"""Paper-explainer scenes (dev_scene kinds pe_intro, pe_explain, pe_close) for the "What's the difference?" series,
and the skia overlay drawn over its Blender hero shots (params "paper": {...}).

Layout (1080x1920): a progress HUD of six chips (y 236-292); two side-by-side paper panels with a bold label each (red
#E5484D left, blue #2F6FEB right) and an animated diagram (y 320-860); big kinetic text synced to the voice, at most
four words, the key word on a yellow #FFD43B marker (y ~930); Stick, the presenter, at the bottom (feet on y 1500).
Labels >= 30 px; key text between x 60 and 1020 and y 236-1500 (clear of both platforms' UI).

Every pair follows the same beat: label slam left -> label slam right -> Stick "think" -> a whoosh push-in into the
explanation (scene cut) -> the "aha" pose on the key line; a pull-back at the pair's end. Three depth layers (faint
pencil doodles, the panels, the kinetic text and Stick) move at different rates for a 2.5D parallax. Idle parts
bob; dots flow along lines; arrows draw in; nothing holds still for more than a second.

Transitions between pairs, drawn by the scenes themselves (scenes are joined by cuts, covered at the cut):
"tear" (a torn paper sheet wipes across), "flip" (a page turns), "splat" (an ink splat covers, then a splat-shaped
hole reveals), "match" (P3's load balancer becomes P4's), plus the built-in "whip" and "zoom" (devscenes).

Spec fields (besides devscenes'): "pair": 1-6, "ev": {name: cue}, "kin": [{"at", "text", "hot"}],
"stick": {"x", "start", "start_aim", "acts": [{"at", "pose", "aim"} | {"at", "hop", "dur"}]}, "pe_hud": {"done_at"},
"ptin" / "ptout": "tear" | "flip" | "splat" (paper transitions).
No logos: product names are plain text; icons are Lucide (ISC) or simple shapes drawn here.
"""
from __future__ import annotations
import math
import skia
from . import assets, design as D, stick as ST, paperx
from .design import col, clamp, lerp, spring
from .devscenes import io

W, H = 1080.0, 1920.0
K = dict(paper="#F7F1E3", card="#FFFDF7", ink="#1B1A17", ink2="#5B564C", faint="#B9B1A0", red="#E5484D",
         blue="#2F6FEB", yellow="#FFD43B", green="#2F9E5B", shadow="#1B1A17")
RECT = {"L": (55.0, 342.0, 470.0, 540.0), "R": (555.0, 342.0, 470.0, 540.0)}
WATCH_Y = 930.0                          # the P1 stopwatches in the Blender shot (top of the dial)
KIN_X, KIN_Y, KIN_W = 350.0, 1340.0, 540.0     # kinetic text: left of Stick, below his pointing hand
PANEL_K = 0.955                          # the panel layer's scale about (540, 320)
STICK_Y = 1500.0
STICK_SCALE = 1.22
PT_DUR = 0.42          # paper transitions, outgoing side of the cut
PT_IN = 0.30           # incoming side: the picture is clear <= 0.15 s after the voice starts (pad 0.2 + 0.15 lead rule)

PAIRS = {
    1: dict(L="CONTAINER", R="VIRTUAL MACHINE"),
    2: dict(L="DOCKER", R="KUBERNETES"),
    3: dict(L="VERTICAL", R="HORIZONTAL"),
    4: dict(L="LOAD BALANCER", R="API GATEWAY"),
    5: dict(L="AUTHENTICATION", R="AUTHORIZATION"),
    6: dict(L="LATENCY", R="THROUGHPUT"),
}

# anchors (fractions of the panel's diagram area, then mapped into the panel) that Stick points at
ANCH = {
    1: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:kernel": (0.5, 0.623), "L:apps": (0.5, 0.343), "L:watch": (0.5, 0.26),
        "R:guestos": (0.5, 0.463), "R:hypervisor": (0.5, 0.623), "R:watch": (0.5, 0.26)},     # stacks lifted 78 px (_p1_lift)
    2: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:image": (0.5, 0.30), "L:machine": (0.5, 0.74), "R:counter": (0.5, 0.22),
        "R:nodes": (0.5, 0.62), "R:fail": (0.5, 0.52)},
    3: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:server": (0.34, 0.70), "L:ceiling": (0.5, 0.26), "L:bars": (0.78, 0.70),
        "R:servers": (0.5, 0.80), "R:lb": (0.5, 0.40)},
    4: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:lb": (0.5, 0.26), "L:servers": (0.5, 0.80), "R:door": (0.17, 0.60),
        "R:key": (0.45, 0.40), "R:gauge": (0.45, 0.78), "R:routes": (0.82, 0.60)},
    5: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:scanner": (0.66, 0.50), "R:open": (0.30, 0.55), "R:locked": (0.72, 0.55)},
    6: {"L:label": (0.5, 0.06), "R:label": (0.5, 0.06), "L:watch": (0.5, 0.26), "L:road": (0.5, 0.66), "R:meter": (0.72, 0.24),
        "R:lanes": (0.5, 0.70)},
}
DIAG_TOP, DIAG_H = 86.0, 440.0           # the diagram area inside a panel (local px)


def anchor_xy(pair: int, name: str) -> tuple[float, float]:
    side = name[0]
    fx, fy = ANCH[pair][name]
    x, y, w, h = RECT[side]
    px, py = (x + w / 2, y + 48) if name.endswith(":label") else (x + fx * w, y + DIAG_TOP + fy * DIAG_H)
    return 540 + (px - 540) * PANEL_K, 342 + (py - 342) * PANEL_K          # the panel layer is scaled (frame())


# ------------------------------------------------------------------ small drawing kit
def C(h, a=1.0):
    return col(h, clamp(a))


def fnt(size, rounded=True, weight="SemiBold"):
    if rounded:
        f = skia.Font(assets.typeface("Rounded"), max(30.0, size))
        f.setEdging(skia.Font.Edging.kAntiAlias)
        f.setSubpixel(True)
        return f
    return D.make_font(size, weight)


def tw(s, size, rounded=True, weight="SemiBold"):
    return fnt(size, rounded, weight).measureText(s)


def txt(c, s, x, y, size, color=K["ink"], a=1.0, align="left", rounded=True, weight="SemiBold"):
    if a <= 0.01:
        return
    f = fnt(size, rounded, weight)
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    c.drawString(s, x, y, f, skia.Paint(AntiAlias=True, Color=C(color, a)))


def fit(s, maxw, size, smallest=30.0, rounded=True):
    while size > smallest and tw(s, size, rounded) > maxw:
        size -= 2
    return max(size, smallest)


def stroke(color, w, a=1.0, dash=None, phase=0.0):
    p = skia.Paint(AntiAlias=True, Color=C(color, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash), phase))
    return p


def fill(color, a=1.0):
    return skia.Paint(AntiAlias=True, Color=C(color, a))


def ink_rect(c, x, y, w, h, seed=1, a=1.0, fillc=K["card"], ink=K["ink"], sw=4.0, r=12.0, fa=1.0):
    """A hand-inked rounded rectangle: paper fill and a slightly wobbly ink outline."""
    if a <= 0.01:
        return
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    if fillc:
        c.drawRRect(rr, fill(fillc, a * fa))
    p = skia.Path()
    p.addRRect(rr)
    c.drawPath(D.sketchify(p, seed, 1.2, 18.0), stroke(ink, sw, a))


def arrow(c, x0, y0, x1, y1, k=1.0, color=K["ink"], w=5.0, a=1.0, head=16.0):
    """An arrow that draws in (k 0..1) with its head appearing at the end."""
    if k <= 0.01 or a <= 0.01:
        return
    x, y = lerp(x0, x1, k), lerp(y0, y1, k)
    c.drawLine(x0, y0, x, y, stroke(color, w, a))
    if k > 0.6:
        ang = math.atan2(y1 - y0, x1 - x0)
        kk = clamp((k - 0.6) / 0.4)
        for s in (-1, 1):
            c.drawLine(x, y, x - math.cos(ang + s * 0.5) * head * kk, y - math.sin(ang + s * 0.5) * head * kk, stroke(color, w, a))


def dot(c, x, y, r=9.0, color=K["ink"], a=1.0):
    c.drawCircle(x, y, r, fill(color, a))


def icon(c, name, cx, cy, size, color=K["ink"], a=1.0, sw=2.2):
    assets.draw_icon(c, name, cx, cy, size, color, a, sw, K["card"])


def check(c, x, y, s=1.0, color=K["green"], a=1.0):
    if a <= 0.01:
        return
    c.drawCircle(x, y, 22 * s, fill(color, a))
    p = skia.Path()
    p.moveTo(x - 10 * s, y)
    p.lineTo(x - 2 * s, y + 8 * s)
    p.lineTo(x + 11 * s, y - 8 * s)
    c.drawPath(p, stroke("#FFFFFF", 5 * s, a))


def cross(c, x, y, s=1.0, color=K["red"], a=1.0):
    if a <= 0.01:
        return
    c.drawCircle(x, y, 22 * s, fill(color, a))
    for d in (-1, 1):
        c.drawLine(x - 9 * s, y - 9 * s * d, x + 9 * s, y + 9 * s * d, stroke("#FFFFFF", 5 * s, a))


def marker(c, x, y, w, h, k, a=1.0):
    """A yellow highlighter stroke that sweeps left to right (k 0..1), with ragged ends."""
    if k <= 0.01:
        return
    p = skia.Path()
    ww = w * k
    p.moveTo(x - 6, y + 4)
    p.lineTo(x + ww, y)
    p.lineTo(x + ww + 6, y + h * 0.5)
    p.lineTo(x + ww, y + h)
    p.lineTo(x - 4, y + h - 3)
    p.close()
    c.drawPath(p, fill(K["yellow"], 0.92 * a))


def stopwatch(c, cx, cy, r, frac, label, a=1.0, done=False, color=K["ink"]):
    """A stopwatch dial: the hand sweeps `frac` of a turn; a check when done."""
    if a <= 0.01:
        return
    c.drawCircle(cx, cy, r, fill(K["card"], a))
    c.drawCircle(cx, cy, r, stroke(K["ink"], 4.5, a))
    c.drawRect(skia.Rect.MakeXYWH(cx - 9, cy - r - 14, 18, 12), fill(K["ink"], a))
    sweep = skia.Path()
    sweep.moveTo(cx, cy)
    sweep.arcTo(skia.Rect.MakeXYWH(cx - r + 7, cy - r + 7, 2 * r - 14, 2 * r - 14), -90, 360 * clamp(frac), False)
    sweep.close()
    c.drawPath(sweep, fill(color, 0.22 * a))
    ang = math.radians(-90 + 360 * frac)
    c.drawLine(cx, cy, cx + math.cos(ang) * (r - 10), cy + math.sin(ang) * (r - 10), stroke(K["ink"], 4.5, a))
    dot(c, cx, cy, 5, K["ink"], a)
    if label:
        txt(c, label, cx, cy + r + 40, 30, K["ink"], a, "center")
    if done:
        check(c, cx + r * 0.78, cy - r * 0.72, 0.9, K["green"], a)


def server_box(c, x, y, w, h, a=1.0, seed=3, tint=None, lights=0.0, t=0.0, fillc=K["card"]):
    """A server: an inked box with two drive bays and blinking lights."""
    ink_rect(c, x, y, w, h, seed, a, fillc, r=10)
    n = max(1, int(h // 46))
    for i in range(n):
        yy = y + 12 + i * (h - 18) / n
        c.drawLine(x + 14, yy + 16, x + w - 40, yy + 16, stroke(K["ink2"], 3.5, a))
        on = 0.5 + 0.5 * math.sin(t * 7 + i * 1.9 + seed)
        dot(c, x + w - 24, yy + 16, 6, tint or K["green"], a * (0.35 + 0.65 * on))


# ------------------------------------------------------------------ the scene frame
def _scene_audio(s):
    """The scene's narration samples (timing "wav", written by tts.narrate_scene), or None (words only)."""
    w = s.timing.get("wav")
    if not w:
        return None
    try:
        import soundfile as sf
        a, _ = sf.read(w, dtype="float32")
        return a if a.ndim == 1 else a.mean(axis=1)
    except Exception:
        return None


class Ctx:
    """Per-scene state built once: cue times, Stick, kinetic items."""

    def __init__(self, s):
        sp = s.sp
        self.s = s
        self.pair = int(sp.get("pair", 1))
        # a fixed time ({"t": x}) may be negative (already done on frame 1); an unresolved cue is None
        self.ev = {k: (float(v["t"]) if isinstance(v, dict) and "word" not in v and "t" in v else s.at(v, None))
                   for k, v in (sp.get("ev") or {}).items()}
        self.kin = sorted(({"t": s.at(k["at"], 0.0), "text": k["text"], "hot": k.get("hot", "")} for k in sp.get("kin", [])),
                          key=lambda k: k["t"])
        st = sp.get("stick") or {}
        x0 = float(st.get("x", 540.0))
        aim = st.get("start_aim")
        self.stick = ST.Stick(x=x0, y=STICK_Y, scale=STICK_SCALE, seed=self.pair)
        self.stick.keys = [(-10.0, self.stick._resolve(st.get("start", "idle"), self.aim(aim, 0.0), x0))]
        if st.get("talk", True):                               # lip-flap from the measured words (pro upgrade 3)
            from . import lipsync
            self.stick.talk = lipsync.Mouth(s.timing.get("words", []), _scene_audio(s), offset=s.pad0, duration=s.dur)
        for act in st.get("acts", []):
            t = s.at(act["at"], 0.0)
            if "hop" in act:
                self.stick.hop(t, t + float(act.get("dur", 0.42)), float(act["hop"]))
            elif "walk" in act:
                self.stick.walk(t, t + float(act.get("dur", 0.9)), float(act["walk"]))
        for act in st.get("acts", []):
            if "pose" in act:
                t_ = s.at(act["at"], 0.0)
                self.stick.pose(t_, act["pose"], self.aim(act.get("aim"), t_ + 0.4))

    def aim(self, a, t=0.0):
        if a is None:
            return None
        if isinstance(a, str) and hasattr(self.s, "anchor3d"):       # a Blender shot: aim at the 3D element
            p = self.s.anchor3d(a, t)
            if p is not None:
                return p
            if a.endswith(":watch"):                                  # the skia stopwatches under the stacks
                return (RECT[a[0]][0] + RECT[a[0]][2] / 2 - 80, WATCH_Y + 40)
        if isinstance(a, str) and a.endswith(":panel"):      # a whole panel (L, R) or the gap between both (M): the pointer
            r = RECT["L" if a[0] == "M" else a[0]]            # stops at the card's bottom edge under its centre
            px = 540.0 if a[0] == "M" else r[0] + r[2] / 2
            return 540 + (px - 540) * PANEL_K, 342 + (r[1] + r[3] - 342) * PANEL_K + 16
        if isinstance(a, str):
            x, y = anchor_xy(self.pair, a)
            if a.endswith(":label"):
                return x, y
            # the pointer stops at the card's bottom edge under its target (the diagram highlights the target
            # itself), so it never crosses the card's labels
            r = RECT[a[0]]
            return x, 342 + (r[1] + r[3] - 342) * PANEL_K + 16
        return tuple(a)

    def e(self, name, default=1e9):
        v = self.ev.get(name, default)
        return default if v is None else v

    def k(self, t, name, dur=0.45, off=0.0):
        return io((t - self.e(name) - off) / dur)


def ctx(s) -> Ctx:
    if getattr(s, "_pe", None) is None:
        s._pe = Ctx(s)
    return s._pe


def doodles(c, t, dx):
    """The far layer: faint pencil marks scattered over the page (they drift against the camera)."""
    c.save()
    c.translate(dx, 0)
    p = stroke(K["faint"], 2.5, 0.55)
    for i in range(16):
        r1 = (math.sin(i * 12.9898) * 43758.5453) % 1.0
        r2 = (math.sin(i * 78.233) * 12543.123) % 1.0
        x, y = 40 + r1 * 1000, 300 + r2 * 1240
        if 300 < y < 880 and 40 < x < 1040:
            continue                                   # keep the panels clean
        kind = i % 4
        if kind == 0:
            c.drawLine(x - 9, y - 9, x + 9, y + 9, p); c.drawLine(x - 9, y + 9, x + 9, y - 9, p)
        elif kind == 1:
            c.drawCircle(x, y, 8, p)
        elif kind == 2:
            q = skia.Path(); q.moveTo(x - 16, y); q.quadTo(x - 8, y - 10, x, y); q.quadTo(x + 8, y + 10, x + 16, y); c.drawPath(q, p)
        else:
            c.drawLine(x - 10, y, x + 10, y, p); c.drawLine(x, y - 10, x, y + 10, p)
    c.restore()


def hud(c, sp, t, s):
    """Six chips 1/6 .. 6/6: done pairs are filled ink, the current one is outlined in red and fills when done."""
    pair = int(sp.get("pair", 1))
    done_at = s.at((sp.get("pe_hud") or {}).get("done_at"), 1e9) if (sp.get("pe_hud") or {}).get("done_at") is not None else 1e9
    n, cw, gap = 6, 118.0, 14.0
    x0 = (W - (n * cw + (n - 1) * gap)) / 2
    y = 240.0                                           # chips and their burst stay below the 230 px safe line
    for i in range(n):
        x = x0 + i * (cw + gap)
        num = i + 1
        filled = 1.0 if num < pair else (io((t - done_at) / 0.4) if num == pair else 0.0)
        cur = num == pair
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, cw, 46), 23, 23)
        c.drawRRect(rr, fill(K["card"], 0.95))
        if filled > 0:
            c.save()
            c.clipRRect(rr, True)
            c.drawRect(skia.Rect.MakeXYWH(x, y, cw * filled, 46), fill(K["ink"]))
            c.restore()
        c.drawRRect(rr, stroke(K["red"] if cur and filled < 1 else K["ink"], 4.5 if cur else 3))
        label = f"{num}/6"
        tc = K["card"] if filled > 0.5 else (K["ink"] if num <= pair else K["ink2"])
        txt(c, label, x + cw / 2, y + 33, 28, tc, 1.0, "center")
    if done_at < 1e8:                                  # a small burst on the chip as it completes
        k = (t - done_at - 0.35) / 0.5
        if 0 <= k <= 1:
            x = x0 + (pair - 1) * (cw + gap) + cw / 2
            for j in range(8):
                ang = j * math.pi / 4
                r0, r1 = 40 + 30 * k, 52 + 40 * k
                c.drawLine(x + math.cos(ang) * r0, y + 23 + math.sin(ang) * r0 * 0.35, x + math.cos(ang) * r1,
                           y + 23 + math.sin(ang) * r1 * 0.35, stroke(K["ink"], 4, 1 - k))


def panel(c, side, label, color, t, k_in, k_slam, seed, dim=0.0):
    """A paper card with a strip of tape, the label slamming in (k_slam 0..1) with a scribbled underline."""
    x, y, w, h = RECT[side]
    if k_in <= 0.01:
        return
    rot = (-0.8 if side == "L" else 0.7)
    c.save()
    c.translate(x + w / 2, y + h / 2)
    c.rotate(rot)
    c.translate(-(x + w / 2), -(y + h / 2) + (1 - k_in) * 60)
    D.soft_shadow(c, x + 6, y + 10, w, h, 16, K["shadow"], 0.10 * k_in, 14) if hasattr(D, "soft_shadow") else None
    ink_rect(c, x, y, w, h, seed, k_in, K["card"], sw=4.5, r=16)
    tape = skia.Rect.MakeXYWH(x + w / 2 - 60, y - 16, 120, 34)
    c.save(); c.rotate(-3 if side == "L" else 3, x + w / 2, y)
    c.drawRect(tape, fill("#E9DFC4", 0.85 * k_in)); c.drawRect(tape, stroke("#CDBF9C", 2, 0.8 * k_in))
    c.restore()
    if k_slam > 0.01:
        sz = fit(label, w - 40, 56)
        sc = lerp(1.9, 1.0, spring(clamp(k_slam), 1.3))
        cx, cy = x + w / 2, y + 66
        c.save()
        c.translate(cx, cy - 18); c.scale(sc, sc); c.translate(-cx, -(cy - 18))
        txt(c, label, cx, cy, sz, color, clamp(k_slam * 3), "center")
        c.restore()
        uw = tw(label, sz) * clamp((k_slam - 0.3) / 0.5)
        if uw > 4:
            q = skia.Path()
            q.moveTo(cx - tw(label, sz) / 2, cy + 14)
            q.quadTo(cx - tw(label, sz) / 2 + uw / 2, cy + 22, cx - tw(label, sz) / 2 + uw, cy + 12)
            c.drawPath(q, stroke(color, 6))
    if dim > 0.01:
        c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(K["paper"], 0.55 * dim))
    c.restore()


def _lines(words, maxw, top=92, low=66):
    """One line if it fits at >= `low` px, else two balanced lines; returns (rows, size)."""
    one = " ".join(words)
    if fit(one, maxw, top, low) > low or len(words) == 1:
        return [words], fit(one, maxw, top, 48)
    best = min(range(1, len(words)), key=lambda i: max(tw(" ".join(words[:i]), 80), tw(" ".join(words[i:]), 80)))
    rows = [words[:best], words[best:]]
    size = min(fit(" ".join(r), maxw, top, 48) for r in rows)
    return rows, size


def kinetic(c, items, t, cx=KIN_X, cy=KIN_Y, maxw=KIN_W):
    """The active kinetic line (left of Stick, below the panels): pops on its word, the hot words on a yellow
    marker; max 4 words; wraps to two lines when one line would get small."""
    cur = None
    for it in items:
        if t >= it["t"]:
            cur = it
    if cur is None:
        return
    k = clamp((t - cur["t"]) / 0.32)
    words = cur["text"].split()
    assert len(words) <= 4, cur["text"]
    hot = [h.upper() for h in cur["hot"].split()]
    rows, size = _lines(words, maxw)
    lead = size * 1.12
    space = tw(" ", size)
    sc = spring(k, 2.2) if k < 1 else 1.0
    c.save()
    c.translate(cx, cy)
    c.scale(lerp(0.55, 1.0, sc), lerp(0.55, 1.0, sc))
    c.rotate(lerp(-4, -1.2, sc))
    c.translate(-cx, -cy)
    y0 = cy - (len(rows) - 1) * lead / 2
    for r, row in enumerate(rows):
        widths = [tw(wd, size) for wd in row]
        x = cx - (sum(widths) + space * (len(row) - 1)) / 2
        y = y0 + r * lead
        for wd, wv in zip(row, widths):
            if wd.upper() in hot or wd.strip(".,?!:").upper() in hot:
                marker(c, x - 10, y - size * 0.78, wv + 20, size * 0.98, clamp((t - cur["t"] - 0.1) / 0.3))
            txt(c, wd, x, y, size, K["ink"], clamp(k * 2.5))
            x += wv + space
    c.restore()


# ------------------------------------------------------------------ the pairs' diagrams (local panel coords)
def local(c, side):
    x, y, w, h = RECT[side]
    rot = (-0.8 if side == "L" else 0.7)
    c.save()
    c.translate(x + w / 2, y + h / 2)
    c.rotate(rot)
    c.translate(-(x + w / 2), -(y + h / 2))
    c.translate(x, y + DIAG_TOP)
    return w, DIAG_H


def bar(c, x, y, w, h, label, a=1.0, hl=0.0, seed=2, fillc=K["card"], size=30):
    ink_rect(c, x, y, w, h, seed, a, fillc, r=9)
    if hl > 0.01:
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 9, 9), fill(K["yellow"], 0.85 * hl * a))
        ink_rect(c, x, y, w, h, seed, a * hl, None, r=9)
    txt(c, label, x + w / 2, y + h / 2 + 11, fit(label, w - 16, size), K["ink"], a, "center")


def pop(t, t0, d=0.35):
    return spring(clamp((t - t0) / d), 2.0) if t >= t0 else 0.0


def _p1_lift(cx, t, intro):
    """The stacks sit centred in the card; they slide down when the stopwatch race needs the top (no half-empty card)."""
    if intro:
        return -78.0
    return -78.0 * (1 - io((t - (cx.e("seconds") - 0.1)) / 0.4))


def p1_container(cx, c, t, intro):
    w, h = local(c, "L")
    c.translate(0, _p1_lift(cx, t, intro))
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    for i, (lab, yy) in enumerate((("Hardware", 388), ("Host OS + kernel", 340), ("Container runtime", 292))):
        k = io((t - t0 - 0.12 * i) / 0.35)
        glow = cx.k(t, "shares", 0.35) if lab.startswith("Host") else 0.0
        bar(c, 20, yy + (1 - k) * 40, w - 40, 44, lab, k, glow, seed=11 + i)
    for j in range(3):
        k = pop(t, t0 + 0.45 + 0.1 * j)
        bx = 28 + j * 142
        c.save(); c.translate(bx + 62, 230); c.scale(k, k); c.translate(-(bx + 62), -230)
        ink_rect(c, bx, 182, 124, 96, 20 + j, clamp(k), K["card"], r=10)
        icon(c, "box", bx + 62, 214 + math.sin(t * 2 + j) * 3, 40, K["red"], clamp(k))
        txt(c, "App", bx + 62, 266, 30, K["ink"], clamp(k), "center")
        c.restore()
    ks = cx.k(t, "shares", 0.5)
    if ks > 0.01:                                       # apps -> one shared kernel: dots flow down
        for j in range(3):
            bx = 28 + j * 142 + 62
            c.drawLine(bx, 278, bx, 340, stroke(K["red"], 3.5, ks, (8, 8), -t * 40))
            q = ((t * 1.3 + j * 0.3) % 1.0)
            dot(c, bx, lerp(282, 336, q), 6, K["red"], ks)
    _race(cx, c, t, w, fast=True)
    c.restore()


def p1_vm(cx, c, t, intro):
    w, h = local(c, "R")
    c.translate(0, _p1_lift(cx, t, intro))
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    for i, (lab, yy) in enumerate((("Hardware", 388), ("Hypervisor", 340))):
        k = io((t - t0 - 0.12 * i) / 0.35)
        hl = cx.k(t, "virtual", 0.35) * (1 - cx.k(t, "shares", 0.35)) if lab == "Hypervisor" else 0.0
        bar(c, 20, yy + (1 - k) * 40, w - 40, 44, lab, k, hl, seed=31 + i)
    ghost = cx.k(t, "shares", 0.6)
    for j in range(3):
        k = pop(t, t0 + 0.35 + 0.1 * j)
        bx = 22 + j * 145
        c.save(); c.translate(bx + 66, 260); c.scale(k, k); c.translate(-(bx + 66), -260)
        hl = cx.k(t, "full", 0.35) * (1 - ghost)
        a_os = clamp(k) * (1 - 0.7 * ghost)
        ink_rect(c, bx, 246, 132, 82, 40 + j, a_os, K["card"], r=9)
        if hl > 0.01:
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, 246, 132, 82), 9, 9), fill(K["yellow"], 0.85 * hl))
        txt(c, "Guest", bx + 66, 280, 30, K["ink"], a_os, "center")
        txt(c, "OS", bx + 66, 314, 30, K["ink"], a_os, "center")
        if ghost > 0.01:
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, 246, 132, 82), 9, 9), stroke(K["ink2"], 3, ghost, (10, 8)))
        ink_rect(c, bx + 10, 164, 112, 74, 50 + j, clamp(k), K["card"], r=9)
        icon(c, "box", bx + 40, 201 + math.sin(t * 2 + j) * 3, 34, K["blue"], clamp(k))
        txt(c, "App", bx + 86, 212, 30, K["ink"], clamp(k), "center")
        c.restore()
    _race(cx, c, t, w, fast=False)
    c.restore()


def _race(cx, c, t, w, fast):
    """'starts in seconds': two stopwatches start together; the container's finishes first (~1 s, Docker docs)."""
    t0 = cx.e("seconds")
    if t0 > 1e8:
        return
    a = io((t - t0 + 0.1) / 0.2)                     # on "starts": after the kernel note has gone
    frac = clamp((t - t0) / (0.9 if fast else 3.2))
    stopwatch(c, w / 2 - 70, 86, 56, frac, None, a, frac >= 1 and fast, K["red"] if fast else K["blue"])
    if fast:
        txt(c, "~1 s", w / 2 + 20, 100, 40, K["red"], a * clamp((t - t0 - 0.9) / 0.2))
    else:
        txt(c, "Boots", w / 2 + 10, 80, 30, K["ink2"], a * clamp((t - t0 - 0.5) / 0.3))
        txt(c, "a full OS", w / 2 + 10, 116, 30, K["ink2"], a * clamp((t - t0 - 0.5) / 0.3))


def p2_docker(cx, c, t, intro):
    w, h = local(c, "L")
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    kb = cx.k(t, "builds", 0.5) if not intro else 0.0             # intro: the Dockerfile waits; the build is explained
    k1 = pop(t, t0)
    c.save(); c.translate(80, 92); c.scale(k1, k1); c.translate(-80, -92)
    icon(c, "file-code", 80, 80 + math.sin(t * 2) * 3, 58, K["ink"], clamp(k1))
    txt(c, "Dockerfile", 80, 148, 30, K["ink"], clamp(k1), "center")
    c.restore()
    arrow(c, 128, 80, 200, 80, kb, K["ink"], 5)
    k2 = pop(t, cx.e("builds")) if not intro else 0.0
    c.save(); c.translate(250, 80); c.scale(k2, k2); c.translate(-250, -80)
    icon(c, "package", 250, 78 + math.sin(t * 2 + 1) * 3, 62, K["red"], clamp(k2))
    txt(c, "Image", 250, 148, 30, K["ink"], clamp(k2), "center")
    c.restore()
    kr = cx.k(t, "runs", 0.4) if not intro else 0.0
    arrow(c, 300, 80, 380, 150, kr, K["ink"], 5)
    ink_rect(c, 20, 190, w - 40, 238, 61, clamp(k1), K["card"], r=14)
    txt(c, "One machine", 44, 232, 30, K["ink2"], clamp(k1))
    for j in range(3):
        k = pop(t, cx.e("runs") + 0.12 * j) if not intro else 0.0
        bx = 44 + j * 136
        c.save(); c.translate(bx + 56, 330); c.scale(k, k); c.translate(-(bx + 56), -330)
        ink_rect(c, bx, 262, 114, 136, 70 + j, clamp(k), "#FDECEC", r=10)
        icon(c, "container", bx + 57, 312 + math.sin(t * 2.2 + j) * 3, 50, K["red"], clamp(k))
        txt(c, "Run", bx + 57, 380, 30, K["ink"], clamp(k), "center")
        c.restore()
    c.restore()


NODES = [(28, 140), (172, 140), (316, 140), (100, 290), (244, 290)]


def p2_k8s(cx, c, t, intro):
    w, h = local(c, "R")
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    t_fail = cx.e("restarting")
    fail = io((t - t_fail) / 0.35)
    for i, (nx, ny) in enumerate(NODES):
        k = pop(t, t0 + 0.08 * i)
        red = fail if i == 1 else 0.0
        c.save(); c.translate(nx + 63, ny + 60); c.scale(k, k); c.translate(-(nx + 63), -(ny + 60))
        ink_rect(c, nx, ny, 126, 120, 80 + i, clamp(k), "#FCE3E3" if red > 0.5 else K["card"], r=10,
                 ink=K["red"] if red > 0.5 else K["ink"])
        txt(c, "Node", nx + 63, ny + 110, 30, K["ink2"], clamp(k), "center")
        c.restore()
        if red > 0.01:
            cross(c, nx + 112, ny + 10, 0.9, K["red"], red)
    # pods: (node, slot, appear cue)
    t_sched = cx.e("scheduling") if not intro else 1e9               # intro: empty nodes
    t_scale = cx.e("scaling")
    pods = [(0, 0, t_sched), (1, 0, t_sched + 0.15), (2, 0, t_sched + 0.3), (3, 0, t_scale + 0.25), (4, 0, t_scale + 0.4)]
    for n, (ni, slot, ta) in enumerate(pods):
        if t < ta:
            continue
        k = clamp((t - ta) / 0.35)
        nx, ny = NODES[ni]
        tx, ty = nx + 63, ny + 50
        sx, sy = w / 2, -10
        if ni == 1 and t > t_fail + 0.35:                 # rescheduled: an arc to node 4 (index 3)
            kk = io((t - t_fail - 0.35) / 0.6)
            ex, ey = NODES[3][0] + 98, NODES[3][1] + 50
            px = lerp(tx, ex, kk)
            py = lerp(ty, ey, kk) - math.sin(math.pi * kk) * 90
            if kk < 1:
                q = skia.Path(); q.moveTo(tx, ty); q.quadTo((tx + ex) / 2, min(ty, ey) - 120, ex, ey)
                c.drawPath(q, stroke(K["blue"], 3.5, 0.8, (8, 8), -t * 50))
            tx, ty = px, py
        else:
            tx, ty = lerp(sx, tx, io(k)), lerp(sy, ty, io(k)) - math.sin(math.pi * io(k)) * 40
            if ni == 3:
                tx -= 0
        ok_red = ni == 1 and t_fail <= t < t_fail + 0.35
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx - 26, ty - 22, 52, 44), 10, 10)
        c.drawRRect(r, fill(K["red"] if ok_red else K["blue"]))
        c.drawRRect(r, stroke(K["ink"], 3.5))
        c.drawLine(tx - 12, ty, tx + 12, ty, stroke("#FFFFFF", 3.5))
    # the replica counter
    kc = pop(t, t0 + 0.3)
    n = 5 if t >= t_scale + 0.25 else 3
    roll = io((t - t_scale) / 0.4) if t_scale < 1e8 else 0
    c.save(); c.translate(w / 2, 44); c.scale(kc, kc); c.translate(-w / 2, -44)
    ink_rect(c, w / 2 - 140, 14, 280, 62, 95, clamp(kc), K["card"], r=31)
    txt(c, "Replicas:", w / 2 - 110, 56, 30, K["ink"], clamp(kc))
    yy = 56 - (1 - roll) * 0 if n == 3 else 56
    txt(c, str(n), w / 2 + 90, yy, 40, K["blue"], clamp(kc), "center")
    if 0 < roll < 1:
        txt(c, "3", w / 2 + 90, 56 + roll * 40, 40, K["blue"], 1 - roll, "center")
    c.restore()
    c.restore()


def p3_vertical(cx, c, t, intro):
    w, h = local(c, "L")
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    grow = 0.35 * io((t - t0 - 0.2) / 0.6) if intro else lerp(0.35, 1.0, io((t - cx.e("CPU")) / 0.9))
    bump_t = cx.e("ceiling")
    bump = math.exp(-(t - bump_t) * 7) * math.sin((t - bump_t) * 30) * 8 if t > bump_t else 0.0
    top = lerp(270, 96, grow) if t < bump_t else 96
    top += bump
    ka = pop(t, t0)
    server_box(c, 60, top, 170, 410 - top, clamp(ka), 5, None, 1, t)
    # ceiling
    kc = io((t - (bump_t - 1.2 if bump_t < 1e8 else 1e9)) / 0.4) if not intro else 0.0
    if kc > 0.01:
        c.drawLine(10, 86, w - 10, 86, stroke(K["red"], 6, kc, (18, 12)))
        txt(c, "Ceiling", w - 20, 70, 30, K["red"], kc, "right")
        if t > bump_t:
            fl = math.exp(-(t - bump_t) * 3)
            c.drawRect(skia.Rect.MakeXYWH(60, 86, 170, 30), fill(K["red"], 0.25 * fl))
    # CPU & RAM bars
    for i, (nm, ic) in enumerate((("CPU", "cpu"), ("RAM", "memory-stick"))):
        bx = 290 + i * 80
        k = clamp(ka)
        ink_rect(c, bx, 120, 52, 290, 7 + i, k, K["card"], r=8)
        lvl = lerp(0.25, 0.95, grow)
        c.drawRect(skia.Rect.MakeXYWH(bx + 6, 120 + 290 * (1 - lvl) + 4, 40, 290 * lvl - 10), fill(K["red"] if i == 0 else "#F08A8D", k))
        icon(c, ic, bx + 26, 444, 40, K["ink"], k)
    txt(c, "CPU", 316, 112, 30, K["ink"], clamp(ka) * 0, "center")
    c.restore()


def p3_horizontal(cx, c, t, intro):
    w, h = local(c, "R")
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    t_add = cx.e("adds")                                  # intro: 1 -> 2 servers; explanation: 2 -> 4 on "adds"
    t_lb = cx.e("load")
    klb = pop(t, t_lb, 0.4)
    for i in range(4):
        if intro:
            k = pop(t, t0) if i == 0 else pop(t, t0 + 0.45) if i == 1 else 0.0
        else:
            k = 1.0 if i < 2 else pop(t, t_add + 0.25 * (i - 2))
        if k <= 0.01:
            continue
        bx = 20 + i * 110
        c.save(); c.translate(bx + 45, 410); c.scale(k, k); c.translate(-(bx + 45), -410)
        server_box(c, bx, 250, 90, 160, clamp(k), 12 + i, K["blue"], 1, t)
        c.restore()
    if klb > 0.01:
        lx, ly = w / 2, 132
        for i in range(4):
            sx = 20 + i * 110 + 45
            c.drawLine(lx, ly + 30, sx, 250, stroke(K["ink"], 3.5, clamp(klb), (10, 8), -t * 50))
            q = (t * 1.1 + i * 0.25) % 1.0
            dot(c, lerp(lx, sx, q), lerp(ly + 30, 250, q), 7, K["blue"], clamp(klb))
        draw_lb(c, lx, ly, klb, t)
    c.restore()


def draw_lb(c, x, y, k, t, color=K["blue"]):
    c.save(); c.translate(x, y); c.scale(k, k); c.translate(-x, -y)
    ink_rect(c, x - 150, y - 34, 300, 68, 97, clamp(k), "#E6EEFE", r=34)
    icon(c, "split", x - 108, y, 38, color, clamp(k))
    txt(c, "Load balancer", x + 22, y + 11, 30, K["ink"], clamp(k), "center")
    c.restore()


def p4_lb(cx, c, t, intro):
    w, h = local(c, "L")
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    lx, ly = w / 2, 114
    for i in range(3):
        k = pop(t, t0 + 0.2 + 0.1 * i)
        sx = 40 + i * 140
        server_box(c, sx, 300, 110, 126, clamp(k), 21 + i, K["red"], 1, t)
        txt(c, f"#{i + 1}", sx + 55, 288, 30, K["ink2"], clamp(k), "center")
    ka = io((t - t0 - 0.3) / 0.4)
    for i in range(3):                                     # round-robin: request n goes to server n mod 3
        sx = 40 + i * 140 + 55
        c.drawLine(lx, ly + 34, sx, 300, stroke(K["ink"], 3.5, ka, (10, 8), -t * 50))
    period = 0.42
    for n in range(6):
        ts = t0 + 0.5 + n * period
        q = (t - ts) % (period * 6) / 1.0
        if t < ts or q > 1:
            continue
        i = n % 3
        sx = 40 + i * 140 + 55
        if q < 0.35:
            dot(c, lx, lerp(-30, ly - 30, q / 0.35), 9, K["red"], ka)
        else:
            qq = (q - 0.35) / 0.65
            dot(c, lerp(lx, sx, qq), lerp(ly + 34, 300, qq), 9, K["red"], ka)
    if not (cx.s.sp.get("match_in") and t < 0.6):
        draw_lb(c, lx, ly, 1.0 if t > t0 else pop(t, 0, 0.3), t, K["red"])
    c.restore()


def p4_gateway(cx, c, t, intro):
    w, h = local(c, "R")
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    k = pop(t, t0)
    door = cx.k(t, "front", 0.4)
    # the front door
    ink_rect(c, 30, 110, 100, 230, 101, clamp(k), "#E6EEFE", r=8)          # sits clear of the card's edges
    c.drawRect(skia.Rect.MakeXYWH(42, 124, 76, 208), stroke(K["ink"], 3, clamp(k)))
    dot(c, 106, 232, 7, K["ink"], clamp(k))
    if door > 0.01:
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(22, 102, 116, 246), 10, 10), stroke(K["yellow"], 9, door))
    txt(c, "Front door", 84, 392, 30, K["ink"], clamp(k), "center")
    # checks: key (auth), gauge (rate limit)
    ka = cx.k(t, "authentication", 0.35)
    kr = cx.k(t, "rate", 0.35)
    for (ic, yy, kk) in (("key", 176, ka), ("gauge", 344, kr)):
        kk2 = pop(t, t0 + 0.2)
        c.drawCircle(212, yy, 42, fill("#FFF6D6" if kk > 0.5 else K["card"], clamp(kk2)))
        c.drawCircle(212, yy, 42, stroke(K["ink"], 4, clamp(kk2)))
        icon(c, ic, 212, yy, 44, K["blue"], clamp(kk2))
        if kk > 0.01:
            c.drawCircle(212, yy, 50 + 6 * math.sin(t * 6), stroke(K["yellow"], 6, kk))
    # routes
    kroute = cx.k(t, "routing", 0.4) if not intro else io((t - t0 - 0.4) / 0.4)
    for (nm, path, yy) in (("Users", "/users", 140), ("Orders", "/orders", 330)):
        kb = pop(t, t0 + 0.3)
        ink_rect(c, 316, yy, 140, 74, 110 + yy, clamp(kb), K["card"], r=10)
        txt(c, nm, 386, yy + 48, 30, K["ink"], clamp(kb), "center")
        q = skia.Path(); q.moveTo(256, 260); q.quadTo(290, yy + 37, 314, yy + 37)
        c.drawPath(q, stroke(K["blue"], 4, 0.25 + 0.75 * kroute))
    # request flow: through the door -> key -> gauge -> a route; one blocked request bounces with 429
    for n in range(4):
        ts = t0 + 0.6 + n * 0.8
        q = (t - ts) % 3.2
        if t < ts or q > 1.6:
            continue
        u = q / 1.6
        if n == 3 and kr > 0.5:                          # the blocked one: bounces off the gauge
            if u < 0.5:
                x, y = lerp(-20, 170, u / 0.5), lerp(260, 344, u / 0.5)
            else:
                v = (u - 0.5) / 0.5
                x, y = lerp(170, 40, v), 344 - math.sin(v * math.pi) * 60
                tag = clamp(v * 3) * (1 - clamp((v - 0.8) / 0.2))
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(150, 268, 96, 46), 10, 10), fill(K["red"], tag))
                txt(c, "429", 198, 302, 32, "#FFFFFF", tag, "center")
            dot(c, x, y, 10, K["red"])
            continue
        pts = [(-20, 260), (74, 260), (212, 176 if n % 2 == 0 else 344), (256, 260), (316, 177 if n % 2 == 0 else 367)]
        seg = min(3, int(u * 4))
        v = u * 4 - seg
        x, y = lerp(pts[seg][0], pts[seg + 1][0], v), lerp(pts[seg][1], pts[seg + 1][1], v)
        dot(c, x, y, 9, K["blue"], clamp(k))
    c.restore()


def p5_authn(cx, c, t, intro):
    w, h = local(c, "L")
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    k = pop(t, t0)
    t_scan = cx.e("who") if not intro else 1e9                   # intro: the scanner waits
    # the door with a scanner
    ink_rect(c, 290, 90, 150, 300, 131, clamp(k), "#FDECEC", r=8)
    ink_rect(c, 236, 170, 62, 104, 132, clamp(k), K["card"], r=8)
    beam = 0.5 + 0.5 * math.sin(t * 9)
    c.drawLine(244, 222, 290, 222, stroke(K["red"], 4, clamp(k) * (0.4 + 0.6 * beam)))
    # the person with an ID card
    px = lerp(40, 120, io((t - t_scan + 0.6) / 0.6))
    icon(c, "user", px, 220, 96, K["ink"], clamp(k))
    kc = io((t - t_scan) / 0.5)
    cxp, cyp = lerp(px + 50, 250, kc), lerp(260, 222, kc)
    c.save(); c.translate(cxp, cyp); c.rotate(lerp(-12, 0, kc))
    ink_rect(c, -36, -24, 72, 48, 133, clamp(k), K["card"], r=6)
    icon(c, "fingerprint", -14, 0, 30, K["red"], clamp(k))
    c.drawLine(4, -6, 26, -6, stroke(K["ink"], 3, clamp(k))); c.drawLine(4, 8, 22, 8, stroke(K["ink"], 3, clamp(k)))
    c.restore()
    ok = clamp((t - t_scan - 0.55) / 0.25)
    check(c, 268, 136, 1.0, K["green"], ok)
    txt(c, "Who are you?", w / 2, 430, 34, K["red"], io((t - t_scan - 0.2) / 0.4), "center")
    c.restore()


def p5_authz(cx, c, t, intro):
    w, h = local(c, "R")
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    k = pop(t, t0)
    t_open = cx.e("allowed") if not intro else 1e9
    for i, (badge, ok) in enumerate((("read", True), ("admin", False))):
        dx = 40 + i * 220
        ink_rect(c, dx, 130, 150, 250, 140 + i, clamp(k), K["card"], r=8)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(dx + 20, 72, 110, 44), 22, 22), fill("#E6EEFE" if ok else "#F2E6E6", clamp(k)))
        txt(c, badge, dx + 75, 104, 30, K["ink"], clamp(k), "center")
        if ok:                                          # opens: the door panel swings (foreshortened)
            ko = io((t - t_open) / 0.5)
            dw = lerp(150, 40, ko)
            c.drawRect(skia.Rect.MakeXYWH(dx, 130, dw, 250), fill("#CFE0FC", clamp(k)))
            c.drawRect(skia.Rect.MakeXYWH(dx, 130, dw, 250), stroke(K["ink"], 3.5, clamp(k)))
            check(c, dx + 120, 250, 1.0, K["green"], clamp((t - t_open - 0.4) / 0.25))
        else:
            kl = clamp((t - t_open - 0.5) / 0.3)
            shake = math.sin((t - t_open - 0.5) * 40) * 5 * math.exp(-(t - t_open - 0.5) * 5) if t > t_open + 0.5 else 0
            icon(c, "lock", dx + 75 + shake, 255, 60, K["red"], clamp(k))
            cross(c, dx + 130, 160, 0.8, K["red"], kl)
    txt(c, "What can you do?", w / 2, 430, 34, K["blue"], io((t - t_open - 0.2) / 0.4), "center")
    c.restore()


def p5_timeline(cx, c, t):
    """Two checks left of Stick, no order implied: Identity (on "identity") and Permissions (on "permissions")."""
    y = 1030.0                                          # between the cards and the kinetic text
    for name, x, lab, col in (("identity", 110.0, "Identity check", K["red"]), ("permissions", 420.0, "Permission check", K["blue"])):
        k = cx.k(t, name, 0.3)
        if k > 0.01:
            dot(c, x, y, 13, col, k)
            txt(c, lab, x + 26, y + 12, 32, col, k)


def draw_note(cx, c, t):
    """A small on-screen definition (spec "note": text; ev "note": when), left of Stick, above the kinetic text."""
    text = cx.s.sp.get("note")
    if not text:
        return
    a = clamp((t - cx.e("note")) / 0.25) * clamp((cx.e("note_end", 1e9) - t) / 0.25)
    if a <= 0.01:
        return
    txt(c, text, 50, 935, fit(text, 540, 32, 22), K["ink"], a, rounded=False)     # under the cards, left of Stick


def p6_latency(cx, c, t, intro):
    w, h = local(c, "L")
    t0 = (cx.e("lslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    k = pop(t, t0)
    road(c, 10, 250, w - 20, 1, clamp(k), t)
    trip = 2.0
    q = ((t - t0) % trip) / trip
    car(c, lerp(20, w - 90, q), 268, K["red"], clamp(k))
    stopwatch(c, w / 2, 96, 58, q, None, clamp(k), False, K["red"])
    txt(c, "Trip: 2.0 s", w / 2, 216, 34, K["ink"], clamp(k), "center")
    c.restore()


def p6_throughput(cx, c, t, intro):
    w, h = local(c, "R")
    t0 = (cx.e("rslam", 0.0) + 0.0 if intro else -10.0)          # explanation: already built in the intro
    k = pop(t, t0)
    t_lane = cx.e("other")
    lanes = 2 if t >= t_lane else 1
    kl = io((t - t_lane) / 0.5)
    road(c, 10, 250, w - 20, 1 + kl, clamp(k), t)
    trip = 2.0
    for ln in range(lanes):
        for j in range(3):
            q = (((t - t0) / trip) + j / 3 + ln * 0.17) % 1.0
            y = 268 + ln * 92
            car(c, lerp(20, w - 90, q), y, K["blue"], clamp(k) * (kl if ln == 1 else 1.0))
    cph = int(lerp(5400, 10800, kl)) if t >= t_lane else 5400
    ink_rect(c, w - 230, 40, 210, 120, 151, clamp(k), K["card"], r=14)
    txt(c, f"{cph:,}", w - 125, 96, 44, K["blue"], clamp(k), "center")
    txt(c, "Cars/hour", w - 125, 138, 30, K["ink"], clamp(k), "center")
    ink_rect(c, 20, 40, 180, 120, 152, clamp(k), K["card"], r=14)
    txt(c, f"Lanes: {lanes}", 110, 92, 36, K["ink"], clamp(k), "center")
    txt(c, "Trip: 2.0 s", 110, 138, 30, K["ink2"], clamp(k), "center")
    c.restore()


def road(c, x, y, w, lanes, a, t):
    hgt = 92 * lanes
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, hgt), fill("#E4DDCF", a))
    c.drawLine(x, y, x + w, y, stroke(K["ink"], 4, a))
    c.drawLine(x, y + hgt, x + w, y + hgt, stroke(K["ink"], 4, a))
    if lanes > 1.01:
        c.drawLine(x, y + 92, x + w, y + 92, stroke(K["ink2"], 3.5, a * clamp(lanes - 1), (22, 16), -t * 120))


def car(c, x, y, color, a):
    if a <= 0.01:
        return
    body = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y + 14, 70, 34), 10, 10)
    c.drawRRect(body, fill(color, a))
    c.drawRRect(body, stroke(K["ink"], 3.5, a))
    cab = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 14, y, 40, 22), 8, 8)
    c.drawRRect(cab, fill(K["card"], a))
    c.drawRRect(cab, stroke(K["ink"], 3.5, a))
    for wx in (x + 16, x + 54):
        c.drawCircle(wx, y + 50, 9, fill(K["ink"], a))


DIAGRAMS = {1: (p1_container, p1_vm), 2: (p2_docker, p2_k8s), 3: (p3_vertical, p3_horizontal), 4: (p4_lb, p4_gateway),
            5: (p5_authn, p5_authz), 6: (p6_latency, p6_throughput)}


# ------------------------------------------------------------------ paper transitions (screen space)
def paper_transition(c, kind, k, entering):
    """k: 0..1 over PT_DUR. Outgoing (entering=False): the cover arrives; incoming: the cover leaves."""
    if kind == "tear":
        x = lerp(W + 60, -40, io(k)) if not entering else lerp(-40, -W - 120, io(k))
        img = paperx.paper_image(int(W), int(H))
        p = skia.Path()
        p.moveTo(x, 0)
        n = 26
        for i in range(n + 1):
            yy = H * i / n
            jag = ((math.sin(i * 7.31) * 43758.5) % 1.0 - 0.5) * 46
            p.lineTo(x + jag, yy)
        p.lineTo(x + W + 200, H)
        p.lineTo(x + W + 200, 0)
        p.close()
        c.save()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color=C(K["shadow"], 0.18), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
        c.clipPath(p, skia.ClipOp.kIntersect, True)
        c.drawImage(img, 0, 0)
        c.restore()
        c.drawPath(p, stroke("#E2D7BD", 5))
    elif kind == "flip":
        # a page hinged on the left edge turns over the frame (out), then the page turns away (in)
        ang = lerp(-90, 0, io(k)) if not entering else lerp(0, 90, io(k))
        sx = math.cos(math.radians(ang))
        if sx <= 0.02:
            return
        img = paperx.paper_image(int(W), int(H))
        c.save()
        hinge = 0.0 if not entering else W
        c.translate(hinge, 0)
        c.scale(sx if not entering else -sx, 1)
        c.translate(-hinge if not entering else -W, 0)
        if entering:
            c.translate(0, 0)
        c.drawImage(img, 0, 0)
        c.drawRect(skia.Rect.MakeWH(W, H), fill(K["shadow"], 0.12 * (1 - sx)))
        c.drawLine(W - 2, 0, W - 2, H, stroke(K["ink2"], 4, 0.5))
        c.restore()
    elif kind == "splat":
        r = lerp(0, 1500, io(k)) if not entering else lerp(1500, 0, io(1 - k)) if False else 0
        blob = skia.Path()
        cx0, cy0 = W / 2, 700.0
        rad = lerp(10, 1500, io(k))
        for i in range(37):
            a = i / 36 * math.tau
            wob = 1 + 0.18 * math.sin(a * 5 + 1.3) + 0.1 * math.sin(a * 11)
            pt = (cx0 + math.cos(a) * rad * wob, cy0 + math.sin(a) * rad * wob)
            (blob.moveTo if i == 0 else blob.lineTo)(*pt)
        blob.close()
        if not entering:
            c.drawPath(blob, fill(K["ink"]))
            for j in range(9):                              # droplets
                a = j * 0.7
                d = rad * (1.15 + 0.1 * (j % 3))
                c.drawCircle(cx0 + math.cos(a) * d, cy0 + math.sin(a) * d, 14 + 6 * (j % 3), fill(K["ink"]))
        else:
            full = skia.Path()
            full.addRect(skia.Rect.MakeWH(W, H))
            full.addPath(blob)
            full.setFillType(skia.PathFillType.kEvenOdd)
            c.drawPath(full, fill(K["ink"]))


# ------------------------------------------------------------------ the scene kinds
def _focus(cx, c, t):
    """Intro: the panel being named glows while its word is spoken, the other one dims; both are normal again on "What's
    the difference?" (the last kinetic line). Glow from the term's word, dim from the other term's word."""
    tl, tr = cx.e("lslam", 1e9), cx.e("rslam", 1e9)
    tq = cx.kin[-1]["t"] if cx.kin and cx.kin[-1]["text"].startswith("WHAT'S") else 1e9
    r = lambda t0: io((t - t0) / 0.18)
    glow = {"L": r(tl) - r(tr), "R": r(tr) - r(tq)}
    dim = {"L": r(tr) - r(tq), "R": 0.0}
    for side in ("L", "R"):
        x, y, w, h = RECT[side]
        if dim[side] > 0.01:
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 4, y - 4, w + 8, h + 8), 16, 16, fill(K["paper"], 0.55 * dim[side]))
        if glow[side] > 0.01:
            p = stroke(K["red"] if side == "L" else K["blue"], 12, 0.55 * glow[side])
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9))
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 2, y - 2, w + 4, h + 4), 14, 14, p)


def frame(s, c, t, explain: bool):
    cx = ctx(s)
    sp = s.sp
    pair = cx.pair
    sway = math.sin(t * 0.7 + pair) * 9.0
    # camera: push-in when the explanation starts, pull-back at the pair's end
    # intro: a quick push-in on the whoosh at its end; explanation: starts pushed in and settles (one continuous move)
    if explain:
        z = 1.035 - 0.035 * io(t / 0.55)
    else:
        z = 1.0 + 0.035 * io((t - (s.dur - 0.32)) / 0.32)
    c.save()
    fx, fy = 540.0, 760.0
    c.translate(fx, fy); c.scale(z, z); c.translate(-fx, -fy)
    doodles(c, t, -sway * 0.6)
    # panels (mid layer)
    c.save()
    c.translate(sway * 0.25, 0)
    c.translate(540, 342); c.scale(PANEL_K, PANEL_K); c.translate(-540, -342)    # borders stay inside x 40..1040
    t_in = 0.0
    k_in = 1.0 if (explain or sp.get("panels_in", 0) == 0) else io((t - t_in) / 0.4)
    labs = PAIRS[pair]
    kL = 1.0 if explain else clamp((t - cx.e("lslam", 0.0)) / 0.38)
    kR = 1.0 if explain else clamp((t - cx.e("rslam", 1e9)) / 0.38)
    # intro: each card drops in just before its label slams (no empty card waits on screen)
    inL = 1.0 if explain else io((t - (cx.e("lslam", 0.0) - 0.1)) / 0.1)
    inR = 1.0 if explain else io((t - (cx.e("rslam", 1e9) - 0.1)) / 0.1)
    panel(c, "L", labs["L"], K["red"], t, k_in * inL, kL, 7 + pair)
    panel(c, "R", labs["R"], K["blue"], t, k_in * inR, kR, 9 + pair)
    fL, fR = DIAGRAMS[pair]
    if explain or t >= cx.e("lslam", 0.0):
        fL(cx, c, t, not explain)
    if explain or t >= cx.e("rslam", 1e9):
        fR(cx, c, t, not explain)
    if not explain:
        _focus(cx, c, t)
    if pair == 5 and explain:
        p5_timeline(cx, c, t)
    if sp.get("match_in") and t < 0.6:                 # the match cut: P3's load balancer flies into P4's left panel
        k = io(t / 0.6)
        x0, y0 = RECT["R"][0] + RECT["R"][2] / 2, RECT["R"][1] + DIAG_TOP + 132
        x1, y1 = RECT["L"][0] + RECT["L"][2] / 2, RECT["L"][1] + DIAG_TOP + 114
        draw_lb(c, lerp(x0, x1, k), lerp(y0, y1, k) - math.sin(k * math.pi) * 60, 1.0, t, K["red"] if k > 0.5 else K["blue"])
    c.restore()
    # front layer: Stick, then the kinetic text over him (a pointer passes behind the words)
    draw_note(cx, c, t)
    cx.stick.draw(c, t)
    c.save()
    c.translate(sway * 0.6, 0)
    kinetic(c, cx.kin, t)
    c.restore()
    c.restore()
    hud(c, sp, t, s)
    _paper_transitions(s, c, t)


def _paper_transitions(s, c, t):
    sp = s.sp
    tin, tout = sp.get("ptin"), sp.get("ptout")
    if tin and t < PT_IN:                               # the incoming cover starts half gone: no blank page frame
        paper_transition(c, tin, 0.5 + 0.5 * t / PT_IN, True)
    if tout and t > s.dur - PT_DUR:
        paper_transition(c, tout, (t - (s.dur - PT_DUR)) / PT_DUR, False)


CAM_DUR = 0.3


def _camera(s, t):
    """Whip and zoom between scenes as a camera move on fully opaque frames (no fade to an empty page)."""
    sp, m = s.sp, skia.Matrix()
    tin, tout = sp.get("ptin"), sp.get("ptout")
    if tin == "whip" and t < CAM_DUR:
        m.setTranslate(600 * (1 - io(t / CAM_DUR)), 0)          # arrives from the right; never an empty frame
    elif tin == "zoom" and t < CAM_DUR:
        z = lerp(0.8, 1.0, io(t / CAM_DUR))
        m.setScale(z, z, 540, 760)
    if tout == "whip" and t > s.dur - CAM_DUR:
        k = (t - (s.dur - CAM_DUR)) / CAM_DUR
        m.setTranslate(-600 * k * k, 0)
    elif tout == "zoom" and t > s.dur - CAM_DUR:
        k = (t - (s.dur - CAM_DUR)) / CAM_DUR
        m.setScale(1 + 1.4 * k * k, 1 + 1.4 * k * k, 540, 760)
    return m


def _speed_lines(s, c, t):
    sp = s.sp
    k = 0.0
    if sp.get("ptin") == "whip" and t < CAM_DUR:
        k = 1 - t / CAM_DUR
    if sp.get("ptout") == "whip" and t > s.dur - CAM_DUR:
        k = (t - (s.dur - CAM_DUR)) / CAM_DUR
    if k > 0.02:
        for j in range(9):
            y = 300 + j * 140 + (j * 37 % 60)
            x0 = (j * 173) % 500
            c.drawLine(x0, y, x0 + 380 + 120 * (j % 3), y, stroke(K["ink2"], 4, 0.35 * k))


def _with_camera(s, c, t, draw):
    c.save()
    c.concat(_camera(s, t))
    draw()
    c.restore()
    _speed_lines(s, c, t)


def pe_intro(self, c, t):
    _with_camera(self, c, t, lambda: frame(self, c, t, False))


def pe_explain(self, c, t):
    _with_camera(self, c, t, lambda: frame(self, c, t, True))


CLOSE = [(1, "CONTAINER", "VIRTUAL MACHINE", "Shared kernel vs full OS"), (2, "DOCKER", "KUBERNETES", "Build and run vs run at scale"),
         (3, "VERTICAL", "HORIZONTAL", "Bigger server vs more servers"), (4, "LOAD BALANCER", "API GATEWAY", "Spreads traffic vs front door"),
         (5, "AUTHENTICATION", "AUTHORIZATION", "Who you are vs what's allowed"), (6, "LATENCY", "THROUGHPUT", "Trip time vs how many cars")]


def pe_close(self, c, t):
    _with_camera(self, c, t, lambda: _close(self, c, t))


def _close(self, c, t):
    cx = ctx(self)
    sway = math.sin(t * 0.7) * 9.0
    doodles(c, t, -sway * 0.6)
    t0 = cx.e("grid", -0.5)                              # the cards are on the page from the first frame
    cw, ch, gx, gy = 470.0, 196.0, 20.0, 22.0
    x0, y0 = (W - 2 * cw - gx) / 2, 322.0
    for i, (n, l, r, why) in enumerate(CLOSE):
        k = io((t - t0 - 0.09 * i) / 0.45)
        if k <= 0.01:
            continue
        col_, row = i % 2, i // 2
        x, y = x0 + col_ * (cw + gx), y0 + row * (ch + gy)
        fx_, fy_ = (-300 if col_ == 0 else W + 300), 1500 - 300 * row
        xx, yy = lerp(fx_, x, k), lerp(fy_, y, k)
        c.save()
        c.translate(xx + cw / 2, yy + ch / 2)
        c.rotate(lerp(18 if col_ else -18, (-1.2 if (i % 3 == 0) else 0.9), k))
        c.translate(-(xx + cw / 2), -(yy + ch / 2) + math.sin(t * 1.6 + i) * 2.5 * k)
        ink_rect(c, xx, yy, cw, ch, 160 + i, 1.0, K["card"], sw=4, r=16)
        c.drawCircle(xx + 36, yy + 40, 22, fill(K["ink"]))
        txt(c, str(n), xx + 36, yy + 51, 30, K["card"], 1.0, "center")
        sz = fit(l, 190, 36)
        sz = min(sz, fit(r, 190, 36))
        txt(c, l, xx + 70, yy + 54, sz, K["red"])
        txt(c, "vs", xx + 70, yy + 102, 30, K["ink2"])
        txt(c, r, xx + 120, yy + 102, sz, K["blue"])
        txt(c, why, xx + 24, yy + 160, 26, K["ink"], 1.0, rounded=False, weight="SemiBold")
        c.restore()
    cx.stick.draw(c, t)
    kinetic(c, cx.kin, t)
    hud(c, dict(self.sp, pair=7), t, self)
    _paper_transitions(self, c, t)


SCENES = {"pe_intro": pe_intro, "pe_explain": pe_explain, "pe_close": pe_close}


# ------------------------------------------------------------------ over the Blender hero shots
class _Shim:
    """Gives the shot overlay the dev-scene interface (at, w, sp, dur) on top of the 3D scene."""

    def __init__(self, ms):
        self.ms = ms
        self.sp = ms.sc.spec
        self.dur = ms.sc.dur
        self.timing, self.pad0 = ms.sc.timing, ms.sc.pad0       # Ctx's lip-flap needs the measured words
        self._pe = None

    # 2D aim names -> the 3D anchors that show the same element
    AIM3D = {"L:kernel": "ct_os", "L:apps": "ct_apps", "R:guestos": "vm_os", "R:hypervisor": "vm_hv",
             "L:image": "machine", "L:machine": "machine", "R:nodes": "cluster", "R:counter": "counter", "R:fail": "fail"}

    def anchor3d(self, name, t):
        """Frame position of a 3D anchor at time t, beside or under its label (the pointer never covers a label)."""
        a = self.ms.anchors.get(self.AIM3D.get(name, ""))
        if not a:
            return None
        f = int(clamp(t * self.ms.fps, 0, len(a) - 1))
        x, y = self.ms.place_xy(a[f][0], a[f][1])
        if name in ("L:kernel", "L:apps", "R:guestos", "R:hypervisor"):
            return x + 125, y + 4                       # the slab face right of its label: the tip never covers text
        if name in ("L:image", "L:machine"):
            return x + 150, y + 10                      # the machine's face right of "One machine"
        return x, y + 34

    def at(self, cue, default=0.0):
        if isinstance(cue, (int, float)):
            return float(cue)
        return self.ms.cue_t(cue, default)


def shot_overlay(self, c, t, f):
    """Labels in skia at the 3D anchors, plus the HUD, the kinetic text and Stick."""
    sh = getattr(self, "_pe_shim", None)
    if sh is None:
        sh = self._pe_shim = _Shim(self)
    cx = ctx(sh)
    pr = self.sc.spec["params"]["paper"]
    for lab in pr.get("labels", []):
        pts = self.anchors.get(lab["anchor"])
        if not pts:
            continue
        t0 = sh.at(lab.get("at"), 0.0)
        k = io((t - t0) / 0.35)
        t1 = sh.at(lab.get("until"), 1e9) if lab.get("until") is not None else 1e9
        k *= 1 - io((t - t1) / 0.3)
        if k <= 0.01:
            continue
        x, y = self.place_xy(pts[f - 1][0], pts[f - 1][1])
        x, y = x + lab.get("dx", 0), y + lab.get("dy", 0)
        size = lab.get("size", 34)
        w = tw(lab["text"], size) + 36
        x = clamp(x - w / 2, 62, 1018 - w)
        y = clamp(y, 330, 880)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y - size * 0.95, w, size * 1.45), 14, 14)
        c.drawRRect(rr, fill(K["card"], 0.95 * k))
        c.drawRRect(rr, stroke(lab.get("color", K["ink"]), 3.5, k))
        txt(c, lab["text"], x + 18, y + 2, size, K["ink"], k)
    for side, colr in (("L", K["red"]), ("R", K["blue"])):     # the pair's two labels stay pinned at the top
        x, y, w, h = RECT[side]
        lab = PAIRS[cx.pair][side]
        sz = fit(lab, w - 110, 50, 24)                       # fits inside its pill with 25 px each side
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 30, y - 2, w - 60, 70), 35, 35)
        c.drawRRect(rr, fill(K["card"], 0.92))
        c.drawRRect(rr, stroke(colr, 4))
        txt(c, lab, x + w / 2, y + 50, sz, colr, 1.0, "center")
    if cx.pair == 1:
        for side, fast in (("L", True), ("R", False)):
            c.save()
            x, y, w, h = RECT[side]
            c.translate(x, WATCH_Y + 66)                         # under the 3D stacks, clear of Stick's cap
            t0 = cx.e("seconds")
            if t0 < 1e8:
                a = io((t - t0 + 0.1) / 0.2)                     # on "starts": after the kernel note has gone
                frac = clamp((t - t0) / (0.9 if fast else 3.2))
                stopwatch(c, w / 2 - 80, -66, 44, frac, None, a, frac >= 1 and fast, K["red"] if fast else K["blue"])
                ka = a * (clamp((t - t0 - 0.9) / 0.2) if fast else clamp((t - t0 - 0.6) / 0.3))
                if fast:
                    txt(c, "~1 s", w / 2 - 20, -54, 30, K["ink"], ka)
                else:                                       # left of its dial: clear of the slab and Stick's cap
                    txt(c, "Boots a full OS", w / 2 - 140, -54, 30, K["ink"], ka, "right")
            c.restore()
    draw_note(cx, c, t)
    cx.stick.draw(c, t)
    kinetic(c, cx.kin, t)
    hud(c, self.sc.spec, t, sh)
    _paper_transitions(sh, c, t)
