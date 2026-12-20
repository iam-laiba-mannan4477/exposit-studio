"""Automatic best-take selection (pro upgrade 2, 2026-12-11).

Chatterbox varies from take to take: in wtd-devops-1 one take had a tail artefact ("...difference? different. 7"),
and two misread "Kubernetes" and "latency". Instead of checking takes by ear, every line gets N takes and each take is
scored (lower is better):
  - words:   word errors against the script (faster-whisper transcript, aligned with difflib), as a rate;
             extra words after the line (a tail artefact) count as errors too
  - tail:    seconds of sound after the last scripted word ends (+0.25 s grace)
  - clip:    the share of samples at or above 0.99 full scale
  - gaps:    the longest silence inside the line beyond 0.6 s
  - length:  |log(duration / expected)|, expected = words / 2.8 words per second
  - pitch:   curious lines only (not wh-questions: what/why/how/which/who may fall): the rise over the line in semitones (median F0 of the last fifth minus the first half)
             should be a natural 3-5 st (penalised below 3, above 5, more above 6); a range over 10 st is "exaggerated"
score = 10*words + 5*tail + 20*clip + 3*gaps + 2*length + pitch penalty.
pick() keeps the best take and writes every take's scores to <line>.takes.json.

Tail trim (default, 2026-12-12): Chatterbox adds junk words after the line ("kernel. juvenile. mineral", "429. 29.").
Every take is cut after its LAST scripted word before it is scored:
  1. whisper hears the raw take; the first extra word after the last scripted word marks where the junk starts;
  2. the CTC aligner (known-script wav2vec2, on the SPOKEN text, only up to that point) gives the end of the last word;
  3. cut = that end + 0.15 s (never later than the junk start + 0.05 s), a 30 ms fade-out; the raw take is kept;
  4. whisper hears the trimmed take: if the last scripted word was clipped, the cut widens by 0.15 s (twice at most).
A take is rejected when a scripted word is wrong or missing after trimming; each extra word costs 25 points. A line whose
takes are all rejected has no pick (best["ok"] is False) and needs new takes.
make_takes() runs the Chatterbox worker (.venv-tts) once for all takes: one model load."""
from __future__ import annotations
import difflib, json, math, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from . import config

WPS = 2.8


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}


NUMWORDS = set(NUM.values()) | {"ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                                 "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
                                 "hundred", "thousand"}


def _is_num(t: str) -> bool:
    return t.isdigit() or t in NUMWORDS


def _group_nums(tokens: list[str], owners: list | None = None):
    """A number said in pieces ("429", "four twenty nine", "4 29", "3 5 9") is ONE token "#num": a cut never lands inside it,
    and the pieces never count as extra or missing words. With `owners` (one per token) returns the merged first/last owners."""
    out, first, last, i = [], [], [], 0
    while i < len(tokens):
        j = i
        if _is_num(tokens[i]):
            while j + 1 < len(tokens) and _is_num(tokens[j + 1]):
                j += 1
            out.append("#num")
        else:
            out.append(tokens[i])
        if owners is not None:
            first.append(owners[i]); last.append(owners[j])
        i = j + 1
    return (out, first, last) if owners is not None else out


def _words(text: str) -> list[str]:
    return _group_nums(_words_flat(text))


def _words_flat(text: str) -> list[str]:
    text = re.sub(r"(?<=\d)\.(?=\d)", " ", text.replace("\u2019", "'"))            # 2.0 -> 2 0
    text = re.sub(r"(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])", " ", text)           # p99 -> p 99
    text = re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", " ", text)                        # eighty-six -> eighty six (x86 = x eighty-six)
    out = []
    for w in text.split():
        n = _norm(w)
        if n:
            out.append(NUM.get(n, n))
    return out


def compare(ref: list[str], hyp: list[str]) -> dict:
    """Align the heard words to the script. Returns {"pairs": [(ref i, heard j)], "missing": [ref i], "extra": [heard j]}.
    Spacing differences (OpenID / open ID, containerd / container d) and a near-miss spelling (ratio >= 0.8) count as
    heard; a different word is missing (and extra)."""
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    pairs, missing, extra = [], [], []
    joined = lambda ws: "".join(ws)
    if joined(ref) == joined(hyp) and ref:
        pairs = [(i, min(i, len(hyp) - 1)) for i in range(len(ref) - 1)] + [(len(ref) - 1, len(hyp) - 1)]
        return {"pairs": pairs, "missing": [], "extra": []}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            pairs += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        elif op == "delete":
            missing += range(i1, i2)
        elif op == "insert":
            extra += range(j1, j2)
        else:
            rs, hs = ref[i1:i2], hyp[j1:j2]
            if difflib.SequenceMatcher(None, joined(rs), joined(hs)).ratio() >= 0.85 and len(joined(rs)) > 3:
                pairs += [(i, min(j1 + (i - i1), j2 - 1)) for i in range(i1, i2 - 1)] + [(i2 - 1, j2 - 1)]
            elif len(rs) == len(hs):
                for k, (r, h) in enumerate(zip(rs, hs)):
                    if difflib.SequenceMatcher(None, r, h).ratio() >= 0.8:
                        pairs.append((i1 + k, j1 + k))
                    else:
                        missing.append(i1 + k); extra.append(j1 + k)
            else:
                missing += range(i1, i2); extra += range(j1, j2)
    return {"pairs": pairs, "missing": sorted(missing), "extra": sorted(extra)}


def first_full_match(ref: list[str], hyp: list[str]) -> int | None:
    """The length L of the SHORTEST heard prefix that matches the whole script in order (no missing, no extra word), or
    None. The script ends at heard token L-1; everything after it is junk, even if it repeats a script word."""
    if not ref:
        return None
    for n in range(1, len(hyp) + 1):
        c = compare(ref, hyp[:n])
        if not c["missing"] and not c["extra"]:
            return n
    return None


def _heard(rec: list[dict], last: bool = False):
    """(heard tokens, the rec index each token came from) for a recogniser result. A token made of several pieces (a
    number) comes from its FIRST piece, or from its LAST piece with last=True (use that for where the token ends)."""
    toks, own = [], []
    for k, r in enumerate(rec):
        for t in _words_flat(r["w"]):
            toks.append(t); own.append(k)
    g, first, lastp = _group_nums(toks, own)
    return (g, lastp) if last else (g, first)


def f0_track(a: np.ndarray, sr: int, fmin: float = 70.0, fmax: float = 400.0, hop: float = 0.01, win: float = 0.04,
             thr: float = 0.3):
    """YIN pitch tracker (de Cheveigne and Kawahara 2002): the cumulative-mean-normalised difference function, the
    first dip under `thr`, parabolic refinement; then a 5-frame median and octave correction against the running
    median (plain autocorrelation jumps octaves on real voices). Returns [(t, hz or None)]."""
    n, h = int(win * sr), int(hop * sr)
    lo, hi = max(2, int(sr / fmax)), int(sr / fmin)
    raw = []
    for i in range(0, max(0, len(a) - n - hi), h):
        x = a[i:i + n + hi].astype(np.float64)
        if float(np.dot(x[:n], x[:n])) < 1e-5 * n:
            raw.append((i / sr, None)); continue
        # d(tau) = sum_j (x_j - x_{j+tau})^2 for j < n, via FFT correlation and cumulative energies
        fx = np.fft.rfft(x, 2 * len(x))
        corr = np.fft.irfft(fx * np.conj(np.fft.rfft(x[:n], 2 * len(x))))[:hi + 1]
        e = np.cumsum(np.concatenate([[0.0], x ** 2]))
        taus = np.arange(hi + 1)
        d = e[n] + (e[taus + n] - e[taus]) - 2 * corr
        d[0] = 0.0
        cm = d[1:] * np.arange(1, hi + 1) / np.maximum(np.cumsum(d[1:]), 1e-12)
        cm = np.concatenate([[1.0], cm])
        k = None
        for tau in range(lo, hi):
            if cm[tau] < thr:
                while tau + 1 < hi and cm[tau + 1] < cm[tau]:
                    tau += 1
                k = tau
                break
        if k is None:
            raw.append((i / sr, None)); continue
        if 1 <= k < hi - 1:                                   # parabolic interpolation
            a0, b0, c0 = cm[k - 1], cm[k], cm[k + 1]
            den = a0 - 2 * b0 + c0
            k = k + (0.5 * (a0 - c0) / den if den else 0.0)
        raw.append((i / sr, sr / k))
    hz = np.array([f if f else np.nan for _, f in raw])
    out = []
    for j, (t, f) in enumerate(raw):
        if f is None:
            out.append((t, None)); continue
        w = hz[max(0, j - 2): j + 3]
        med = float(np.nanmedian(w))
        while f > med * 1.6:                                   # octave correction
            f /= 2
        while f < med / 1.6:
            f *= 2
        out.append((t, f))
    return out


def pitch_stats(a: np.ndarray, sr: int):
    """(rise in semitones, range in semitones) over the voiced frames, or (None, None)."""
    hz = [f for _, f in f0_track(a, sr) if f]
    if len(hz) < 8:
        return None, None
    st = 12 * np.log2(np.array(hz) / 100.0)
    m = len(st)
    rise = float(np.median(st[-max(3, m // 5):]) - np.median(st[: m // 2]))
    return rise, float(np.percentile(st, 90) - np.percentile(st, 10))


def _active(a, sr, thr_db=-40.0, hop=0.01):
    """Times (s) of 10 ms frames louder than thr_db."""
    h = int(hop * sr)
    fr = a[: len(a) // h * h].reshape(-1, h)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    return np.nonzero(db > thr_db)[0] * hop


def quiet_after(a: np.ndarray, sr: int, t: float, thr_db: float = -40.0, hop: float = 0.01) -> bool:
    """True when the audio after time t never rises above thr_db (10 ms RMS frames): silence or breath, not speech."""
    seg = a[max(0, int(t * sr)):]
    h = int(hop * sr)
    if len(seg) < h:
        return True
    fr = seg[: len(seg) // h * h].reshape(-1, h)
    return bool((20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9) < thr_db).all())


FILLER_WORDS = {"so", "okay", "ok", "well", "and", "but", "now", "hmm", "hm", "oh", "ah", "right", "wait", "hey", "then", "alright",
                "like", "um", "uh", "yeah", "yes", "no", "wow", "see"}
WH_WORDS = {"what", "whats", "why", "how", "which", "who", "whom", "whose", "where", "when"}


def is_wh_question(text: str) -> bool:
    """A wh-question ("What's the difference?"): a falling end is natural, so no pitch rule applies to it."""
    t = text.strip()
    if not t.endswith("?"):
        return False
    words = re.findall(r"[A-Za-z']+", t.lower())
    while words and words[0] in FILLER_WORDS:             # "So how...?", "Okay, but why...?"
        words.pop(0)
    return bool(words and words[0].replace("'", "") in WH_WORDS)


def score(wav, text: str, emotion: str = "", recognise=None) -> dict:
    """Score one take. `recognise(audio16k) -> [{w, s, e}]` defaults to exposit.align.recognise."""
    from . import align
    rec_fn = recognise or (lambda x: align.recognise_checked(x, text))
    a, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    from scipy.signal import resample_poly
    g = math.gcd(sr, 16000)
    rec = rec_fn(resample_poly(a, 16000 // g, sr // g).astype(np.float32))
    ref = _words(text)
    hyp, owner = _heard(rec)
    _, owner_end = _heard(rec, last=True)
    cmp = compare(ref, hyp)
    missing, extra = len(cmp["missing"]), len(cmp["extra"])
    last_j = max((j for _, j in cmp["pairs"]), default=None)
    trail = sum(1 for j in cmp["extra"] if last_j is None or j > last_j)
    halluc = 0
    if trail and last_j is not None and quiet_after(a, sr, float(rec[owner_end[last_j]]["e"]) + 0.05):
        halluc, extra, trail = trail, extra - trail, 0           # words "heard" over silence: Whisper hallucinating, not junk
    words = (missing + extra) / max(1, len(ref))
    act = _active(a, sr)
    dur = float(act[-1] - act[0] + 0.01) if len(act) else 0.0
    # the end of the last SCRIPTED word that was heard
    last_end = float(rec[owner_end[last_j]]["e"]) if last_j is not None else None
    tail = max(0.0, float(act[-1]) - (last_end + 0.25)) if (len(act) and last_end is not None) else 0.0
    clip = float(np.mean(np.abs(a) >= 0.99))
    gaps = 0.0
    if len(act) > 1:
        gaps = max(0.0, float(np.max(np.diff(act))) - 0.6)
    expected = max(0.4, len(ref) / WPS)
    length = abs(math.log(max(0.05, dur) / expected))
    pitch_rule = emotion == "curious" and not is_wh_question(text)   # only yes/no questions must rise
    rise, rng = pitch_stats(a, sr) if pitch_rule else (None, None)
    pen = 0.0
    if pitch_rule:
        pen = 1.5 if rise is None else (max(0.0, 3.0 - rise) * 0.5 + max(0.0, rise - 5.0) * 0.4
               + max(0.0, rise - 6.0) * 0.6 + max(0.0, (rng or 0) - 10.0) * 0.3)   # natural rise 3-5 st; >6 too dramatic
    rejected = missing > 0                     # a scripted word is wrong or missing: this take cannot be used
    total = 10 * words + 25 * extra + (100 if rejected else 0) + 5 * tail + 20 * clip + 3 * gaps + 2 * length + pen
    return {"wav": str(wav), "heard": " ".join(r["w"] for r in rec), "words": round(words, 3), "missing": missing,
            "extra": extra, "trail_extra": trail, "hallucinated": halluc, "rejected": rejected, "tail": round(tail, 3),
            "clip": round(clip, 5), "gaps": round(gaps, 3), "length": round(length, 3),
            "rise_st": None if rise is None else round(rise, 2), "range_st": None if rng is None else round(rng, 2),
            "score": round(total, 3)}


MARGIN, FADE = 0.15, 0.03          # cut after the last scripted word by this much (s), with this fade-out (s)


def _mono16(wav):
    from scipy.signal import resample_poly
    a, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    g = math.gcd(sr, 16000)
    return a, sr, resample_poly(a, 16000 // g, sr // g).astype(np.float32)


def _ctc_ends(items):
    from . import align_ctc
    return align_ctc.word_ends_many(items) if align_ctc.available() else [None] * len(items)


def trim_takes(jobs: list[dict], recognise=None, aligner=None, outdir=None, margin: float = MARGIN, fade: float = FADE) -> list[dict]:
    """Cut the junk after the last scripted word of every take. jobs: [{"wav", "text", "spoken"?}] (`spoken` is the text
    the voice was given, default: tts.spoken(text)). The raw take is kept; the trimmed copy goes to <take folder>/trim/.
    `recognise(audio16k, text) -> [{w, s, e}]` and `aligner([(wav, spoken, limit_s)]) -> [{"end"} or None]` can be faked.
    Returns one dict per job: {"raw", "wav" (the trimmed file), "cut", "duration", "junk_start", "ctc_end", "end_source",
    "widened", "raw_heard"}. One whisper pass per take, ONE aligner process for all takes."""
    from . import align, tts
    rec_fn = recognise or (lambda x, text: align.recognise_checked(x, text))
    info = []
    for j in jobs:                                              # 1. where does the junk start?
        a, sr, a16 = _mono16(j["wav"])
        rec = rec_fn(a16, j["text"])
        ref, (hyp, owner), (_h2, owner_end) = _words(j["text"]), _heard(rec), _heard(rec, last=True)
        cmp = compare(ref, hyp)
        full = first_full_match(ref, hyp)                       # the first complete in-order match of the script
        if full is not None:
            last_j = full - 1
            trailing = list(range(full, len(hyp)))              # everything after it is junk, repeats included
        else:
            last_j = max((y for _, y in cmp["pairs"]), default=None)
            trailing = [y for y in cmp["extra"] if last_j is not None and y > last_j]
        wend = float(rec[owner_end[last_j]]["e"]) if last_j is not None else None
        if trailing and wend is not None and quiet_after(a, sr, wend + 0.05):
            trailing = []                                       # the "junk" is over silence: Whisper hallucinating, nothing to cut
        info.append({"job": j, "a": a, "sr": sr, "last_is_num": bool(ref and ref[-1] == "#num"), "dur": len(a) / sr, "rec": rec, "last_j": last_j, "owner": owner,
                     "junk": float(rec[owner[min(trailing)]]["s"]) if trailing else None,
                     "whisper_end": float(rec[owner_end[last_j]]["e"]) if last_j is not None else None})
    spoken = lambda j: j.get("spoken") or tts.spoken(j["text"])
    todo = [(k, (x["job"]["wav"], spoken(x["job"]), (x["junk"] + 0.10) if x["junk"] is not None else None))
            for k, x in enumerate(info) if x["last_j"] is not None]
    ends = (aligner or _ctc_ends)([t for _, t in todo])          # 2. the exact end of the last word (one model load)
    for (k, _), e in zip(todo, ends):
        info[k]["ctc_end"] = None if e is None else float(e["end"])
    res = []
    for x in info:                                              # 3. cut, fade, verify
        j = x["job"]
        end, src = x.get("ctc_end"), "ctc"
        if end is None:
            end, src = x["whisper_end"], "whisper" if x["whisper_end"] is not None else "none"
        out = Path(outdir or Path(j["wav"]).parent / "trim") / Path(j["wav"]).name
        out.parent.mkdir(parents=True, exist_ok=True)
        r = {"raw": str(j["wav"]), "wav": str(out), "duration": round(x["dur"], 3), "junk_start": x["junk"],
             "ctc_end": x.get("ctc_end"), "end_source": src, "widened": 0, "cut": None,
             "raw_heard": " ".join(w["w"] for w in x["rec"])}
        if end is None:                                         # nothing of the script was heard: keep it whole (it will be rejected)
            sf.write(str(out), x["a"], x["sr"]); res.append(r); continue
        if x["last_is_num"] and x["whisper_end"] is not None:
            end = max(end, x["whisper_end"])                    # a number said in pieces: never cut inside it
        cut = end + margin                                      # no junk word: the last scripted word's end + margin
        if x["junk"] is not None:
            gap = x["junk"] - end                               # silence between the last scripted word and the first junk word
            if gap < 0.05:
                cut = end + max(gap, 0.0) / 2                   # nearly touching: cut at the middle of the gap
            else:
                cut = min(end + margin, x["junk"] - 0.03)       # never closer than 30 ms to the junk
        for widen in range(3):
            c = min(x["dur"], cut + 0.15 * widen)
            n = int(c * x["sr"])
            seg = x["a"][:n].copy()
            f = min(len(seg), int(fade * x["sr"]))
            if f:
                seg[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)).astype(np.float32) ** 2
            sf.write(str(out), seg, x["sr"])
            if c >= x["dur"] - 1e-3:
                break
            _, _, s16 = _mono16(out)
            ref = _words(j["text"]); hyp, _o = _heard(rec_fn(s16, j["text"]))
            if (len(ref) - 1) in {i for i, _ in compare(ref, hyp)["pairs"]}:
                break                                           # the last scripted word is still there
            r["widened"] = widen + 1                            # the cut clipped it: widen and look again
        r["cut"] = round(c, 3)
        res.append(r)
    return res


def pick_many(lines: list[dict], recognise=None, aligner=None, trim: bool = True, margin: float = MARGIN) -> list[dict]:
    """Trim (one aligner load for ALL takes), score and pick for several lines.
    lines: [{"takes": [wav], "text", "emotion"?, "out"?, "spoken"?}]. Returns, per line, the best take's score dict plus
    "ok" (False when every take is rejected: then no `out` file is written and the line needs new takes) and "n".
    <out>.takes.json lists every take with its scores, what was heard after trimming, and how it was cut."""
    from . import align
    flat = [(i, {"wav": t, "text": ln["text"], "spoken": ln.get("spoken")}) for i, ln in enumerate(lines) for t in ln["takes"]]
    trimmed = trim_takes([j for _, j in flat], recognise, aligner, margin=margin) if trim else None
    rec_for = (lambda text: (lambda x: recognise(x, text))) if recognise else (lambda text: (lambda x: align.recognise_checked(x, text)))
    per = [[] for _ in lines]
    for k, (i, j) in enumerate(flat):
        ln = lines[i]
        sc = score(trimmed[k]["wav"] if trim else j["wav"], ln["text"], ln.get("emotion", ""), rec_for(ln["text"]))
        sc["raw"] = str(j["wav"])
        if trim:
            sc.update(cut=trimmed[k]["cut"], duration_raw=trimmed[k]["duration"], junk_start=trimmed[k]["junk_start"],
                      end_source=trimmed[k]["end_source"], widened=trimmed[k]["widened"], raw_heard=trimmed[k]["raw_heard"])
        per[i].append(sc)
    out = []
    for ln, scored in zip(lines, per):
        scored.sort(key=lambda s: s["score"])
        usable = [s for s in scored if not s["rejected"]]
        best = dict(usable[0] if usable else scored[0], ok=bool(usable), n=len(scored))
        if ln.get("out"):
            o = Path(ln["out"])
            if usable:
                a, sr = sf.read(best["wav"], dtype="float32")
                sf.write(str(o), a, sr)
            elif o.exists():
                o.unlink()                                      # a stale pick from an older, untrimmed run must not survive
            o.with_suffix(".takes.json").write_text(json.dumps(
                {"text": ln["text"], "emotion": ln.get("emotion", ""), "picked": best["wav"] if usable else None,
                 "ok": bool(usable), "takes": scored}, indent=1), encoding="utf-8")
        out.append(best)
    return out


def pick(takes: list, text: str, emotion: str = "", out=None, recognise=None, spoken=None, trim: bool = True,
         aligner=None) -> dict:
    """Trim, score and pick the best take of ONE line (see pick_many); copy it to `out`; write <out>.takes.json.
    `recognise` here takes the audio only: recognise(audio16k) -> [{w, s, e}] (a fake, in tests)."""
    rec = (lambda x, _t: recognise(x)) if recognise else None
    return pick_many([{"takes": takes, "text": text, "emotion": emotion, "out": out, "spoken": spoken}], rec, aligner, trim)[0]


def make_takes(jobs: list[dict], n: int, workdir: Path) -> dict:
    """Generate n Chatterbox takes of every job (one worker process, one model load). Returns {job out: [take paths]}."""
    workdir = Path(workdir); workdir.mkdir(parents=True, exist_ok=True)
    all_jobs, takes = [], {}
    for j in jobs:
        stem = Path(j["out"]).stem
        ps = [str(workdir / f"{stem}_take{k}.wav") for k in range(n)]
        takes[j["out"]] = ps
        all_jobs += [dict(j, out=p) for p in ps]
    jf = workdir / "takes_jobs.json"
    jf.write_text(json.dumps(all_jobs, indent=1), encoding="utf-8")
    from .heavy import heavy
    with heavy("chatterbox"):
        subprocess.run([str(config.tts_python()), str(config.ROOT / "exposit" / "tts_chatterbox_worker.py"), str(jf)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return takes
