"""G1 voice tests (2026-12-12): 3 Chatterbox takes per line for Stick (calm, mature teacher) and Byte (curious,
younger student) on 4 sample lines each; voice_takes.pick keeps the best take and saves the scores next to it.
Out: voice-tests/g1_<who>_<n>_<emotion>.wav (+ .takes.json); takes in voice-tests/takes/. No 3D, no rendering.
Run: .venv/Scripts/python.exe docs/plans/wtd-devops-long/voice_tests.py"""
import sys
from pathlib import Path
P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R))
from exposit import voice_takes as VT

VT_DIR = P / "voice-tests"
STICK_REF = "docs/plans/voice-samples/ref_voice.wav"
BYTE_REF = "docs/plans/wtd-devops-long/voice-tests/ref_byte_am_puck.wav"
# per-emotion presets (Chatterbox: keep exaggeration <= 0.7 so curious lines don't rush)
PRESET = {"mature": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7),
          "confident": dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8),
          "warm": dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75),
          "curious": dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8)}
LINES = [
 ("stick", STICK_REF, "mature", "The kernel is the core of an operating system. Think of it as the foundation: every program stands on it.", None),
 ("stick", STICK_REF, "confident", "By the end, you'll explain all six like a senior engineer.", ["like", 0.25]),
 ("stick", STICK_REF, "mature", "That's Kubernetes. It runs containers across many machines, and schedules, scales and restarts them.", None),
 ("stick", STICK_REF, "warm", "Nobody gets paged at three in the morning to restart it by hand.", None),
 ("byte", BYTE_REF, "curious", "What's the difference?", None),
 ("byte", BYTE_REF, "curious", "Wait, what's a kernel?", None),
 ("byte", BYTE_REF, "warm", "My interviewer asked me the difference between a container and a virtual machine... and I froze.", None),
 ("byte", BYTE_REF, "warm", "Ohh! So Docker packs the box, and Kubernetes runs the port.", None),
]

jobs, meta = [], []
for k, (who, ref, emo, text, pause) in enumerate(LINES):
    n = k % 4 + 1
    out = VT_DIR / f"g1_{who}_{n}_{emo}.wav"
    j = dict(text=text, out=str(out.relative_to(R)).replace("\\", "/"), ref=ref, **PRESET[emo])
    if pause:
        j["pause_before"] = pause
    jobs.append(j); meta.append((out, text, emo))

takes = VT.make_takes(jobs, 3, VT_DIR / "takes")
for j, (out, text, emo) in zip(jobs, meta):
    best = VT.pick(takes[j["out"]], text, emo, out=out)
    print(f"{out.relative_to(R)}  score {best['score']:.2f}  picked {Path(best['wav']).name}")
