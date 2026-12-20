"""QA: finds stretches over 1 s where the picture hardly changes (mean abs frame difference at 10 fps), on the preview video.
Usage: motion_check.py [video]   (prints the quiet windows; exit 1 if any window of >= 1.0 s is quiet)"""
import subprocess, sys
from pathlib import Path
import numpy as np
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import config
v = sys.argv[1] if len(sys.argv) > 1 else str(H / "out" / "preview_rattle_540x960.mp4")
w, h = 54, 96
raw = subprocess.run([config.ffmpeg_exe(), "-v", "error", "-i", v, "-vf", f"fps=10,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
thr = 0.35
quiet, start = [], None
for i, x in enumerate(d):
    if x < thr and start is None:
        start = i
    if (x >= thr or i == len(d) - 1) and start is not None:
        if (i - start) / 10 >= 1.0:
            quiet.append((start / 10, i / 10))
        start = None
print(f"{len(fr)} frames, median motion {np.median(d):.2f}, min {d.min():.2f}")
for a, b in quiet:
    print(f"quiet {a:.1f}-{b:.1f} s ({b - a:.1f} s)")
print("OK: something moves at least every 1 s" if not quiet else f"{len(quiet)} quiet window(s)")
sys.exit(1 if quiet else 0)
