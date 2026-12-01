"""Renders S3 (the stack3d code tower) in Blender for this Reel's production (pid.txt), exactly as the studio would (same
spec, seconds, 720x1280 3D layer for a 1080x1920 video), into the production's shots/s3/3d/<hash> folder, so the
studio's next render finds it cached. One Blender process, EEVEE, 2 threads, the 2.5 GB memory watchdog and a
timeout. Usage: .venv\\Scripts\\python.exe docs\\plans\\superintelligence\\render_s3.py"""
import json, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
from exposit.render import blender3d, engine
H = Path(__file__).parent
pid = (H / "pid.txt").read_text().strip()        # written when the production is created
P = R / "data" / "productions" / pid
board = json.loads((P / "storyboard" / "board.json").read_text(encoding="utf-8"))
spec = next(s for s in board["scenes"] if s["id"] == "s3")
assert (spec.get("params") or {}).get("tower"), "the production's board has no S3 tower"
tf = P / "audio" / "s3.timing.json"
if not tf.exists():                                  # not narrated by the studio yet: the plan's narration is identical
    tf = H / "audio" / "s3.timing.json"              # (same text, voice am_michael, speed 1.1, Kokoro is deterministic)
tm = json.loads(tf.read_text(encoding="utf-8"))
spec2 = dict(spec, seconds=round(engine.Scene(spec, tm, "proof-noir").dur, 2))
print("Blender:", blender3d.info().get("path"), "| estimate", round(blender3d.estimate_seconds(spec2, 1920) / 60, 1), "min", flush=True)
t0 = time.time()
d = blender3d.render_shot(spec2, P / "shots" / "s3" / "3d", 1080, 1920, 30, log=print)
print("FAILED (see the log above)" if d is None else f"done in {time.time() - t0:.0f} s -> {d}\n{(d / 'done.json').read_text()}")
