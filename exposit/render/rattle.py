"""Rattle short scenes ("Anthropic just released its own programming language: Rattle"), dev_scene kinds rt_*, in the
claude-orange-dark template (warm black, terracotta accent, Nunito display type, JetBrains Mono code). No logos.

Every action LANDS on a named beat: spec["beats"] = {name: {"word", "offset", "occurrence"}} (the land time is the
measured word start + offset; a beat must land between 0.10 s before and 0.05 s after its word: docs/plans/rattle/sync_check.py).
An animation of length d starts at land - d. The same beats drive the sound effects (spec["cues"]). Bound onto devscenes.Scene.
Key text stays between y 230 and 1530 (the platforms' UI keeps the rest)."""
from __future__ import annotations
import math
import random
import skia
from . import assets, design as D, codeblock as CB, motion2 as M2
from .design import col, clamp, lerp, spring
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


# ------------------------------------------------------------------ helpers
def lt(self, name):
    """The land time (s, scene clock) of a beat."""
    return self.ms.cue_t(self.sp["beats"][name], 0.0)


def pr(self, t, name, d=0.3):
    """0..1 progress of an animation of length d that lands on the beat."""
    return clamp((t - (lt(self, name) - d)) / d)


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


def pill(c, cx, cy, text, color, a=1.0, size=34, pad=26, fill=None, mono=False):
    w = tw(text, size, "SemiBold", mono) + 2 * pad
    h = size + 30
    box(c, cx - w / 2, cy - h / 2, w, h, h / 2, fill or P["panel"], color, 2.5, a)
    txt(c, text, cx, cy + size * 0.36, color, a, size, "SemiBold", mono, "center")
    return w


def stampbox(c, cx, cy, text, color, k, rot=-4.0, size=64, w=None):
    """A rubber stamp slamming down: scale 1.9 -> 1 with a small overshoot, tilted, double border."""
    if k <= 0:
        return
    s = lerp(1.9, 1.0, spring(clamp(k / 0.85), 1.1)) if k < 0.85 else 1.0
    w = w or nun_w(text, size) + 90
    h = size + 56
    c.save()
    c.translate(cx, cy); c.rotate(rot); c.scale(s, s)
    a = clamp(k * 3)
    box(c, -w / 2, -h / 2, w, h, 14, col_mix(P["bg"], color, 0.12), color, 7.0, a)
    box(c, -w / 2 + 12, -h / 2 + 12, w - 24, h - 24, 8, None, color, 2.0, a * 0.7)
    nun(c, text, 0, size * 0.36, size, color, a, "center")
    c.restore()
    if 0.8 < k < 1.0:                                   # an impact ring where it lands
        kk = (k - 0.8) / 0.2
        c.drawCircle(cx, cy, 40 + 260 * kk, D.paint(col(color, 0.35 * (1 - kk)), 4.0))


def col_mix(a, b, k):
    ca, cb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(ca, cb))


def tick_icon(c, cx, cy, r, color, k, a=1.0):
    """A check mark drawn on inside a circle."""
    c.drawCircle(cx, cy, r, D.paint(col(color, a * 0.18)))
    c.drawCircle(cx, cy, r, D.paint(col(color, a), 4.0))
    p = skia.Path()
    p.moveTo(cx - r * 0.45, cy + r * 0.02); p.lineTo(cx - r * 0.12, cy + r * 0.38); p.lineTo(cx + r * 0.5, cy - r * 0.34)
    c.drawPath(M2.draw_on(p, k), _stroke(col(color, a), 6.0))


def _stroke(color, w):
    p = D.paint(color, w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def glow(c, x, y, r, color, a):
    p = skia.Paint()
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [col(color, a), col(color, 0.0)]))
    c.drawCircle(x, y, r, p)


def token_row(c, x, y, seed, w_total, a=1.0, h=14):
    """A code-like line: coloured rounded bars (no readable text)."""
    rnd = random.Random(seed)
    cols = (P["acc"], P["bright"], P["text2"], "#7FB77E", "#E8C9A0", P["text2"])
    xx = x + rnd.choice((0, 0, 24, 48))
    while xx < x + w_total:
        wd = rnd.uniform(26, 120)
        wd = min(wd, x + w_total - xx)
        c.drawRoundRect(skia.Rect.MakeXYWH(xx, y, wd, h), 5, 5, D.paint(col(rnd.choice(cols), a)))
        xx += wd + rnd.uniform(10, 22)


def rain(c, t, a=0.16, seed=5, n=11):
    """Faint code columns drifting down (the background of the hook)."""
    rnd = random.Random(seed)
    for i in range(n):
        x = 40 + i * (W - 80) / (n - 1)
        sp = rnd.uniform(60, 160)
        off = rnd.uniform(0, 600)
        for j in range(26):
            y = ((j * 78 + t * sp + off) % 2100) - 120
            token_row(c, x - 36, y, i * 100 + j, 78, a * (0.4 + 0.6 * ((j * 7 + i) % 5) / 4), 10)


# ------------------------------------------------------------------ S1  hook
def rt_hook(self, c, t):
    rain(c, t, 0.13)
    glow(c, CX, 900, 700, P["acc"], 0.10)
    kk = pr(self, t, "kick", 0.4)
    nun(c, "ANTHROPIC", CX, 470, 46, P["acc"], io(kk), "center")
    c.drawRect(skia.Rect.MakeXYWH(CX - 200 * io(kk), 495, 400 * io(kk), 4), D.paint(col(P["acc"], io(kk))))
    slam = pr(self, t, "slam", 0.30)
    # before the slam: a code window types a first program
    if lt(self, "slam") - t > 0.0:
        wk = io(pr(self, t, "win", 0.5))
        out = io((t - (lt(self, "slam") - 0.18)) / 0.18)
        a = wk * (1 - out)
        if a > 0.01:
            x, y, w_, h_ = 70, 600, 940, 560
            box(c, x, y, w_, h_, 22, "#131211", P["border"], 2.0, a, True)
            for i, cc in enumerate(("#E5604D", "#F5B942", "#7FB77E")):
                c.drawCircle(x + 40 + i * 34, y + 38, 10, D.paint(col(cc, a)))
            txt(c, "main.rt", x + w_ / 2, y + 48, P["text2"], a, 30, "Regular", True, "center")
            lines = ["// a new programming language", "fn main() {", '    println!("hello, rattle");', "}"]
            code = CB.Code("\n".join(lines), "rust", x + 40, y + 90, 36, 1.6, False)
            CB.draw(c, code, t, lt(self, "win") - 0.9, 20, a=a, panel=False)
    if slam > 0:
        k = spring(slam, 1.2)
        s = lerp(2.6, 1.0, k)
        fy = 900.0
        for dx, tint in ((-9, "#FF3B3B"), (9, "#3DD6D0")) if slam < 0.999 or t < lt(self, "slam") + 0.22 else ():
            c.save(); c.translate(CX + dx, fy); c.scale(s, s)
            nun(c, "RATTLE", 0, 70, 205, tint, 0.55 * (1 - slam * 0.4), "center")
            c.restore()
        c.save(); c.translate(CX, fy); c.scale(s, s)
        nun(c, "RATTLE", 0, 70, 205, P["text"], clamp(slam * 4), "center")
        c.restore()
        if slam >= 1.0:                                   # shockwave
            kk2 = clamp((t - lt(self, "slam")) / 0.5)
            if kk2 < 1:
                c.drawCircle(CX, fy, 80 + 700 * ease_o(kk2), D.paint(col(P["acc"], 0.5 * (1 - kk2)), 6.0))
    sk = io(pr(self, t, "sub", 0.45))
    if sk > 0:
        nun(c, "a new language from Anthropic", CX, 1090 + (1 - sk) * 30, 54, P["bright"], sk, "center")
        c.drawRect(skia.Rect.MakeXYWH(CX - 330 * sk, 1130, 660 * sk, 3), D.paint(col(P["acc"], 0.8 * sk)))
        pill(c, CX, 1250, "open source · Apache 2.0", P["text2"], sk * 0.9, 32)


def ease_o(x):
    return D.ease_out(clamp(x))


# ------------------------------------------------------------------ S2  problem: the flood, nobody can review it
def rt_problem(self, c, t):
    slam = io(pr(self, t, "who", 0.3))
    flood_a = lerp(1.0, 0.32, slam)
    # --- the code flood: streams of code lines pour down; more columns join as the line goes on
    cols_n = 12
    rnd = random.Random(9)
    for i in range(cols_n):
        t_on = 0.10 + i * 0.16
        if t < t_on:
            continue
        x = 40 + i * 83
        sp = rnd.uniform(520, 900)
        off = rnd.uniform(0, 400)
        k_on = clamp((t - t_on) / 0.35)
        for j in range(20):
            y = ((j * 105 + (t - t_on) * sp + off) % 2100) - 160
            if y > 1250 and False:
                continue
            token_row(c, x, y, i * 31 + j, 70, 0.9 * flood_a * k_on, 14)
    # --- the reviewer (a tiny human with a magnifier) and the pile that buries them
    bury = io((t - (lt(self, "who") - 0.2)) / 1.4)
    px, py = 270, 1380
    hs = lerp(1.0, 0.0, 0.0)
    c.save(); c.translate(px, py)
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
    # --- "who checks it?"
    if slam > 0:
        k = spring(clamp(pr(self, t, "who", 0.3)), 1.1)
        s = lerp(1.4, 1.0, k)
        c.save(); c.translate(CX, 640); c.scale(s, s)
        w_ = nun_w("who checks it?", 112) + 100
        box(c, -w_ / 2, -105, w_, 210, 30, "#171615", P["acc"], 5.0, clamp(slam * 2), True)
        nun(c, "who checks it?", 0, 38, 112, P["text"], clamp(slam * 2), "center")
        c.restore()
    # --- a human review meter: fills at the speed of reading, then the code keeps coming
    mk = io(pr(self, t, "meter", 0.4))
    if mk > 0:
        x0, y0, w_ = 120, 930, 840
        txt(c, "reviewing by hand", x0, y0 - 20, P["text2"], mk, 34, "SemiBold")
        box(c, x0, y0, w_, 46, 23, "#1E1C1A", P["border"], 2.0, mk)
        fill = clamp((t - lt(self, "meter")) / max(0.1, lt(self, "scale") - lt(self, "meter") - 0.1))
        fw = (w_ - 12) * 0.26 * io(fill)
        c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, max(10, fw), 34), 17, 17, D.paint(col(P["ok"], mk)))
        # code arrives faster than it can be read: a red bar races past the end
        race = io((t - lt(self, "race")) / max(0.1, lt(self, "scale") - lt(self, "race")))
        if race > 0:
            rw = (w_ - 12) * (0.26 + 0.9 * race)
            c.save(); c.clipRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, w_ - 12, 34))
            c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 6, rw, 34), 17, 17, D.paint(col(P["bad"], 0.9)))
            c.restore()
            if race > 0.95:
                txt(c, "OVERFLOW", x0 + w_ - 10, y0 + 90, P["bad"], 1.0, 34, "SemiBold", True, "right")
    sk = pr(self, t, "scale", 0.3)
    if sk > 0:
        stampbox(c, CX, 1130, "DOESN'T SCALE", P["bad"], sk, -3.0, 70)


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


def rt_contract(self, c, t):
    code = _code(self)
    nodes = [(CX, 760, "Rattle source", "frontend"), (CX, 960, "MIR", "intermediate representation"),
             (CX, 1160, "x86 machine code", "the bytes"), (CX, 1360, "CPU", "your processor")]
    # --- the code card: top-left to the top when the proof starts
    sh = io(pr(self, t, "proof", 0.55))
    s = lerp(1.0, 0.64, sh)
    cw_ = 936.0
    x0 = lerp(48.0, (W - cw_ * s) / 2, sh)
    y0 = lerp(560.0, 330.0, sh)
    ca = io(pr(self, t, "code", 0.4))
    # label chips above the card
    rk = io(pr(self, t, "rust", 0.3))
    if rk > 0 and sh < 0.6:
        pill(c, 330, 470, "Rust-like", P["bright"], rk * (1 - sh / 0.6), 36)
        pill(c, 640, 470, "dependently typed", P["text2"], rk * (1 - sh / 0.6), 32)
    c.save(); c.translate(x0, y0); c.scale(s, s)
    code.x, code.y = 0, 0
    # contract highlights (tint under the text)
    pn = code.rect()
    c.drawRoundRect(pn, 16, 16, D.paint(col("#1B1A19", ca)))
    c.drawRoundRect(pn, 16, 16, D.paint(col(P["border"], ca), 2.0))
    nk, pk = io(pr(self, t, "needs", 0.3)), io(pr(self, t, "promises", 0.3))
    for ln, k, cc in ((3, nk, P["bright"]), (4, pk, P["ok"])):
        if k > 0:
            r = skia.Rect.MakeXYWH(-24, (ln - 0.78) * code.lh, pn.width(), code.lh)
            c.drawRect(r, D.paint(col(cc, 0.20 * k)))
            c.drawRect(skia.Rect.MakeXYWH(-24, (ln - 0.78) * code.lh, 6, code.lh), D.paint(col(cc, k)))
    focus = {3} if pk <= 0 and nk > 0 else ({4} if pk > 0 else None)
    fk = nk if pk <= 0 else pk
    if sh > 0.5:
        focus, fk = None, 0
    CB.draw(c, code, t, lt(self, "code") - 0.2, 42, focus=focus, focus_k=fk, a=ca, panel=False)
    c.restore()
    # --- CONTRACT chip + the two callouts
    ck = io(pr(self, t, "contract", 0.3))
    ex = 1 - io((t - (lt(self, "proof") - 0.4)) / 0.4)
    if ck > 0 and ex > 0:
        nun(c, "CONTRACT", CX, 975, 54, P["acc"], ck * ex, "center")
    for k, y, head, sub, cc in ((nk, 1010, "NEEDS  ·  requires", "callers must prove the index is in range", P["bright"]),
                                (pk, 1160, "PROMISES  ·  ensures", "the result is the item at that index", P["ok"])):
        if k > 0 and ex > 0:
            a = k * ex
            xo = (1 - k) * 60
            box(c, 70 + xo, y, 940, 120, 20, "#171615", cc, 3.0, a, True)
            nun(c, head, 110 + xo, y + 52, 42, cc, a)
            txt(c, sub, 110 + xo, y + 98, P["text"], a, 32, "Regular")
    # --- the proof chain (draw-on), with a green check travelling down it
    ck_t = {"n0": lt(self, "verify"), "n1": lt(self, "mir"), "n2": lt(self, "x86"), "n3": lt(self, "cpu")}
    appear = io(pr(self, t, "proof", 0.5))
    chain_start = lt(self, "verify")
    # links: 0->1 draws 'verify'..'mir'; 1->2 draws 'down'..'x86'; 2->3 draws 'x86'..'cpu'
    seg_t = [(lt(self, "verify") - 0.15, lt(self, "mir")), (lt(self, "down"), lt(self, "x86")), (lt(self, "x86") + 0.05, lt(self, "cpu"))]
    node_a = []
    for i, (nx, ny, head, sub) in enumerate(nodes):
        na = clamp(appear * 1.0) if t >= lt(self, "proof") - 0.3 else 0.0
        if i >= 1:
            na = io((t - (seg_t[i - 1][0] - 0.1)) / 0.3)
        node_a.append(na)
    for i in range(3):
        a0, a1 = nodes[i], nodes[i + 1]
        k = clamp((t - seg_t[i][0]) / max(0.1, seg_t[i][1] - seg_t[i][0]))
        if k > 0:
            p = skia.Path(); p.moveTo(CX, a0[1] + 55); p.lineTo(CX, a1[1] - 55)
            c.drawPath(p, D.paint(col(P["border"], 1.0), 6.0))
            c.drawPath(M2.draw_on(p, io(k)), _stroke(col(AMBER if i == 0 else P["ok"], 1.0), 6.0))
            if io(k) > 0.95:                                         # arrow head
                ay = a1[1] - 56
                ap = skia.Path(); ap.moveTo(CX - 14, ay - 18); ap.lineTo(CX, ay); ap.lineTo(CX + 14, ay - 18)
                c.drawPath(ap, _stroke(col(AMBER if i == 0 else P["ok"], 1.0), 6.0))
    for i, (nx, ny, head, sub) in enumerate(nodes):
        a = node_a[i]
        if a <= 0:
            continue
        reached = t >= ck_t[f"n{i}"]
        stroke_c = P["ok"] if reached else P["border"]
        box(c, CX - 300, ny - 55, 600, 110, 22, "#171615", stroke_c, 4.0 if reached else 2.5, a, True)
        if reached:
            glow(c, CX, ny, 330, P["ok"], 0.10 * a)
        nun(c, head, CX - 260, ny + 4, 44, P["text"], a)
        txt(c, sub, CX - 260, ny + 44, P["text2"], a, 30, "Regular")
        if reached:
            kk = clamp((t - ck_t[f"n{i}"]) / 0.3)
            tick_icon(c, CX + 235, ny, 30, P["ok"], kk, a)
    # amber label on the first link: the frontend is trusted, not proved
    lk = io((t - (lt(self, "verify") - 0.1)) / 0.35)
    if lk > 0 and appear > 0.5:
        ly = (nodes[0][1] + 55 + nodes[1][1] - 55) / 2
        w_ = tw("trusted (not proved)", 32, "SemiBold") + 50
        box(c, CX + 40 + (1 - lk) * 40, ly - 31, w_, 62, 31, "#2A2013", AMBER, 3.0, lk)
        txt(c, "trusted (not proved)", CX + 65 + (1 - lk) * 40, ly + 11, AMBER, lk, 32, "SemiBold")
    # AnTT chip: the proof checker that rides with the check mark
    ak = io(pr(self, t, "checker", 0.3))
    if ak > 0:
        pill(c, CX, 610, "AnTT proof checker", P["ok"], ak, 32, mono=False)
    # the travelling check mark
    pts = [(CX - 370, nodes[0][1])]
    kmark = None
    times = [ck_t["n0"], ck_t["n1"], ck_t["n2"], ck_t["n3"]]
    if t >= times[0] - 0.2:
        for i in range(3):
            if times[i] <= t < times[i + 1]:
                k = io((t - times[i]) / (times[i + 1] - times[i]))
                kmark = (CX - 370, lerp(nodes[i][1], nodes[i + 1][1], k))
        if t >= times[3]:
            kmark = (CX - 370, nodes[3][1])
        if kmark:
            glow(c, kmark[0], kmark[1], 70, P["ok"], 0.5)
            tick_icon(c, kmark[0], kmark[1], 34, P["ok"], 1.0, 1.0)
    # footnote: where the proofs stop
    fk2 = io((t - (lt(self, "cpu") + 0.1)) / 0.4)
    if fk2 > 0:
        txt(c, "proofs end at a formal model of x86 + Linux", CX, 1475, P["text2"], fk2, 32, "Regular", False, "center")


# ------------------------------------------------------------------ S4  built for AI, skills
def rt_ai(self, c, t):
    ak = spring(clamp(pr(self, t, "ai", 0.35)), 1.4)
    cx, cy = CX, 560.0
    if ak > 0:
        glow(c, cx, cy, 260, P["acc"], 0.18 * ak)
        c.save(); c.translate(cx, cy); c.scale(ak, ak)
        box(c, -120, -120, 240, 240, 52, "#1B1A19", P["acc"], 5.0, 1.0, True)
        nun(c, "AI", 0, 40, 120, P["acc"], 1.0, "center")
        c.restore()
    # --- code cards pour out of the model: "writes most code"
    t0 = lt(self, "writes")
    ws = lt(self, "skill0") - 0.25
    if t > t0 - 0.2:
        rnd = random.Random(4)
        for j in range(64):
            tj = t0 + j * 0.04
            if t < tj:
                break
            k = (t - tj) / 2.0
            if k > 1:
                continue
            x = cx + rnd.uniform(-440, 440) * io(clamp(k * 1.3))
            y = cy + 170 + 800 * k * k * 0.8 + 380 * k
            fade = (1 - clamp((t - (ws - 0.5)) / 0.4)) * min(1.0, k * 6) * (1 - clamp((k - 0.75) / 0.25))
            if fade <= 0:
                continue
            sz = rnd.uniform(0.9, 1.35)
            box(c, x - 80 * sz, y - 38 * sz, 160 * sz, 76 * sz, 12, "#1E1C1A", P["acc"] if j % 5 == 0 else P["border"], 1.8, fade)
            token_row(c, x - 64 * sz, y - 14 * sz, j, 128 * sz, fade * 0.9, 11)
    txt(c, "AI writes most code", CX, 770, P["text2"], io(pr(self, t, "most", 0.3)) * (1 - clamp((t - (ws - 0.4)) / 0.4)), 38, "SemiBold", False, "center")
    # --- two skills
    hk = io(pr(self, t, "ships", 0.35))
    if hk > 0:
        nun(c, "AGENT SKILLS", CX, 905 + (1 - hk) * 20, 50, P["bright"], hk, "center")
    for i, (name, nb) in enumerate((("rattle", "skills"), ("antt", "skills"))):
        k = spring(clamp(pr(self, t, f"skill{i}", 0.35)), 1.2)
        if k <= 0:
            continue
        x = 70 + i * 480
        y = 960 + (1 - k) * 90
        # connector from the AI chip
        p = skia.Path(); p.moveTo(cx, cy + 125); p.cubicTo(cx, 760, x + 205, 800, x + 205, y)
        c.drawPath(M2.draw_on(p, io(k)), D.paint(col(P["acc"], 0.6), 3.0))
        box(c, x, y, 410, 190, 22, "#171615", P["acc"], 3.0, clamp(k * 2), True)
        nun(c, name, x + 40, y + 88, 66, P["text"], clamp(k * 2))
        txt(c, "SKILL.md", x + 40, y + 140, P["text2"], clamp(k * 2), 32, "Regular", True)
        c.drawRoundRect(skia.Rect.MakeXYWH(x + 300, y + 30, 80, 80), 18, 18, D.paint(col(P["acc"], 0.15 * clamp(k * 2))))
        txt(c, "{ }", x + 340, y + 84, P["bright"], clamp(k * 2), 40, "SemiBold", True, "center")
    # --- code AND proof come out of the model
    for i, (key, label, cc, x) in enumerate((("code", "code", P["bright"], 70), ("proof", "proof", P["ok"], 560))):
        k = spring(clamp(pr(self, t, key, 0.35)), 1.2)
        if k <= 0:
            continue
        y = 1260 + (1 - k) * 70
        a_ = clamp(k * 2)
        ar = skia.Path(); ar.moveTo(x + 215, 1215); ar.lineTo(x + 215, y - 8)
        c.drawPath(M2.draw_on(ar, io(k)), D.paint(col(cc, 0.7 * a_), 4.0))
        box(c, x, y, 430, 190, 22, "#171615", cc, 3.5, clamp(k * 2), True)
        nun(c, label, x + 40, y + 90, 62, cc, clamp(k * 2))
        if i == 0:
            token_row(c, x + 40, y + 120, 77, 330, clamp(k * 2) * 0.9, 14)
            token_row(c, x + 40, y + 148, 78, 250, clamp(k * 2) * 0.9, 14)
        else:
            tick_icon(c, x + 350, y + 95, 40, P["ok"], io(clamp((t - lt(self, "proof")) / 0.35)), clamp(k * 2))
            token_row(c, x + 40, y + 120, 79, 200, clamp(k * 2) * 0.9, 14)
    hp = io(pr(self, t, "help", 0.3))
    if hp > 0 and t < lt(self, "proof") + 1.5:
        pill(c, CX, 1190, "AI helps with both", P["acc"], hp, 34)


# ------------------------------------------------------------------ S5  speed
def rt_speed(self, c, t):
    # edit -> binary, the loop the goal is about
    ek = io(pr(self, t, "edit", 0.3))
    y = 560.0
    for i, (label, x, cc) in enumerate((("edit", 250, P["bright"]), ("binary", 830, P["ok"]))):
        a = ek
        box(c, x - 150, y - 60, 300, 120, 26, "#171615", cc, 3.5, a, True)
        nun(c, label, x, y + 20, 56, cc, a, "center")
    p = skia.Path(); p.moveTo(420, y); p.lineTo(660, y)
    c.drawPath(M2.draw_on(p, ek), _stroke(col(P["acc"], 1.0), 6.0))
    ap = skia.Path(); ap.moveTo(640, y - 18); ap.lineTo(662, y); ap.lineTo(640, y + 18)
    if ek > 0.9:
        c.drawPath(ap, _stroke(col(P["acc"], 1.0), 6.0))
    # a stopwatch: the hand races round, then snaps to a tenth of a second
    sk = spring(clamp(pr(self, t, "watch", 0.45)), 1.2)
    cx, cy, r = CX, 985.0, 270.0
    if sk > 0:
        c.save(); c.translate(cx, cy); c.scale(sk, sk)
        glow(c, 0, 0, r + 150, P["acc"], 0.12)
        c.drawRoundRect(skia.Rect.MakeXYWH(-34, -r - 62, 68, 40), 10, 10, D.paint(col(P["text2"], 1.0)))
        c.drawCircle(0, 0, r + 14, D.paint(col("#1B1A19", 1.0)))
        c.drawCircle(0, 0, r + 14, D.paint(col(P["border"], 1.0), 6.0))
        for i in range(40):
            a = math.radians(i * 9 - 90)
            major = i % 4 == 0
            r0 = r - (34 if major else 18)
            c.drawLine(math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * (r - 4), math.sin(a) * (r - 4),
                       D.paint(col(P["text"] if major else P["text2"], 1.0 if major else 0.6), 4.0 if major else 2.0))
        # the 0.1 s mark (36 degrees)
        am = math.radians(36 - 90)
        c.drawLine(math.cos(am) * (r - 60), math.sin(am) * (r - 60), math.cos(am) * (r + 6), math.sin(am) * (r + 6), D.paint(col(P["acc"], 1.0), 8.0))
        # hand: full turns while "rebuild your code", then a snap to 36 degrees
        t_run, t_snap = lt(self, "run"), lt(self, "tenth")
        if t < t_snap - 0.12:
            ang = ((t - t_run) * 520.0) % 360 if t > t_run else 0.0
        else:
            kk = clamp((t - (t_snap - 0.12)) / 0.12)
            ang = lerp(((t_snap - 0.12 - t_run) * 520.0) % 360 if t_snap - 0.12 > t_run else 0.0, 360 + 36, io(kk)) if kk < 1 else 36 + 360 * 0
            if kk >= 1:
                over = clamp((t - t_snap) / 0.35)
                ang = 36 + 7 * math.sin(over * 14) * (1 - over)
        ah = math.radians(ang - 90)
        c.drawLine(0, 0, math.cos(ah) * (r - 50), math.sin(ah) * (r - 50), _stroke(col(P["bright"], 1.0), 10.0))
        c.drawCircle(0, 0, 18, D.paint(col(P["bright"], 1.0)))
        c.restore()
    # readout + the honest label
    dk = io(pr(self, t, "tenth", 0.25))
    if dk > 0:
        txt(c, "0.1 s", CX, 1480, P["text"], dk, 90, "Bold", True, "center")
    gk = io(pr(self, t, "goal", 0.3))
    if gk > 0:
        w_ = tw("goal: <100 ms (incremental)", 34, "SemiBold") + 70
        box(c, CX - w_ / 2, 1330 - 40 + (1 - gk) * 20, w_, 78, 39, "#2A1A13", P["acc"], 3.0, gk)
        txt(c, "goal: <100 ms (incremental)", CX, 1330 + 12 + (1 - gk) * 20, P["bright"], gk, 34, "SemiBold", False, "center")


# ------------------------------------------------------------------ S6  the catch: stamps
def rt_catch(self, c, t):
    hk = io(pr(self, t, "catch", 0.3))
    nun(c, "THE CATCH", CX, 400, 84, P["bad"], hk, "center")
    c.drawRect(skia.Rect.MakeXYWH(CX - 250 * hk, 428, 500 * hk, 5), D.paint(col(P["bad"], hk)))
    stamps = (("st0", "RESEARCH PREVIEW", AMBER, 3.0), ("st1", "NOT MAINTAINED", P["bad"], -3.0), ("st2", "NOT AUDITED", P["bad"], 2.0),
              ("st3", "x86 LINUX ONLY", AMBER, -2.5), ("st4", "NOT FOR PRODUCTION", P["bad"], 3.5))
    for i, (nm, text, cc, rot) in enumerate(stamps):
        k = pr(self, t, nm, 0.32)
        if k > 0:
            stampbox(c, CX + (-30 if i % 2 else 30), 600 + i * 215, text, cc, k, rot, 62 if len(text) < 17 else 56, w=900)


# ------------------------------------------------------------------ S7  the question
def rt_question(self, c, t):
    kk = spring(clamp(pr(self, t, "card", 0.4)), 1.2)
    cy = 700.0
    if kk > 0:
        c.save(); c.translate(CX, cy); c.scale(kk, kk)
        box(c, -400, -190, 800, 380, 30, "#171615", P["border"], 3.0, 1.0, True)
        txt(c, "AI-written code", -330, -110, P["text2"], 1.0, 36, "SemiBold")
        for j in range(6):
            token_row(c, -330, -60 + j * 38, 300 + j, 660 - (j % 3) * 120, 0.9, 14)
        c.restore()
    sk = pr(self, t, "seal", 0.35)
    if sk > 0:
        s = lerp(2.2, 1.0, spring(clamp(sk), 1.1))
        c.save(); c.translate(CX + 230, cy + 130); c.rotate(-8); c.scale(s, s)
        glow(c, 0, 0, 260, P["ok"], 0.28 * clamp(sk * 2))
        c.drawCircle(0, 0, 130, D.paint(col("#10190F", clamp(sk * 3))))
        c.drawCircle(0, 0, 130, D.paint(col(P["ok"], clamp(sk * 3)), 9.0))
        c.drawCircle(0, 0, 108, D.paint(col(P["ok"], clamp(sk * 3) * 0.6), 2.5))
        tick_icon(c, 0, -20, 52, P["ok"], io(clamp((sk - 0.3) / 0.7)), clamp(sk * 3))
        nun(c, "PROVED", 0, 78, 40, P["ok"], clamp(sk * 3), "center")
        c.restore()
    for i, (nm, label, cc, x) in enumerate((("yes", "YES", P["ok"], 300), ("no", "NO", P["bad"], 780))):
        k = spring(clamp(pr(self, t, nm, 0.3)), 1.3)
        if k <= 0:
            continue
        pulse = 1 + 0.03 * math.sin((t - lt(self, nm)) * 7) if k >= 1 else k
        c.save(); c.translate(x, 1230); c.scale(pulse, pulse)
        box(c, -190, -95, 380, 190, 40, col_mix(P["bg"], cc, 0.16), cc, 6.0, 1.0, True)
        nun(c, label, 0, 36, 100, cc, 1.0, "center")
        c.restore()


SCENES = dict(rt_hook=rt_hook, rt_problem=rt_problem, rt_contract=rt_contract, rt_ai=rt_ai, rt_speed=rt_speed,
              rt_catch=rt_catch, rt_question=rt_question)
