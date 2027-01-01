"""Narration for goal-drift-short (REDO): Chatterbox on ref_voice.wav, 3 takes per line, best take picked and tail-trimmed
(voice_takes.pick_many), then polished, joined and CTC-measured by tts.narrate_scene.
Length = narration + gaps + the storyboard holds, without the end slide. Target 65-75 s (owner, 2026-12-31): reported only,
no line is ever left out. The end slides are the approved end-yt.wav / end.wav, copied whole.
One spelling everywhere (owner, 2026-12-31): AI = "ay eye", "Open A I" = "Open ay eye". A take of a line with either is
usable only if (letters()) no "AI" in it sounds doubled, missing or wrong (hear.py), Whisper writes no "AII" / "II", and
"I" follows "A" without a pause. The same check runs again on the finished narration.
MUST-HEAR words (poetry, goal drift): a take is usable only if Whisper (no prompt) AND a free wav2vec2 decode (hear.py) both
read them. Neither can prove the sound is right: listen to audio/listen_*.wav.
Exit status is 1 if any line or check fails, so run_all is not started on bad audio (--accept s05,s11 after listening).
A line with no passing take gets TAKES more, for that line only, up to ROUNDS x TAKES takes; then it stops.
Resumable: run the same command again; finished takes are kept, changed lines are re-recorded.
--redo s01,s12 throws those lines' takes away first (leave it out when resuming). --takes N (default 3).
Run in the container from /app: /opt/venv/bin/python -u docs/plans/goal-drift-short/narrate.py   (--status, --redo, --takes, --accept)
Out: audio/narration.wav, audio/part<n>.wav + .timing.json, audio/narration.json, audio/report.md."""
from __future__ import annotations
import gc, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from lines import LINES
from exposit import config as C, tts, voice_takes as VT

A = H / "audio"
REF = R / "docs" / "plans" / "voice-samples" / "ref_voice.wav"
END_SRC = C.DATA / "productions" / "p7d3d7219a3" / "audio"
ENDS = ("end-yt.wav", "end.wav")
PRESET = dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7)
TAKES = int(sys.argv[sys.argv.index("--takes") + 1]) if "--takes" in sys.argv else 3
NAME = "Open A I"
SAY = "Open ay eye"                         # owner, 2026-12-31: one spelling, no dots, no hyphen, no fallback
MAX_ONSET, MAX_QUIET = 0.35, 0.15           # "A" -> "I": the dropped-I takes had 0.6-0.76 s and 0.52-0.74 s
MAX_EXTRA, MAX_MISSING = -4.0, 0.0          # hear.py scores above these fail (measured values: see hear.py)
DOUBLE_TEXT = re.compile(r"\b(?:open)?(?:a{2,}i+|a+i{2,}|ii+|i[ -]+i|a[ -]+i[ -]+i)\b", re.I)    # "AII", "II", "I -I"
ROUNDS = 4                                  # "ay eye" still comes out doubled in many takes
MAX_S, MIN_S = 75.0, 65.0                   # target, reported only
GROUPS = (("s01", "s08"), ("s09", "s10"), ("s11", "s13"))   # split at the storyboard holds
JOINS = (0.26 + 0.4, 0.26 + 0.6)                            # breath gap + hold before the freeze (s09) and after the power-off (s10)
MUST = {"s05": "poetry", "s08": "poetry", "s11": "goal drift"}
MUST_SAY = {"poetry": "poe-a-tree", "goal drift": "goal, drift"}      # fallback spelling if no take is heard right
ACCEPT = set(sys.argv[sys.argv.index("--accept") + 1].split(",")) if "--accept" in sys.argv else set()
TEXT = {i: t for i, _b, t, _c, _k in LINES}


def variants():
    f = A / "variants.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def spoken(uid):
    v = variants()
    table = {"AI": "ay eye", NAME: SAY}
    if uid in MUST and v.get(uid + ":word"):
        table[MUST[uid]] = v[uid + ":word"]
    return tts.spoken(TEXT[uid], table)


def stem(uid):
    return f"{uid}_{hashlib.sha1(spoken(uid).encode()).hexdigest()[:8]}"


def takes(uid, more=0):
    """TAKES paths, or as many as a retry round already made (plus `more` new ones)."""
    have = [int(p.stem.rsplit("take", 1)[1]) + 1 for p in (A / "takes").glob(f"{stem(uid)}_take*.wav")]
    return [A / "takes" / f"{stem(uid)}_take{k}.wav" for k in range(max([TAKES, *have]) + more)]


def fix_heard(rec):
    """Whisper writes "17th" for "seventeenth"; spell it out so a correct take is not rejected."""
    return [dict(r, w=re.sub(r"\b17th\b", "seventeenth", r["w"])) for r in rec]


def recognise(audio, text):
    from exposit import align
    return fix_heard(align.recognise_checked(audio, text))


def has_ai():
    return [u for u in TEXT if NAME in TEXT[u] or re.search(r"\bAI\b", TEXT[u])]


def ai_words(text):
    """The line as letters, every AI (also in "Open A I") as ONE token "AI"."""
    return re.sub(r"[^A-Za-z' ]", " ", text.replace(NAME, "Open AI")).split()


def both_heard(words):
    """The recogniser wrote both letters after "Open"."""
    s = re.sub(r"[^a-z]", "", " ".join(words).lower())
    return "openai" in s or "openayeye" in s


def letters(items):
    """[(wav, line text)] -> [(ok, note)]. Every "AI" of the line: no extra, missing or wrong letter sound (hear.py), no
    "AII" / "II" in Whisper's transcript, and "I" follows "A" without a pause."""
    from exposit import align, align_ctc
    if not items:
        return []
    scores = decode([dict(wav=str(w), words=ai_words(x)) for w, x in items])
    jobs = [{"wav": str(w), "words": " ".join("A I" if t == "AI" else t for t in ai_words(x)).split(), "spans": None}
            for w, x in items]
    out = []
    for (wav, text), job, res, sc in zip(items, jobs, align_ctc._run(jobs), scores):
        a, sr = sf.read(str(wav), dtype="float32")
        g = 16000 / sr
        a16 = np.interp(np.arange(int(len(a) * g)) / g, np.arange(len(a)), a).astype(np.float32)
        heard = " ".join(r["w"] for r in align.recognise_checked(a16, text))
        ws, h = job["words"], int(0.02 * sr)
        ok, notes = not DOUBLE_TEXT.search(heard) and (NAME not in text or both_heard([heard])), []
        pairs = [i for i in range(len(ws) - 1) if ws[i:i + 2] == ["A", "I"]]
        assert len(pairs) == len(sc) > 0, (text, ws, sc)
        for k, (score, reading, missing) in zip(pairs, sc):
            x, y = res["words"][k], res["words"][k + 1]
            if not (x and y):
                ok = False; notes.append("letters not aligned"); continue
            seg = a[int(x["s"] * sr):int(y["s"] * sr)]
            quiet = 0.02 * sum(np.sqrt(np.mean(seg[i:i + h] ** 2)) < 10 ** (-35 / 20) for i in range(0, len(seg) - h + 1, h))
            onset = y["s"] - x["s"]
            ok = ok and score <= MAX_EXTRA and missing <= MAX_MISSING and onset <= MAX_ONSET and quiet <= MAX_QUIET
            notes.append(f"AI at {x['s']:.2f} s: extra-sound {score:+.1f} (limit {MAX_EXTRA:+.0f}, nearest wrong {reading!r}), "
                         f"dropped-letter {missing:+.1f} (limit {MAX_MISSING:+.0f}), "
                         f"A->I {onset:.2f} s, quiet {quiet:.2f} s")
        out.append((bool(ok), "; ".join(notes) + f"; heard {heard!r}"))
    align._model = None; gc.collect()
    return out


def save_variant(key, value):
    (A / "variants.json").write_text(json.dumps(dict(variants(), **{key: value})), encoding="utf-8")


def good_takes():
    """{line: takes that pass the letters and must-hear checks}. No must-hear pass: record the fallback spelling."""
    good = {}
    for u, word in MUST.items():
        for say in (None, MUST_SAY[word]):
            if say:
                if variants().get(u + ":word") == say:
                    break
                print(f"{u}: no take says {word!r}, recording it as {say!r}", flush=True)
                save_variant(u + ":word", say)
                generate([u])
            res = must_hear([(u, p) for p in takes(u)])
            for p, (ok, note) in zip(takes(u), res):
                print(f"   {p.name} {'PASS' if ok else 'fail'}: {note}", flush=True)
            good[u] = [p for p, (ok, _) in zip(takes(u), res) if ok]
            if good[u]:
                break
        if not good[u]:         # neither spelling was heard: keep the natural one for listening / --accept
            (A / "variants.json").write_text(json.dumps({k: v for k, v in variants().items() if k != u + ":word"}), encoding="utf-8")
    for u in has_ai():
        good[u] = and_retry(u, good.get(u))
    return good


def and_retry(u, must_ok):
    """The takes of one line that pass letters() (and the must-hear check). None usable: make TAKES more and check those."""
    seen, passed = set(), []
    while True:
        new = [p for p in takes(u) if p not in seen]
        res = letters([(p, TEXT[u]) for p in new])
        for p, (ok, note) in zip(new, res):
            print(f"   {p.name} {'PASS' if ok else 'fail'}: {note}", flush=True)
        ok_new = [p for p, (ok, _) in zip(new, res) if ok]
        if u in MUST and ok_new:                       # a MUST line has to pass both checks
            fresh_ = [p for p in ok_new if p not in (must_ok or [])]
            heard = dict(zip(fresh_, must_hear([(u, p) for p in fresh_])))
            ok_new = [p for p in ok_new if p not in heard or heard[p][0]]
        seen.update(new); passed += ok_new
        # pick() also rejects a take with a wrong or missing word: do not stop before one survives that
        if passed and VT.pick_many([{"takes": [str(p) for p in passed], "text": TEXT[u], "spoken": spoken(u)}],
                                   recognise=recognise)[0]["ok"]:
            return passed
        if len(takes(u)) >= ROUNDS * TAKES:
            return []
        print(f"{u}: no usable take in {len(seen)}, making {TAKES} more", flush=True)
        generate([u], more=TAKES)


def squash(s):
    return re.sub(r"[^a-z]", "", s.lower())


def decode(items):
    """hear.py on each item: a wav -> free decode; {"wav", "words"} -> the doubled-letter scores."""
    from exposit import align_ctc
    from exposit.heavy import heavy
    jf = A / "takes" / "hear.json"
    jf.write_text(json.dumps([w if isinstance(w, dict) else str(w) for w in items]), encoding="utf-8")
    env = dict(os.environ, TORCH_HOME=str(align_ctc.TORCH_HOME))
    with heavy("alignment"):
        r = subprocess.run([str(C.tts_python()), str(H / "hear.py"), str(jf)], capture_output=True, text=True, env=env, timeout=3600)
    if r.returncode:
        sys.exit("free decode failed: " + r.stderr[-600:])
    return json.loads(r.stdout)


def must_hear(items):
    """[(uid, wav)] -> [(ok, note)]: Whisper and the free decode both read the line's MUST word."""
    from exposit import align
    free = decode([w for _, w in items]) if items else []
    out = []
    for (u, wav), f in zip(items, free):
        a, sr = sf.read(str(wav), dtype="float32")
        g = 16000 / sr
        a16 = np.interp(np.arange(int(len(a) * g)) / g, np.arange(len(a)), a).astype(np.float32)
        heard = " ".join(r["w"] for r in align.recognise_checked(a16, TEXT[u]))
        ok = squash(MUST[u]) in squash(heard) and squash(MUST[u]) in squash(f)
        out.append((ok, f"Whisper {heard!r}; free decode {f!r}"))
    align._model = None; gc.collect()
    return out


def generate(ids, more=0):
    todo = [dict(text=spoken(u), out=str(p), ref=str(REF), **PRESET) for u in ids for p in takes(u, more) if not p.exists()]
    print(f"{len(ids)} lines, {len(todo)} takes to make", flush=True)
    if not todo:
        return
    jf = A / "takes" / "jobs_current.json"
    jf.write_text(json.dumps(todo, indent=1), encoding="utf-8")
    from exposit.heavy import heavy
    with heavy("chatterbox narration"):
        r = subprocess.run([str(C.tts_python()), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
    if r.returncode:
        sys.exit(f"Chatterbox stopped (exit {r.returncode}); run the same command again to continue")


def pick(good):
    (A / "lines").mkdir(parents=True, exist_ok=True)
    res = VT.pick_many([{"takes": [str(p) for p in (good.get(u) or takes(u))], "text": TEXT[u], "spoken": spoken(u), "emotion": "",
                         "out": A / "lines" / f"{u}.wav"} for u in TEXT], recognise=recognise)
    out = dict(zip(TEXT, res))
    for u, b in out.items():
        if u in good and not good[u]:
            b["ok"] = False             # no take passes its letters / must-hear check
        if not b["ok"]:                 # every take rejected: keep the best one and flag it for listening
            a, sr = sf.read(b["wav"], dtype="float32"); sf.write(str(A / "lines" / f"{u}.wav"), a, sr)
        print(u, "ok" if b["ok"] else "LISTEN", repr(b["heard"]), flush=True)
    from exposit import align
    align._model = None; gc.collect()
    return out


def assemble():
    """Join the picked lines; returns (total seconds, part documents). Writes audio/part<n>.wav and narration.wav."""
    said = {}

    def synth(text, voice, speed, lang="en-us", pron=None):
        a, sr = sf.read(str(A / "lines" / f"{said[text]}.wav"), dtype="float32")
        assert sr == tts.SR, sr
        return tts._trim(a)
    tts.synth_sentence = synth
    ids = list(TEXT)
    chunks, parts, t = [], [], 0.0
    for n, (first, last) in enumerate(GROUPS):
        group = ids[ids.index(first):ids.index(last) + 1]
        said.clear(); said.update({spoken(u): u for u in group})
        wav = A / f"part{n + 1}.wav"
        doc = tts.narrate_scene([spoken(u) for u in group], wav, "chatterbox", 1.0, gap="auto")
        a, sr = sf.read(str(wav), dtype="float32")
        parts.append({"wav": wav.name, "start": round(t, 3), "lines": group, "alignment": doc.get("alignment")})
        chunks.append(a); t += len(a) / sr
        if n < len(JOINS):
            chunks.append(np.zeros(int(JOINS[n] * sr), dtype=np.float32)); t += JOINS[n]
    sf.write(str(A / "narration.wav"), np.concatenate(chunks), sr)
    return round(t, 2), parts


def final_letters(parts):
    """The same check on the line as it sits in the finished narration."""
    items = []
    for part in parts:
        doc = json.loads((A / part["wav"]).with_suffix(".timing.json").read_text(encoding="utf-8"))
        a, sr = sf.read(str(A / part["wav"]), dtype="float32")
        for u, s in zip(part["lines"], doc["sentences"]):
            if u in has_ai():
                sf.write(str(A / f"check_{u}.wav"), a[int(s["s"] * sr):int(s["e"] * sr)], sr)
                items.append(u)
    return dict(zip(items, letters([(A / f"check_{u}.wav", TEXT[u]) for u in items])))


def final_words(parts):
    """The must-hear check again on the finished narration; also writes audio/listen_<line>.wav."""
    items = []
    for part in parts:
        doc = json.loads((A / part["wav"]).with_suffix(".timing.json").read_text(encoding="utf-8"))
        a, sr = sf.read(str(A / part["wav"]), dtype="float32")
        for u, s in zip(part["lines"], doc["sentences"]):
            if u in MUST:
                sf.write(str(A / f"listen_{u}.wav"), a[int(s["s"] * sr):int(s["e"] * sr)], sr)
                items.append((u, A / f"listen_{u}.wav"))
    return dict(zip([u for u, _ in items], must_hear(items)))


def signature():
    return hashlib.sha1(json.dumps([[u, spoken(u)] for u in TEXT] + [GROUPS, JOINS]).encode()).hexdigest()[:12]


def report(best, total, parts, checks, words):
    verdict = f"over the {MIN_S:.0f}-{MAX_S:.0f} s target" if total > MAX_S else \
        f"under the {MIN_S:.0f}-{MAX_S:.0f} s target" if total < MIN_S else f"inside {MIN_S:.0f}-{MAX_S:.0f} s"
    failed = sorted(({u for u, b in best.items() if not b["ok"]} | {u for u, (ok, _) in {**checks, **words}.items() if not ok}) - ACCEPT)
    engines = sorted({str((p["alignment"] or {}).get("engine") if isinstance(p["alignment"], dict) else p["alignment"]) for p in parts})
    rows = ["# goal-drift-short: narration report (G2)", "",
            f"Length with holds, without the end slide: **{total} s** ({verdict}). All {len(TEXT)} lines.",
            f"Failed checks: {', '.join(failed) or 'none'}. Accepted by ear: {', '.join(sorted(ACCEPT)) or 'none'}. Word timings: {', '.join(engines)}.", "",
            "| line | pick | heard | script |", "|---|---|---|---|",
            *[f"| {u} | {'ok' if b['ok'] else 'LISTEN: every take rejected'} | {b['heard']} | {TEXT[u]} |" for u, b in best.items()]]
    rows += ["", 'Every "AI" in the finished narration:', "",
             *[f"- {u}: {'PASS' if ok else 'LISTEN'}, said as {spoken(u)!r}; {note}" for u, (ok, note) in checks.items()]]
    rows += ["", "Must-hear words (listen to audio/listen_<line>.wav; no automatic check proves the sound):", "",
             *[f"- {u} {MUST[u]!r}: {'PASS' if ok else 'LISTEN'}, said as {spoken(u)!r}; {note}" for u, (ok, note) in words.items()]]
    for u, (ok, note) in words.items():
        print(f"{MUST[u]!r} {u}: {'PASS' if ok else 'LISTEN'} ({note})")
    for u, (ok, note) in checks.items():
        print(f"letters {u}: {'PASS' if ok else 'LISTEN'} ({spoken(u)!r}; {note})")
    (A / "report.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (A / "narration.json").write_text(json.dumps({"total": total, "sig": signature(), "failed": failed, "parts": parts},
                                                 indent=1), encoding="utf-8")
    print(f"\nTOTAL {total} s ({verdict}); failed checks: {', '.join(failed) or 'none'}")
    print(f"Listen: docs/plans/goal-drift-short/audio/narration.wav   Report: .../audio/report.md")
    if failed:
        sys.exit(f"STOP: listen to {', '.join(failed)}. Then --redo <lines> (new takes) or --accept <lines> (keep).")


def main():
    if "--status" in sys.argv:
        print(f"{sum(p.exists() for u in TEXT for p in takes(u))} of {TAKES * len(TEXT)} takes made")
    from exposit import align_ctc
    miss = [str(p) for p in (REF, *(END_SRC / e for e in ENDS)) if not p.exists()]
    if miss:
        sys.exit("Missing: " + ", ".join(miss))
    if not align_ctc.available():
        sys.exit(f"CTC aligner weights missing under {align_ctc.TORCH_HOME}")
    if "--status" in sys.argv:
        print("ref voice, end slides and CTC weights: found")
        return
    (A / "takes").mkdir(parents=True, exist_ok=True)
    for e in ENDS:
        shutil.copyfile(END_SRC / e, A / e)
    if "--redo" in sys.argv:
        redo = sys.argv[sys.argv.index("--redo") + 1].split(",")
        (A / "variants.json").write_text(json.dumps({u: v for u, v in variants().items() if u.split(":")[0] not in redo}), encoding="utf-8")
        for u in redo:
            assert u in TEXT, u
            for f in (A / "takes").glob(f"{u}_*.wav"):
                f.unlink()
    nj = A / "narration.json"
    if nj.exists() and "--redo" not in sys.argv:
        old = json.loads(nj.read_text(encoding="utf-8"))
        if old.get("sig") == signature() and not set(old.get("failed", [0])) - ACCEPT:
            nj.write_text(json.dumps(dict(old, failed=[]), indent=1), encoding="utf-8")     # accepted by ear
            print(f"narration already done for this script ({old['total']} s): nothing to do")
            return
    generate(list(TEXT))
    best = pick(good_takes())
    total, parts = assemble()
    report(best, total, parts, final_letters(parts), final_words(parts))


if __name__ == "__main__":
    main()
