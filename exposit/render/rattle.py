"""Rattle short scenes ("Anthropic just released its own programming language: Rattle"), dev_scene kinds rt_*, in the
claude-orange-dark template (warm black, terracotta accent, Nunito display type, JetBrains Mono code). No logos.

Pro polish (2026-12-21): every reveal is a spring with anticipation and overshoot (0.85 -> 1.06 -> 1.0), lists and words stagger
40-80 ms apart, fast moves carry ghost-copy motion blur, landings wobble, pulse and throw sparks; three parallax layers (dotted
grid, content, foreground dust) drift all the time; the camera floats (handheld), pushes on key words and shakes on every slam
and stamp; key phrases are kinetic type that lands word by word ON the spoken words; light sweeps cross the title and the seal;
a vignette and a warm colour grade sit on top.

Every action LANDS on a named beat: spec["beats"] = {name: {"word", "offset", "occurrence"}} (the land time is the measured word
start + offset; a beat must land between 0.10 s before and 0.05 s after its word: docs/plans/rattle/sync_check.py). An animation
of length d starts at land - d; staggered followers (40-80 ms apart) come after the beat. The same beats drive the sound
effects (spec["cues"]), the camera shakes (spec["slams"]) and the flashes. Key text stays between y 230 and 1530."""
from __future__ import annotations
import math
import random
import skia
from . import assets, design as D, codeblock as CB, motion2 as M2
from .design import col, clamp, lerp
from .devscenes import W, H, P, txt, tw, box, io

AMBER = "#F5B942"
CX = W / 2

RUST_SRC = """#[total]
pub fn at(&self, index: usize) -> &T
    requires { index < length self.now }
    ensures { specs.IsAt self.now index result.now }
{
    unsafe { &*self.buffer.as_ptr().add(index) }
}"""                                                     # anthropics/rattle README (Apache-2.0), Vec::at


# ------------------------------------------------------------------ timing helpers
def lt(self, name):
    """The land time (s, scene clock) of a beat."""
    return self.ms.cue_t(self.sp["beats"][name], 0.0)


def pr(self, t, name, d=0.3, delay=0.0):
    """0..1 progress of an animation of length d that lands on the beat (+ delay for staggered followers)."""
    return clamp((t - (lt(self, name) + delay - d)) / d)


def ease_o(x):
    return D.ease_out(clamp(x))


def pop_s(k):
    """Spring with anticipation and overshoot: scale 0.85 -> 1.06 -> 1.0 (a tiny settle wobble at the end)."""
    k = clamp(k)
    if k <= 0:
        return 0.85
    if k < 0.58:
        return lerp(0.85, 1.06, ease_o(k / 0.58))
    j = (k - 0.58) / 0.42
    return lerp(1.06, 1.0, io(j)) + 0.012 * math.sin(j * 13) * (1 - j)


def pop_a(k):
    return clamp(k * 3.2)


def begin_pop(c, cx, cy, k, rot=0.0):
    s = pop_s(k)
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(s, s); c.translate(-cx, -cy)


def wob(self, t, name, amp=4.0, freq=15.0, decay=6.5, delay=0.0):
    """A small decaying wobble (degrees) after a beat lands."""
    dt = t - lt(self, name) - delay
    return amp * math.sin(freq * dt) * math.exp(-decay * dt) if dt > 0 else 0.0


def pulse(self, t, name, w=0.55, delay=0.0):
    """0..1..0 once, right after the beat lands (a glow that breathes in on the landing)."""
    dt = t - lt(self, name) - delay
    return math.sin(math.pi * dt / w) if 0 < dt < w else 0.0


# ------------------------------------------------------------------ drawing helpers
def nun(c, s, x, y, size, color, a=1.0, align="left"):
    """Nunito (Black) display text."""
    if a <= 0.01 or not s:
        return 0.0
    f = skia.Font(assets.typeface("Rounded"), size)
    f.setSubpixel(True)
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    D.put_text(c, s, x, y, f, col(color, clamp(a)))
    return w


def nun_w(s, size):
    return skia.Font(assets.typeface("Rounded"), size).measureText(s)


def col_mix(a, b, k):
    ca, cb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(ca, cb))


def _stroke(color, w):
    p = D.paint(color, w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def glow(c, x, y, r, color, a):
    """A soft radial bloom, added to the picture (screen blend)."""
    if a <= 0.01:
        return
    p = skia.Paint(BlendMode=skia.BlendMode.kScreen)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [col(color, clamp(a)), col(color, 0.0)]))
    c.drawCircle(x, y, r, p)


def pill(c, cx, cy, text, color, a=1.0, size=34, pad=26, fill=None, mono=False):
    w = tw(text, size, "SemiBold", mono) + 2 * pad
    h = size + 30
    box(c, cx - w / 2, cy - h / 2, w, h, h / 2, fill or P["panel"], color, 2.5, a)
    txt(c, text, cx, cy + size * 0.36, color, a, size, "SemiBold", mono, "center")
    return w


def sparks(c, x, y, t, land, color, n=16, speed=560.0, life=0.6, seed=1, g=700.0):
    dt = t - land
    if dt < 0 or dt > life:
        return
    rnd = random.Random(seed)
    for _ in range(n):
        ang, v = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.35, 1.0) * speed
        px, py = x + math.cos(ang) * v * dt, y + math.sin(ang) * v * dt + 0.5 * g * dt * dt
        a = (1 - dt / life) ** 1.2
        r = rnd.uniform(2.0, 5.5)
        c.drawLine(px, py, px - math.cos(ang) * v * 0.035, py - math.sin(ang) * v * 0.035, _stroke(col(color, a * 0.7), r * 0.9))
        c.drawCircle(px, py, r * a + 0.8, D.paint(col("#FFFFFF" if rnd.random() < 0.25 else color, a)))


def ring(c, x, y, t, land, color, r1=320.0, dur=0.55, w=6.0, a=0.6):
    k = (t - land) / dur
    if 0 <= k < 1:
        c.drawCircle(x, y, 30 + r1 * ease_o(k), D.paint(col(color, a * (1 - k)), w * (1 - 0.6 * k)))


def stampbox(self, c, t, name, cx, cy, text, color, rot=-4.0, size=64, w=None, seed=1):
    """A rubber stamp slamming down: scale 2.1 -> 1 (ghost trail, then a tiny bounce), an impact ring, sparks, a glow pulse."""
    d = 0.30
    k = pr(self, t, name, d)
    if k <= 0:
        return
    w = w or nun_w(text, size) + 90
    h = size + 56

    def one(s, a):
        c.save(); c.translate(cx, cy); c.rotate(rot + wob(self, t, name, 2.5, 17, 7)); c.scale(s, s)
        box(c, -w / 2, -h / 2, w, h, 14, col_mix(P["bg"], color, 0.14), color, 7.0, a)
        box(c, -w / 2 + 12, -h / 2 + 12, w - 24, h - 24, 8, None, color, 2.0, a * 0.7)
        nun(c, text, 0, size * 0.36, size, color, a, "center")
        c.restore()
    dt = t - lt(self, name)
    s_now = lerp(2.1, 1.0, ease_o(k)) if k < 1 else 1.0 + 0.045 * math.sin(dt * 24) * math.exp(-dt * 9)
    if k < 1:
        for g in range(4, 0, -1):                               # motion-blur ghosts: where the stamp was a moment ago
            one(lerp(2.1, 1.0, ease_o(max(0.0, k - 0.07 * g))), 0.10 * (1 - g / 5) * clamp(k * 4))
    glow(c, cx, cy, 420, color, 0.22 * pulse(self, t, name, 0.6))
    one(s_now, pop_a(k))
    ring(c, cx, cy, t, lt(self, name), color, 380, 0.55, 8.0)
    sparks(c, cx, cy, t, lt(self, name), color, 18, 620, 0.6, seed)


def tick_icon(c, cx, cy, r, color, k, a=1.0):
    """A check mark drawn on inside a circle."""
    c.drawCircle(cx, cy, r, D.paint(col(color, a * 0.18)))
    c.drawCircle(cx, cy, r, D.paint(col(color, a), 4.0))
    p = skia.Path()
    p.moveTo(cx - r * 0.45, cy + r * 0.02); p.lineTo(cx - r * 0.12, cy + r * 0.38); p.lineTo(cx + r * 0.5, cy - r * 0.34)
    c.drawPath(M2.draw_on(p, k), _stroke(col(color, a), 6.0))


def token_row(c, x, y, seed, w_total, a=1.0, h=14, trail=0.0):
    """A code-like line: coloured rounded bars (no readable text). trail > 0 adds vertical motion-blur copies above it."""
    rnd = random.Random(seed)
    cols = (P["acc"], P["bright"], P["text2"], "#7FB77E", "#E8C9A0", P["text2"])
    xx = x + rnd.choice((0, 0, 24, 48))
    bars = []
    while xx < x + w_total:
        wd = min(rnd.uniform(26, 120), x + w_total - xx)
        bars.append((xx, wd, rnd.choice(cols)))
        xx += wd + rnd.uniform(10, 22)
    for g, ga in (((2, 0.10), (1, 0.22), (0, 1.0)) if trail > 0 else ((0, 1.0),)):
        for bx, bw, bc in bars:
            c.drawRoundRect(skia.Rect.MakeXYWH(bx, y - g * trail, bw, h), 5, 5, D.paint(col(bc, a * ga)))


def kinetic(self, c, t, items, cx, y, size, color, hot=(), hot_color=None, gap=0.36, a=1.0):
    """Kinetic type: each word pops in ON its spoken beat (spring, ghost copies while it travels); the hot word lands bigger
    and brighter and settles to its size. items: [(text, beat)]."""
    ws = [nun_w(x, size) for x, _ in items]
    sp_ = size * gap
    total = sum(ws) + sp_ * (len(items) - 1)
    x = cx - total / 2
    for (word, beat), w_ in zip(items, ws):
        k = pr(self, t, beat, 0.26)
        if k > 0:
            hotw = word in hot
            dt = t - lt(self, beat)
            emph = (1.0 + 0.12 * math.exp(-max(0.0, dt) * 5.0)) if hotw else 1.0
            s = pop_s(k) * emph
            yy = y + (1 - ease_o(k)) * 46
            colr = hot_color if (hotw and hot_color) else color
            mx, my = x + w_ / 2, yy - size * 0.32
            c.save(); c.translate(mx, my); c.scale(s, s); c.translate(-mx, -my)
            if k < 1:
                for g in (2, 1):
                    nun(c, word, x, yy - g * 12, size, colr, 0.16 * a * (1 - g / 3))
            nun(c, word, x, yy, size, colr, a * pop_a(k))
            c.restore()
        x += w_ + sp_


def sweep_in(c, path, bounds, t, t0, dur=0.7, a=0.8):
    """A diagonal light band crossing a shape (clipped to it)."""
    k = (t - t0) / dur
    if not 0 <= k <= 1:
        return
    x0, y0, x1, y1 = bounds
    xb = lerp(x0 - 160, x1 + 160, io(k))
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    p = skia.Paint(BlendMode=skia.BlendMode.kPlus)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(xb - 90, y0), skia.Point(xb + 90, y1)],
                                               [col("#FFFFFF", 0.0), col("#FFE9D6", a), col("#FFFFFF", 0.0)]))
    c.drawRect(skia.Rect.MakeLTRB(x0 - 10, y0 - 10, x1 + 10, y1 + 10), p)
    c.restore()


# ------------------------------------------------------------------ the 3 parallax layers, camera, shake, overlay
def far_layer(self, c, t, z, fx, fy):
    """Back layer: a dotted grid and big soft embers that drift slowly and move less than the content when the camera pushes."""
    c.save()
    s = z ** -0.5
    c.translate(fx, fy); c.scale(s, s); c.translate(-fx, -fy)
    dp = D.paint(col(P["text2"], 0.10))
    ox, oy = (t * 9) % 90, (t * 5) % 90
    for i in range(-1, 14):
        for j in range(-1, 24):
            c.drawCircle(i * 90 + ox, j * 90 + oy, 2.2, dp)
    rnd = random.Random(12)
    for i in range(6):
        x = (rnd.uniform(0, W) + t * rnd.uniform(-9, 9)) % W
        y = (rnd.uniform(0, H) + t * rnd.uniform(-7, 7)) % H
        glow(c, x, y, rnd.uniform(220, 380), P["acc"], 0.045)
    c.restore()


def near_layer(self, c, t, z, fx, fy):
    """Front layer: light dust and a few out-of-focus bokeh discs that move faster than the content."""
    c.save()
    s = z ** 0.5
    c.translate(fx, fy); c.scale(s, s); c.translate(-fx, -fy)
    rnd = random.Random(33)
    for i in range(26):
        x0, y0, v = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(18, 60)
        r = rnd.uniform(1.6, 4.2)
        x = (x0 + 24 * math.sin(t * 0.5 + i)) % W
        y = (y0 - v * t) % H
        c.drawCircle(x, y, r, D.paint(col("#FFE3CF", 0.22 + 0.12 * math.sin(t * 2 + i))))
    bk = D.blur(D.paint(col(P["bright"], 0.10)), 9.0)
    for i in range(4):
        x0, y0, v = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(25, 55)
        c.drawCircle((x0 + 30 * math.sin(t * 0.3 + i)) % W, (y0 - v * t) % H, rnd.uniform(30, 60), bk)
    c.restore()


def layered(fn):
    def run(self, c, t):
        z, fx, fy = getattr(self, "cam", (1.0, CX, 900.0))
        far_layer(self, c, t, z, fx, fy)
        fn(self, c, t)
        near_layer(self, c, t, z, fx, fy)
    return run


def handheld(self, t, z, fx, fy):
    """A subtle handheld float and a settle-in on arrival (the picture is already clear on frame 1)."""
    z *= lerp(1.05, 1.0, io(t / 0.55)) * (1 + 0.004 * math.sin(0.6 * t))
    fx += 5 * math.sin(0.9 * t) + 2.5 * math.sin(2.3 * t + 1.0)
    fy += 4 * math.sin(0.7 * t + 2.0) + 2.0 * math.sin(1.9 * t)
    return z, fx, fy


def shake(self, t):
    """A short camera shake after every slam and stamp: spec["slams"] = [{"beat", "amp"}]."""
    ox = oy = 0.0
    for s_ in self.sp.get("slams", []):
        dt = t - lt(self, s_["beat"])
        if 0 < dt < 0.34:
            a = s_.get("amp", 10.0) * (1 - dt / 0.34) ** 2
            ox += a * math.sin(dt * 96); oy += a * math.cos(dt * 79)
    return ox, oy


def overlay(self, c, t):
    """Screen-space finish: an impact flash, the warm colour grade and a vignette."""
    for s_ in self.sp.get("slams", []):
        dt = t - lt(self, s_["beat"])
        if 0 <= dt < 0.14:
            c.drawRect(skia.Rect.MakeWH(W, H), D.paint(col("#FFE9D6", 0.20 * (s_.get("amp", 10) / 14) * (1 - dt / 0.14))))
    g = skia.Paint(BlendMode=skia.BlendMode.kSoftLight)
    g.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [col("#F0A07E", 0.16), col("#D97757", 0.02), col("#7A3B22", 0.16)]))
    c.drawRect(skia.Rect.MakeWH(W, H), g)
    v = skia.Paint()
    v.setShader(skia.GradientShader.MakeRadial(skia.Point(CX, 940), 1180, [col("#000000", 0.0), col("#000000", 0.0), col("#000000", 0.55)], [0.0, 0.52, 1.0]))
    c.drawRect(skia.Rect.MakeWH(W, H), v)


# ------------------------------------------------------------------ S1  hook
def slam_text(c, text, cx, cy, size, color, k, ghosts=True, split=True):
    """Big type slamming in: scale 2.4 -> 1 with a bounce, ghost-copy motion blur and a chromatic edge while it travels."""
    if k <= 0:
        return
    s = lerp(2.4, 1.0, ease_o(k)) if k < 1 else 1.0
    a = clamp(k * 5)

    def one(s_, al, dx=0.0, colr=color):
        c.save(); c.translate(cx + dx, cy); c.scale(s_, s_)
        nun(c, text, 0, size * 0.34, size, colr, al, "center")
        c.restore()
    if ghosts and k < 1:
        for g in range(5, 0, -1):
            one(lerp(2.4, 1.0, ease_o(max(0.0, k - 0.05 * g))), 0.16 * (1 - g / 6) * a)
    if split:
        sp_ = 11 if k < 1 else 0.0
        if sp_:
            one(s, 0.5 * a, -sp_, "#FF4B3A")
            one(s, 0.5 * a, sp_, "#3DD6D0")
    one(s, a)


@layered
def rt_hook(self, c, t):
    rnd = random.Random(5)                                           # backdrop: code rain
    for i in range(11):
        x = 40 + i * (W - 80) / 10
        sp_, off = rnd.uniform(70, 190), rnd.uniform(0, 600)
        for j in range(26):
            y = ((j * 78 + t * sp_ + off) % 2100) - 120
            token_row(c, x - 36, y, i * 100 + j, 78, 0.13 * (0.4 + 0.6 * ((j * 7 + i) % 5) / 4), 10, trail=9)
    glow(c, CX, 900, 760, P["acc"], 0.16)
    # 1) the hit on frame 1: ANTHROPIC slams, then shrinks to a tag as the code window opens
    ka = pr(self, t, "anth", 0.22)
    shr = io(pr(self, t, "shrink", 0.55))
    if ka > 0:
        size = lerp(138, 46, shr) * (1 + 0.05 * clamp((t - lt(self, "anth")) / 1.3))      # a slow push-in while it holds
        cy = lerp(840, 470, shr)
        slam_text(c, "ANTHROPIC", CX, cy, size, P["acc"], ka if shr < 0.02 else 1.0, ghosts=shr < 0.02)
        if shr < 0.5:
            ring(c, CX, 840, t, lt(self, "anth"), P["acc"], 520, 0.6, 9.0, 0.7)
            sparks(c, CX, 840, t, lt(self, "anth"), P["bright"], 24, 700, 0.6, 3)
        w_ = nun_w("ANTHROPIC", size)
        c.drawRect(skia.Rect.MakeXYWH(CX - w_ / 2 * shr, cy + 25 + 20 * (1 - shr), w_ * shr, 4), D.paint(col(P["acc"], shr)))
    # 2) a code window types a first program, and collapses on the slam
    slam_k = lt(self, "slam")
    if t < slam_k:
        wk = pr(self, t, "win", 0.4)
        out = io((t - (slam_k - 0.2)) / 0.2)
        a = pop_a(wk) * (1 - out)
        if a > 0.01:
            x, y, w_, h_ = 70, 600, 940, 560
            begin_pop(c, CX, y + h_ / 2, wk)
            box(c, x, y, w_, h_, 22, "#131211", P["border"], 2.0, a, True)
            for i, cc in enumerate(("#E5604D", "#F5B942", "#7FB77E")):
                c.drawCircle(x + 40 + i * 34, y + 38, 10, D.paint(col(cc, a)))
            txt(c, "main.rt", x + w_ / 2, y + 48, P["text2"], a, 30, "Regular", True, "center")
            lines = ["// a new programming language", "fn main() {", '    println!("hello, rattle");', "}"]
            code = CB.Code("\n".join(lines), "rust", x + 40, y + 90, 36, 1.6, False)
            CB.draw(c, code, t, lt(self, "win") - 0.9, 20, a=a, panel=False)
            c.restore()
    # 3) RATTLE slams: ghost trail, chromatic split, shockwave, sparks, then a light sweep across the title
    ks = pr(self, t, "slam", 0.30)
    if ks > 0:
        glow(c, CX, 900, 620, P["acc"], 0.30 * pulse(self, t, "slam", 0.9))
        slam_text(c, "RATTLE", CX, 900, 205, P["text"], ks)
        ring(c, CX, 900, t, slam_k, P["acc"], 760, 0.7, 10.0, 0.7)
        ring(c, CX, 900, t, slam_k + 0.08, P["bright"], 520, 0.55, 5.0, 0.5)
        sparks(c, CX, 900, t, slam_k, P["bright"], 34, 900, 0.75, 8)
        if ks >= 1.0:
            f = skia.Font(assets.typeface("Rounded"), 205)
            wd = f.measureText("RATTLE")
            path = M2.text_path("RATTLE", f, CX - wd / 2, 900 + 205 * 0.34)
            sweep_in(c, path, (CX - wd / 2, 760, CX + wd / 2, 960), t, slam_k + 0.25, 0.8)
    # 4) the subtitle word by word (70 ms apart), then the licence pill
    words = ["a", "new", "language", "from", "Anthropic"]
    x = CX - (sum(nun_w(w, 54) for w in words) + 54 * 0.3 * 4) / 2
    for i, w in enumerate(words):
        k = pr(self, t, "sub", 0.28, i * 0.07)
        if k > 0:
            nun(c, w, x, 1095 + (1 - ease_o(k)) * 38, 54, P["bright"], pop_a(k))
        x += nun_w(w, 54) + 54 * 0.3
    sk = pr(self, t, "sub", 0.3, 0.42)
    if sk > 0:
        begin_pop(c, CX, 1250, sk)
        pill(c, CX, 1250, "open source · Apache 2.0", P["text2"], pop_a(sk) * 0.9, 32)
        c.restore()
        c.drawRect(skia.Rect.MakeXYWH(CX - 330 * ease_o(sk), 1132, 660 * ease_o(sk), 3), D.paint(col(P["acc"], 0.8 * pop_a(sk))))


# ------------------------------------------------------------------ S2  problem: the flood, nobody can review it
@layered
def rt_problem(self, c, t):
    slam = pr(self, t, "who", 0.3)
    flood_a = lerp(1.0, 0.30, io(slam))
    rnd = random.Random(9)                                           # columns join one by one; falling rows drag a blur trail
    for i in range(12):
        t_on = 0.10 + i * 0.16
        if t < t_on:
            continue
        x = 40 + i * 83
        sp_, off = rnd.uniform(520, 900), rnd.uniform(0, 400)
        k_on = clamp((t - t_on) / 0.35)
        for j in range(20):
            y = ((j * 105 + (t - t_on) * sp_ + off) % 2100) - 160
            token_row(c, x, y, i * 31 + j, 70, 0.9 * flood_a * k_on, 14, trail=22)
    bury = io((t - (lt(self, "who") - 0.2)) / 1.4)
    px, py = 270, 1380
    c.save(); c.translate(px, py + 3 * math.sin(t * 4.0) * (1 - bury))      # the reviewer nervously bobs until buried
    c.drawCircle(0, -86, 20, D.paint(col(P["text"], 0.95)))
    c.drawRoundRect(skia.Rect.MakeXYWH(-22, -62, 44, 68), 14, 14, D.paint(col(P["text"], 0.95)))
    mg = D.paint(col(P["bright"], 1.0), 6.0)
    c.drawCircle(46, -40, 17, mg); c.drawLine(58, -28, 76, -8, mg)
    c.restore()
    if bury > 0:
        pts = [(i, py + 40 - 330 * bury * (0.55 + 0.45 * math.sin(i * 0.011 + 1.0)) * math.exp(-((i - 270) / 520) ** 2)) for i in range(-20, 1110, 20)]
        hill = skia.Path(); hill.moveTo(-20, py + 120)
        for x_, y_ in pts:
            hill.lineTo(x_, y_)
        hill.lineTo(1100, py + 120); hill.close()
        c.drawPath(hill, D.paint(col("#1E1C1A", 0.96 * bury)))
        edge = skia.Path(); edge.moveTo(*pts[0])
        for x_, y_ in pts[1:]:
            edge.lineTo(x_, y_)
        c.drawPath(edge, D.paint(col(P["acc"], 0.55 * bury), 3.0))
        for j in range(16):
            xx = 120 + (j * 59) % 340
            yy = py + 18 - 280 * bury * (0.6 + 0.4 * math.cos(j)) * math.exp(-((xx - 270) / 300) ** 2)
            token_row(c, xx - 30, yy, 400 + j, 90, 0.85 * bury, 12)
    if slam > 0:                                                     # the card pops on 'who'; words land on who / checks / it
        w_ = nun_w("who checks it?", 112) + 100
        begin_pop(c, CX, 640, slam, wob(self, t, "who", 1.6, 14, 6))
        glow(c, CX, 640, 520, P["acc"], 0.20 * pulse(self, t, "who", 0.7))
        box(c, CX - w_ / 2, 640 - 105, w_, 210, 30, "#171615", P["acc"], 5.0, pop_a(slam), True)
        c.restore()
        kinetic(self, c, t, [("who", "who"), ("checks", "checks"), ("it?", "it")], CX, 678, 112, P["text"], hot=("who", "checks", "it?"),
                hot_color=P["bright"])
        sparks(c, CX, 640, t, lt(self, "who"), P["bright"], 14, 520, 0.5, 4)
    mk = pr(self, t, "meter", 0.35)                                  # reviewing by hand: fills at reading speed, then the code keeps coming
    if mk > 0:
        x0, y0, w_ = 120, 930, 840
        begin_pop(c, CX, y0 + 20, mk)
        txt(c, "reviewing by hand", x0, y0 - 20, P["text2"], pop_a(mk), 34, "SemiBold")
        box(c, x0, y0, w_, 46, 23, "#1E1C1A", P["border"], 2.0, pop_a(mk))
        fill = clamp((t - lt(self, "meter")) / max(0.1, lt(self, "scale") - lt(self, "meter") - 0.1))
        c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, max(10, (w_ - 12) * 0.26 * io(fill)), 34), 17, 17, D.paint(col(P["ok"], pop_a(mk))))
        race = io((t - lt(self, "race")) / max(0.1, lt(self, "scale") - lt(self, "race")))
        if race > 0:
            c.save(); c.clipRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, w_ - 12, 34))
            for g in (2, 1, 0):                                         # a red bar racing past the end, with a trail
                rw = (w_ - 12) * (0.26 + 0.9 * max(0.0, race - 0.04 * g))
                c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, rw, 34), 17, 17, D.paint(col(P["bad"], 0.9 if g == 0 else 0.25)))
            c.restore()
            if race > 0.95:
                txt(c, "OVERFLOW", x0 + w_ - 10, y0 + 90, P["bad"], 1.0, 34, "SemiBold", True, "right")
        c.restore()
    stampbox(self, c, t, "scale", CX, 1130, "DOESN'T SCALE", P["bad"], -3.0, 70, seed=6)


# ------------------------------------------------------------------ S3  contract, the proof chain
def _code(self):
    if getattr(self, "_rt_code", None) is None:
        code = CB.Code(RUST_SRC, "rust", 0, 0, 30, 1.45, False)
        for tk in code.tokens:
            if tk["text"] == "requires":
                tk["color"] = 0xFFF0A07E
            elif tk["text"] == "ensures":
                tk["color"] = 0xFF7FB77E
        self._rt_code = code
    return self._rt_code


NODES = [(CX, 740, "Rattle source", "frontend"), (CX, 930, "MIR", "intermediate representation"),
         (CX, 1120, "x86 machine code", "the bytes"), (CX, 1310, "CPU", "your processor")]
NODE_BEATS = ["verify", "mir", "x86", "cpu"]


@layered
def rt_contract(self, c, t):
    code = _code(self)
    sh = io(pr(self, t, "proof", 0.55))
    s = lerp(1.0, 0.64, sh)
    cw_ = 936.0
    x0, y0 = lerp(48.0, (W - cw_ * s) / 2, sh), lerp(560.0, 330.0, sh)
    ca = pr(self, t, "code", 0.4)
    for i, (label, cx_, colr, sz) in enumerate((("Rust-like", 330, P["bright"], 36), ("dependently typed", 640, P["text2"], 32))):
        rk = pr(self, t, "rust", 0.3, i * 0.07)                      # chips pop on the word, 70 ms apart
        if rk > 0 and sh < 0.6:
            begin_pop(c, cx_, 470, rk)
            pill(c, cx_, 470, label, colr, pop_a(rk) * (1 - sh / 0.6), sz)
            c.restore()
    # the code card: pops in, types itself, then morphs (shrinks and rises) into the head of the proof chain
    c.save(); c.translate(x0, y0); c.scale(s, s)
    code.x, code.y = 0, 0
    pn = code.rect()
    c.save()
    if ca < 1:
        c.translate(pn.centerX(), pn.centerY()); c.scale(pop_s(ca), pop_s(ca)); c.translate(-pn.centerX(), -pn.centerY())
    c.drawRoundRect(pn, 16, 16, D.paint(col("#1B1A19", pop_a(ca))))
    c.drawRoundRect(pn, 16, 16, D.paint(col(P["border"], pop_a(ca)), 2.0))
    if sh < 0.2 and ca >= 1.0:                                           # a soft scan light keeps travelling down the card while it types
        sy_ = ((t - lt(self, "code")) % 1.3) / 1.3 * pn.height()
        sp2 = skia.Paint(BlendMode=skia.BlendMode.kPlus)
        sp2.setShader(skia.GradientShader.MakeLinear([skia.Point(0, sy_ - 70), skia.Point(0, sy_ + 70)],
                                                     [col("#FFFFFF", 0.0), col(P["bright"], 0.10), col("#FFFFFF", 0.0)]))
        c.drawRoundRect(pn, 16, 16, sp2)
    nk, pk = pr(self, t, "needs", 0.3), pr(self, t, "promises", 0.3)
    for ln, k, cc in ((3, nk, P["bright"]), (4, pk, P["ok"])):           # highlight bars sweep in from the left
        if k > 0:
            hh = skia.Rect.MakeXYWH(-24, (ln - 0.78) * code.lh, pn.width() * ease_o(k), code.lh)
            c.drawRect(hh, D.paint(col(cc, 0.20 * pop_a(k))))
            c.drawRect(skia.Rect.MakeXYWH(-24, (ln - 0.78) * code.lh, 6, code.lh), D.paint(col(cc, pop_a(k))))
    focus = {3} if pk <= 0 and nk > 0 else ({4} if pk > 0 else None)
    fk = nk if pk <= 0 else pk
    if sh > 0.5:
        focus, fk = None, 0
    CB.draw(c, code, t, lt(self, "code") - 0.2, 42, focus=focus, focus_k=fk, a=pop_a(ca), panel=False)
    c.restore()
    c.restore()
    for nm, ln, cc in (("needs", 3, P["bright"]), ("promises", 4, P["ok"])):
        pl = pulse(self, t, nm, 0.6)
        if pl > 0 and sh < 0.5:
            glow(c, x0 + 400 * s, y0 + (ln - 0.28) * code.lh * s, 360, cc, 0.22 * pl)
    ex = 1 - io((t - (lt(self, "proof") - 0.4)) / 0.4)
    ck = pr(self, t, "contract", 0.3)
    if ck > 0 and ex > 0:
        begin_pop(c, CX, 960, ck)
        nun(c, "CONTRACT", CX, 975, 54, P["acc"], pop_a(ck) * ex, "center")
        c.restore()
    # kinetic "what it NEEDS / what it PROMISES": the words land on the spoken words
    for key, y, items, sub, cc in (("needs", 1010, [("what", "what0"), ("it", "it0"), ("needs", "needs")], "requires: callers must prove the index is in range", P["bright"]),
                                   ("promises", 1160, [("what", "what1"), ("it", "it1"), ("promises", "promises")], "ensures: the result is the item at that index", P["ok"])):
        k = pr(self, t, items[0][1], 0.3)
        if k > 0 and ex > 0:
            a = pop_a(k) * ex
            begin_pop(c, CX, y + 60, k)
            box(c, 70, y, 940, 120, 20, "#171615", cc, 3.0, a, True)
            c.restore()
            kinetic(self, c, t, items, 290, y + 52, 44, P["text"], hot=(key,), hot_color=cc, a=ex)
            kn = pr(self, t, key, 0.3)
            if kn > 0:
                txt(c, sub, 110, y + 98, P["text2"], pop_a(kn) * ex, 30, "Regular")
    # --- the proof chain (draw-on) with a green check travelling down it
    ck_t = [lt(self, b) for b in NODE_BEATS]
    seg_t = [(lt(self, "verify") - 0.15, lt(self, "mir")), (lt(self, "down"), lt(self, "x86")), (lt(self, "x86") + 0.05, lt(self, "cpu"))]
    for i in range(3):
        a0, a1 = NODES[i], NODES[i + 1]
        k = clamp((t - seg_t[i][0]) / max(0.1, seg_t[i][1] - seg_t[i][0]))
        if k > 0:
            p = skia.Path(); p.moveTo(CX, a0[1] + 55); p.lineTo(CX, a1[1] - 55)
            c.drawPath(p, D.paint(col(P["border"], 1.0), 6.0))
            colr = AMBER if i == 0 else P["ok"]
            c.drawPath(M2.draw_on(p, io(k)), _stroke(col(colr, 1.0), 6.0))
            if io(k) > 0.95:
                ay = a1[1] - 56
                ap = skia.Path(); ap.moveTo(CX - 14, ay - 18); ap.lineTo(CX, ay); ap.lineTo(CX + 14, ay - 18)
                c.drawPath(ap, _stroke(col(colr, 1.0), 6.0))
    appear = pr(self, t, "proof", 0.5)
    for i, (nx, ny, head, sub) in enumerate(NODES):
        k = appear if i == 0 else clamp((t - (seg_t[i - 1][0] - 0.1)) / 0.35)
        if k <= 0:
            continue
        reached = t >= ck_t[i]
        begin_pop(c, CX, ny, k, wob(self, t, NODE_BEATS[i], 1.4, 16, 7) if reached else 0.0)
        a = pop_a(k)
        box(c, CX - 300, ny - 55, 600, 110, 22, "#171615", P["ok"] if reached else P["border"], 4.0 if reached else 2.5, a, True)
        if reached:
            glow(c, CX, ny, 380, P["ok"], 0.14 * a + 0.20 * pulse(self, t, NODE_BEATS[i], 0.6))
        nun(c, head, CX - 260, ny + 4, 44, P["text"], a)
        txt(c, sub, CX - 260, ny + 44, P["text2"], a, 30, "Regular")
        if reached:
            tick_icon(c, CX + 235, ny, 30, P["ok"], clamp((t - ck_t[i]) / 0.3), a)
        c.restore()
    lk = pr(self, t, "verify", 0.35, 0.05)                           # amber: the frontend is trusted, not proved
    if lk > 0 and appear > 0.5:
        ly = (NODES[0][1] + 55 + NODES[1][1] - 55) / 2
        w_ = tw("trusted (not proved)", 32, "SemiBold") + 50
        begin_pop(c, CX + 40 + w_ / 2, ly, lk)
        glow(c, CX + 40 + w_ / 2, ly, 200, AMBER, 0.20 * pulse(self, t, "verify", 0.7, 0.05))
        box(c, CX + 40, ly - 31, w_, 62, 31, "#2A2013", AMBER, 3.0, pop_a(lk))
        txt(c, "trusted (not proved)", CX + 65, ly + 11, AMBER, pop_a(lk), 32, "SemiBold")
        c.restore()
    ak = pr(self, t, "checker", 0.3)
    if ak > 0:
        begin_pop(c, CX, 610, ak)
        pill(c, CX, 610, "AnTT proof checker", P["ok"], pop_a(ak), 32)
        c.restore()
    if t >= ck_t[0] - 0.2:                                           # the travelling check mark, with a glowing trail
        kmark = None
        for i in range(3):
            if ck_t[i] <= t < ck_t[i + 1]:
                span = ck_t[i + 1] - ck_t[i]
                kmark = (CX - 370, lerp(NODES[i][1], NODES[i + 1][1], io((t - ck_t[i]) / span)))
                for g in range(1, 5):
                    yy = lerp(NODES[i][1], NODES[i + 1][1], io(max(0.0, (t - ck_t[i]) / span - 0.05 * g)))
                    c.drawCircle(CX - 370, yy, 30 - 4 * g, D.paint(col(P["ok"], 0.12 * (1 - g / 5))))
        if t >= ck_t[3]:
            kmark = (CX - 370, NODES[3][1])
        if kmark:
            glow(c, kmark[0], kmark[1], 90, P["ok"], 0.55)
            tick_icon(c, kmark[0], kmark[1], 34, P["ok"], 1.0, 1.0)
    kinetic(self, c, t, [("down", "down"), ("to", "to"), ("the", "the"), ("x86", "x86"), ("machine", "machine"), ("code", "code2")],
            CX, 1478, 52, P["text"], hot=("machine", "code"), hot_color=P["ok"], gap=0.34)
    fk2 = pr(self, t, "cpu", 0.4, 0.5)
    if fk2 > 0:
        txt(c, "proofs end at a formal model of x86 + Linux", CX, 1518, P["text2"], pop_a(fk2), 30, "Regular", False, "center")
    rp = pulse(self, t, "runs", 0.9)                                 # the CPU lights up on "runs." (the outgoing zoom dives into it)
    if rp > 0:
        glow(c, CX, NODES[3][1], 560, P["ok"], 0.45 * rp)


# ------------------------------------------------------------------ S4  built for AI, skills
@layered
def rt_ai(self, c, t):
    ak = pr(self, t, "ai", 0.35)
    cx, cy = CX, 560.0
    ok_ = pr(self, t, "built", 0.5)                                   # "a world where AI writes most code": a ring of code orbits the spot
    if ok_ > 0:
        rnd_ = random.Random(2)
        for i in range(34):
            ang = i / 34 * 2 * math.pi + t * (0.9 + 0.4 * (i % 3))
            rad = (230 + 40 * (i % 4)) * (0.4 + 0.6 * ease_o(ok_)) * (1 + 0.15 * ak)
            x_, y_ = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad * 0.62
            a_ = 0.8 * ok_ * (1 - 0.55 * ak)
            token_row(c, x_ - 26, y_, 700 + i, 52, a_, 9, trail=0)
    if ak > 0:
        glow(c, cx, cy, 340, P["acc"], 0.20 * pop_a(ak) + 0.25 * pulse(self, t, "ai", 0.7))
        begin_pop(c, cx, cy, ak, wob(self, t, "ai", 3.0, 15, 6))
        box(c, -120 + cx, -120 + cy, 240, 240, 52, "#1B1A19", P["acc"], 5.0, pop_a(ak), True)
        nun(c, "AI", cx, cy + 40, 120, P["acc"], pop_a(ak), "center")
        c.restore()
        ring(c, cx, cy, t, lt(self, "ai"), P["acc"], 300, 0.6, 6.0, 0.5)
        sparks(c, cx, cy, t, lt(self, "ai"), P["bright"], 14, 480, 0.55, 2)
    t0, ws = lt(self, "writes"), lt(self, "skill0") - 0.25
    if t > t0 - 0.2:                                                 # code cards pour out, with motion-blur ghosts
        rnd = random.Random(4)
        for j in range(70):
            tj = t0 + j * 0.04
            if t < tj:
                break
            k = (t - tj) / 2.0
            if k > 1:
                continue
            x = cx + rnd.uniform(-440, 440) * ease_o(clamp(k * 1.3))
            y = cy + 170 + 800 * k * k * 0.8 + 380 * k
            fade = (1 - clamp((t - (ws - 0.5)) / 0.4)) * min(1.0, k * 6) * (1 - clamp((k - 0.75) / 0.25))
            if fade <= 0:
                continue
            sz = rnd.uniform(0.9, 1.35)
            for g in (3, 2, 1):
                box(c, x - 80 * sz, y - 38 * sz - g * 26 * k, 160 * sz, 76 * sz, 12, "#1E1C1A", None, 0, fade * 0.07)
            box(c, x - 80 * sz, y - 38 * sz, 160 * sz, 76 * sz, 12, "#1E1C1A", P["acc"] if j % 5 == 0 else P["border"], 1.8, fade)
            token_row(c, x - 64 * sz, y - 14 * sz, j, 128 * sz, fade * 0.9, 11)
    mk = pr(self, t, "most", 0.3)
    if mk > 0:
        txt(c, "AI writes most code", CX, 770, P["text2"], pop_a(mk) * (1 - clamp((t - (ws - 0.4)) / 0.4)), 38, "SemiBold", False, "center")
    for i, wd in enumerate(("AGENT", "SKILLS")):                      # 80 ms apart
        k = pr(self, t, "ships", 0.3, i * 0.08)
        if k > 0:
            nun(c, wd, CX - 150 + i * 190, 905 + (1 - ease_o(k)) * 30, 50, P["bright"], pop_a(k), "center")
    for i, name in enumerate(("rattle", "antt")):
        kn = f"skill{i}"
        k = pr(self, t, kn, 0.35)
        if k <= 0:
            continue
        x, y = 70 + i * 480, 960
        pth = skia.Path(); pth.moveTo(cx, cy + 125); pth.cubicTo(cx, 760, x + 205, 800, x + 205, y)
        c.drawPath(M2.draw_on(pth, io(k)), D.paint(col(P["acc"], 0.6), 3.0))
        begin_pop(c, x + 205, y + 95, k, wob(self, t, kn, 2.2, 15, 6))
        glow(c, x + 205, y + 95, 300, P["acc"], 0.20 * pulse(self, t, kn, 0.6))
        box(c, x, y, 410, 190, 22, "#171615", P["acc"], 3.0, pop_a(k), True)
        nun(c, name, x + 40, y + 88, 66, P["text"], pop_a(k))
        txt(c, "SKILL.md", x + 40, y + 140, P["text2"], pop_a(k), 32, "Regular", True)
        c.drawRoundRect(skia.Rect.MakeXYWH(x + 300, y + 30, 80, 80), 18, 18, D.paint(col(P["acc"], 0.15 * pop_a(k))))
        txt(c, "{ }", x + 340, y + 84, P["bright"], pop_a(k), 40, "SemiBold", True, "center")
        c.restore()
        sparks(c, x + 205, y, t, lt(self, kn), P["bright"], 10, 380, 0.5, 20 + i)
    hp = pr(self, t, "help", 0.3)
    if hp > 0 and t < lt(self, "proof") + 1.5:
        begin_pop(c, CX, 1190, hp)
        pill(c, CX, 1190, "AI helps with both", P["acc"], pop_a(hp), 34)
        c.restore()
    for i, (key, label, cc, x) in enumerate((("code", "code", P["bright"], 70), ("proof", "proof", P["ok"], 560))):
        k = pr(self, t, key, 0.35)
        if k <= 0:
            continue
        y, a_ = 1260, pop_a(k)
        ar = skia.Path(); ar.moveTo(x + 215, 1215); ar.lineTo(x + 215, y - 8)
        c.drawPath(M2.draw_on(ar, io(k)), D.paint(col(cc, 0.7 * a_), 4.0))
        begin_pop(c, x + 215, y + 95, k, wob(self, t, key, 2.5, 15, 6))
        glow(c, x + 215, y + 95, 320, cc, 0.22 * pulse(self, t, key, 0.6))
        box(c, x, y, 430, 190, 22, "#171615", cc, 3.5, a_, True)
        nun(c, label, x + 40, y + 90, 62, cc, a_)
        if i == 0:
            token_row(c, x + 40, y + 120, 77, 330, a_ * 0.9, 14)
            token_row(c, x + 40, y + 148, 78, 250, a_ * 0.9, 14)
        else:
            tick_icon(c, x + 350, y + 95, 40, P["ok"], io(clamp((t - lt(self, "proof")) / 0.35)), a_)
            token_row(c, x + 40, y + 120, 79, 200, a_ * 0.9, 14)
        c.restore()
        sparks(c, x + 215, y, t, lt(self, key), cc, 10, 380, 0.5, 30 + i)


# ------------------------------------------------------------------ S5  speed
@layered
def rt_speed(self, c, t):
    y = 560.0
    for i, (label, x, cc) in enumerate((("edit", 250, P["bright"]), ("binary", 830, P["ok"]))):
        k = pr(self, t, "edit", 0.32, i * 0.08)                      # staggered 80 ms
        if k > 0:
            begin_pop(c, x, y, k, wob(self, t, "edit", 2.5, 15, 6, i * 0.08))
            box(c, x - 150, y - 60, 300, 120, 26, "#171615", cc, 3.5, pop_a(k), True)
            nun(c, label, x, y + 20, 56, cc, pop_a(k), "center")
            c.restore()
    ek = pr(self, t, "edit", 0.3, 0.16)
    if ek > 0:
        p = skia.Path(); p.moveTo(420, y); p.lineTo(660, y)
        c.drawPath(M2.draw_on(p, io(ek)), _stroke(col(P["acc"], 1.0), 6.0))
        if ek > 0.9:
            ap = skia.Path(); ap.moveTo(640, y - 18); ap.lineTo(662, y); ap.lineTo(640, y + 18)
            c.drawPath(ap, _stroke(col(P["acc"], 1.0), 6.0))
    sk = pr(self, t, "watch", 0.45)
    cx, cy, r = CX, 985.0, 270.0
    t_run, t_snap = lt(self, "run"), lt(self, "tenth")
    if sk > 0:
        begin_pop(c, cx, cy, sk)
        glow(c, cx, cy, r + 220, P["acc"], 0.16 * pop_a(sk) + 0.2 * pulse(self, t, "tenth", 0.8))
        c.save(); c.translate(cx, cy)
        c.drawRoundRect(skia.Rect.MakeXYWH(-34, -r - 62, 68, 40), 10, 10, D.paint(col(P["text2"], pop_a(sk))))
        c.drawCircle(0, 0, r + 14, D.paint(col("#1B1A19", pop_a(sk))))
        c.drawCircle(0, 0, r + 14, D.paint(col(P["border"], pop_a(sk)), 6.0))
        for i in range(40):                                          # tick marks stagger in around the dial (12 ms apart)
            kt = clamp((t - (lt(self, "watch") - 0.3 + i * 0.012)) / 0.2)
            if kt <= 0:
                continue
            a = math.radians(i * 9 - 90)
            major = i % 4 == 0
            r0 = r - (34 if major else 18)
            c.drawLine(math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * (r - 4), math.sin(a) * (r - 4),
                       D.paint(col(P["text"] if major else P["text2"], (1.0 if major else 0.6) * kt), 4.0 if major else 2.0))
        am = math.radians(36 - 90)
        c.drawLine(math.cos(am) * (r - 60), math.sin(am) * (r - 60), math.cos(am) * (r + 6), math.sin(am) * (r + 6), D.paint(col(P["acc"], 1.0), 8.0))
        run_ang = lambda tt: ((tt - t_run) * 640.0) % 360 if tt > t_run else 0.0
        if t < t_snap - 0.12:
            ang = run_ang(t)
            hands = [(ang - 14 * g, 0.22 / g) for g in (1, 2, 3, 4)] if t > t_run else []         # motion-blurred spin
        else:
            kk = clamp((t - (t_snap - 0.12)) / 0.12)
            if kk < 1:
                ang = lerp(run_ang(t_snap - 0.12), 360 + 36, io(kk)); hands = [(ang - 22 * g, 0.2 / g) for g in (1, 2, 3)]
            else:
                over = clamp((t - t_snap) / 0.5)
                ang = 36 + 9 * math.sin(over * 16) * (1 - over) ** 1.5; hands = []
        for hang, ha in hands:
            hh = math.radians(hang - 90)
            c.drawLine(0, 0, math.cos(hh) * (r - 50), math.sin(hh) * (r - 50), _stroke(col(P["bright"], ha), 10.0))
        ah = math.radians(ang - 90)
        c.drawLine(0, 0, math.cos(ah) * (r - 50), math.sin(ah) * (r - 50), _stroke(col(P["bright"], 1.0), 10.0))
        c.drawCircle(0, 0, 18, D.paint(col(P["bright"], 1.0)))
        glow(c, math.cos(ah) * (r - 50), math.sin(ah) * (r - 50), 70, P["bright"], 0.5)
        c.restore()
        c.restore()
        ring(c, cx, cy, t, t_snap, P["acc"], 420, 0.6, 8.0, 0.6)
        sparks(c, cx + math.cos(am) * (r - 50), cy + math.sin(am) * (r - 50), t, t_snap, P["bright"], 18, 520, 0.6, 7)
    dk = pr(self, t, "tenth", 0.25)                                  # the readout counts up to 0.10 and pops
    if dk > 0:
        v = 0.10 * ease_o(clamp((t - (t_snap - 0.25)) / 0.25))
        begin_pop(c, CX, 1450, dk)
        txt(c, f"{v:.2f} s", CX, 1480, P["text"], pop_a(dk), 90, "Bold", True, "center")
        c.restore()
    gk = pr(self, t, "goal", 0.3)
    if gk > 0:
        w_ = tw("goal: <100 ms (incremental)", 34, "SemiBold") + 70
        begin_pop(c, CX, 1330, gk)
        box(c, CX - w_ / 2, 1290, w_, 78, 39, "#2A1A13", P["acc"], 3.0, pop_a(gk))
        txt(c, "goal: <100 ms (incremental)", CX, 1342, P["bright"], pop_a(gk), 34, "SemiBold", False, "center")
        c.restore()


# ------------------------------------------------------------------ S6  the catch: stamps
@layered
def rt_catch(self, c, t):
    hk = pr(self, t, "catch", 0.3)
    word = "THE CATCH"
    x = CX - nun_w(word, 84) / 2
    for i, ch in enumerate(word):                                    # letter by letter, 45 ms apart
        k = pr(self, t, "catch", 0.26, i * 0.045)
        wd = nun_w(ch, 84)
        if k > 0 and ch != " ":
            c.save(); c.translate(x + wd / 2, 380); c.scale(pop_s(k), pop_s(k)); c.translate(-(x + wd / 2), -380)
            nun(c, ch, x, 400 + (1 - ease_o(k)) * 40, 84, P["bad"], pop_a(k))
            c.restore()
        x += wd
    if hk > 0:
        c.drawRect(skia.Rect.MakeXYWH(CX - 250 * ease_o(hk), 428, 500 * ease_o(hk), 5), D.paint(col(P["bad"], pop_a(hk))))
    stamps = (("st0", "RESEARCH PREVIEW", AMBER, 3.0), ("st1", "NOT MAINTAINED", P["bad"], -3.0), ("st2", "NOT AUDITED", P["bad"], 2.0),
              ("st3", "x86 LINUX ONLY", AMBER, -2.5), ("st4", "NOT FOR PRODUCTION", P["bad"], 3.5))
    for i, (nm, text, cc, rot) in enumerate(stamps):
        stampbox(self, c, t, nm, CX + (-30 if i % 2 else 30), 600 + i * 215, text, cc, rot, 62 if len(text) < 17 else 56, w=900, seed=10 + i)


# ------------------------------------------------------------------ S7  the question
@layered
def rt_question(self, c, t):
    kk = pr(self, t, "card", 0.4)
    cy = 700.0
    if kk > 0:
        begin_pop(c, CX, cy, kk, wob(self, t, "card", 1.8, 14, 6))
        box(c, CX - 400, cy - 190, 800, 380, 30, "#171615", P["border"], 3.0, pop_a(kk), True)
        txt(c, "AI-written code", CX - 330, cy - 110, P["text2"], pop_a(kk), 36, "SemiBold")
        for j in range(6):                                             # lines of code stagger in, 50 ms apart
            kl = pr(self, t, "card", 0.25, 0.05 + j * 0.05)
            token_row(c, CX - 330, cy - 60 + j * 38, 300 + j, (660 - (j % 3) * 120) * ease_o(kl), pop_a(kl) * 0.9, 14)
        if kk >= 1.0:
            sy_ = ((t - lt(self, "card")) % 1.1) / 1.1 * 380
            sp2 = skia.Paint(BlendMode=skia.BlendMode.kPlus)
            sp2.setShader(skia.GradientShader.MakeLinear([skia.Point(0, cy - 190 + sy_ - 60), skia.Point(0, cy - 190 + sy_ + 60)],
                                                         [col("#FFFFFF", 0.0), col(P["bright"], 0.12), col("#FFFFFF", 0.0)]))
            c.drawRoundRect(skia.Rect.MakeXYWH(CX - 400, cy - 190, 800, 380), 30, 30, sp2)
        c.restore()
    sk = pr(self, t, "seal", 0.32)
    if sk > 0:
        sx, sy = CX + 230, cy + 130
        dt = t - lt(self, "seal")
        glow(c, sx, sy, 380, P["ok"], 0.32 * pop_a(sk) + 0.3 * pulse(self, t, "seal", 0.8))
        sc_ = lerp(2.2, 1.0, ease_o(sk)) * (1 if sk < 1 else 1 + 0.05 * math.sin(dt * 22) * math.exp(-dt * 8))
        c.save(); c.translate(sx, sy); c.rotate(-8 + wob(self, t, "seal", 4, 14, 6)); c.scale(sc_, sc_)
        c.drawCircle(0, 0, 130, D.paint(col("#10190F", pop_a(sk))))
        c.drawCircle(0, 0, 130, D.paint(col(P["ok"], pop_a(sk)), 9.0))
        c.drawCircle(0, 0, 108, D.paint(col(P["ok"], pop_a(sk) * 0.6), 2.5))
        tick_icon(c, 0, -20, 52, P["ok"], io(clamp(dt / 0.4)), pop_a(sk))
        nun(c, "PROVED", 0, 78, 40, P["ok"], pop_a(sk), "center")
        if sk >= 1.0:
            cp = skia.Path(); cp.addCircle(0, 0, 130)
            sweep_in(c, cp, (-130, -130, 130, 130), t, lt(self, "seal") + 0.2, 0.7, 0.7)
        c.restore()
        ring(c, sx, sy, t, lt(self, "seal"), P["ok"], 360, 0.6, 8.0, 0.6)
        sparks(c, sx, sy, t, lt(self, "seal"), P["ok"], 22, 620, 0.7, 5)
    for nm, label, cc, x in (("yes", "YES", P["ok"], 300), ("no", "NO", P["bad"], 780)):
        k = pr(self, t, nm, 0.3)
        if k <= 0:
            continue
        idle = 1 + 0.03 * math.sin((t - lt(self, nm)) * 6) if k >= 1 else 1.0
        glow(c, x, 1230, 340, cc, 0.22 * pulse(self, t, nm, 0.7))
        c.save(); c.translate(x, 1230); c.rotate(wob(self, t, nm, 3, 15, 6)); c.scale(pop_s(k) * idle, pop_s(k) * idle)
        box(c, -190, -95, 380, 190, 40, col_mix(P["bg"], cc, 0.16), cc, 6.0, pop_a(k), True)
        nun(c, label, 0, 36, 100, cc, pop_a(k), "center")
        c.restore()
        sparks(c, x, 1230, t, lt(self, nm), cc, 12, 420, 0.5, 40)


SCENES = dict(rt_hook=rt_hook, rt_problem=rt_problem, rt_contract=rt_contract, rt_ai=rt_ai, rt_speed=rt_speed,
              rt_catch=rt_catch, rt_question=rt_question)
