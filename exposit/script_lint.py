"""Script linter gate (pro upgrade 9, 2026-12-11). Runs on a script BEFORE narration (gate A/B). Errors fail the
gate; warnings are listed for the writer and the reviewer.

Input: lines = [{"text", "speaker"?, "chapter"?, "note"? (an on-screen beat), "kind"? ("cta", "payoff", "q")}].
Times are estimated at WPS words per second (2.6) plus a 0.3 s breath per line, unless a line has "t".

Rules (YouTube Help, "key moments for audience retention": viewers decide in the first 30 s; dips show where they
leave; "consider introducing the compelling content earlier"):
  hook        error  the first question or promise starts within 5 s
  promise     error  a payoff promise ("by the end", "you'll", "here's", "in the next" ...) within 30 s
  interrupts  warn   no stretch over 30 s without an on-screen beat (a line with a "note"); long-form only
  open_loop   warn   each chapter's last line points forward (a question, "next", "but", "coming up" ...)
  grade       warn   explanation lines above Flesch-Kincaid grade 10 (target 7-9; textstat, MIT)
  long        warn   sentences over 20 words
  passive     warn   passive voice ("is/was/been ... -ed/-en" + optional "by")
  jargon      error  a glossary term used before the line that defines it (naming it in a question is a set-up)
  you         warn   under 15% of lines address the viewer ("you", "your")
  cta         error  a call to action (subscribe / like / comment / follow) before the first payoff
A line may be marked kind "hook" (a story or stakes hook counts for the 5 s rule), and may carry
"waive": {"rule": "reason"}: the finding moves to "waived", listed with its reason for the reviewer.
lint(lines, glossary=None, long_form=True) -> {"ok", "errors", "warnings", "waived", "stats"}; report_md(result) -> markdown.
"""
from __future__ import annotations
import re

WPS = 2.6
PROMISE = re.compile(r"\b(by the end|you'll (know|see|learn|never)|here's (how|why|what|the)|in the next|"
                     r"i'll show you|let's (find out|see)|stick around|you're about to)\b", re.I)
FORWARD = re.compile(r"(\?\s*$|\b(next|but|coming up|which brings|so what|here's the catch|let's see|until)\b)", re.I)
CTA = re.compile(r"\b(subscribe|hit (the )?like|leave a comment|comment below|follow (for|me))\b", re.I)
PASSIVE = re.compile(r"\b(is|are|was|were|be|been|being|gets|got)\s+(\w+ly\s+)?(\w+ed|built|done|made|given|known|"
                     r"seen|shown|taken|written|run|sent|held|kept|set|split|spread)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|you'll|you've|yourself)\b", re.I)
DEFINES = re.compile(r"\b(is|are|means|mean|stands for|refers to|is called|are called)\b|—|:|=", re.I)


def _words(s):
    return len(s.split())


def _times(lines):
    t, out = 0.0, []
    for ln in lines:
        s = float(ln["t"]) if "t" in ln else t
        e = s + _words(ln["text"]) / WPS
        out.append((s, e))
        t = e + 0.3
    return out


def _fk(text):
    try:
        import textstat
        return float(textstat.flesch_kincaid_grade(text))
    except Exception:                                   # the formula, if textstat is missing
        ws = re.findall(r"[A-Za-z']+", text)
        sy = sum(max(1, len(re.findall(r"[aeiouy]+", w.lower())) - (w.lower().endswith("e") and len(w) > 3)) for w in ws)
        ss = max(1, len(re.findall(r"[.!?]+", text)) or 1)
        return 0.39 * len(ws) / ss + 11.8 * sy / max(1, len(ws)) - 15.59


def lint(lines: list[dict], glossary: dict | None = None, long_form: bool = True) -> dict:
    errors, warnings = [], []
    tt = _times(lines)
    dur = tt[-1][1] if tt else 0.0

    def add(lst, rule, i, msg):
        lst.append({"rule": rule, "line": i + 1 if i is not None else None,
                    "t": round(tt[i][0], 1) if i is not None else None, "msg": msg})

    hook = next((i for i, ln in enumerate(lines) if "?" in ln["text"] or PROMISE.search(ln["text"])
                 or ln.get("kind") == "hook"), None)
    if hook is None or tt[hook][0] > 5.0:
        add(errors, "hook", hook, "no question or promise in the first 5 s" + (f" (first at {tt[hook][0]:.1f} s)" if hook is not None else ""))
    prom = next((i for i, ln in enumerate(lines) if PROMISE.search(ln["text"]) or ln.get("kind") == "promise"), None)
    if prom is None or tt[prom][0] > 30.0:
        add(errors, "promise", prom, "no payoff promise in the first 30 s")
    if long_form:
        beats = [tt[i][0] for i, ln in enumerate(lines) if ln.get("note")] + [dur]
        prev = 0.0
        for b in sorted(beats):
            if b - prev > 30.0:
                i = max(k for k, (s, _) in enumerate(tt) if s <= prev + 30.0)
                add(warnings, "interrupts", i, f"{b - prev:.0f} s with no on-screen beat ({prev:.0f}-{b:.0f} s)")
            prev = b
    chapters = {}
    for i, ln in enumerate(lines):
        if ln.get("chapter") is not None:
            chapters[ln["chapter"]] = i
    for ch, i in list(chapters.items())[:-1]:
        if not FORWARD.search(lines[i]["text"]):
            add(warnings, "open_loop", i, f"chapter {ch} ends without pointing forward")
    for i, ln in enumerate(lines):
        txt = ln["text"]
        for sent in re.split(r"(?<=[.!?])\s+", txt):
            if _words(sent) > 20:
                add(warnings, "long", i, f"{_words(sent)} words in one sentence")
        if _words(txt) >= 6 and ln.get("kind") not in ("cta", "q"):
            g = _fk(txt)
            if g > 10.0:
                add(warnings, "grade", i, f"grade {g:.1f} (target 7-9)")
        m = PASSIVE.search(txt)
        if m:
            add(warnings, "passive", i, f"passive voice: '{m.group(0)}'")
    for term, _def in (glossary or {}).items():
        pat = re.compile(r"\b" + re.escape(term) + r"\b", re.I)
        # naming a term in a question ("VM or container?") sets it up; it is not a use that needs the definition
        uses = [i for i, ln in enumerate(lines) if pat.search(ln["text"]) and not ln["text"].rstrip().endswith("?")]
        defs = [i for i in uses if DEFINES.search(lines[i]["text"])]
        if uses and (not defs or uses[0] < defs[0]):
            add(errors, "jargon", uses[0], f"'{term}' is used before it is defined" + ("" if defs else " (never defined)"))
    you = sum(1 for ln in lines if YOU.search(ln["text"])) / max(1, len(lines))
    if you < 0.15:
        add(warnings, "you", None, f"only {you:.0%} of lines talk to the viewer (target >= 15%)")
    pay = next((i for i, ln in enumerate(lines) if ln.get("kind") == "payoff"), None)
    first_pay_t = tt[pay][0] if pay is not None else min(30.0, dur * 0.25)
    for i, ln in enumerate(lines):
        if CTA.search(ln["text"]) and tt[i][0] < first_pay_t:
            add(errors, "cta", i, f"call to action at {tt[i][0]:.1f} s, before the first payoff ({first_pay_t:.1f} s)")
    # waivers: a line may carry "waive": {"rule": "reason"}; the finding moves to "waived" (the reviewer sees it)
    waived = []
    for lst in (errors, warnings):
        for x in list(lst):
            w = (lines[x["line"] - 1].get("waive") or {}) if x["line"] else {}
            if x["rule"] in w:
                lst.remove(x)
                waived.append(dict(x, reason=w[x["rule"]]))
    stats = {"lines": len(lines), "words": sum(_words(l["text"]) for l in lines), "seconds": round(dur, 1),
             "you_share": round(you, 2), "mean_grade": round(sum(_fk(l["text"]) for l in lines) / max(1, len(lines)), 1)}
    return {"ok": not errors, "errors": errors, "warnings": warnings, "waived": waived, "stats": stats}


def report_md(r: dict) -> str:
    out = [f"## Script lint: {'PASS' if r['ok'] else 'FAIL'}", "",
           f"{r['stats']['lines']} lines, {r['stats']['words']} words, ~{r['stats']['seconds']} s; mean grade "
           f"{r['stats']['mean_grade']}; 'you' in {r['stats']['you_share']:.0%} of lines.", ""]
    for kind in ("errors", "warnings"):
        if r.get(kind):
            out += [f"**{kind.title()}**", "", "| Rule | Line | t (s) | Issue |", "|---|---|---|---|"]
            out += [f"| {x['rule']} | {x['line'] or '-'} | {x['t'] if x['t'] is not None else '-'} | {x['msg']} |" for x in r[kind]]
            out.append("")
    if r.get("waived"):
        out += ["**Waived (with reasons; the reviewer checks them)**", "", "| Rule | Line | Issue | Reason |", "|---|---|---|---|"]
        out += [f"| {x['rule']} | {x['line']} | {x['msg']} | {x['reason']} |" for x in r["waived"]]
        out.append("")
    return "\n".join(out)
