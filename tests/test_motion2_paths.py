"""Pro upgrade 5: path draw-on and shape morphs (exposit/render/motion2.py)."""
import math
import pytest
import skia
from exposit.render import motion2 as M


def length(p):
    m = skia.PathMeasure(p, False); tot = 0.0
    while True:
        tot += m.getLength()
        if not m.nextContour():
            return tot


def circle(cx=100, cy=100, r=50):
    p = skia.Path(); p.addCircle(cx, cy, r); return p


def square(cx=100, cy=100, h=50):
    p = skia.Path(); p.addRect(skia.Rect.MakeLTRB(cx - h, cy - h, cx + h, cy + h)); return p


def test_draw_on_length_is_proportional():
    p = skia.Path(); p.moveTo(0, 0); p.lineTo(100, 0); p.moveTo(0, 10); p.lineTo(100, 10)
    assert length(M.draw_on(p, 0.25)) == pytest.approx(50, abs=0.5)
    assert length(M.draw_on(p, 0.75)) == pytest.approx(150, abs=0.5)
    assert M.draw_on(p, 0).isEmpty()


def test_morph_ends_match_the_shapes():
    a, b = circle(), square()
    pts = M.morph_points(a, b, 64)
    p0, p1 = M.morph(a, b, 0, pts=pts), M.morph(a, b, 1, pts=pts)
    assert p0.getBounds().width() == pytest.approx(100, abs=1)
    for x, y in [(p1.getPoint(i).x(), p1.getPoint(i).y()) for i in range(p1.countPoints())]:
        assert max(abs(x - 100), abs(y - 100)) == pytest.approx(50, abs=0.6)   # on the square


def test_morph_does_not_twist():
    a, b = circle(), square()
    pa, pb = M.morph_points(a, b, 64)
    # matched points stay close: no point travels across the shape
    assert max(math.dist(p, q) for p, q in zip(pa, pb)) < 30


def test_text_path_and_write_on():
    f = skia.Font(skia.Typeface("Arial"), 60)
    tp = M.text_path("Hi", f, 10, 80)
    assert not tp.isEmpty() and tp.getBounds().width() > 40
    s = skia.Surface(200, 120); c = s.getCanvas(); c.clear(0xFFFFFFFF)
    st = skia.Paint(AntiAlias=True, Color=0xFF000000, Style=skia.Paint.kStroke_Style, StrokeWidth=2)
    M.write_on(c, tp, 0.3, st, skia.Paint(AntiAlias=True, Color=0xFF000000))
    ink_part = int((s.makeImageSnapshot().toarray()[..., 0] < 128).sum())
    c.clear(0xFFFFFFFF); M.write_on(c, tp, 1.0, st, skia.Paint(AntiAlias=True, Color=0xFF000000))
    ink_full = int((s.makeImageSnapshot().toarray()[..., 0] < 128).sum())
    assert 0 < ink_part < ink_full
