"""Covers: a Blender hero (chip, rings, a message-board screen and a failing-tests screen) with GOAL DRIFT in Anton.
cover.png (Instagram, TechHub) and thumbnail-youtube.png (Tech with Laiba). The mark is never bottom-right."""
from pathlib import Path
import skia
import scene as S

H = Path(__file__).parent
ANTON = skia.Typeface.MakeFromFile(str(H / "assets" / "Anton-Regular.ttf"))


def screens(out):
    """The two 3D screen pictures (no logos; message rows are unreadable bars)."""
    paths = []
    for name in ("chat", "tests"):
        surf = skia.Surface(648, 472)
        c = surf.getCanvas()
        c.clear(0xFF0E1320)
        if name == "chat":
            S.T(c, "MESSAGE BOARD", 324, 60, 56, check=False, maxw=600)
            S.bars(c, 40, 130, 570, 6, 0.0, step=54)
        else:
            S.T(c, "TESTS FAILING", 324, 70, 70, S.RED, check=False, maxw=600)
            for i in range(3):
                S.box(c, 40, 140 + i * 100, 568, 80, 16, "#2A0B0B", S.RED)
                S.xmark(c, 150, 180 + i * 100, 18, S.RED)
                S.T(c, f"TEST {i + 1}   FAIL", 350, 180 + i * 100, 46, S.RED, check=False)
        p = out / f"screen-{name}.png"
        surf.makeImageSnapshot().save(str(p))
        paths.append(p)
    return paths


def word(c, s, y, size, colors):
    f = skia.Font(ANTON, size)
    f.setSubpixel(True)
    w = f.measureText(s)
    if w > 960:
        f.setSize(size * 960 / w); w = 960
    x = 540 - w / 2
    c.drawString(s, x, y, f, skia.Paint(AntiAlias=True, Color=S.rgb(colors[-1], 0.55), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30)))
    c.drawString(s, x, y + 7, f, skia.Paint(AntiAlias=True, Color=S.rgb("#05070D"), Style=skia.Paint.kStroke_Style, StrokeWidth=9))
    g = skia.GradientShader.MakeLinear([skia.Point(0, y - size), skia.Point(0, y)], [S.rgb(colors[0]), S.rgb(colors[1])])
    c.drawString(s, x, y, f, skia.Paint(AntiAlias=True, Shader=g))


def make(o, ex, dry=False):
    assert ANTON is not None, "Anton font missing"
    plate = o / "plates" / "cover" / "000.png"
    for brand, name in (("TechHub", "cover.png"), ("Tech with Laiba", "thumbnail-youtube.png")):
        surf = skia.Surface(1080, 1920)
        c = surf.getCanvas()
        c.clear(0xFF05070D)
        if plate.exists():
            c.drawImageRect(skia.Image.open(str(plate)), skia.Rect.MakeWH(1080, 1920), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
        else:
            print("WARNING: no 3D cover plate: 2D stand-in")
            S.ring_pair(c, 540, 760, 170)
            S.box(c, 320, 960, 440, 360, 40, "#1A1F2A", S.RED, glow=S.RED)
        word(c, "GOAL", 450, 215, ("#FFFFFF", "#D6E2FF"))
        word(c, "DRIFT", 730, 250, ("#FFD24A", "#FF7A1A"))
        f = skia.Font(ANTON, 54)
        w = f.measureText(brand)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(70, 1590, w + 52, 90), 45, 45), S.paint("#0A0E17", 0.85))
        c.drawString(brand, 96, 1654, f, S.paint("#FFFFFF"))
        surf.makeImageSnapshot().save(str(ex / name))
        print("wrote", ex / name)
