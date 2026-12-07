r"""Renders one of this Reel's three Blender shots (s2 = x-ray padlock, s5 = vault, s6 = hybrid padlock; one padlock model for s2 and s6) for its production
(pid.txt), exactly as the studio would (same spec and seconds, 720x1280 3D layer for a 1080x1920 video), into the
production's shots/<sid>/3d/<hash> folder, so the studio's next render finds it cached. One Blender process, EEVEE,
the memory watchdog and a timeout. Usage: .venv\Scripts\python.exe docs\plans\pqc-https\render_shot.py s5"""
import json, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
from exposit.render import blender3d, engine
H = Path(__file__).parent
sid = sys.argv[1] if len(sys.argv) > 1 else ""
assert sid in ("s2", "s5", "s6"), "usage: render_shot.py s2|s5|s6"
pid = (H / "pid.txt").read_text().strip()        # written when the production is created
P = R / "data" / "productions" / pid
bf = P / "storyboard" / "board.json"
if not bf.exists():                                  # before the storyboard stage: the plan's board (the same specs)
    bf = H / "board.json"
board = json.loads(bf.read_text(encoding="utf-8"))
spec = next(s for s in board["scenes"] if s["id"] == sid)
assert spec.get("treatment") == "blender3d", f"the production's {sid} is not a Blender shot"
tf = P / "audio" / f"{sid}.timing.json"
if not tf.exists():                                  # not narrated by the studio yet: the plan's narration is identical
    tf = H / "audio" / f"{sid}.timing.json"
tm = json.loads(tf.read_text(encoding="utf-8"))
spec2 = dict(spec, seconds=round(engine.Scene(spec, tm, "lock-noir").dur, 2))
print("Blender:", blender3d.info().get("path"), "| estimate", round(blender3d.estimate_seconds(spec2, 1920) / 60, 1), "min", flush=True)
t0 = time.time()
d = blender3d.render_shot(spec2, P / "shots" / sid / "3d", 1080, 1920, 30, log=print)
print("FAILED (see the log above)" if d is None else f"done in {time.time() - t0:.0f} s -> {d}\n{(d / 'done.json').read_text()}")
