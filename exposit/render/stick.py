"""Stick: the studio's own stick-figure presenter, drawn in code (skia vectors), for the "paper-explainer" template.

An original character: a round head with two oval eyes, short brows and a small mouth, a single-line body, thick
round-capped ink strokes on paper. No outfit, no props beyond its own gestures.

Rig (y down, angles in degrees, 0 = screen right, 90 = straight down): hip -> torso (lean) -> neck -> head;
shoulder -> elbow -> wrist for each arm ("L" is the arm on the screen-left side); hip -> knee -> foot for each leg.

Poses: idle, point-left, point-right, think, explain, aha, shrug, thumbs-up. A pose may aim at a target point:
point-* and explain bend the arm so the fingertip (or palm) lies on the line to the target, which is how Stick
points EXACTLY at an anchor.

Motion: every change of pose is tweened. Arms use an overshooting spring that settles; torso and head use an
ease-in-out, so the arms lead and overshoot while the body follows. On arrival a short squash-and-recover plays.
Idle bob, breathing, blinks and a slow head tilt run all the time. Moves: hop (anticipation squash, arc, stretch,
landing squash) and walk (alternating legs, a small bounce).

Usage:
    s = Stick(x=540, y=1480, scale=1.0)            # (x, y) = point between the feet
    s.pose(0.0, "point-left", aim=(270, 600))
    s.pose(0.6, "think")
    s.hop(1.2, 1.7, to_x=700)
    s.draw(canvas, t)
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import skia
from . import assets
from .design import clamp, ease_in_out, ease_out, spring, lerp

INK = "#1B1A17"
PAPER = "#FBF6EC"
YELLOW = "#FFD43B"

# lengths at scale 1 (figure is ~440 px tall)
HEAD_R = 50.0
NECK = 16.0
TORSO = 118.0
UPPER = 72.0
FORE = 66.0
THIGH = 76.0
SHIN = 74.0
STROKE = 11.0

ARM_DUR = 0.42      # seconds for an arm to reach a new pose (spring, overshoots then settles)
BODY_DUR = 0.36     # torso / head / legs (ease-in-out)
SQUASH_DUR = 0.28

# A pose: arm angles (upper, fore) per side, torso lean, head tilt, face, hand shapes, extras.
POSES: dict[str, dict] = {
    "idle":        dict(lu=112, lf=100, ru=68, rf=80, lean=0, tilt=0, brow=0.0, mouth=0.35, lh="rest", rh="rest", look=(0, 0)),
    "point-left":  dict(lu=196, lf=192, ru=74, rf=84, lean=-5, tilt=-6, brow=0.25, mouth=0.45, lh="point", rh="rest", look=(-1, -0.3)),
    "point-right": dict(lu=106, lf=96, ru=-16, rf=-12, lean=5, tilt=6, brow=0.25, mouth=0.45, lh="rest", rh="point", look=(1, -0.3)),
    "think":       dict(lu=104, lf=12, ru=62, rf=-122, lean=-2, tilt=9, brow=-0.5, mouth=-0.05, lh="rest", rh="chin", look=(0.7, -0.8), q=1.0),
    "explain":     dict(lu=110, lf=98, ru=-28, rf=-42, lean=4, tilt=4, brow=0.3, mouth=0.5, lh="rest", rh="palm", look=(1, -0.6)),
    "aha":         dict(lu=108, lf=96, ru=-62, rf=-88, lean=-1, tilt=-3, brow=0.9, mouth=0.0, lh="rest", rh="finger", look=(0.3, -0.9), spark=1.0, o=1.0),
    "shrug":       dict(lu=128, lf=205, ru=52, rf=-25, lean=0, tilt=8, brow=0.8, mouth=-0.25, lh="palm", rh="palm", look=(0, 0), shoulders=1.0),
    "thumbs-up":   dict(lu=108, lf=96, ru=28, rf=-72, lean=3, tilt=-5, brow=0.35, mouth=0.95, lh="rest", rh="thumb", look=(0.2, 0)),
}
NUM_KEYS = ("lu", "lf", "ru", "rf", "lean", "tilt", "brow", "mouth", "q", "spark", "o", "shoulders")


def _angdiff(a: float, b: float) -> float:
    return (b - a + 180.0) % 360.0 - 180.0


def _pt(x, y, ang, length):
    r = math.radians(ang)
    return x + math.cos(r) * length, y + math.sin(r) * length


def _aim_arm(shoulder, target, side: str, bend: float) -> tuple[float, float]:
    """Upper and fore angles so the wrist lies on the line from the shoulder towards the target, with a small elbow
    bend (degrees) that keeps the arm looking natural; the hand then points along the forearm, at the target."""
    dx, dy = target[0] - shoulder[0], target[1] - shoulder[1]
    d = math.degrees(math.atan2(dy, dx))
    # bend the elbow away from the body: down for upward aims
    sgn = 1 if side == "L" else -1
    up = d + sgn * bend
    # fore angle chosen so that the wrist sits exactly on the aim line
    # solve: shoulder + U(up)*UPPER + U(fore)*FORE is on the ray at angle d -> perpendicular offset is zero
    off = UPPER * math.sin(math.radians(up - d))           # perpendicular offset of the elbow from the ray
    k = clamp(-off / FORE, -1, 1)
    fore = d + math.degrees(math.asin(k))
    return up, fore


@dataclass
class Stick:
    x: float = 540.0
    y: float = 1480.0
    scale: float = 1.0
    seed: int = 3
    keys: list = field(default_factory=list)       # (t, pose dict)
    moves: list = field(default_factory=list)      # (t0, t1, x0, x1, kind)

    def __post_init__(self):
        self.keys = [(-10.0, self._resolve("idle", None))]

    # ------------------------------------------------------------------ authoring
    def _shoulder_at(self, x):
        s = self.scale
        return x, self.y - (THIGH + SHIN + TORSO - 6) * s

    def _resolve(self, name: str, aim, x=None) -> dict:
        p = dict(POSES[name])
        p["name"] = name
        if aim is not None and name in ("point-left", "point-right", "explain"):
            x = self.x if x is None else x
            sx, sy = self._shoulder_at(x)
            side = "L" if name == "point-left" or (name == "explain" and aim[0] < x) else "R"
            sx += (-10 if side == "L" else 10) * self.scale
            tgt = ((aim[0] - sx) / self.scale + sx, (aim[1] - sy) / self.scale + sy) if self.scale != 1 else aim
            bend = 10 if name != "explain" else 26
            u, f = _aim_arm((sx, sy), tgt, side, bend)
            if side == "L":
                p.update(lu=u, lf=f, lh="point" if name != "explain" else "palm")
                if name == "explain":
                    p.update(ru=72, rf=84, rh="rest", look=(-1, -0.6), lean=-4)
            else:
                p.update(ru=u, rf=f, rh="point" if name != "explain" else "palm")
            p["aim"] = aim
        return p

    def pose(self, t: float, name: str, aim=None) -> "Stick":
        x = self._x_at(t)
        self.keys.append((t, self._resolve(name, aim, x)))
        self.keys.sort(key=lambda k: k[0])
        return self

    def hop(self, t0: float, t1: float, to_x: float) -> "Stick":
        self.moves.append((t0, t1, self._x_at(t0), to_x, "hop"))
        return self

    def walk(self, t0: float, t1: float, to_x: float) -> "Stick":
        self.moves.append((t0, t1, self._x_at(t0), to_x, "walk"))
        return self

    # ------------------------------------------------------------------ evaluation
    def _x_at(self, t: float) -> float:
        x = self.x
        for t0, t1, x0, x1, kind in sorted(self.moves):
            if t >= t1:
                x = x1
            elif t > t0:
                k = (t - t0) / (t1 - t0)
                return lerp(x0, x1, ease_in_out(k) if kind == "hop" else k)
        return x

    def _move_state(self, t: float):
        """(dy lift, squash factor, leg phase or None, kind) from hops and walks."""
        for t0, t1, x0, x1, kind in self.moves:
            if kind == "hop":
                pre, post = 0.12, SQUASH_DUR
                if t0 - pre <= t < t0:                    # anticipation squash
                    k = (t - (t0 - pre)) / pre
                    return 0.0, -0.10 * math.sin(k * math.pi / 2), None, "pre"
                if t0 <= t < t1:
                    k = (t - t0) / (t1 - t0)
                    lift = 4 * k * (1 - k) * 150 * self.scale
                    stretch = 0.10 * (1 - abs(2 * k - 1))
                    return lift, stretch, None, "air"
                if t1 <= t < t1 + post:                   # landing squash, damped
                    k = (t - t1) / post
                    return 0.0, -0.14 * math.exp(-4 * k) * math.cos(k * math.pi * 2.2), None, "land"
            elif kind == "walk" and t0 <= t < t1:
                ph = (t - t0) / 0.32 * math.pi
                return abs(math.sin(ph)) * 8 * self.scale, 0.0, ph, "walk"
        return 0.0, 0.0, None, None

    def _state(self, t: float) -> dict:
        """Blend the active key with the previous one: arms on a spring, body on ease-in-out."""
        prev, cur = self.keys[0], self.keys[0]
        for k in self.keys:
            if k[0] <= t:
                prev, cur = cur, k
        t0, p1 = cur
        p0 = prev[1]
        xn = self._x_at(t)                       # aims follow Stick as it moves, so the finger stays on the anchor
        if "aim" in p1:
            p1 = self._resolve(p1["name"], p1["aim"], xn)
        if "aim" in p0:
            p0 = self._resolve(p0["name"], p0["aim"], xn)
        ka = spring((t - t0) / ARM_DUR, 1.9)
        kb = ease_in_out((t - t0) / BODY_DUR)
        st = {}
        for key in NUM_KEYS:
            a, b = p0.get(key, 0.0), p1.get(key, 0.0)
            if key in ("lu", "lf", "ru", "rf"):
                st[key] = a + _angdiff(a, b) * ka
            else:
                st[key] = lerp(a, b, kb)
        st["look"] = tuple(lerp(a, b, kb) for a, b in zip(p0["look"], p1["look"]))
        st["hand_mix"] = clamp((t - t0) / 0.24)
        st["lh0"], st["lh1"], st["rh0"], st["rh1"] = p0["lh"], p1["lh"], p0["rh"], p1["rh"]
        st["since"] = t - t0
        st["name"] = p1["name"]
        # arrival squash on a new pose
        k = (t - t0) / SQUASH_DUR
        st["arrive"] = -0.05 * math.sin(clamp(k) * math.pi) if t0 > -5 and 0 <= k <= 1 else 0.0
        return st

    # ------------------------------------------------------------------ drawing
    def draw(self, c: skia.Canvas, t: float) -> dict:
        """Draw Stick at time t; returns anchors (head, hands) in screen space."""
        s = self.scale
        st = self._state(t)
        lift, sq, leg_ph, phase = self._move_state(t)
        x = self._x_at(t)
        sq = sq + st["arrive"] if phase is None else sq
        bob = math.sin(t * 2 * math.pi / 1.7 + self.seed) * 3.0
        breathe = 1.0 + 0.012 * math.sin(t * 2 * math.pi / 2.6)
        c.save()
        c.translate(x, self.y - lift)
        c.scale(s * (1 - sq * 0.6), s * (1 + sq) * breathe)      # squash (sq < 0) / stretch (sq > 0) about the feet
        ink = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(INK)),
                         Style=skia.Paint.kStroke_Style, StrokeWidth=STROKE, StrokeCap=skia.Paint.kRound_Cap,
                         StrokeJoin=skia.Paint.kRound_Join)
        fill = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(PAPER)))
        dot = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(INK)))

        # ground shadow (shrinks while airborne)
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(27, 26, 23, int(40 * (1 - min(1, lift / (160 * s))) + 10)))
        c.drawOval(skia.Rect.MakeXYWH(-62, -8 + lift / s, 124, 16), sh)

        # legs
        hip = (0.0, -(THIGH + SHIN) + bob * 0.3)
        if phase == "air":
            legs = [(112, 60), (68, 120)]                 # tucked
        elif leg_ph is not None:
            sw = math.sin(leg_ph) * 22
            legs = [(98 + sw, 98 + sw * 1.3), (82 - sw, 82 - sw * 1.3)]
        else:
            legs = [(104, 96), (76, 84)]
        for ua, la in legs:
            k = _pt(*hip, ua, THIGH)
            f = _pt(*k, la, SHIN)
            c.drawPath(_poly([hip, k, f]), ink)
            c.drawLine(f[0], f[1], f[0] + (-14 if ua > 90 else 14), f[1], ink)   # small feet

        # torso
        lean = st["lean"] + bob * 0.15
        top = _pt(*hip, -90 + lean, TORSO)
        c.drawLine(*hip, *top, ink)
        neck = _pt(*top, -90 + lean, NECK * 0.4)
        shrug = st["shoulders"] * 10
        anchors = {}

        # arms
        for side in ("L", "R"):
            sx = top[0] + (-10 if side == "L" else 10)
            sy = top[1] + 14 - shrug
            u = st["lu" if side == "L" else "ru"]
            f_ = st["lf" if side == "L" else "rf"]
            e = _pt(sx, sy, u, UPPER)
            w = _pt(*e, f_, FORE)
            c.drawPath(_poly([(top[0], top[1] + 8), (sx, sy), e, w]), ink)
            mix = st["hand_mix"]
            h0, h1 = st[f"{side.lower()}h0"], st[f"{side.lower()}h1"]
            if h0 == h1:
                tip = _hand(c, h1, w, f_, side, 1.0, ink, dot, t)
            else:
                if mix < 0.5:
                    tip = _hand(c, h0, w, f_, side, 1 - mix * 2, ink, dot, t)
                else:
                    tip = _hand(c, h1, w, f_, side, (mix - 0.5) * 2, ink, dot, t)
            anchors[f"hand{side}"] = _to_screen(tip, x, self.y - lift, s, sq, breathe)

        # head
        tilt = st["tilt"] + math.sin(t * 2 * math.pi / 3.1 + self.seed) * 2.0
        hc = _pt(*neck, -90 + lean, HEAD_R + NECK * 0.6)
        c.save()
        c.rotate(tilt, hc[0], hc[1])
        c.drawCircle(hc[0], hc[1], HEAD_R, fill)
        c.drawCircle(hc[0], hc[1], HEAD_R, ink)
        lx, ly = st["look"]
        blink = _blink(t, self.seed)
        o = st["o"]
        for ex in (-17, 17):
            cx, cy = hc[0] + ex + lx * 5, hc[1] - 6 + ly * 4
            eh = (13 + o * 3) * (1 - blink * 0.88)
            c.drawOval(skia.Rect.MakeXYWH(cx - 6.5, cy - eh / 2, 13, eh), dot)
            if blink < 0.5:
                c.drawCircle(cx + 2.2, cy - eh * 0.22, 2.4, fill)          # glint
            # brows
            by = hc[1] - 26 - st["brow"] * 6
            bp = skia.Paint(ink)
            bp.setStrokeWidth(6)
            inner = -st["brow"] * 4 if st["brow"] < 0 else st["brow"] * 1.5
            c.drawLine(cx - 9, by + (inner if ex > 0 else 0), cx + 9, by + (inner if ex < 0 else 0), bp)
        mp = skia.Paint(ink)
        mp.setStrokeWidth(6)
        my = hc[1] + 22
        if o > 0.5:
            c.drawOval(skia.Rect.MakeXYWH(hc[0] - 6 + lx * 3, my - 7, 12, 14 * o), mp)
        else:
            m = st["mouth"]
            path = skia.Path()
            path.moveTo(hc[0] - 14 + lx * 3, my)
            path.quadTo(hc[0] + lx * 3, my + m * 16, hc[0] + 14 + lx * 3, my - (0.3 if m < 0 else 0))
            c.drawPath(path, mp)
        c.restore()
        anchors["head"] = _to_screen(hc, x, self.y - lift, s, sq, breathe)

        # extras: "?" pop for think, sparkle for aha
        if st["q"] > 0.01:
            k = spring(clamp((st["since"] - 0.15) / 0.35), 2.4) * st["q"] if st["name"] == "think" else st["q"]
            if k > 0.01:
                f = skia.Font(assets.typeface("Heavy"), 74 * k)
                qx, qy = hc[0] + 62, hc[1] - 62 + math.sin(t * 5) * 3
                c.save()
                c.rotate(12 + math.sin(t * 3) * 4, qx, qy)
                c.drawString("?", qx - 18 * k, qy + 26 * k, f, dot)
                c.restore()
        if st["spark"] > 0.01 and st["name"] == "aha":
            tip = anchors.get("handR")
            loc = (tip[0] - x) / s, (tip[1] - (self.y - lift)) / (s * (1 + sq) * breathe)
            k = clamp((st["since"] - 0.12) / 0.5)
            for i, (dx, dy, r) in enumerate(((0, -40, 28), (30, -22, 16), (-28, -24, 13))):
                kk = clamp(k * 1.6 - i * 0.25)
                sc = math.sin(kk * math.pi) * (1.0 if kk < 1 else 0) + (0.55 if kk >= 1 else 0)
                _sparkle(c, loc[0] + dx, loc[1] + dy, r * sc, t * 90 + i * 30)
        c.restore()
        anchors["x"] = x
        return anchors


def _rgb(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


def _poly(pts) -> skia.Path:
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    return p


def _to_screen(p, x, base_y, s, sq, breathe):
    return x + p[0] * s * (1 - sq * 0.6), base_y + p[1] * s * (1 + sq) * breathe


def _blink(t: float, seed: int) -> float:
    """0 open .. 1 closed; blinks every ~2.1-3.3 s, 0.14 s long, sometimes a double blink."""
    period = 2.7
    n = math.floor(t / period)
    off = (math.sin(n * 12.9898 + seed) * 43758.5453) % 1.0 * 0.6
    k = (t - n * period - off) / 0.14
    if 0 <= k <= 1:
        return math.sin(k * math.pi)
    if n % 3 == 1 and 0 <= k - 1.6 <= 1:
        return math.sin((k - 1.6) * math.pi)
    return 0.0


def _hand(c, kind, w, fore_ang, side, k, ink, dot, t):
    """Draw a hand shape at the wrist, scaled by k (0..1) for the swap between shapes. Returns its tip."""
    if k <= 0.01:
        return w
    p = skia.Paint(ink)
    if kind == "rest":
        c.drawCircle(w[0], w[1], 5.5 * k, dot)
        return w
    if kind == "point":
        tip = _pt(*w, fore_ang, 34 * k)
        c.drawLine(*w, *tip, p)
        c.drawCircle(*_pt(*w, fore_ang, 4), 10 * k, dot)
        return tip
    if kind == "palm":
        p.setStrokeWidth(6)
        for da in (-34, -12, 10, 32):
            q = _pt(*w, fore_ang + da, 26 * k)
            c.drawLine(*w, *q, p)
        thumb = _pt(*w, fore_ang + (-70 if side == "R" else 70), 18 * k)
        c.drawLine(*w, *thumb, p)
        return _pt(*w, fore_ang, 24 * k)
    if kind == "chin":
        c.drawCircle(w[0], w[1], 12 * k, dot)
        return w
    if kind == "finger":
        c.drawCircle(w[0], w[1], 11 * k, dot)
        tip = (w[0], w[1] - 36 * k)
        c.drawLine(*w, *tip, p)
        return tip
    if kind == "thumb":
        c.drawRoundRect(skia.Rect.MakeXYWH(w[0] - 13 * k, w[1] - 10 * k, 26 * k, 22 * k), 8, 8, dot)
        tip = (w[0] - 4 * k, w[1] - 38 * k)
        c.drawLine(w[0] - 4 * k, w[1] - 8 * k, *tip, p)
        return tip
    return w


def _sparkle(c, x, y, r, rot):
    if r <= 0.5:
        return
    p = skia.Path()
    for i in range(8):
        a = math.radians(rot + i * 45)
        rr = r if i % 2 == 0 else r * 0.32
        q = (x + math.cos(a) * rr, y + math.sin(a) * rr)
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    fillp = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(YELLOW)))
    c.drawPath(p, fillp)
    edge = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(INK)), Style=skia.Paint.kStroke_Style, StrokeWidth=3,
                      StrokeJoin=skia.Paint.kRound_Join)
    c.drawPath(p, edge)
