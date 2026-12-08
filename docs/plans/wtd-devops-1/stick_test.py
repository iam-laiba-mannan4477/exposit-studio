"""Gate item 1: the 4-second Stick test (all poses, tweening, a hop, exact pointing at anchors).

Run:  .venv\\Scripts\\python docs/plans/wtd-devops-1/stick_test.py
Out:  docs/plans/wtd-devops-1/out/stick-test.mp4 (1080x1920, 30 fps) and out/stick-test-sheet.png (contact sheet)
"""
from __future__ import annotations
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import numpy as np
import skia
from exposit.config import ffmpeg_exe
from exposit.render import paperx, stick, assets

W, H, FPS, DUR = 1080, 1920, 30, 4.0
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

# anchors standing in for diagram elements in the left panel, the right panel, and one explained element
A_LEFT, A_RIGHT, A_EXPLAIN = (270, 520), (810, 520), (760, 860)

s = stick.Stick(x=440, y=1500, scale=1.0)
s.pose(0.10, "point-left", aim=A_LEFT)
s.hop(0.55, 0.92, to_x=640)
s.pose(0.70, "point-right", aim=A_RIGHT)
s.pose(1.18, "think")
s.pose(1.78, "explain", aim=A_EXPLAIN)
s.pose(2.36, "aha")
s.pose(2.92, "shrug")
s.pose(3.42, "thumbs-up")
LABELS = [(0.10, "point-left"), (0.70, "point-right + hop"), (1.18, "think"), (1.78, "explain"), (2.36, "aha"),
          (2.92, "shrug"), (3.42, "thumbs-up")]


def ink(hexs, a=255):
    h = hexs.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def frame(t: float) -> np.ndarray:
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas()
    paperx.background(c, W, H, t)
    # the stand-in panels and anchors
    for (x, y), col in ((A_LEFT, paperx.RED), (A_RIGHT, paperx.BLUE), (A_EXPLAIN, paperx.INK)):
        p = skia.Paint(AntiAlias=True, Color=ink(col), Style=skia.Paint.kStroke_Style, StrokeWidth=6)
        c.drawCircle(x, y, 26 + 3 * np.sin(t * 6), p)
        c.drawCircle(x, y, 7, skia.Paint(AntiAlias=True, Color=ink(col)))
    anchors = s.draw(c, t)
    label = [n for t0, n in LABELS if t >= t0]
    f = skia.Font(assets.typeface("Heavy"), 44)
    c.drawString("STICK TEST: " + (label[-1] if label else "idle"), 60, 230, f, skia.Paint(AntiAlias=True, Color=ink(paperx.INK)))
    # draw where the fingertip is (to show it lands on the anchor)
    aim = {"point-left": ("handL", A_LEFT), "point-right + hop": ("handR", A_RIGHT), "explain": ("handR", A_EXPLAIN)}
    if label and label[-1] in aim:
        hk, (axx, ayy) = aim[label[-1]]
        hx, hy = anchors[hk]
        gp = skia.Paint(AntiAlias=True, Color=ink(paperx.INK, 90), Style=skia.Paint.kStroke_Style, StrokeWidth=3,
                        PathEffect=skia.DashPathEffect.Make([14, 12], 0))
        c.drawLine(hx, hy, axx, ayy, gp)
    for k in ("handL", "handR"):
        hx, hy = anchors[k]
        c.drawCircle(hx, hy, 5, skia.Paint(AntiAlias=True, Color=ink(paperx.YELLOW)))
    img = surf.makeImageSnapshot()
    return np.ascontiguousarray(np.array(img)[..., :3])


def main():
    n = int(DUR * FPS)
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           str(OUT / "stick-test.mp4")]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    sheet = []
    for i in range(n):
        t = i / FPS
        rgb = frame(t)
        pr.stdin.write(rgb.tobytes())
        if i in (12, 30, 50, 68, 85, 102, 117):
            sheet.append(rgb)
    pr.stdin.close()
    pr.wait()
    # contact sheet: 7 frames side by side at 1/3 scale, plus the last frame
    sheet.append(frame(DUR - 1 / FPS))
    small = [s_[::3, ::3] for s_ in sheet]
    row = np.concatenate(small, axis=1)
    skia.Image.fromarray(np.dstack([row, np.full(row.shape[:2], 255, np.uint8)]).copy(),
                         colorType=skia.kRGBA_8888_ColorType).save(str(OUT / "stick-test-sheet.png"))
    print("ok", OUT / "stick-test.mp4")


if __name__ == "__main__":
    main()
