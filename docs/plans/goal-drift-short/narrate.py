"""G2 narration for goal-drift-short: Chatterbox on ref_voice.wav, 3 takes per line, best take picked and tail-trimmed
(voice_takes.pick_many), then polished, joined and CTC-measured by tts.narrate_scene.
Length = narration + gaps + the storyboard holds, without the end slide. Over 58 s: s03 is left out first (owner,
2026-12-30); nothing else is cut. The end slides are the approved end-yt.wav / end.wav, copied whole.
Resumable: run the same command again; finished takes are kept, changed lines are re-recorded.
Run in the container from /app: /opt/venv/bin/python -u docs/plans/goal-drift-short/narrate.py   (--status)
Out: audio/narration.wav, audio/part<n>.wav + .timing.json, audio/narration.json, audio/report.md."""
from __future__ import annotations
import gc, hashlib, json, re, shutil, subprocess, sys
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
TAKES = 3
MAX_S, MIN_S = 58.0, 50.0
GROUPS = (("s01", "s07"), ("s08", "s12"), ("s13", "s16"))   # split at the storyboard holds
JOINS = (0.26 + 0.8, 0.26 + 0.6)                            # breath gap + hold after s07 and after s12
TEXT = {i: t for i, _b, t, _c, _k in LINES}


def spoken(uid):
    return tts.spoken(TEXT[uid], {"AI": "ay eye"})


def stem(uid):
    return f"{uid}_{hashlib.sha1(spoken(uid).encode()).hexdigest()[:8]}"


def takes(uid):
    return [A / "takes" / f"{stem(uid)}_take{k}.wav" for k in range(TAKES)]


def fix_heard(rec):
    """Whisper writes "17th" for "seventeenth"; spell it out so a correct take is not rejected."""
    return [dict(r, w=re.sub(r"\b17th\b", "seventeenth", r["w"])) for r in rec]


def recognise(audio, text):
    from exposit import align
    return fix_heard(align.recognise_checked(audio, text))


def generate():
    todo = [dict(text=spoken(u), out=str(p), ref=str(REF), **PRESET) for u in TEXT for p in takes(u) if not p.exists()]
    print(f"{len(TEXT)} lines, {len(todo)} takes to make", flush=True)
    if not todo:
        return
    jf = A / "takes" / "jobs_current.json"
    jf.write_text(json.dumps(todo, indent=1), encoding="utf-8")
    from exposit.heavy import heavy
    with heavy("chatterbox narration"):
        r = subprocess.run([str(C.tts_python()), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
    if r.returncode:
        sys.exit(f"Chatterbox stopped (exit {r.returncode}); run the same command again to continue")


def pick():
    (A / "lines").mkdir(parents=True, exist_ok=True)
    res = VT.pick_many([{"takes": [str(p) for p in takes(u)], "text": TEXT[u], "spoken": spoken(u), "emotion": "",
                         "out": A / "lines" / f"{u}.wav"} for u in TEXT], recognise=recognise)
    out = dict(zip(TEXT, res))
    for u, b in out.items():
        if not b["ok"]:                 # every take rejected: keep the best one and flag it for listening
            a, sr = sf.read(b["wav"], dtype="float32"); sf.write(str(A / "lines" / f"{u}.wav"), a, sr)
        print(u, "ok" if b["ok"] else "LISTEN", repr(b["heard"]), flush=True)
    from exposit import align
    align._model = None; gc.collect()
    return out


def assemble(skip=()):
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
        group = [u for u in ids[ids.index(first):ids.index(last) + 1] if u not in skip]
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


def report(best, total, parts, full):
    dropped = [u for u in TEXT if not any(u in p["lines"] for p in parts)]
    verdict = f"OVER {MAX_S:.0f} s: stop, the owner decides" if total > MAX_S else \
        f"under {MIN_S:.0f} s" if total < MIN_S else f"inside {MIN_S:.0f}-{MAX_S:.0f} s"
    engines = sorted({str((p["alignment"] or {}).get("engine") if isinstance(p["alignment"], dict) else p["alignment"]) for p in parts})
    rows = ["# goal-drift-short: narration report (G2)", "",
            f"Length with holds, without the end slide: **{total} s** ({verdict}). All 16 lines: {full} s.",
            f"Left out: {', '.join(dropped) or 'nothing'}. Word timings: {', '.join(engines)}.", "",
            "| line | pick | heard | script |", "|---|---|---|---|",
            *[f"| {u} | {'ok' if b['ok'] else 'LISTEN: every take rejected'} | {b['heard']} | {TEXT[u]} |" for u, b in best.items()]]
    (A / "report.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (A / "narration.json").write_text(json.dumps({"total": total, "all_lines_total": full, "dropped": dropped, "parts": parts},
                                                 indent=1), encoding="utf-8")
    print(f"\nTOTAL {total} s ({verdict}); all lines {full} s; left out: {', '.join(dropped) or 'nothing'}")
    print(f"Listen: docs/plans/goal-drift-short/audio/narration.wav   Report: .../audio/report.md")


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
    generate()
    best = pick()
    full, parts = assemble()
    total = full
    if full > MAX_S:
        print(f"{full} s is over {MAX_S:.0f} s: leaving out s03", flush=True)
        total, parts = assemble(skip=("s03",))
    report(best, total, parts, full)


if __name__ == "__main__":
    main()
