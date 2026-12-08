"""Gate item 1: the 4-second Stick test (all poses, tweening, a hop, exact pointing at anchors) + a stills sheet.

Run:  .venv\\Scripts\\python docs/plans/wtd-devops-1/stick_test.py
Out:  docs/plans/wtd-devops-1/out/stick-test.mp4 (1080x1920, 30 fps)
      docs/plans/wtd-devops-1/out/stick-test-sheet.png (frames from the video)
      docs/plans/wtd-devops-1/out/stick-poses.png (every pose, held and settled)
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
SCALE = 1.3
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

# anchors standing in for diagram elements in the left panel, the right panel, and one explained element
A_LEFT, A_RIGHT, A_EXPLAIN = (270, 520), (810, 520), (840, 800)

s = stick.Stick(x=400, y=1500, scale=SCALE)
s.pose(0.10, "point-left", aim=A_LEFT)
s.hop(0.55, 0.92, to_x=620)
s.pose(0.70, "point-right", aim=A_RIGHT)
s.pose(1.15, "think")
s.pose(1.62, "explain-pointer", aim=A_EXPLAIN)
s.pose(2.10, "aha")
s.pose(2.52, "aha-glasses")
s.pose(2.98, "shrug")
s.pose(3.42, "thumbs-up")
LABELS = [(0.10, "point-left"), (0.70, "point-right + hop"), (1.15, "think"), (1.62, "explain (pointer)"),
          (2.10, "aha"), (2.52, "aha (glasses push)"), (2.98, "shrug"), (3.42, "thumbs-up")]
AIM = {"point-left": A_LEFT, "point-right + hop": A_RIGHT, "explain (pointer)": A_EXPLAIN}


def ink(hexs, a=255):
    h = hexs.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def canvas():
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas()
    paperx.background(c, W, H)
    return surf, c


def title(c, text):
    f = skia.Font(assets.typeface("Rounded"), 52)
    c.drawString(text, 60, 230, f, skia.Paint(AntiAlias=True, Color=ink(paperx.INK)))


def frame(t: float) -> np.ndarray:
    surf, c = canvas()
    for (x, y), col in ((A_LEFT, paperx.RED), (A_RIGHT, paperx.BLUE), (A_EXPLAIN, paperx.INK)):
        p = skia.Paint(AntiAlias=True, Color=ink(col), Style=skia.Paint.kStroke_Style, StrokeWidth=6)
        c.drawCircle(x, y, 26 + 3 * np.sin(t * 6), p)
        c.drawCircle(x, y, 7, skia.Paint(AntiAlias=True, Color=ink(col)))
    anchors = s.draw(c, t)
    label = [n for t0, n in LABELS if t >= t0]
    title(c, "STICK TEST: " + (label[-1] if label else "idle"))
    if label and label[-1] in AIM and "tip" in anchors:         # guide from the tip to its anchor
        gp = skia.Paint(AntiAlias=True, Color=ink(paperx.INK, 90), Style=skia.Paint.kStroke_Style, StrokeWidth=3,
                        PathEffect=skia.DashPathEffect.Make([14, 12], 0))
        c.drawLine(*anchors["tip"], *AIM[label[-1]], gp)
    return np.ascontiguousarray(np.array(surf.makeImageSnapshot())[..., :3])


def save(arr, path):
    rgba = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)]).copy()
    skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType).save(str(path))


def poses_sheet():
    """Every pose, held so it has settled, cropped to the presenter area, in a 5 x 2 grid."""
    names = [("idle", None), ("point-left", A_LEFT), ("point-right", A_RIGHT), ("think", None),
             ("explain", A_EXPLAIN), ("explain-pointer", A_EXPLAIN), ("aha", None), ("aha-glasses", None),
             ("shrug", None), ("thumbs-up", None)]
    tiles = []
    for n, aim in names:
        st = stick.Stick(x=540, y=1500, scale=SCALE)
        if n != "idle":
            st.pose(0.0, n, aim=aim)
        surf, c = canvas()
        st.draw(c, 1.2 if n != "aha-glasses" else 0.42)          # aha-glasses: mid-push
        f = skia.Font(assets.typeface("Rounded"), 56)
        c.drawString(n, 140, 860, f, skia.Paint(AntiAlias=True, Color=ink(paperx.INK)))
        arr = np.array(surf.makeImageSnapshot())[780:1560, 120:960, :3]
        tiles.append(arr[::2, ::2])
    rows = [np.concatenate(tiles[i:i + 5], axis=1) for i in (0, 5)]
    save(np.concatenate(rows, axis=0), OUT / "stick-poses.png")


def main():
    n = int(DUR * FPS)
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           str(OUT / "stick-test.mp4")]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    grab = (12, 24, 31, 60, 76, 84, 92, 105, 119)
    sheet = {}
    for i in range(n):
        rgb = frame(i / FPS)
        pr.stdin.write(rgb.tobytes())
        if i in grab:
            sheet[i] = rgb
    pr.stdin.close()
    pr.wait()
    save(np.concatenate([sheet[i][::3, ::3] for i in sorted(sheet)], axis=1), OUT / "stick-test-sheet.png")
    poses_sheet()
    print("ok", OUT / "stick-test.mp4")


if __name__ == "__main__":
    main()
