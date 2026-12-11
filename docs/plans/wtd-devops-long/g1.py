"""G1 gate for the long-form script: lint (script_lint), reviewer tools (claim coverage + quotes against cached
snapshots), and script.md regenerated from lines.py with the lint report inside it.
Run: .venv/Scripts/python.exe docs/plans/wtd-devops-long/g1.py
Writes script.md, lint-report.md, review-tools.md and review-input.json (the package for the independent reviewer)."""
import json, sys
from pathlib import Path
P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(P))
from exposit import script_lint as SL, review_tools as RT
import lines as LL

# the glossary the linter checks (terms that must be defined before they are used)
GLOSS = {"kernel": "", "orchestrator": "", "replica": "", "load balancer": "", "API gateway": "", "latency": "",
         "throughput": "", "percentile": ""}


def entries():
    """(chapter id, title, target, index in chapter, speaker, emotion, text, claims, note, extra) for every line."""
    for cid, title, target, ls in LL.CHAPTERS:
        for k, ln in enumerate(ls):
            spk, emo, text, claims, note = ln[:5]
            extra = ln[5] if len(ln) > 5 else {}
            yield cid, title, target, k, len(ls), spk, emo, text, claims, note, extra


E = list(entries())
lint_lines = [dict({"text": LL.spoken(t), "speaker": s, "note": n, "chapter": c if k == m - 1 else None,
                    "kind": "q" if t == LL.Q else None}, **x)
              for c, _ti, _tg, k, m, s, _e, t, _cl, n, x in E]
lint = SL.lint(lint_lines, GLOSS)
lint_md = SL.report_md(lint)
(P / "lint-report.md").write_text("# wtd-devops-long: script lint (G1)\n\n" + lint_md, encoding="utf-8")

src = RT.parse_sources(P / "sources_base.md", P / "sources.md")
rev_lines = [{"text": LL.spoken(t), "claims": cl, "kind": "q" if t == LL.Q else None}
             for _c, _ti, _tg, _k, _m, _s, _e, t, cl, _n, _x in E]
cov = RT.coverage(rev_lines, src)
quotes = RT.verify_quotes(src)
found = sum(1 for q in quotes if q["found"])
nf = [q for q in quotes if q["found"] is False]
er = [q for q in quotes if q["found"] is None]
rmd = ["# wtd-devops-long: reviewer tools (G1)", "", RT.coverage_md(cov),
       f"## Quotes against snapshots: {found} found, {len(nf)} not found, {len(er)} fetch errors", ""]
rmd += [f"- {q['claim']}: {'NOT FOUND' if q['found'] is False else 'error ' + str(q.get('error'))}: {q['quote']} ({q['url']})"
        for q in nf + er]
rmd += ["", "Uncited lines for the reviewer to decide (claim id, or kind story/opinion/joke):", ""]
rmd += [f"- line {n}: {rev_lines[n - 1]['text']}" for n in cov["uncited_factual_lines"]]
(P / "review-tools.md").write_text("\n".join(rmd) + "\n", encoding="utf-8")

(P / "review-input.json").write_text(json.dumps({
    "production": "wtd-devops-long", "gate": "G1", "script": "docs/plans/wtd-devops-long/script.md",
    "lines": [dict(l, n=i + 1, speaker=E[i][5], chapter=E[i][0]) for i, l in enumerate(rev_lines)],
    "lint": lint, "waivers_to_check": lint["waived"], "coverage": cov,
    "quotes": {"found": found, "not_found": nf, "errors": er},
    "asks": ["check every waiver", "fail claims backed only by tier 3-4, quotes not found, unknown claim ids",
             "decide every uncited factual line", "fill rubric 1-5 (hook, clarity, pacing, interrupts, payoff, cta) "
             "with one concrete fix each, plus quotes_checked / quotes_not_found"]}, indent=1), encoding="utf-8")

# script.md
out = ["# 6 DevOps & System Design Differences Every Engineer Must Know: script (G1, pending review)", "",
       "Speakers: **T** = the teacher (Stick), **B** = the student (Byte). Emotion per line. `|` = the emphasis pause "
       "(not spoken). Claims: `sources.md`.",
       "Revision 2026-12-12 (2): the owner's G1 review (kernel named before Byte asks; stateless logic; Byte answers the quiz; 401 Unauthorized = unauthenticated; OAuth before OIDC; machine, not node; p99 in plain words; sheepish cold open; pronunciation table PRON in lines.py; outro on the end-slide rule with 0.55 s pauses).", "Revision 2026-12-12: linter fixes (kernel explained by Byte's question and Stick's analogy before first use; a "
       "forward pointer at the end of the cold open, ch5, ch6 and the recap; three lines rewritten below grade 10; the "
       "cold-open hook kept, its lint finding waived on the owner's word).", ""]
tot_s = 0.0
for cid, title, target, ls in LL.CHAPTERS:
    w = sum(LL.words(l[2]) for l in ls)
    s = w / LL.WPS + LL.EXTRA.get(cid, 0) + (LL.CARD if cid.startswith("ch") else 0)
    tot_s += s
    out += [f"## {title}  (~{s:.0f} s, target {target} s, {w} words)", "",
            "| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |", "|---|---|---|---|---|---|---|"]
    for k, ln in enumerate(ls, 1):
        spk, emo, text, claims, note = ln[:5]
        wv = (ln[5] if len(ln) > 5 else {}).get("waive")
        lnote = f"waived: {', '.join(wv)}" if wv else "-"
        out.append(f"| {k} | {spk} | {emo} | {text} | {', '.join(claims) or '-'} | {note or '-'} | {lnote} |")
    out.append("")
words_all = sum(LL.words(l[2]) for _c, _t, _g, ls in LL.CHAPTERS for l in ls)
out.insert(4, f"Length: {words_all} spoken words; estimated total ~{tot_s:.0f} s = {tot_s / 60:.1f} min (hard range 7-10 min).")
# YouTube chapters (estimated from the script; final times come from compose.youtube_timestamps after narration)
chap, t = ["## Chapters (estimated)", ""], 0.0
for cid, title, target, ls in LL.CHAPTERS:
    chap.append(f"- {int(t // 60)}:{int(t % 60):02d} {'Intro' if cid == 'cold' else title}")
    t += sum(LL.words(l[2]) for l in ls) / LL.WPS + LL.EXTRA.get(cid, 0) + (LL.CARD if cid.startswith("ch") else 0)
out[5:5] = chap + [""]
out += ["# Script lint", "", lint_md]
(P / "script.md").write_text("\n".join(out) + "\n", encoding="utf-8")

print(lint_md)
print("\n".join(rmd[:12]))
print(f"quotes: {found} found, {len(nf)} not found, {len(er)} errors; uncited lines: {len(cov['uncited_factual_lines'])}")
