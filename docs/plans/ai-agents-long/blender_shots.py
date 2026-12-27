"""The five Blender shots of ai-agents-long, one per call (one Blender process, 2 threads, 8 samples, 4 GB watchdog, CPU
only, EEVEE; no GPU, so frames are small and few: see SIZE). Cached by shot hash: a finished shot is never re-rendered.
  blender_shots.py <1..5>      in the container from /app.  A shot that cannot render in LIMIT seconds uses the 2D
stand-in (scenes_full.draw_shot): it says "used 2D fallback", writes that into shot<n>.json and EXITS 0."""
import json, os, sys, time
from pathlib import Path
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2]))
from exposit.render import blender3d as B

SHOTS = [  # (name, end of chapter it follows, spec)
    ("agent-loop orbit", "ch1", {"shot": "path3d", "seconds": 4.5, "params": {}}),
    ("inference rack with GPUs", "ch8", {"shot": "cluster3d", "seconds": 4.5, "params": {}}),
    ("layered production stack", "ch8", {"shot": "layers3d", "seconds": 5.0, "params": {}}),
    ("the full diagram in 3D", "ch9", {"shot": "network3d", "seconds": 5.0, "params": {}}),
    ("data-flow tunnel", "ch5", {"shot": "path3d", "seconds": 4.0, "params": {}, "camera": {"orbit": 8, "elevation": 20}}),
]
CACHE = P / "out" / "blender"
# (width, height, fps) per shot, upscaled to 1920x1080 when composited. Measured on the 2-vCPU server: 10-16 s per frame
# at 960x540; shot 3 takes 29 s there and 22 s at 640x360, so it also gets fewer frames. Each shot: about 12-18 min.
SIZE = {3: (640, 360, 10)}
DEFAULT_SIZE = (960, 540, 15)
LIMIT = 1500                                            # seconds per Blender call (25 min)
B.timeout_for = lambda *a, **k: LIMIT                   # set here: exposit/ is baked into the image, only docs/ is mounted

if __name__ == "__main__":
    n = int(sys.argv[1])
    name, after, spec = SHOTS[n - 1]
    spec = dict(spec, transparent=True)
    os.environ["EXPOSIT_BLENDER_CYCLES_FALLBACK"] = "0"  # Cycles on this CPU is about twice as slow as EEVEE: it cannot help
    t0 = time.time()
    w, h, fps = SIZE.get(n, DEFAULT_SIZE)
    try:
        d = B.render_shot(spec, CACHE, w, h, fps, log=lambda m: print(m, flush=True))
    except Exception as e:                               # noqa: BLE001  any 3D failure falls back to 2D
        print(f"3D: {type(e).__name__}: {e}", flush=True)
        d = None
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"shot{n}.json").write_text(json.dumps({"name": name, "dir": str(d) if d else None, "after": after, "spec": spec}), encoding="utf-8")
    if d is None:
        print(f"shot {n} {name}: used 2D fallback ({time.time() - t0:.0f}s; reason on the 3D: line above)")
    else:
        print(f"shot {n} {name}: {d} ({time.time() - t0:.0f}s)")
