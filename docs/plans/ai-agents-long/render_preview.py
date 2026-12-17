"""G3 preview renderer. In the container from /app:
  stills:  /opt/venv/bin/python docs/plans/ai-agents-long/render_preview.py --stills t1,t2,...   -> stills/s_<t>.png
  video:   /opt/venv/bin/python docs/plans/ai-agents-long/render_preview.py --video [--part i/n]  (silent clip, 30 fps)
Frames are drawn with Skia on the CPU and piped to ffmpeg (libx264)."""
import argparse, subprocess, sys, time
from pathlib import Path
import numpy as np, skia
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import timeline, scenes
from kit import W, H

FPS = 30


def build():
    tl = timeline.Timeline(timeline.preview_ids())
    return tl, scenes.Preview(tl)


def frame(pv, surf, t):
    c = surf.getCanvas()
    c.clear(0xFF0B0B0F)
    pv.draw(c, t)
    return surf.makeImageSnapshot()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills"); ap.add_argument("--video", action="store_true"); ap.add_argument("--part", default="1/1")
    ap.add_argument("--out", default=str(P / "out"))
    a = ap.parse_args()
    tl, pv = build()
    surf = skia.Surface(W, H)
    if a.stills:
        (P / "stills").mkdir(exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            frame(pv, surf, t).save(str(P / "stills" / f"s_{t:07.2f}.png"))
            print("still", t, flush=True)
        return
    i, n = map(int, a.part.split("/"))
    total = int(pv.dur * FPS) + 1
    lo, hi = (i - 1) * total // n, i * total // n
    out = Path(a.out); out.mkdir(exist_ok=True)
    dst = out / f"preview_silent_{i}of{n}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", str(dst)],
                          stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(lo, hi):
        img = frame(pv, surf, f / FPS)
        ff.stdin.write(img.tobytes() if hasattr(img, "tobytes") else bytes(img.toarray()) if False else np.array(img.convert(alphaType=skia.kUnpremul_AlphaType)).tobytes())
        if (f - lo) % 150 == 0:
            el = time.time() - t0
            print(f"frame {f - lo}/{hi - lo}  {el:.0f}s elapsed, {el / max(1, f - lo + 1) * (hi - f):.0f}s left", flush=True)
    ff.stdin.close(); ff.wait()
    print("done", dst, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
