"""Pro upgrade 4: easing set, indications, lagged start, camera (exposit/render/motion2.py)."""
import math
import pytest
import skia
from exposit.render import motion2 as M


@pytest.mark.parametrize("name", sorted(M.EASE))
def test_every_ease_starts_and_ends_right(name):
    v0, v1 = M.ease(name, 0.0), M.ease(name, 1.0)
    if name in ("there_and_back", "there_and_back_with_pause", "wiggle"):
        assert v0 == pytest.approx(0, abs=1e-3) and v1 == pytest.approx(0, abs=1e-3)
    elif name == "not_quite_there":
        assert v1 == pytest.approx(0.7, abs=1e-3)
    elif name == "exponential_decay":
        assert v1 > 0.99
    else:
        assert v0 == pytest.approx(0, abs=1e-3) and v1 == pytest.approx(1, abs=1e-3), (v0, v1)


def test_back_overshoots_and_running_start_pulls_back():
    assert max(M.ease("ease_out_back", k / 100) for k in range(101)) > 1.05
    assert min(M.ease("running_start", k / 100) for k in range(101)) < -0.05


def test_lagged_start_and_stagger():
    p = [M.lagged(i, 4, 0.5, 0.0, 1.0, 0.2) for i in range(4)]
    assert p[0] > p[1] > p[2] > p[3]
    assert M.lagged(3, 4, 1.0, 0.0, 1.0, 0.2) == pytest.approx(1.0)
    assert M.stagger(2, 5, 0.1, frm="center") == 0 and M.stagger(0, 5, 0.1, frm="center") == pytest.approx(0.2)


def test_spring_settles_at_one():
    assert M.spring_mass(0) == 0
    assert max(M.spring_mass(t / 100) for t in range(200)) > 1.0
    assert M.spring_mass(5.0) == pytest.approx(1.0, abs=1e-3)


def _ink(fn):
    s = skia.Surface(400, 300); c = s.getCanvas(); c.clear(0xFFFFFFFF); fn(c)
    return int((s.makeImageSnapshot().toarray()[..., :3].min(axis=-1) < 128).sum())   # yellow and black: one channel low


def test_indications_draw_only_while_running():
    r = skia.Rect.MakeXYWH(120, 100, 160, 80)
    assert _ink(lambda c: M.circumscribe(c, r, 0.0)) == 0
    assert _ink(lambda c: M.circumscribe(c, r, 0.5)) > 1500                 # fully drawn at half way
    assert _ink(lambda c: M.circumscribe(c, r, 1.0)) == 0
    assert _ink(lambda c: M.flash(c, 200, 150, 0.5)) > 200
    assert _ink(lambda c: M.flash(c, 200, 150, 1.0)) == 0
    p = skia.Path(); p.moveTo(20, 150); p.lineTo(380, 150)
    assert _ink(lambda c: M.passing_flash(c, p, 0.5)) > 100


def test_indicate_scales_then_returns():
    r = skia.Rect.MakeXYWH(150, 120, 100, 60)
    box = lambda c: c.drawRect(r, skia.Paint(Color=0xFF000000))
    a, b, e = (_ink(lambda c: M.indicate_wrap(c, r, k, box)) for k in (0.0, 0.5, 1.0))
    assert b > a * 1.3 and e == a


def test_camera_centres_and_maps_points():
    cam = M.Camera([(0, 960, 540, 1.0, 0, "smooth"), (1, 400, 300, 2.0, 0, "smooth")])
    assert cam.to_screen((960, 540), 0, 1920, 1080) == pytest.approx((960, 540))
    assert cam.to_screen((400, 300), 1, 1920, 1080) == pytest.approx((960, 540))
    x, y = cam.to_screen((500, 300), 1, 1920, 1080)
    assert x == pytest.approx(960 + 200)                                    # zoom 2
