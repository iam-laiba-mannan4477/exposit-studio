"""The five Blender shots of ai-agents-long, one per call (memory-safe: one Blender process, 2 threads, 8 samples, the
studio's 4 GB watchdog, CPU only; EEVEE first, Cycles-on-CPU retry). Cached by shot hash: a finished shot is never re-rendered.
  blender_shots.py <1..5>      in the container from /app.  A failed or aborted shot EXITS NON-ZERO (no silent 2D fallback)."""
import json, sys, time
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

if __name__ == "__main__":
    n = int(sys.argv[1])
    name, after, spec = SHOTS[n - 1]
    spec = dict(spec, transparent=True)
    t0 = time.time()
    d = B.render_shot(spec, CACHE, 1920, 1080, 30, log=lambda m: print(m, flush=True))
    if d is None:
        sys.exit(f"BLENDER SHOT {n} ({name}) FAILED: see the 3D: line above and the blender.log in {CACHE}/<hash>/")
    (CACHE / f"shot{n}.json").write_text(json.dumps({"name": name, "dir": str(d), "after": after, "spec": spec}), encoding="utf-8")
    print(f"shot {n} {name}: {d} ({time.time() - t0:.0f}s)")
