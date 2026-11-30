"""A persistent "mission HUD" drawn over every scene of a video that asks for it (spec["hud"]), in 9:16 logical space
(1080x1920), outside the camera so it never zooms or shakes:

- a thin three-step progress bar at the top (inside the Instagram safe band, y 228-300) that fills as the video
  advances; the current step glows;
- thin control-room corner brackets on the frame;
- optional "data handoff" dots: the last moving dot of one scene ends where the next scene's first dot starts.

spec["hud"] = {"steps": ["1 Move bytes early", ...], "from": 0.0, "to": 0.35, "glow": [1] (1-based steps that glow),
               "handoff_in": {"from": [x, y], "to": [x, y]}, "handoff_out": {"from": [x, y], "to": [x, y]}}
"from"/"to" are the bar's fill (0..len(steps), one unit per step) at the scene's first and last frame.

Also small helpers the launch scenes share: rolling counters and labelled callouts with leader lines."""
from __future__ import annotations
import math
import skia
from . import design as D
from .design import col, clamp, lerp

BAR_Y = 236.0
X0, X1 = 48.0, 1032.0
GAP = 20.0


def _io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def fill_at(hud: dict, t: float, dur: float) -> float:
    return lerp(float(hud.get("from", 0.0)), float(hud.get("to", 0.0)), clamp(t / max(dur, 0.1)))


def draw(c: skia.Canvas, spec: dict, t: float, dur: float, pal: dict) -> None:
    hud = spec.get("hud")
    if not hud:
        return
    steps = hud.get("steps") or []
    n = max(1, len(steps))
    v = fill_at(hud, t, dur)
    glow = set(hud.get("glow") if hud.get("glow") is not None else ([int(v) + 1] if 0 < v < n else []))
    pulse = 0.5 + 0.5 * math.sin(t * 5.0)
    # a soft mask under the band: anything a camera push carries up there fades out instead of colliding
    c.drawRect(skia.Rect.MakeWH(1080, 300), D.paint(col(pal["bg"], 0.95)))
    mp = skia.Paint()
    mp.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 300), skia.Point(0, 336)], [col(pal["bg"], 0.95), col(pal["bg"], 0.0)]))
    c.drawRect(skia.Rect.MakeXYWH(0, 300, 1080, 36), mp)
    fonts = [D.make_font(30, "SemiBold") for _ in steps]
    want = [fonts[i].measureText(l) + 12 for i, l in enumerate(steps)]          # each segment fits its label
    k_w = (X1 - X0 - GAP * (n - 1)) / max(1.0, sum(want))
    xs = [X0 + sum(want[:i]) * k_w + GAP * i for i in range(n)]
    for i, label in enumerate(steps):
        sx, seg = xs[i], want[i] * k_w
        c.drawRoundRect(skia.Rect.MakeXYWH(sx, BAR_Y, seg, 6), 3, 3, D.paint(col(pal["border"], 0.9)))
        k = clamp(v - i)
        on = (i + 1) in glow
        colr = pal["orange"] if on else pal["teal"]
        if (i + 1) in (hud.get("red") or []):              # a warning marker (e.g. "The catch")
            colr = pal.get("red", "#E5604D")
        if k > 0:
            if on:
                D.halo(c, sx + seg * k, BAR_Y + 3, 26, colr, 0.25 + 0.2 * pulse)
            c.drawRoundRect(skia.Rect.MakeXYWH(sx, BAR_Y, seg * k, 6), 3, 3, D.paint(col(colr, 0.95)))
        # the step marker: a ring at the segment's start, filled once the step is reached
        mx = sx + 4
        reached = v > i
        c.drawCircle(mx, BAR_Y + 3, 9, D.paint(col(pal["bg"])))
        c.drawCircle(mx, BAR_Y + 3, 9, D.paint(col(colr if reached else pal["text2"], 0.9), 2.5))
        if reached:
            c.drawCircle(mx, BAR_Y + 3, 4.5, D.paint(col(colr)))
        a = 1.0 if on else (0.75 if reached else 0.45)
        f = D.make_font(30, "SemiBold" if on else "Medium")
        D.put_text(c, fit(label, f, seg - 8), sx, BAR_Y + 46, f, col(pal["text"] if on else pal["text2"], a))
    corners(c, pal)
    tag = hud.get("tag")                                  # a HUD tag under the bar (not camera-affected)
    if tag and t >= float(tag.get("t", 0)):
        k = clamp((t - float(tag["t"])) / 0.3)
        f = D.make_font(32, "SemiBold")
        w = f.measureText(tag["text"]) + 40
        y = 312 + (1 - k) * 10
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(1032 - w, y, w, 52), 10, 10)
        c.drawRRect(rr, D.paint(col(pal["bg"], 0.92 * k)))
        c.drawRRect(rr, D.paint(col(pal["teal"], k), 2))
        D.put_text(c, tag["text"], 1032 - w + 20, y + 37, f, col(pal["text"], k))
    for key, k in (("handoff_in", clamp(t / 0.5)), ("handoff_out", clamp((t - (dur - 0.5)) / 0.5))):
        h = hud.get(key)
        if h and 0 < k < 1:
            q = _io(k)
            x, y = lerp(h["from"][0], h["to"][0], q), lerp(h["from"][1], h["to"][1], q)
            for j in range(1, 4):                         # a short trail behind the dot
                qq = _io(max(0.0, k - 0.05 * j))
                c.drawCircle(lerp(h["from"][0], h["to"][0], qq), lerp(h["from"][1], h["to"][1], qq), 9 - 2 * j,
                             D.paint(col(pal["orange"], 0.35 / j)))
            D.halo(c, x, y, 40, pal["orange"], 0.35)
            c.drawCircle(x, y, 11, D.paint(col(pal["orange"])))


def fit(s: str, f: skia.Font, maxw: float) -> str:
    if f.measureText(s) <= maxw:
        return s
    while s and f.measureText(s + "…") > maxw:
        s = s[:-1]
    return s + "…"


def corners(c: skia.Canvas, pal: dict, inset: float = 34.0, arm: float = 64.0) -> None:
    p = D.paint(col(pal["text2"], 0.35), 2.0)
    for x, y, sx, sy in ((inset, inset, 1, 1), (1080 - inset, inset, -1, 1), (inset, 1920 - inset, 1, -1), (1080 - inset, 1920 - inset, -1, -1)):
        c.drawLine(x, y, x + arm * sx, y, p)
        c.drawLine(x, y, x, y + arm * sy, p)


# ------------------------------------------------------------------ helpers for the scenes
def roll(value: float, t: float, t0: float, dur: float = 0.9) -> float:
    """A counter rolling up from 0 to value, ease-out, starting at t0."""
    k = clamp((t - t0) / dur)
    return value * (1 - (1 - k) ** 3)


def callout(c: skia.Canvas, tx: float, ty: float, lx: float, ly: float, text: str, k: float, colr: str, pal: dict,
            size: float = 30, align: str = "left") -> None:
    """A labelled tag at (lx, ly) with a leader line that draws to the exact point (tx, ty)."""
    if k <= 0:
        return
    q = clamp(k / 0.6)
    c.drawCircle(tx, ty, 7 * q, D.paint(col(colr, k)))
    c.drawCircle(tx, ty, 7 + 10 * q, D.paint(col(colr, 0.4 * k * (1 - q * 0.5)), 2))
    ex, ey = lerp(tx, lx, q), lerp(ty, ly, q)
    c.drawLine(tx, ty, ex, ey, D.paint(col(colr, 0.9 * k), 2.5))
    kk = clamp((k - 0.5) / 0.5)
    if kk <= 0:
        return
    f = D.make_font(size, "SemiBold")
    w = f.measureText(text) + 36
    h = size * 1.55
    x = lx - (w if align == "right" else (w / 2 if align == "center" else 0))
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, ly - h / 2, w, h), 10, 10)
    c.drawRRect(rr, D.paint(col(pal["bg"], 0.92 * kk)))
    c.drawRRect(rr, D.paint(col(colr, kk), 2))
    D.put_text(c, text, x + 18, ly + size * 0.36, f, col(pal["text"], kk))
