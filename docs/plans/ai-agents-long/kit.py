"""Drawing kit for the AI-agents video (G3). Composes the studio's primitives; adds no engine:
  design (template premium-technical: fonts, background, card), motion2 (Camera, draw_on, write_on, morph, indicate,
  circumscribe, flash, lagged), codeblock (Code, draw, typing_done), assets.draw_icon (lucide icons).
Cue(...) is the land-time sync rule: an action LANDS (is half visible) 25 ms before its spoken word starts
(rule window: -0.10 .. +0.05 s); every cue is logged for the sync table (sync_check.py)."""
from __future__ import annotations
import math
import skia
from exposit.render import design, assets, motion2 as M

TPL = design.template("premium-technical")
design.set_active(TPL)
W, H = 1920, 1080

# layer colours (one per layer, the same on the diagram, the code highlights and the cards)
LAYER = {"core": "#EDEDF2", "knowledge": "#52A7F5", "tools": "#3DCB8C", "security": "#F0575C", "infra": "#A3A3B2",
         "obs": "#7C6CF6", "warn": "#F2B34A"}
BG = "#0B0B0F"
PANEL = "#171720"
LINE = "#34343F"
TEXT = "#EDEDF2"
TEXT2 = "#A3A3B2"


def rgb(hexs, a=1.0):
    h = hexs.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(max(0.0, min(1.0, a)) * 255))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def mix(a, b, k):
    return a + (b - a) * k


def paint(color=None, a=1.0, stroke=0.0, cap=None, dash=None, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=rgb(color, a) if isinstance(color, str) else (color or 0xFFFFFFFF))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(cap or skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


import functools


@functools.lru_cache(maxsize=512)
def font(size, weight="SemiBold", mono=False):
    return design.make_font(round(size * 2) / 2, weight, mono)


def text(c, s, x, y, size, color=TEXT, weight="SemiBold", align="left", a=1.0, mono=False):
    f = font(size, weight, mono)
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    c.drawString(s, x, y, f, paint(color, a))
    return w


def fit_text(c, s, cx, cy, maxw, size, color=TEXT, weight="SemiBold", a=1.0, smallest=30):
    sz = design.fit_size(s, maxw, size, smallest, weight)
    f = font(sz, weight)
    c.drawString(s, cx - f.measureText(s) / 2, cy + sz * 0.34, f, paint(color, a))


def wrap(s, size, maxw, weight="SemiBold"):
    f = font(size, weight)
    out, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if f.measureText(t) <= maxw or not cur:
            cur = t
        else:
            out.append(cur); cur = w
    return out + ([cur] if cur else [])


NOW = 0.0                       # the frame time, set by Preview.draw: icons and idle effects are pure functions of it
NO_AMBIENT = False              # stillness.py: draw without drift, to measure only the content's own motion


def icon(c, name, cx, cy, size, color, a=1.0, stroke=2.4):
    """Lucide icon. Two are alive: the gear (settings) turns, the network icon (the model's 'brain') pulses with a ring."""
    if name == "settings" and a > 0.02:
        c.save(); c.translate(cx, cy); c.rotate((NOW * 50.0) % 360.0)
        assets.draw_icon(c, name, 0, 0, size, color, a, stroke)
        c.restore()
        return
    if name == "network" and a > 0.02:
        ph = (NOW * 0.9 + cx * 0.001) % 1.0
        c.drawCircle(cx, cy, size * (0.52 + 0.30 * ph), paint(color, 0.35 * a * (1 - ph), stroke=2.5))
        k = 1.0 + 0.09 * math.sin(NOW * 5.6)
        c.save(); c.translate(cx, cy); c.scale(k, k)
        assets.draw_icon(c, name, 0, 0, size, color, a, stroke)
        c.restore()
        return
    assets.draw_icon(c, name, cx, cy, size, color, a, stroke)


def rrect(c, x, y, w, h, r, fill=None, line=None, a=1.0, lw=2.5, glow=0.0, glow_color=None):
    rect = skia.Rect.MakeXYWH(x, y, w, h)
    if glow > 0:
        c.drawRoundRect(rect, r, r, paint(glow_color or line or "#FFFFFF", 0.55 * glow * a, blur=18))
    if fill:
        c.drawRoundRect(rect, r, r, paint(fill, a))
    if line:
        c.drawRoundRect(rect, r, r, paint(line, a, stroke=lw))


# ------------------------------------------------------------------ easing and cues
def e_out(t): return 1 - (1 - clamp(t)) ** 3
def e_back(t): return design.spring(clamp(t), 1.3)
def e_io(t): return design.ease_in_out(clamp(t))
def e_lin(t): return clamp(t)


CUES: list[dict] = []          # the sync table; filled while the scene is built
CUE_OBJS: list = []
DISABLED: set = set()          # calibrate.py forces a cue's progress to 0 to find the pixels it is responsible for
import json as _json
from pathlib import Path as _Path
_ADJ_FILE = _Path(__file__).parent / "calibration.json"
ADJ: dict = _json.loads(_ADJ_FILE.read_text()) if _ADJ_FILE.exists() else {}   # per-cue start shifts, measured from pixels            # the cue objects (sync_check re-measures each one from its own curve)


class Cue:
    """An action tied to a spoken word. p(t) runs 0..1 over `dur`; it is HALF done (landed) at word start - 0.025 + off.
    `kind`: "word" (sync-checked) or "struct" (fixed time; exempt, with the reason)."""
    TARGET = -0.025

    def __init__(self, name, tl, line, word, occ=1, dur=0.4, fn=e_out, off=0.0, note=""):
        s, e = tl.word(line, word, occ)
        self.name, self.dur, self.fn, self.word_t, self.line, self.word = name, dur, fn, s, line, word
        half = self._half(fn)
        CUE_OBJS.append(self)
        self.land = s + self.TARGET + off
        self.t0 = self.land - half * dur + ADJ.get(name, 0.0)
        CUES.append(dict(name=name, line=line, word=word, occ=occ, word_t=round(s, 3), land=self.land_actual(), exempt="",
                         note=note))

    @staticmethod
    def _half(fn):
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if fn(mid) < 0.5:
                lo = mid
            else:
                hi = mid
        return hi

    def land_actual(self):
        return round(self.t0 + self._half(self.fn) * self.dur, 3)

    def p(self, t):
        return self.fn((t - self.t0) / self.dur) if (t >= self.t0 and self not in DISABLED) else 0.0

    def on(self, t):
        return t >= self.t0 and self not in DISABLED

    def raw(self, t):
        """Linear progress 0..1 of the cue (for effects that have their own shape: pulses, shakes, humps)."""
        return clamp((t - self.t0) / self.dur) if (t >= self.t0 and self not in DISABLED) else 0.0

    @property
    def t1(self):
        return self.t0 + self.dur


class Fixed:
    """A fixed-time structure cue (transition, card hold, music). Exempt from the word rule; the reason is logged."""

    def __init__(self, name, t0, dur=0.4, fn=e_out, why="scene structure"):
        self.name, self.t0, self.dur, self.fn = name, t0, dur, fn
        CUES.append(dict(name=name, line="", word="", occ=0, word_t=None, land=round(t0 + 0.5 * dur, 3), exempt=why, note=""))

    def p(self, t):
        return self.fn((t - self.t0) / self.dur) if t >= self.t0 else 0.0

    def on(self, t):
        return t >= self.t0

    @property
    def t1(self):
        return self.t0 + self.dur


def span(a, b, t):
    """1 between cue a's start and cue b's start (b may be None), with its in-ease and the out-ease of b."""
    return a.p(t) * (1 - (b.p(t) if b is not None else 0.0))


# ------------------------------------------------------------------ shared pieces
def bg(c, t=0.0):
    design.background(c, TPL, W, H)


def noise(n):
    """Deterministic 0..1 noise from an integer (frame index): never a shared RNG, so every render half agrees."""
    return (math.sin(n * 12.9898 + 78.233) * 43758.5453) % 1.0


def hump(k):
    """0 -> 1 -> 0 over k in 0..1, eased both ways (a push-in that comes back)."""
    k = clamp(k)
    return e_io(k * 2) if k < 0.5 else 1 - e_io((k - 0.5) * 2)


def pulses(k, n=2):
    """n soft pulses over k in 0..1, fading out: for a box that 'breathes' when it is mentioned."""
    k = clamp(k)
    return (0.5 - 0.5 * math.cos(2 * math.pi * n * k)) * (1 - 0.5 * k) if 0 < k < 1 else 0.0


def shake(t, t_hit, amp=18.0, decay=7.0, freq=55.0, dur=0.7):
    """Screen shake after an impact at t_hit: (dx, dy, rot_deg), a damped oscillation (pure function of t)."""
    dt = t - t_hit
    if dt <= 0 or dt > dur:
        return 0.0, 0.0, 0.0
    e = math.exp(-decay * dt)
    return amp * e * math.sin(freq * dt), amp * 0.7 * e * math.cos(freq * 0.83 * dt + 1.0), 0.45 * (amp / 18.0) * e * math.sin(freq * 0.7 * dt)


STAMP_HIT = 0.55                 # share of the stamp's cue at which it hits the screen


def stamp(c, label, cx, cy, k, color, size=96, angle=-6):
    """A rubber stamp slam: starts big and rotated, drops fast onto the screen (hit at STAMP_HIT), bounces once, ink ring."""
    if k <= 0:
        return
    s_in = clamp(k / STAMP_HIT)
    sc = 1 + 1.9 * (1 - e_out(s_in)) ** 1.5
    if k > STAMP_HIT:
        sc -= 0.05 * math.sin(math.pi * clamp((k - STAMP_HIT) / 0.3))
    f = font(size, "Bold")
    w = f.measureText(label)
    c.save()
    c.translate(cx, cy); c.rotate(angle + 5.0 * (1 - e_out(s_in))); c.scale(sc, sc)
    a = clamp(k * 6)
    r = skia.Rect.MakeXYWH(-w / 2 - 36, -size * 0.78, w + 72, size * 1.4)
    c.drawRoundRect(r, 14, 14, paint(BG, 0.85 * a))
    c.drawRoundRect(r, 14, 14, paint(color, 0.16 * a))
    c.drawRoundRect(r, 14, 14, paint(color, a, stroke=9))
    c.drawString(label, -w / 2, size * 0.3, f, paint(color, a))
    c.restore()
    if k > STAMP_HIT:                                    # the ink ring that leaves the stamp on impact
        q = clamp((k - STAMP_HIT) / 0.45)
        c.save(); c.translate(cx, cy); c.rotate(angle)
        pad = 36 + 120 * e_out(q)
        c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 - pad, -size * 0.78 - pad * 0.6, w + 2 * pad, size * 1.4 + pad * 1.2), 30, 30,
                        paint(color, 0.5 * (1 - q), stroke=5))
        c.restore()


def sheen(c, x, y, w, h, r, t, period=3.4, phase=0.0, a=0.10):
    """An idle highlight band that crosses a card now and then (keeps long holds alive). Pure function of t."""
    ph = ((t + phase) % period) / period
    if ph > 0.45:
        return
    k = ph / 0.45
    c.save()
    pth = skia.Path(); pth.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    c.clipPath(pth, True)
    bx = x - 0.3 * w + k * 1.6 * w
    band = skia.Path(); band.moveTo(bx, y + h); band.lineTo(bx + 0.12 * w, y + h); band.lineTo(bx + 0.12 * w + 0.25 * h, y); band.lineTo(bx + 0.25 * h, y); band.close()
    c.drawPath(band, paint("#FFFFFF", a * math.sin(math.pi * k)))
    c.restore()


FULL = skia.Rect.MakeLTRB(-120, -120, W + 120, H + 120)      # scrims reach past the frame: the overlay layer drifts


def card(c, x, y, w, h, a=1.0, line=LINE, fill=PANEL, r=22, lw=2.5, glow=0.0, glow_color=None, idle=True):
    rrect(c, x, y, w, h, r, fill, line, a, lw, glow, glow_color)
    if idle and a > 0.3 and w > 300:
        # the sheen is local to the card's own space; callers that scale/translate the canvas get it moved with them
        sheen(c, x, y, w, h, r, NOW, 3.4 + (w % 7) * 0.1, (x * 0.37 + y * 0.11) % 3.0, 0.07 * a)
