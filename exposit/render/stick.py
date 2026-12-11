"""Stick: the studio's own stick-figure presenter, drawn in code (skia vectors), for the "paper-explainer" template.

An original teacher/student character: a stick figure with a round head, oval eyes behind round glasses, short
brows and a small mouth, wearing a mortarboard cap (with a swinging tassel) and a short flat white lab coat (two
pockets, a pen in the breast pocket). Thick round-capped ink strokes on paper.

Rig (y down, angles in degrees, 0 = screen right, 90 = straight down): hip -> torso (lean) -> neck -> head;
shoulder -> elbow -> wrist for each arm ("L" is the arm on the screen-left side); hip -> knee -> foot for each leg.

Poses: idle, point-left, point-right, think, explain, explain-pointer, aha, aha-glasses, shrug, thumbs-up.
point-*, explain and explain-pointer may aim at a target: the arm is solved every frame from where Stick stands,
and the finger / pointer tip is turned onto the line to the target, so Stick points EXACTLY at an anchor.

Motion: every change of pose is tweened. Arms use an overshooting spring that settles; torso and head use an
ease-in-out (arms lead, body follows); a short squash plays on arrival. Idle bob, breathing, blinks and a slow head
tilt run all the time. Secondary motion: the tassel is a damped pendulum and the coat hem a damped spring, both
driven by the head's / hips' real acceleration (hops, walks, turns, pose changes). Moves: hop (anticipation squash,
arc, stretch, landing squash) and walk.

Usage:
    s = Stick(x=540, y=1500, scale=1.3)            # (x, y) = point between the feet
    s.pose(0.0, "point-left", aim=(270, 600))
    s.pose(0.6, "think")
    s.hop(1.2, 1.7, to_x=700)
    anchors = s.draw(canvas, t)                    # {"head", "handL", "handR", "tip", "x"} in screen space
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import skia
from . import assets
from .design import clamp, ease_in_out, spring, lerp

INK = "#1B1A17"
PAPER = "#FBF6EC"
COAT = "#FFFFFF"
YELLOW = "#FFD43B"
PEN = "#2F6FEB"
POINTER = "#B07A3B"
HOODIE = "#8EC5FF"
HOODIE_DARK = "#5F9FE6"
LAPTOP = "#9AA3AE"

# lengths at scale 1
HEAD_R = 50.0
NECK = 16.0
TORSO = 118.0
UPPER = 72.0
FORE = 66.0
THIGH = 76.0
SHIN = 74.0
STROKE = 11.0
SHOULDER_DX = 26.0

ARM_DUR = 0.42      # seconds for an arm to reach a new pose (spring, overshoots then settles)
BODY_DUR = 0.36     # torso / head / legs (ease-in-out)
SQUASH_DUR = 0.28

POSES: dict[str, dict] = {
    "idle":        dict(lu=112, lf=100, ru=68, rf=80, lean=0, tilt=0, brow=0.0, mouth=0.35, lh="rest", rh="rest", look=(0, 0)),
    "point-left":  dict(lu=196, lf=192, ru=74, rf=84, lean=-5, tilt=-6, brow=0.25, mouth=0.45, lh="point", rh="rest", look=(-1, -0.3)),
    "point-right": dict(lu=106, lf=96, ru=-16, rf=-12, lean=5, tilt=6, brow=0.25, mouth=0.45, lh="rest", rh="point", look=(1, -0.3)),
    "think":       dict(lu=104, lf=12, ru=62, rf=-122, lean=-2, tilt=9, brow=-0.5, mouth=-0.05, lh="rest", rh="chin", look=(0.7, -0.8), q=1.0),
    "explain":     dict(lu=110, lf=98, ru=-28, rf=-42, lean=4, tilt=4, brow=0.3, mouth=0.5, lh="rest", rh="palm", look=(1, -0.6)),
    "explain-pointer": dict(lu=110, lf=98, ru=-20, rf=-30, lean=4, tilt=4, brow=0.3, mouth=0.5, lh="rest", rh="pointer", look=(1, -0.6)),
    "aha":         dict(lu=108, lf=96, ru=-62, rf=-88, lean=-1, tilt=-3, brow=0.9, mouth=0.0, lh="rest", rh="finger", look=(0.3, -0.9), spark=1.0, o=1.0),
    "aha-glasses": dict(lu=108, lf=96, ru=0, rf=0, lean=-1, tilt=-4, brow=0.9, mouth=0.6, lh="rest", rh="finger", look=(0, -0.2), spark=1.0, push=1.0),
    "shrug":       dict(lu=128, lf=205, ru=52, rf=-25, lean=0, tilt=8, brow=0.8, mouth=-0.25, lh="palm", rh="palm", look=(0, 0), shoulders=1.0),
    "thumbs-up":   dict(lu=108, lf=96, ru=40, rf=-58, lean=3, tilt=-5, brow=0.35, mouth=0.95, lh="rest", rh="thumb", look=(0.2, 0)),
}
# Byte's poses (the "student" costume). The left arm always holds the laptop, so only the right arm gestures.
POSES.update({
    "raise-hand": dict(lu=112, lf=100, ru=-58, rf=-92, lean=-2, tilt=-4, brow=0.8, mouth=0.55, lh="rest", rh="palm", look=(0.3, -0.5)),
    "scratch":    dict(lu=112, lf=100, ru=-52, rf=-168, lean=-1, tilt=6, brow=-0.6, mouth=-0.2, lh="rest", rh="palm", look=(0.2, -0.3), q=1.0),
    "nod":        dict(lu=112, lf=100, ru=68, rf=80, lean=1, tilt=7, brow=0.35, mouth=0.6, lh="rest", rh="rest", look=(0, 0.5)),
    "typing":     dict(lu=70, lf=60, ru=110, rf=120, lean=3, tilt=0, brow=0.2, mouth=0.1, lh="rest", rh="rest", look=(0, 0.6)),
})
NUM_KEYS = ("lu", "lf", "ru", "rf", "lean", "tilt", "brow", "mouth", "q", "spark", "o", "shoulders", "push")
AIMED = ("point-left", "point-right", "explain", "explain-pointer")


def _angdiff(a: float, b: float) -> float:
    return (b - a + 180.0) % 360.0 - 180.0


def _pt(x, y, ang, length):
    r = math.radians(ang)
    return x + math.cos(r) * length, y + math.sin(r) * length


def _aim_arm(shoulder, target, side: str, bend: float) -> tuple[float, float]:
    """Upper and fore angles so the wrist lies on the line from the shoulder towards the target, with a small elbow
    bend (degrees) that keeps the arm natural."""
    d = math.degrees(math.atan2(target[1] - shoulder[1], target[0] - shoulder[0]))
    up = d + (1 if side == "L" else -1) * bend
    off = UPPER * math.sin(math.radians(up - d))           # perpendicular offset of the elbow from the aim ray
    fore = d + math.degrees(math.asin(clamp(-off / FORE, -1, 1)))
    return up, fore


def _ik(shoulder, target, side: str) -> tuple[float, float]:
    """Two-bone IK: upper/fore angles that put the wrist on `target` (elbow bent outward/down)."""
    dx, dy = target[0] - shoulder[0], target[1] - shoulder[1]
    d = min(math.hypot(dx, dy), UPPER + FORE - 0.5)
    base = math.degrees(math.atan2(dy, dx))
    a = math.degrees(math.acos(clamp((UPPER ** 2 + d ** 2 - FORE ** 2) / (2 * UPPER * d), -1, 1)))
    sgn = -1 if side == "R" else 1
    up = base - sgn * a
    e = _pt(*shoulder, up, UPPER)
    fore = math.degrees(math.atan2(target[1] - e[1], target[0] - e[0]))
    return up, fore


# local (scale-1, feet at 0,0) rest geometry, used by the IK poses
HIP_Y = -(THIGH + SHIN)
TOP_Y = HIP_Y - TORSO
HEAD_Y = TOP_Y - NECK * 0.4 - (HEAD_R + NECK * 0.6)


@dataclass
class Stick:
    x: float = 540.0
    y: float = 1500.0
    scale: float = 1.3
    seed: int = 3
    keys: list = field(default_factory=list)       # (t, pose dict)
    moves: list = field(default_factory=list)      # (t0, t1, x0, x1, kind)
    talk: object = None                            # lipsync.Mouth: lip-flap while narrating (pro upgrade 3)
    costume: str = "teacher"                       # "student" = Byte: hoodie, backpack, laptop, big eyes (no cap, no glasses)

    def __post_init__(self):
        self.keys = [(-10.0, self._resolve("idle", None))]

    # ------------------------------------------------------------------ authoring
    def _resolve(self, name: str, aim, x=None) -> dict:
        p = dict(POSES[name])
        p["name"] = name
        if name == "aha-glasses":                      # finger on the bridge of the glasses
            sh = (SHOULDER_DX, TOP_Y + 14)
            u, f = _ik(sh, (HEAD_R * 0.95, HEAD_Y + 30), "R")
            p.update(ru=u, rf=f)
        if name == "typing":                           # both hands on the keys of the laptop on the table
            for side, kx in (("L", -20.0), ("R", 20.0)):
                u, f = _ik((-SHOULDER_DX if side == "L" else SHOULDER_DX, TOP_Y + 14), (kx, TOP_Y + TORSO * 0.78), side)
                p.update({"lu" if side == "L" else "ru": u, "lf" if side == "L" else "rf": f})
        if aim is not None and name in AIMED:
            x = self.x if x is None else x
            s = self.scale
            local = ((aim[0] - x) / s, (aim[1] - self.y) / s)          # aim in the rig's local space
            side = "L" if name == "point-left" or (name.startswith("explain") and local[0] < 0) else "R"
            sh = ((-SHOULDER_DX if side == "L" else SHOULDER_DX), TOP_Y + 14)
            u, f = _aim_arm(sh, local, side, 26 if name.startswith("explain") else 10)
            hand = {"point-left": "point", "point-right": "point", "explain": "palm", "explain-pointer": "pointer"}[name]
            if side == "L":
                p.update(lu=u, lf=f, lh=hand)
                if name.startswith("explain"):
                    p.update(ru=72, rf=84, rh="rest", look=(-1, -0.6), lean=-4)
            else:
                p.update(ru=u, rf=f, rh=hand)
            p["aim"], p["aim_side"], p["aim_local"] = aim, side, local
        return p

    def pose(self, t: float, name: str, aim=None) -> "Stick":
        self.keys.append((t, self._resolve(name, aim, self._x_at(t))))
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
        """(lift px, squash factor, leg phase or None, phase name) from hops and walks."""
        for t0, t1, x0, x1, kind in self.moves:
            if kind == "hop":
                pre, post = 0.12, SQUASH_DUR
                if t0 - pre <= t < t0:
                    k = (t - (t0 - pre)) / pre
                    return 0.0, -0.10 * math.sin(k * math.pi / 2), None, "pre"
                if t0 <= t < t1:
                    k = (t - t0) / (t1 - t0)
                    return 4 * k * (1 - k) * 150 * self.scale, 0.10 * (1 - abs(2 * k - 1)), None, "air"
                if t1 <= t < t1 + post:
                    k = (t - t1) / post
                    return 0.0, -0.14 * math.exp(-4 * k) * math.cos(k * math.pi * 2.2), None, "land"
            elif kind == "walk" and t0 <= t < t1:
                ph = (t - t0) / 0.32 * math.pi
                return abs(math.sin(ph)) * 8 * self.scale, 0.0, ph, "walk"
        return 0.0, 0.0, None, None

    def _keys_at(self, t: float):
        prev, cur = self.keys[0], self.keys[0]
        for k in self.keys:
            if k[0] <= t:
                prev, cur = cur, k
        return prev, cur

    def _state(self, t: float) -> dict:
        prev, cur = self._keys_at(t)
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
            st[key] = a + _angdiff(a, b) * ka if key in ("lu", "lf", "ru", "rf") else lerp(a, b, kb)
        st["look"] = tuple(lerp(a, b, kb) for a, b in zip(p0["look"], p1["look"]))
        st["hand_mix"] = clamp((t - t0) / 0.24)
        st["lh0"], st["lh1"], st["rh0"], st["rh1"] = p0["lh"], p1["lh"], p0["rh"], p1["rh"]
        st["since"] = t - t0
        st["name"] = p1["name"]
        st["aim_local"] = p1.get("aim_local") if st["hand_mix"] >= 0.5 else p0.get("aim_local")
        st["aim_side"] = p1.get("aim_side") if st["hand_mix"] >= 0.5 else p0.get("aim_side")
        k = (t - t0) / SQUASH_DUR
        st["arrive"] = -0.05 * math.sin(clamp(k) * math.pi) if t0 > -5 and 0 <= k <= 1 else 0.0
        return st

    def _drivers(self, t: float) -> tuple[float, float, float]:
        """Inputs for secondary motion at time t: head x (px), lift (px), arm activity (deg/s)."""
        lift = self._move_state(t)[0]
        st = self._state(t)
        return self._x_at(t), lift, st["ru"] + st["lu"] + st["lean"] * 4

    def _secondary(self, t: float) -> tuple[float, float]:
        """Tassel angle (deg, 0 = hanging) and coat flare (local px), from a damped pendulum and a damped spring
        integrated over the last 1.6 s of the real motion."""
        dt = 1 / 120
        th = om = 0.0           # tassel
        fl = fv = 0.0           # coat flare
        n = 192
        prev = [self._drivers(t - (n + 2) * dt), self._drivers(t - (n + 1) * dt)]
        for i in range(n, -1, -1):
            cur = self._drivers(t - i * dt)
            ax = (cur[0] - 2 * prev[1][0] + prev[0][0]) / dt ** 2     # horizontal acceleration
            ay = -(cur[1] - 2 * prev[1][1] + prev[0][1]) / dt ** 2    # vertical (lift up = negative y)
            vx = (cur[0] - prev[1][0]) / dt
            vy = -(cur[1] - prev[1][1]) / dt
            va = (cur[2] - prev[1][2]) / dt
            g = 980.0
            alpha = -(g + ay) / 38.0 * math.sin(math.radians(th)) * 57.3 - ax / 38.0 * math.cos(math.radians(th)) * 57.3 \
                - 4.5 * om - va * 0.9
            om += alpha * dt
            th += om * dt
            th = clamp(th, -75, 75)
            acc = -260 * fl - 14 * fv + abs(vy) * 0.9 + abs(vx) * 0.25 + abs(va) * 0.02
            fv += acc * dt
            fl += fv * dt
            prev = [prev[1], cur]
        return th, clamp(fl, -6, 26)

    # ------------------------------------------------------------------ drawing
    def draw(self, c: skia.Canvas, t: float) -> dict:
        """Draw Stick at time t; returns anchors (head, hands, tip) in screen space."""
        s = self.scale
        st = self._state(t)
        lift, sq, leg_ph, phase = self._move_state(t)
        tassel, flare = self._secondary(t)
        x = self._x_at(t)
        sq = sq + st["arrive"] if phase is None else sq
        bob = math.sin(t * 2 * math.pi / 1.7 + self.seed) * 3.0
        breathe = 1.0 + 0.012 * math.sin(t * 2 * math.pi / 2.6)
        base_y = self.y - lift
        sxk, syk = s * (1 - sq * 0.6), s * (1 + sq) * breathe

        def scr(p):
            return x + p[0] * sxk, base_y + p[1] * syk

        def loc(p):
            return (p[0] - x) / sxk, (p[1] - base_y) / syk

        c.save()
        c.translate(x, base_y)
        c.scale(sxk, syk)
        ink = _stroke(INK, STROKE)
        fill = skia.Paint(AntiAlias=True, Color=_c(PAPER))
        dot = skia.Paint(AntiAlias=True, Color=_c(INK))

        sh = skia.Paint(AntiAlias=True, Color=_c(INK, int(40 * (1 - min(1, lift / (160 * s))) + 10)))
        c.drawOval(skia.Rect.MakeXYWH(-62, -8 + lift / s, 124, 16), sh)

        # legs
        hip = (0.0, HIP_Y + bob * 0.3)
        if phase == "air":
            legs = [(112, 60), (68, 120)]
        elif leg_ph is not None:
            sw = math.sin(leg_ph) * 22
            legs = [(98 + sw, 98 + sw * 1.3), (82 - sw, 82 - sw * 1.3)]
        else:
            legs = [(104, 96), (76, 84)]
        for ua, la in legs:
            k = _pt(*hip, ua, THIGH)
            f = _pt(*k, la, SHIN)
            c.drawPath(_poly([hip, k, f]), ink)
            c.drawLine(f[0], f[1], f[0] + (-14 if ua > 90 else 14), f[1], ink)

        # torso + coat (Byte: backpack behind, hoodie)
        lean = st["lean"] + bob * 0.15
        top = _pt(*hip, -90 + lean, TORSO)
        neck = _pt(*top, -90 + lean, NECK * 0.4)
        shrug = st["shoulders"] * 10
        student = self.costume == "student"
        if student:
            _backpack(c, hip, top, lean)
            _hoodie(c, hip, top, lean, flare, shrug)
        else:
            _coat(c, hip, top, lean, flare, shrug)
        sleeve_col = HOODIE if student else COAT

        # arms (with short coat sleeves); a hand at the face is drawn after the head
        anchors = {}
        front = {"R"} if st["name"] == "aha-glasses" and st["hand_mix"] > 0.3 else set()

        def arm(side):
                sx = top[0] + (-SHOULDER_DX if side == "L" else SHOULDER_DX)
                sy = top[1] + 14 - shrug
                u = st["lu" if side == "L" else "ru"]
                f_ = st["lf" if side == "L" else "rf"]
                e = _pt(sx, sy, u, UPPER)
                w = _pt(*e, f_, FORE)
                c.drawPath(_poly([(sx, sy), e, w]), ink)
                cuff = _pt(sx, sy, u, UPPER * 0.62)
                sleeve = _stroke(INK, 30)
                c.drawLine(sx, sy, *cuff, sleeve)
                c.drawLine(sx, sy, *cuff, _stroke(sleeve_col, 30 - 2 * 4.5))
                if student and side == "L":                         # the laptop he carries, held along the forearm
                    _laptop_carried(c, e, w)
                # the hand points at the aim when this side is aiming
                hand_dir = f_
                reach = None
                if st["aim_local"] is not None and st["aim_side"] == side:
                    al = st["aim_local"]
                    reach = math.hypot(al[0] - w[0], al[1] - w[1]) - 18.0
                    hand_dir = math.degrees(math.atan2(al[1] - w[1], al[0] - w[0]))
                    hand_dir = f_ + _angdiff(f_, hand_dir) * clamp(st["hand_mix"] * 2 - 1)
                mix = st["hand_mix"]
                h0, h1 = st[f"{side.lower()}h0"], st[f"{side.lower()}h1"]
                if side in front:                                   # finger to the bridge of the glasses
                    bx, by = hc[0], hc[1] + gy - 4
                    ang = math.degrees(math.atan2(by - w[1], bx - w[0]))
                    ln = math.hypot(bx - w[0], by - w[1])
                    k = clamp(mix * 2 - 1) if h0 != h1 else 1.0
                    tip = _pt(*w, ang, ln * k)
                    c.drawCircle(w[0], w[1], 11, dot)
                    c.drawLine(*w, *tip, _stroke(INK, 8))
                elif h0 == h1:
                    tip = _hand(c, h1, w, hand_dir, side, 1.0, ink, dot, reach)
                elif mix < 0.5:
                    tip = _hand(c, h0, w, f_, side, 1 - mix * 2, ink, dot)
                else:
                    tip = _hand(c, h1, w, hand_dir, side, (mix - 0.5) * 2, ink, dot, reach)
                anchors[f"hand{side}"] = scr(tip)
                if st["aim_side"] == side:
                    anchors["tip"] = scr(tip)

        for side in ("L", "R"):
            if side not in front:
                arm(side)

        # head, glasses, cap
        tilt = st["tilt"] + math.sin(t * 2 * math.pi / 3.1 + self.seed) * 2.0
        hc = _pt(*neck, -90 + lean, HEAD_R + NECK * 0.6)
        c.save()
        c.rotate(tilt, hc[0], hc[1])
        c.drawCircle(hc[0], hc[1], HEAD_R, fill)
        c.drawCircle(hc[0], hc[1], HEAD_R, ink)
        lx, ly = st["look"]
        blink = _blink(t, self.seed)
        o = st["o"]
        push = st["push"] * max(0.0, math.sin(clamp((st["since"] - 0.18) / 0.45) * math.pi)) if st["name"] == "aha-glasses" else 0.0
        gy = -6 - push * 7                                       # glasses ride up as they are pushed
        thin = _stroke(INK, 6)
        ew = 8.5 if student else 6.0                              # Byte: big curious eyes
        for ex in (-19, 19):
            cx, cy = hc[0] + ex + lx * 4, hc[1] - 6 + ly * 3
            eh = ((19 if student else 12) + o * 4) * (1 - blink * 0.88)
            c.drawOval(skia.Rect.MakeXYWH(cx - ew, cy - eh / 2, 2 * ew, eh), dot)
            if blink < 0.5:
                c.drawCircle(cx + ew * 0.35, cy - eh * 0.24, 3.6 if student else 2.3, fill)
                if student:
                    c.drawCircle(cx - ew * 0.3, cy + eh * 0.2, 1.8, fill)
            by = hc[1] - 31 - st["brow"] * 5 - push * 3
            inner = -st["brow"] * 4 if st["brow"] < 0 else st["brow"] * 1.5
            c.drawLine(cx - 9, by + (inner if ex > 0 else 0), cx + 9, by + (inner if ex < 0 else 0), thin)
            if not student:                                       # round glasses
                c.drawCircle(hc[0] + ex, hc[1] + gy, 15, _stroke(INK, 4.5))
        if not student:
            bridge = skia.Path()
            bridge.moveTo(hc[0] - 5, hc[1] + gy - 2)
            bridge.quadTo(hc[0], hc[1] + gy - 7, hc[0] + 5, hc[1] + gy - 2)
            c.drawPath(bridge, _stroke(INK, 4.5))
            for ex in (-1, 1):                                    # temples to the edge of the head
                c.drawLine(hc[0] + ex * 34, hc[1] + gy - 2, hc[0] + ex * 47, hc[1] + gy - 6, _stroke(INK, 4.5))
        my = hc[1] + 24
        mo = self.talk.open(t) if self.talk is not None else 0.0
        if o > 0.5:
            c.drawOval(skia.Rect.MakeXYWH(hc[0] - 6 + lx * 3, my - 7, 12, 14 * o), thin)
        elif mo > 0:                                              # lip-flap: an open mouth, wider as it opens
            mw, mh = 10 + 6 * mo, 3 + 15 * mo
            r = skia.Rect.MakeXYWH(hc[0] - mw + lx * 3, my - 4, 2 * mw, mh)
            c.drawOval(r, skia.Paint(AntiAlias=True, Color=_c(INK)))
            c.drawOval(r, thin)
        else:
            m = st["mouth"]
            path = skia.Path()
            path.moveTo(hc[0] - 14 + lx * 3, my)
            path.quadTo(hc[0] + lx * 3, my + m * 16, hc[0] + 14 + lx * 3, my - (0.3 if m < 0 else 0))
            c.drawPath(path, thin)
        if student:
            _hair(c, hc, t)
        else:
            _cap(c, hc, tassel - tilt, flare)
        c.restore()
        if student and st["name"] == "typing":                    # the laptop on the table, drawn over the wrists
            _laptop_open(c, hip, top)
        for side in front:
            arm(side)
        anchors["head"] = scr(hc)
        anchors["glasses"] = scr((hc[0], hc[1] + gy))

        # "?" pop for think, sparkle for aha
        if st["q"] > 0.01:
            k = spring(clamp((st["since"] - 0.15) / 0.35), 2.4) * st["q"] if st["name"] == "think" else st["q"]
            if k > 0.01:
                f = skia.Font(assets.typeface("Rounded"), 84 * k)
                qx, qy = hc[0] + 70, hc[1] - 80 + math.sin(t * 5) * 3
                c.save()
                c.rotate(12 + math.sin(t * 3) * 4, qx, qy)
                c.drawString("?", qx - 18 * k, qy + 28 * k, f, dot)
                c.restore()
        if student and st["name"] == "aha":                       # the "ohh!" lightbulb above Byte's head
            _bulb(c, hc[0] + 6, hc[1] - HEAD_R - 58, spring(clamp((st["since"] - 0.05) / 0.4), 2.2), t)
        if st["spark"] > 0.01 and st["name"] in ("aha", "aha-glasses") and not student:
            tip = loc(anchors["handR"]) if st["name"] == "aha" else (hc[0] + 44, hc[1] - 40)
            k = clamp((st["since"] - 0.12) / 0.5)
            for i, (dx, dy, r) in enumerate(((0, -40, 28), (30, -22, 16), (-28, -24, 13))):
                kk = clamp(k * 1.6 - i * 0.25)
                sc = math.sin(kk * math.pi) * (1.0 if kk < 1 else 0) + (0.55 if kk >= 1 else 0)
                _sparkle(c, tip[0] + dx, tip[1] + dy, r * sc, t * 90 + i * 30)
        c.restore()
        anchors["x"] = x
        return anchors


# ------------------------------------------------------------------ helpers
def _c(h: str, a: int = 255) -> int:
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _stroke(h: str, w: float) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Color=_c(h), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)


def _poly(pts) -> skia.Path:
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    return p


def _blink(t: float, seed: int) -> float:
    period = 2.7
    n = math.floor(t / period)
    off = (math.sin(n * 12.9898 + seed) * 43758.5453) % 1.0 * 0.6
    k = (t - n * period - off) / 0.14
    if 0 <= k <= 1:
        return math.sin(k * math.pi)
    if n % 3 == 1 and 0 <= k - 1.6 <= 1:
        return math.sin((k - 1.6) * math.pi)
    return 0.0


def _coat(c, hip, top, lean, flare, shrug):
    """A short flat lab coat from the shoulders to mid-thigh: ink outline, lapels, two hip pockets, a breast pocket
    with a pen. The hem flares with `flare` (secondary motion)."""
    c.save()
    c.rotate(lean, hip[0], hip[1])
    tx, ty = hip[0], top[1] + 6 - shrug * 0.5
    hem = hip[1] + 46
    hw = 46 + flare
    p = skia.Path()
    p.moveTo(tx - 28, ty)
    p.lineTo(tx + 28, ty)
    p.quadTo(tx + 38, (ty + hem) / 2, tx + hw, hem + flare * 0.15)
    p.quadTo(tx, hem + 6 - flare * 0.2, tx - hw, hem + flare * 0.15)
    p.quadTo(tx - 38, (ty + hem) / 2, tx - 28, ty)
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=_c(COAT)))
    c.drawPath(p, _stroke(INK, 6))
    thin = _stroke(INK, 4.5)
    # lapels (a V) and the front opening
    c.drawLine(tx - 16, ty, tx, ty + 46, thin)
    c.drawLine(tx + 16, ty, tx, ty + 46, thin)
    c.drawLine(tx, ty + 46, tx + flare * 0.1, hem + 2, thin)
    # hip pockets
    for sx in (-1, 1):
        r = skia.Rect.MakeXYWH(tx + sx * 26 - 12, hip[1] + 4, 24, 20)
        c.drawRect(r, thin)
    # breast pocket (screen-left) with a pen
    bp = skia.Rect.MakeXYWH(tx - 30, ty + 40, 20, 16)
    c.drawLine(tx - 22, ty + 26, tx - 22, ty + 46, _stroke(PEN, 6))
    c.drawCircle(tx - 22, ty + 26, 3.2, skia.Paint(AntiAlias=True, Color=_c(INK)))
    c.drawRect(bp, skia.Paint(AntiAlias=True, Color=_c(COAT)))
    c.drawRect(bp, thin)
    c.restore()


def _cap(c, hc, tassel_deg, flare):
    """Mortarboard: a skullcap band, a flat board seen slightly from the front, a button, and a tassel hanging from
    the board's right corner at `tassel_deg` (0 = straight down, in screen space)."""
    cx, cy = hc[0], hc[1] - HEAD_R + 6
    band = skia.Path()
    band.moveTo(cx - 36, cy + 4)
    band.lineTo(cx + 36, cy + 4)
    band.lineTo(cx + 33, cy - 14)
    band.lineTo(cx - 33, cy - 14)
    band.close()
    dark = skia.Paint(AntiAlias=True, Color=_c(INK))
    c.drawPath(band, dark)
    board = skia.Path()
    by = cy - 16
    board.moveTo(cx - 72, by)
    board.lineTo(cx, by - 16)
    board.lineTo(cx + 72, by)
    board.lineTo(cx, by + 14)
    board.close()
    c.drawPath(board, dark)
    c.drawPath(board, _stroke(INK, 4))
    hl = skia.Path()                                          # a thin highlight edge so the board reads as a plane
    hl.moveTo(cx - 60, by - 1)
    hl.lineTo(cx, by - 13)
    c.drawPath(hl, _stroke("#4A4740", 3))
    c.drawCircle(cx, by - 1, 4.5, skia.Paint(AntiAlias=True, Color=_c(YELLOW)))
    # cord from the button to the right corner, then the hanging tassel
    corner = (cx + 66, by + 1)
    c.drawLine(cx, by - 1, *corner, _stroke(YELLOW, 3.5))
    end = _pt(*corner, 90 + tassel_deg, 34)
    c.drawLine(*corner, *end, _stroke(YELLOW, 4))
    tuft = skia.Path()
    a = math.radians(90 + tassel_deg)
    n_ = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
    d_ = (math.cos(a), math.sin(a))
    tuft.moveTo(end[0] - n_[0] * 3, end[1] - n_[1] * 3)
    tuft.lineTo(end[0] + n_[0] * 3, end[1] + n_[1] * 3)
    tuft.lineTo(end[0] + d_[0] * 18 + n_[0] * 7, end[1] + d_[1] * 18 + n_[1] * 7)
    tuft.lineTo(end[0] + d_[0] * 18 - n_[0] * 7, end[1] + d_[1] * 18 - n_[1] * 7)
    tuft.close()
    c.drawPath(tuft, skia.Paint(AntiAlias=True, Color=_c(YELLOW)))
    c.drawPath(tuft, _stroke(INK, 2.5))


def _hand(c, kind, w, ang, side, k, ink, dot, reach=None):
    """Draw a hand shape at the wrist w, pointing along `ang`, scaled by k (0..1) for the swap between shapes.
    Returns its tip (finger, pointer end, or the wrist)."""
    if k <= 0.01:
        return w
    p = skia.Paint(ink)
    if kind == "rest":
        c.drawCircle(w[0], w[1], 5.5 * k, dot)
        return w
    if kind == "point":
        tip = _pt(*w, ang, 34 * k)
        c.drawLine(*w, *tip, p)
        c.drawCircle(*_pt(*w, ang, 4), 10 * k, dot)
        return tip
    if kind == "pointer":
        c.drawCircle(w[0], w[1], 11 * k, dot)
        ln = 120.0 if reach is None else clamp(reach, 120.0, 560.0)   # telescopic: extends to just short of the target
        tip = _pt(*w, ang, ln * k)
        c.drawLine(*_pt(*w, ang, -10 * k), *tip, _stroke(INK, 9))
        c.drawLine(*_pt(*w, ang, -10 * k), *tip, _stroke(POINTER, 4.5))
        for j in range(1, int(ln * k // 110) + 1):                     # the telescope's joints
            c.drawCircle(*_pt(*w, ang, 110 * j), 4.2, skia.Paint(AntiAlias=True, Color=_c(INK)))
        c.drawCircle(*tip, 6.5 * k, skia.Paint(AntiAlias=True, Color=_c(INK)))
        return tip
    if kind == "palm":
        p.setStrokeWidth(6)
        for da in (-34, -12, 10, 32):
            c.drawLine(*w, *_pt(*w, ang + da, 26 * k), p)
        c.drawLine(*w, *_pt(*w, ang + (-70 if side == "R" else 70), 18 * k), p)
        return _pt(*w, ang, 24 * k)
    if kind == "chin":
        c.drawCircle(w[0], w[1], 12 * k, dot)
        return w
    if kind == "finger":
        c.drawCircle(w[0], w[1], 11 * k, dot)
        tip = (w[0], w[1] - 36 * k)
        c.drawLine(*w, *tip, p)
        return tip
    if kind == "thumb":
        # a clear fist (white, ink outline, knuckle lines) with a fat thumb straight up
        fw, fh = 34 * k, 30 * k
        fx, fy = w[0] - fw * 0.35, w[1] - fh * 0.5
        r = skia.Rect.MakeXYWH(fx, fy, fw, fh)
        c.drawRoundRect(r, 10 * k, 10 * k, skia.Paint(AntiAlias=True, Color=_c(COAT)))
        c.drawRoundRect(r, 10 * k, 10 * k, _stroke(INK, 5))
        for i in (1, 2):
            yy = fy + fh * i / 3
            c.drawLine(fx + fw * 0.45, yy, fx + fw - 2, yy, _stroke(INK, 3.5))
        th = skia.Rect.MakeXYWH(fx + 2, fy - 30 * k, 15 * k, 36 * k)
        c.drawRoundRect(th, 7.5 * k, 7.5 * k, skia.Paint(AntiAlias=True, Color=_c(COAT)))
        c.drawRoundRect(th, 7.5 * k, 7.5 * k, _stroke(INK, 5))
        return (fx + 9.5, fy - 30 * k)
    return w


def _sparkle(c, x, y, r, rot):
    if r <= 0.5:
        return
    p = skia.Path()
    for i in range(8):
        a = math.radians(rot + i * 45)
        rr = r if i % 2 == 0 else r * 0.32
        (p.moveTo if i == 0 else p.lineTo)(x + math.cos(a) * rr, y + math.sin(a) * rr)
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=_c(YELLOW)))
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=_c(INK), Style=skia.Paint.kStroke_Style, StrokeWidth=3,
                             StrokeJoin=skia.Paint.kRound_Join))


# ------------------------------------------------------------------ Byte's costume
def _fillstroke(c, path, col, w=6):
    c.drawPath(path, skia.Paint(AntiAlias=True, Color=_c(col)))
    c.drawPath(path, _stroke(INK, w))


def _hoodie(c, hip, top, lean, flare, shrug):
    """A short hoodie: the hood bunched round the neck, a kangaroo pocket, two drawstrings."""
    c.save()
    c.rotate(lean, hip[0], hip[1])
    tx, ty = hip[0], top[1] + 4 - shrug * 0.5
    hem = hip[1] + 34
    hw = 44 + flare * 0.6
    hood = skia.Path()
    hood.addOval(skia.Rect.MakeXYWH(tx - 40, ty - 16, 80, 36))
    _fillstroke(c, hood, HOODIE_DARK, 5)
    p = skia.Path()
    p.moveTo(tx - 30, ty + 4)
    p.lineTo(tx + 30, ty + 4)
    p.quadTo(tx + 38, (ty + hem) / 2, tx + hw, hem + flare * 0.1)
    p.quadTo(tx, hem + 8, tx - hw, hem + flare * 0.1)
    p.quadTo(tx - 38, (ty + hem) / 2, tx - 30, ty + 4)
    p.close()
    _fillstroke(c, p, HOODIE, 6)
    thin = _stroke(INK, 4.5)
    c.drawLine(tx - 9, ty + 6, tx - 11, ty + 40, thin)             # drawstrings
    c.drawLine(tx + 9, ty + 6, tx + 11, ty + 40, thin)
    c.drawCircle(tx - 11, ty + 42, 3, skia.Paint(AntiAlias=True, Color=_c(INK)))
    c.drawCircle(tx + 11, ty + 42, 3, skia.Paint(AntiAlias=True, Color=_c(INK)))
    pocket = skia.Path()                                           # kangaroo pocket
    pocket.moveTo(tx - 30, ty + 62)
    pocket.lineTo(tx + 30, ty + 62)
    pocket.lineTo(tx + 38, hem - 4)
    pocket.lineTo(tx - 38, hem - 4)
    pocket.close()
    c.drawPath(pocket, thin)
    c.restore()


def _backpack(c, hip, top, lean):
    """The backpack behind Byte: it peeks out on the screen-right side, with a strap over the shoulder."""
    c.save()
    c.rotate(lean, hip[0], hip[1])
    tx, ty = hip[0], top[1]
    bag = skia.Path()
    bag.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx + 6, ty + 4, 58, 84), 16, 16))
    _fillstroke(c, bag, "#FFB03B", 6)
    flap = skia.Path()
    flap.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx + 14, ty + 12, 42, 28), 10, 10))
    c.drawPath(flap, _stroke(INK, 4.5))
    c.drawLine(tx + 35, ty + 40, tx + 35, ty + 48, _stroke(INK, 4.5))
    c.restore()


def _laptop_carried(c, e, w):
    """A closed laptop held along the forearm (elbow e -> wrist w): a thin grey slab with a plain round sticker."""
    ang = math.degrees(math.atan2(w[1] - e[1], w[0] - e[0]))
    mid = ((e[0] + w[0]) / 2, (e[1] + w[1]) / 2)
    c.save()
    c.translate(*mid)
    c.rotate(ang)
    slab = skia.Path()
    slab.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-34, -16, 88, 12), 4, 4))
    _fillstroke(c, slab, LAPTOP, 5)
    c.drawCircle(10, -10, 3.2, skia.Paint(AntiAlias=True, Color=_c(YELLOW)))
    c.restore()


def _laptop_open(c, hip, top):
    """The open laptop on a small table in front of Byte, seen from behind the lid: lid, base, a plain sticker."""
    cx, ky = hip[0], top[1] + TORSO * 0.80
    lid = skia.Path()
    lid.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 52, ky - 70, 104, 66), 6, 6))
    _fillstroke(c, lid, LAPTOP, 5)
    c.drawCircle(cx, ky - 38, 8, skia.Paint(AntiAlias=True, Color=_c(YELLOW)))
    c.drawCircle(cx, ky - 38, 8, _stroke(INK, 3))
    base = skia.Path()
    base.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 62, ky - 4, 124, 12), 4, 4))
    _fillstroke(c, base, "#C4CBD3", 5)


def _hair(c, hc, t):
    """A small tuft with a cowlick, so Byte reads as the younger one."""
    cx, cy = hc[0], hc[1] - HEAD_R
    sway = math.sin(t * 2.2) * 1.5
    for dx, h, lean in ((-12, 16, -5), (0, 24, 2), (13, 17, 9)):
        pth = skia.Path()
        pth.moveTo(cx + dx, cy + 3)
        pth.quadTo(cx + dx + lean * 0.5 + sway, cy - h * 0.5, cx + dx + lean + sway, cy - h)
        c.drawPath(pth, _stroke(INK, 7))


def _bulb(c, x, y, k, t):
    """The "ohh!" lightbulb: pops in with a spring, glows, short rays."""
    if k <= 0.01:
        return
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    glow = skia.Paint(AntiAlias=True, Color=_c(YELLOW, 70))
    c.drawCircle(0, 0, 44 + math.sin(t * 8) * 2, glow)
    b = skia.Path()
    b.addCircle(0, -4, 26)
    _fillstroke(c, b, YELLOW, 5)
    c.drawRect(skia.Rect.MakeXYWH(-11, 20, 22, 14), skia.Paint(AntiAlias=True, Color=_c(LAPTOP)))
    c.drawRect(skia.Rect.MakeXYWH(-11, 20, 22, 14), _stroke(INK, 4))
    fil = skia.Path()
    fil.moveTo(-8, 16); fil.lineTo(-4, 4); fil.lineTo(4, 10); fil.lineTo(8, -2)
    c.drawPath(fil, _stroke(INK, 3))
    for a_ in range(-60, 61, 30):
        r = math.radians(a_ - 90)
        c.drawLine(math.cos(r) * 38, -4 + math.sin(r) * 38, math.cos(r) * 52, -4 + math.sin(r) * 52, _stroke(INK, 4))
    c.restore()
