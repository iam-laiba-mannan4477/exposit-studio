r"""Narrates lines.py with Chatterbox (owner-approved samples, 2026-12-11; docs/plans/voice-samples/jobs.json), one emotion
per line: question = curious, explanation = mature, aha = confident (with a short emphasis pause before the payoff word).
The voice is cloned from docs/plans/voice-samples/ref_voice.wav (the earlier am_michael narration of s2).
Step 1 (Chatterbox venv): .venv-tts\Scripts\python.exe docs\plans\wtd-devops-1\narrate_chatterbox.py jobs
           -> audio/cb/jobs.json; then run exposit/tts_chatterbox_worker.py on it (one model load for all lines)
Step 2 (studio venv):      .venv\Scripts\python.exe docs\plans\wtd-devops-1\narrate_chatterbox.py assemble
           -> audio/<sid>.wav + .timing.json, joined exactly as tts.narrate_scene does, with measured word times."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from lines import LINES

REF = str(R / "docs" / "plans" / "voice-samples" / "ref_voice.wav")
EMO = {"question": dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8),     # the approved samples' settings
       "explain": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7),
       "aha": dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8)}
AHA = {  # (scene, sentence index) -> the word an emphasis pause goes before (None: no pause); board.py's aha beats
    ("s2", 1): "so", ("s4", 1): "scheduling,", ("s6", 2): None, ("s8", 1): "authentication,",
    ("s10", 2): None, ("s10", 3): None, ("s12", 2): None, ("s12", 3): None, ("s13", 0): "six"}
PAUSE = 0.25
CB = H / "audio" / "cb"
# "What's the difference?": ONE take, reused in all six pairs (owner, 2026-12-11). Picked from 15 curious takes for a
# clear rise without exaggeration (pyin: +3.9 semitones over the line, 5.9 semitone range; the others fell or ranged 8-16).
QUESTION = R / "docs" / "plans" / "voice-samples" / "question_pick.wav"


def emotion(sid, i, text):
    if text.endswith("?"):
        return "question"
    return "aha" if (sid, i) in AHA else "explain"


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "jobs":
        CB.mkdir(parents=True, exist_ok=True)
        jobs = []
        for sid, _, sents in LINES:
            for i, (text, _) in enumerate(sents):
                e = emotion(sid, i, text)
                j = dict(text=text, out=str(CB / f"{sid}_{i}.wav"), ref=REF, emotion=e, **EMO[e])
                if e == "aha" and AHA[(sid, i)]:
                    j["pause_before"] = [AHA[(sid, i)], PAUSE]
                jobs.append(j)
        (CB / "jobs.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
        print(len(jobs), "lines:", {e: sum(j["emotion"] == e for j in jobs) for e in EMO})
    elif mode == "assemble":
        import numpy as np, soundfile as sf
        from exposit import tts
        script = {"scenes": [{"id": i, "title": t, "sentences": [{"text": x, "claims": cl} for x, cl in s], "terms": []} for i, t, s in LINES]}
        (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
        # DEFAULT for all Chatterbox narration (2026-12-12): cut the junk words after the last scripted word of every line
        # (exposit/voice_takes.trim_takes: whisper finds where it starts, CTC gives the last word's end; the raw wav is kept
        # and the trimmed copy goes to audio/cb/trim/). One aligner load for all lines.
        from exposit import voice_takes as VT
        lines_cb = [(f"{sid}_{i}", x) for sid, _, sents in LINES for i, (x, _) in enumerate(sents) if x != "What's the difference?"]
        for (name, x), r in zip(lines_cb, VT.trim_takes([{"wav": CB / f"{n}.wav", "text": x, "spoken": x} for n, x in lines_cb])):
            if r["cut"] is not None and r["cut"] < r["duration"] - 0.05:
                print(f"trim {name}: {r['duration']} -> {r['cut']} s ({r['raw_heard']!r})", flush=True)
        cur = {}
        def synth(text, voice, speed, lang="en-us", pron=None):       # the Chatterbox line instead of Kokoro
            f = QUESTION if text == "What's the difference?" else CB / "trim" / f"{cur['sid']}_{cur['texts'].index(text)}.wav"
            a, sr = sf.read(str(f), dtype="float32")
            assert sr == tts.SR, sr
            return tts._trim(a)
        tts.synth_sentence = synth
        total = 0.0
        for sid, _, sents in LINES:
            cur.update(sid=sid, texts=[x for x, _ in sents])
            t = tts.narrate_scene(cur["texts"], H / "audio" / f"{sid}.wav", "chatterbox", 1.0, gap=0.12)
            t["voice"] = "chatterbox (ref_voice.wav), per-line emotion"
            t["emotions"] = [emotion(sid, i, x) for i, x in enumerate(cur["texts"])]
            (H / "audio" / f"{sid}.timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
            m = t.get("alignment", {})
            total += t["duration"]
            print(sid, round(t["duration"], 2), "s", m if isinstance(m, str) else f"{m.get('measured')}/{m.get('words')} measured", flush=True)
        print("narration total", round(total, 2), "s")
