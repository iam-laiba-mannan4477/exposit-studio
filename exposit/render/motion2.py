"""Pro motion language (pro upgrades 4 and 5, 2026-12-11). Techniques re-implemented from Manim (MIT) and
anime.js (MIT): no dependency added.

Upgrade 4:
  EASE: Manim's rate functions by name (linear, smooth, smoothstep, there_and_back, there_and_back_with_pause,
        rush_into, rush_from, slow_into, double_smooth, running_start, not_quite_there, wiggle, lingering,
        exponential_decay, ease_{in,out,in_out}_{sine,quad,cubic,quart,quint,expo,circ,back,elastic,bounce}).
  lagged(i, n, t, t0, dur, lag_ratio)   LaggedStart: the local 0..1 progress of item i of n.
  stagger(i, n, each, start, frm)       anime.js stagger: a start delay; frm = "first" | "last" | "center".
  spring_mass(t, mass, stiffness, damping) a physical spring 0 -> 1 (anime.js spring()).
  indicate(c, rect, k, color)           scale up ~1.2 and tint, then back (Manim Indicate).
  circumscribe(c, rect, k, color)       a line drawn round the rect, then erased from its start (Circumscribe).
  flash(c, x, y, k, color)              short lines bursting outward (Flash).
  focus_on(c, x, y, k, W, H)            a dimming disk shrinking onto the point (FocusOn).
  passing_flash(c, path, k, color)      a short bright segment travelling along a path (ShowPassingFlash).
  wiggle(k)                             (scale, angle) for a wiggle; apply round the item's centre (Wiggle).
  Camera(keys)                          keys [(t, x, y, zoom, rot_deg, ease)]: apply(c, t, W, H) moves the stage
                                        layer; to_screen(p, t) maps a stage point (for pointers and checks).
Upgrade 5:
  draw_on(path, k)                      the first k of the path's length (Manim Create).
  write_on(c, path, k, stroke, fill)    outline drawn on, then the fill fades in (Write / DrawBorderThenFill).
  text_path(text, font, x, y)           glyph outlines as one path.
  morph(a, b, k, pts=morph_points(a,b)) outline a -> b: resampled to N points, same winding, start aligned.
"""
from __future__ import annotations
import math
import skia


def _clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


# ------------------------------------------------------------------ rate functions (Manim names)
def linear(t): return t
def smooth(t, inflection=10.0):
    s = lambda x: 1 / (1 + math.exp(-x))
    return _clamp((s(inflection * (t - 0.5)) - s(-inflection / 2)) / (1 - 2 * s(-inflection / 2)))
def smoothstep(t): t = _clamp(t); return t * t * (3 - 2 * t)
def there_and_back(t): return smooth(2 * t if t < 0.5 else 2 * (1 - t))
def there_and_back_with_pause(t, pause_ratio=1 / 3):
    a = (1 - pause_ratio) / 2
    return smooth(t / a) if t < a else 1.0 if t < 1 - a else smooth((1 - t) / a)
def rush_into(t): return 2 * smooth(t / 2)
def rush_from(t): return 2 * smooth(t / 2 + 0.5) - 1
def slow_into(t): return math.sqrt(max(0.0, 1 - (1 - t) ** 2))
def double_smooth(t): return 0.5 * smooth(2 * t) if t < 0.5 else 0.5 * (1 + smooth(2 * t - 1))
def running_start(t, pull_factor=-0.5):
    # a cubic Bezier with control values (0, 0, pull, pull, 1, 1) as in Manim
    p = [0, 0, pull_factor, pull_factor, 1, 1]
    n = len(p) - 1
    return sum(math.comb(n, k) * (1 - t) ** (n - k) * t ** k * p[k] for k in range(n + 1))
def not_quite_there(t, proportion=0.7): return proportion * smooth(t)
def wiggle_rate(t, wiggles=2): return there_and_back(t) * math.sin(wiggles * math.pi * t)
def lingering(t): return _clamp(t / 0.8)
def exponential_decay(t, half_life=0.1): return 1 - math.exp(-t / half_life)


def _in_out(f_in):
    return lambda t: f_in(2 * t) / 2 if t < 0.5 else 1 - f_in(2 * (1 - t)) / 2


def _out(f_in):
    return lambda t: 1 - f_in(1 - t)


_c1, _c3 = 1.70158, 2.70158
_IN = {
    "sine": lambda t: 1 - math.cos(t * math.pi / 2),
    "quad": lambda t: t ** 2, "cubic": lambda t: t ** 3, "quart": lambda t: t ** 4, "quint": lambda t: t ** 5,
    "expo": lambda t: 0.0 if t == 0 else 2 ** (10 * t - 10),
    "circ": lambda t: 1 - math.sqrt(max(0.0, 1 - t * t)),
    "back": lambda t: _c3 * t ** 3 - _c1 * t ** 2,
    "elastic": lambda t: float(t) if t in (0, 1) else -(2 ** (10 * t - 10)) * math.sin((t * 10 - 10.75) * 2 * math.pi / 3),
}


def _bounce_out(t):
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1: return n1 * t * t
    if t < 2 / d1: t -= 1.5 / d1; return n1 * t * t + 0.75
    if t < 2.5 / d1: t -= 2.25 / d1; return n1 * t * t + 0.9375
    t -= 2.625 / d1; return n1 * t * t + 0.984375


_IN["bounce"] = lambda t: 1 - _bounce_out(1 - t)

EASE = {f.__name__: f for f in (linear, smooth, smoothstep, there_and_back, there_and_back_with_pause, rush_into,
                                rush_from, slow_into, double_smooth, running_start, not_quite_there, lingering,
                                exponential_decay)}
EASE["wiggle"] = wiggle_rate
for _k, _f in _IN.items():
    EASE[f"ease_in_{_k}"] = _f
    EASE[f"ease_out_{_k}"] = _out(_f)
    EASE[f"ease_in_out_{_k}"] = _in_out(_f)


def ease(name: str, t: float) -> float:
    return EASE[name](_clamp(t))


# ------------------------------------------------------------------ timing helpers
def lagged(i: int, n: int, t: float, t0: float, dur: float, lag_ratio: float = 0.2) -> float:
    """Manim LaggedStart: each item runs for `dur / (1 + (n-1)*lag_ratio)`, item i starting i*lag_ratio of that later."""
    each = dur / (1 + max(0, n - 1) * lag_ratio)
    return _clamp((t - t0 - i * lag_ratio * each) / each)


def stagger(i: int, n: int, each: float, start: float = 0.0, frm: str = "first") -> float:
    if frm == "last":
        d = n - 1 - i
    elif frm == "center":
        d = abs(i - (n - 1) / 2)
    else:
        d = i
    return start + d * each


def spring_mass(t: float, mass: float = 1.0, stiffness: float = 100.0, damping: float = 10.0) -> float:
    """Damped spring from 0 to 1 (anime.js spring): x(t) = 1 - e^(-z w t)(cos(wd t) + z w / wd sin(wd t))."""
    if t <= 0:
        return 0.0
    w0 = math.sqrt(stiffness / mass)
    z = damping / (2 * math.sqrt(stiffness * mass))
    if z < 1:
        wd = w0 * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))
    return 1 - math.exp(-w0 * t) * (1 + w0 * t)


# ------------------------------------------------------------------ indications
def _paint(color, a=1.0, width=None):
    p = skia.Paint(AntiAlias=True, Color=(int(255 * _clamp(a)) << 24) | (color & 0xFFFFFF))
    if width:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(width); p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def indicate(c, rect, k: float, color: int = 0xFFFFD43B, scale: float = 1.2):
    """Call BEFORE drawing the item: returns a context manager-free (save count); call c.restoreToCount(n) after
    the item, then indicate_tint(...) for the colour wash. Simpler use: indicate_wrap(c, rect, k, draw_fn)."""
    s = 1 + (scale - 1) * there_and_back(_clamp(k))
    cx, cy = rect.centerX(), rect.centerY()
    n = c.save()
    c.translate(cx, cy); c.scale(s, s); c.translate(-cx, -cy)
    return n


def indicate_wrap(c, rect, k: float, draw_fn, color: int = 0xFFFFD43B, scale: float = 1.2):
    n = indicate(c, rect, k, color, scale)
    draw_fn(c)
    a = there_and_back(_clamp(k)) * 0.35
    if a > 0.01:
        c.drawRoundRect(rect.makeOutset(6, 6), 12, 12, _paint(color, a))
    c.restoreToCount(n)


def circumscribe(c, rect, k: float, color: int = 0xFFFFD43B, width: float = 6.0, buff: float = 10.0):
    """First half: the outline is drawn on; second half: it is erased from its start (Manim Circumscribe)."""
    k = _clamp(k)
    r = rect.makeOutset(buff, buff)
    path = skia.Path(); path.addRoundRect(r, 14, 14)
    seg = _segment(path, max(0.0, 2 * k - 1), min(1.0, 2 * k))
    if seg is not None:
        c.drawPath(seg, _paint(color, 1.0, width))


def flash(c, x: float, y: float, k: float, color: int = 0xFFFFD43B, n: int = 12, r0: float = 18, r1: float = 70,
          width: float = 5.0):
    k = _clamp(k)
    if k <= 0 or k >= 1:
        return
    head = smooth(k)
    tail = smooth(_clamp((k - 0.3) / 0.7))
    for i in range(n):
        a = 2 * math.pi * i / n
        ra, rb = r0 + (r1 - r0) * tail, r0 + (r1 - r0) * head
        c.drawLine(x + ra * math.cos(a), y + ra * math.sin(a), x + rb * math.cos(a), y + rb * math.sin(a),
                   _paint(color, 1.0, width))


def focus_on(c, x: float, y: float, k: float, W: float, H: float, opacity: float = 0.25, r_end: float = 30.0):
    """A dark disk that shrinks from covering the frame onto the point, then fades."""
    k = _clamp(k)
    if k <= 0 or k >= 1:
        return
    R = math.hypot(W, H) * (1 - smooth(k)) + r_end
    a = opacity * (1 - _clamp((k - 0.8) / 0.2))
    c.drawCircle(x, y, R, _paint(0xFF000000, a))


def passing_flash(c, path: skia.Path, k: float, color: int = 0xFFFFD43B, width: float = 8.0, time_width: float = 0.25):
    k = _clamp(k)
    seg = _segment(path, max(0.0, k * (1 + time_width) - time_width), min(1.0, k * (1 + time_width)))
    if seg is not None:
        c.drawPath(seg, _paint(color, 1.0, width))


def wiggle(k: float, scale: float = 1.1, angle_deg: float = 6.0, n: int = 6) -> tuple[float, float]:
    """(scale, rotation in degrees) at progress k (Manim Wiggle)."""
    k = _clamp(k)
    return 1 + (scale - 1) * there_and_back(k), angle_deg * there_and_back(k) * math.sin(n * math.pi * k)


def _segment(path: skia.Path, a: float, b: float):
    """The part of `path` between fractions a and b of its length (all contours)."""
    if b <= a:
        return None
    meas = skia.PathMeasure(path, False)
    lens = []
    while True:
        lens.append(meas.getLength())
        if not meas.nextContour():
            break
    total = sum(lens) or 1.0
    out = skia.Path()
    meas = skia.PathMeasure(path, False)
    acc = 0.0
    for L in lens:
        s0, s1 = max(a * total, acc) - acc, min(b * total, acc + L) - acc
        if s1 > s0:
            part = skia.Path()                        # skia-python's getSegment replaces dst, so add each part
            meas.getSegment(s0, s1, part, True)
            out.addPath(part)
        acc += L
        meas.nextContour()
    return out


# ------------------------------------------------------------------ camera
class Camera:
    """keys: [(t, x, y, zoom, rot_deg, ease_name)]: the stage point (x, y) is shown at the frame centre. Between
    keys the camera eases with the LATER key's ease. Before the first key it holds the first key."""

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def at(self, t: float):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1:5]
        for a, b in zip(ks, ks[1:]):
            if t < b[0]:
                e = ease(b[5] if len(b) > 5 else "smooth", (t - a[0]) / max(1e-6, b[0] - a[0]))
                return tuple(a[i] + (b[i] - a[i]) * e for i in range(1, 5))
        return ks[-1][1:5]

    def matrix(self, t: float, W: float, H: float) -> skia.Matrix:
        x, y, z, r = self.at(t)
        m = skia.Matrix()
        m.setTranslate(-x, -y)
        m.postRotate(r)
        m.postScale(z, z)
        m.postTranslate(W / 2, H / 2)
        return m

    def apply(self, c, t: float, W: float, H: float):
        c.concat(self.matrix(t, W, H))

    def to_screen(self, p, t: float, W: float, H: float):
        return tuple(self.matrix(t, W, H).mapXY(p[0], p[1]))


# ------------------------------------------------------------------ upgrade 5: draw-on and morph
def draw_on(path: skia.Path, k: float) -> skia.Path:
    """Manim Create: the first fraction k of the path's total length (all contours, in order)."""
    k = _clamp(k)
    return _segment(path, 0.0, k) if k > 0 else skia.Path()


def write_on(c, path: skia.Path, k: float, stroke: skia.Paint, fill: skia.Paint | None = None):
    """Manim Write/DrawBorderThenFill: the outline is drawn on in the first 60%, the fill fades in after."""
    k = _clamp(k)
    seg = draw_on(path, k / 0.6)
    c.drawPath(seg, stroke)
    if fill is not None and k > 0.6:
        f = skia.Paint(fill)
        f.setAlphaf(fill.getAlphaf() * smooth((k - 0.6) / 0.4))
        c.drawPath(path, f)


def text_path(text: str, font: skia.Font, x: float, y: float) -> skia.Path:
    """Glyph outlines of a string as one path (for write_on and morph)."""
    out = skia.Path()
    glyphs = font.textToGlyphs(text)
    xs = font.getXPos(glyphs)
    for g, gx in zip(glyphs, xs):
        p = font.getPath(g)
        if p is not None:
            p.offset(x + gx, y)
            out.addPath(p)
    return out


def resample(path: skia.Path, n: int = 120) -> list[tuple[float, float]]:
    """n points evenly spaced along the LONGEST contour (a single outline is what morphs cleanly)."""
    meas = skia.PathMeasure(path, False)
    best, best_len, idx = 0, -1.0, 0
    while True:
        L = meas.getLength()
        if L > best_len:
            best, best_len = idx, L
        idx += 1
        if not meas.nextContour():
            break
    meas = skia.PathMeasure(path, False)
    for _ in range(best):
        meas.nextContour()
    pts = []
    for i in range(n):
        pos, _tan = meas.getPosTan(best_len * i / n)
        pts.append((pos.x(), pos.y()))
    return pts


def _orient(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a >= 0 else pts[::-1]


def morph_points(a: skia.Path, b: skia.Path, n: int = 120):
    """Both outlines resampled to n points, the same winding, and b rotated so its start best matches a's
    (least total squared distance), so the morph does not twist."""
    pa, pb = _orient(resample(a, n)), _orient(resample(b, n))
    best = min(range(n), key=lambda s: sum((pa[i][0] - pb[(i + s) % n][0]) ** 2 + (pa[i][1] - pb[(i + s) % n][1]) ** 2
                                           for i in range(0, n, 4)))
    return pa, pb[best:] + pb[:best]


def morph(a: skia.Path, b: skia.Path, k: float, n: int = 120, pts=None) -> skia.Path:
    """Manim Transform for closed shapes: a closed polygon between outline a (k=0) and b (k=1).
    Pass pts=morph_points(a, b, n) to avoid recomputing the matching every frame."""
    pa, pb = pts or morph_points(a, b, n)
    k = _clamp(k)
    out = skia.Path()
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pa, pb)):
        x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        out.moveTo(x, y) if i == 0 else out.lineTo(x, y)
    out.close()
    return out
