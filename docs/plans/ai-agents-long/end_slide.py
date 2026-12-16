"""Outro end line: the APPROVED end-yt.wav (PQC Reel), used WHOLE, never regenerated or cut (owner, 2026-12-16).
Measures its words (CTC forced alignment), checks the transcript, and writes end-yt.timing.json with the time each
end-screen text line appears (on its first spoken word). Times are relative to the start of the file.
Run in the container from /app: /opt/venv/bin/python docs/plans/ai-agents-long/end_slide.py"""
import json, sys
from pathlib import Path
import soundfile as sf

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2]))
from exposit import align, align_ctc

WAV = P / "end-yt.wav"
TEXT = "If you want tech to make sense to you, Like. Share. And subscribe to Tech with Laiba."
# on-screen line -> index of the word in TEXT it appears on (AGENTS.md section 4 wording)
REVEALS = [("If you want tech", 0), ("to make sense to you", 4), ("Like", 9), ("Share", 10), ("Subscribe", 12), ("Tech with Laiba", 14)]

dur = sf.info(str(WAV)).duration
words = [{"w": w, "s": 0.0, "e": 0.0, "si": 0} for w in TEXT.split()]
t = align_ctc.measure(WAV, {"duration": round(dur, 3), "words": words, "sentences": [{"text": TEXT, "s": 0.0, "e": dur}]})
assert t["alignment"]["measured"] == len(words), t["alignment"]
t["reveals"] = [{"text": x, "at": t["words"][i]["s"], "word": t["words"][i]["w"]} for x, i in REVEALS]
segs, _ = align.model().transcribe(align._audio(WAV), language="en", vad_filter=False, condition_on_previous_text=False)
t["heard"] = " ".join(s.text.strip() for s in segs)
(P / "end-yt.timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
print(f"duration {dur:.2f} s | heard: {t['heard']}")
for w in t["words"]:
    print(f"  {w['s']:6.2f} {w['e']:6.2f} {w.get('conf', 0):.2f}  {w['w']}")
print("reveals:", [(r["text"], r["at"]) for r in t["reveals"]])
