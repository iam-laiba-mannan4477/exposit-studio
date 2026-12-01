"""Proof-noir scenes for "Musk says superintelligence has arrived. Here's what actually happened." (dev_scene kinds pn_*).

Charcoal grid, cyan = verified / machine-checked, amber = claims and quotes, red = limits and pushback, cream text.
Rules every scene keeps: labels >= 30 px; key text between y 320 and 1530 (the HUD owns y 228-300); every number rolls
up; callouts with leader lines appear on the spoken word; nothing is static for more than 1 s (idle parts breathe).
People are commentary illustrations (render/people.py): pop-in, breathing, a <= 3 deg tilt, parallax and a glow while
quoted, nothing else; their words appear only as quote cards that type in with the narrator. No logos anywhere.
Bound onto devscenes.Scene."""
from __future__ import annotations
import math
import skia
from . import assets, design as D, people
from .design import col, clamp, lerp, ease_out, spring
from .devscenes import W, H, txt, tw, box, io
from .hud import roll, callout

N = dict(bg="#0E0F13", panel="#171920", border="#2A2E39", text="#F4F1EA", text2="#A9A8A2", cyan="#3DD6D0",
         amber="#F2B544", red="#E5604D", grid="#1B1E26")
HUDP = dict(bg=N["bg"], border=N["border"], text=N["text"], text2=N["text2"], orange=N["amber"], teal=N["cyan"], red=N["red"])
MUSK = people.PEOPLE / "musk_bust.png"
LECUN = people.PEOPLE / "lecun_bust.png"
MUSK_QUOTE = "Unequivocal super intelligence has arrived. Welcome to the Singularity."
LECUN_QUOTE = "We have superintelligence but we still don't have level-5 autonomous driving."


def breathe(t, period=2.6, amount=0.015):
    return 1.0 + amount * math.sin(t * 2 * math.pi / period)


def headline(c, s, y, a=1.0, colr=None, size=64, x=90.0, align="left"):
    txt(c, s, x, y, colr or N["text"], a, size, "Bold", align=align)


def word_span(self, first, last, occ_first=1, occ_last=1):
    """(t0, t1) from the start of `first` to the end of `last` in this scene's narration (scene time)."""
    from .engine import norm_word
    ws = self.ms.sc.timing.get("words", [])
    pad = self.ms.sc.pad0
    t0 = t1 = None
    n0 = n1 = 0
    for w in ws:
        nw = norm_word(w["w"])
        if t0 is None and nw == norm_word(first):
            n0 += 1
            if n0 == occ_first:
                t0 = pad + w["s"]
        if t0 is not None and nw == norm_word(last):
            n1 += 1
            if n1 >= occ_last:
                t1 = pad + w["e"]
                break
    return (t0 or 0.0, t1 or self.dur)


def typed(t, span, n_words):
    """How many words of a quote are shown at time t, typing in step with the narrator over span."""
    t0, t1 = span
    return clamp((t - t0) / max(0.1, t1 - t0)) * n_words + (0.0 if t < t0 else 0.6)


def fcall(self, c, *a, **kw):
    """A callout on the foreground layer: during camera pushes it moves ~40 % more than the mid layer (2.5D parallax;
    the background grid is the slowest layer, drawn outside the camera)."""
    z, fx, fy = getattr(self, "cam", (1.0, W / 2, 900.0))
    s = 1 + (z - 1) * 0.4
    c.save(); c.translate(fx, fy); c.scale(s, s); c.translate(-fx, -fy)
    callout(c, *a, **kw)
    c.restore()


def hl_k(self, first, last):
    """Highlighter progress 0..1 across the spoken words."""
    t0, t1 = word_span(self, first, last)
    return lambda t: clamp((t - t0) / max(0.2, t1 - t0))


def check_mark(c, x, y, s, colr, k):
    if k <= 0:
        return
    p = skia.Path()
    p.moveTo(x - s * 0.45, y)
    p.lineTo(x - s * 0.1, y + s * 0.35)
    p.lineTo(x + s * 0.5, y - s * 0.35)
    part, _ = D.trim(p, 0, k)
    c.drawPath(part, D.paint(col(colr), 6, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))


def warp_rings(c, cx, cy, t, t0, colr):
    """The subtle lens-distortion pulse: the grid bends in two expanding rings (drawn as warped grid arcs)."""
    k = (t - t0) / 1.1
    if not 0 <= k <= 1:
        return
    for j, d in enumerate((0.0, 0.18)):
        q = clamp(k - d)
        if q <= 0:
            continue
        r = 60 + q * 1100
        a = (1 - q) * 0.5
        c.drawCircle(cx, cy, r, D.blur(D.paint(col(colr, a * 0.6), 18 * (1 - q) + 2), 6))
        c.drawCircle(cx, cy, r, D.paint(col(N["text"], a * 0.35), 1.5))


def pinned_badge(c, x, y, text, colr, k):
    if k <= 0:
        return
    f = D.make_font(30, "SemiBold")
    w = f.measureText(text) + 36
    box(c, x - w / 2, y - 26, w, 52, 26, N["bg"], colr, 2, k)
    D.put_text(c, text, x - w / 2 + 18, y + 11, f, col(colr, k))


# ------------------------------------------------------------------ S1 the post
def pn_hook(self, c, t):
    t_sing = self.w("Singularity", 6.8)
    t_q = self.at(self.sp.get("q_at"), self.w("what", 8.0))
    # the Musk bust pops in beside the card
    tilt = 2.5 * math.sin(math.pi * clamp((t - t_q) / 1.1))
    people.draw_bust(c, MUSK, "Elon Musk", 300, 860, t, t_in=0.35, scale=0.72, tilt=tilt,
                     glow=io((t - 1.6) / 0.4) * (1 - io((t - t_q) / 0.6)), parallax=math.sin(t * 0.7) * 5)
    # a plain post card (no logo) slides up; the quote types in with the narrator
    k = io((t - 0.15) / 0.55)
    y = 980 + (1 - k) * 260
    x0, w0 = 70, 940
    if k > 0:
        box(c, x0, y, w0, 470, 24, N["panel"], N["border"], 2, k, shadow=True)
        c.drawCircle(x0 + 62, y + 66, 30, D.paint(col(N["amber"], 0.25 * k)))
        c.drawCircle(x0 + 62, y + 66, 30, D.paint(col(N["amber"], k), 2))
        txt(c, "EM", x0 + 62, y + 77, N["amber"], k, 30, "Bold", align="center")
        txt(c, "Elon Musk", x0 + 112, y + 60, N["text"], k, 36, "Bold")
        txt(c, "on X · 22 Nov 2026 · 11:26 UTC", x0 + 112, y + 102, N["text2"], k, 30)
        words = MUSK_QUOTE.split()
        n = typed(t, word_span(self, "Unequivocal", "Singularity"), len(words))
        hk = hl_k(self, "superintelligence", "superintelligence")(t)
        f = D.make_font(48, "SemiBold")
        rows = D.wrap_font(MUSK_QUOTE, f, w0 - 90, balance=False)
        if hk > 0:                                        # the highlighter on "super intelligence" as it is spoken
            fw = f.measureText("Unequivocal ")
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 + 44 + fw - 8, y + 200 - 44, f.measureText("super intelligence") * hk + 16, 60), 8, 8),
                        D.paint(col(N["amber"], 0.38 * k)))
        i = 0
        for r, line in enumerate(rows):
            cx = x0 + 44
            for wd in line.split(" "):
                kw = clamp(n - i)
                if kw > 0:
                    hot = wd.startswith("Singularity") and t >= t_sing
                    D.put_text(c, wd, cx, y + 200 + r * 64, f, col(N["amber"] if hot else N["text"], k * kw))
                cx += f.measureText(wd + " ")
                i += 1
        txt(c, "Reply to Liv Boeree, about the Riemann proof", x0 + 44, y + 430, N["text2"], k * io((t - 2.0) / 0.5), 30)
    warp_rings(c, 540, y + 240, t, t_sing, N["amber"])
    # kinetic pop: the question
    kq = clamp((t - t_q) / 0.32)
    if kq > 0:
        s = 0.6 + 0.4 * spring(kq)
        f = D.make_font(76, "Bold")
        txt_ = "What made him say it?"
        wd = f.measureText(txt_)
        c.save(); c.translate(540, 1560); c.scale(s, s)
        box(c, -wd / 2 - 30, -70, wd + 60, 100, 20, N["bg"], N["cyan"], 3, min(1, kq * 1.4))
        D.put_text(c, txt_, -wd / 2, 8, f, col(N["cyan"], min(1, kq * 1.4)))
        c.restore()


# ------------------------------------------------------------------ S2 the trigger
DATES = [("Nov 20", "Proof announced", N["cyan"]), ("Nov 21", "Certified", N["cyan"]), ("Nov 22", "Musk's post", N["amber"])]


def pn_timeline(self, c, t):
    k0 = io(t / 0.4)
    headline(c, "What happened first", 450, k0)
    txt(c, "Two days before the post", 90, 506, N["text2"], k0, 38, "Medium")
    # the camera dollies along the timeline: Nov 20 -> Nov 22, then back to Nov 20 for the match cut
    t_ann = self.w("announced", 2.9)
    t_age = self.w("167-year-old", 7.4)
    t_mil = self.w("problem.", 8.5, 0.5)                 # on screen only (not spoken)
    dolly = lerp(40, -40, io((t - 0.3) / 2.2)) + lerp(0, 40, io((t - t_ann) / 1.6))
    y = 860
    xs = [200 + dolly, 540 + dolly, 880 + dolly]
    kl = io((t - 0.2) / 0.9)
    c.drawLine(80, y, lerp(80, 1300, kl), y, D.paint(col(N["border"]), 4))
    c.drawLine(xs[0], y, lerp(xs[0], xs[2], io((t - 0.4) / 1.6)), y, D.paint(col(N["cyan"], 0.8), 4))
    for i, (d, lab, colr) in enumerate(DATES):
        ki = io((t - 0.4 - i * 0.45) / 0.4)
        if ki <= 0:
            continue
        x = xs[i]
        hot = i == 0 and t >= t_ann
        D.halo(c, x, y, 70 * breathe(t), colr, (0.35 if hot else 0.15) * ki)
        c.drawCircle(x, y, 18 * ki * (breathe(t, 2.0, 0.06) if hot else 1), D.paint(col(colr, ki)))
        c.drawCircle(x, y, 30, D.paint(col(colr, 0.6 * ki), 2))
        txt(c, d, x, y - 60, N["text"], ki, 40, "Bold", align="center")
        txt(c, lab, x, y + 80, colr, ki, 32, "SemiBold", align="center")
    # the mathematician as a name card (no face): pops in on "an Anthropic mathematician", linked to the Nov 20 dot
    t_who = self.w("Anthropic", 1.4, -0.1)
    kn = clamp((t - t_who) / 0.4)
    if kn > 0:
        s_ = 0.9 + 0.1 * spring(kn)
        cx, cy = 540, 1075
        c.drawLine(xs[0], y + 32, lerp(xs[0], 150, io(kn)), lerp(y + 32, cy - 75, io(kn)), D.paint(col(N["cyan"], 0.7 * kn), 2.5))
        c.save(); c.translate(cx, cy); c.scale(s_, s_)
        box(c, -450, -75, 900, 150, 22, N["panel"], N["cyan"], 2.5, min(1, kn * 1.5), shadow=True)
        c.drawCircle(-370, 0, 44, D.paint(col(N["cyan"], 0.15 * kn)))
        c.drawCircle(-370, 0, 44, D.paint(col(N["cyan"], kn), 2.5))
        assets.draw_icon(c, "file-code", -370, 0, 44, N["cyan"], kn, 2.2)
        txt(c, "Levent Alpöge, Anthropic", -300, -8, N["text"], kn, 40, "Bold")
        txt(c, "Proof found with Claude, 20 Nov", -300, 40, N["cyan"], kn, 32, "Medium")
        c.restore()
    # "1859" flips to "167 years"; "USD 1,000,000" rolls up
    ka = io((t - t_age + 0.2) / 0.4)
    if ka > 0:
        flip = clamp((t - t_age - 0.3) / 0.4)
        sy = abs(math.cos(flip * math.pi))
        label = "1859" if flip < 0.5 else "167 years"
        c.save(); c.translate(300, 1300); c.scale(1, max(0.02, sy))
        box(c, -210, -80, 420, 130, 20, N["panel"], N["amber"], 2.5, ka)
        txt(c, label, 0, 20, N["amber"], ka, 64, "Bold", align="center")
        c.restore()
        txt(c, "Riemann hypothesis, proposed", 300, 1420, N["text2"], ka, 30, align="center")
    km = io((t - t_mil + 0.1) / 0.4)
    if km > 0:
        v = roll(1_000_000, t, t_mil, 1.1)
        box(c, 560, 1220, 450, 130, 20, N["panel"], N["amber"], 2.5, km)
        txt(c, "USD {:,.0f}".format(v), 785, 1307, N["amber"], km, 56, "Bold", align="center")
        txt(c, "Millennium Prize", 785, 1420, N["text2"], km, 30, align="center")


# ------------------------------------------------------------------ S4 certified
ITEMS = [("Lean FRO + Mathlib: certified", "check", N["cyan"], "certified"),
         ("Shorter proof: 25 Nov", "check", N["cyan"], None),
         ("Human review: ongoing", "clock", N["amber"], "review"),
         ("Clay Prize: not awarded", "dash", N["amber"], "prize")]


def pn_check(self, c, t):
    k0 = io(t / 0.4)
    headline(c, "Where it stands", 450, k0)
    txt(c, "As of 1 Dec 2026", 90, 506, N["text2"], k0, 36, "Medium")
    t_cert = self.w("certified", 2.0)
    times = [t_cert, t_cert + 0.7, self.w("review", 4.2), self.w("prize", 6.2)]
    for i, ((label, icon, colr, _), ti) in enumerate(zip(ITEMS, times)):
        y = 600 + i * 210
        k = clamp((t - ti + 0.05) / 0.4)
        if k <= 0:
            box(c, 90, y, 900, 160, 22, None, N["border"], 2, 0.5 * k0)
            continue
        s = 0.9 + 0.1 * spring(k)
        c.save(); c.translate(540, y + 80); c.scale(s, s); c.translate(-540, -(y + 80))
        box(c, 90, y, 900, 160, 22, N["panel"], colr, 2.5, min(1, k * 1.5), shadow=True)
        cx, cy = 180, y + 80
        D.halo(c, cx, cy, 60 * breathe(t + i), colr, 0.18 * k)
        c.drawCircle(cx, cy, 42, D.paint(col(colr, 0.18 * k)))
        c.drawCircle(cx, cy, 42, D.paint(col(colr, k), 3))
        if icon == "check":
            check_mark(c, cx, cy, 44, colr, io((t - ti - 0.1) / 0.35))
        elif icon == "clock":
            ang = (t - ti) * 2.2
            c.drawLine(cx, cy, cx + math.cos(ang - math.pi / 2) * 26, cy + math.sin(ang - math.pi / 2) * 26, D.paint(col(colr, k), 5))
            c.drawLine(cx, cy, cx, cy - 18, D.paint(col(colr, k), 5))
        else:
            c.drawLine(cx - 20, cy, cx + 20, cy, D.paint(col(colr, k), 6))
        f = D.make_font(42, "SemiBold")
        D.put_text(c, label, 260, y + 96, f, col(N["text"], k))
        c.restore()


# ------------------------------------------------------------------ S5 pushback (debate layout)
def vs_line(c, t, morph_t=None, y0=380, y1=900):
    """The glowing split line between the two busts; 'VS' morphs into 'AND' at morph_t."""
    x = 540
    g = 0.6 + 0.4 * math.sin(t * 3)
    D.glow_stroke(c, _vline(x, y0, y1), N["cyan"], 0.5 * g, 4)
    k = 0.0 if morph_t is None else io((t - morph_t) / 0.5)
    f = D.make_font(56, "Bold")
    for s, a, colr in (("VS", 1 - k, N["red"]), ("AND", k, N["cyan"])):
        if a <= 0.01:
            continue
        w = f.measureText(s)
        c.save(); c.translate(x, 650); sc = 0.7 + 0.3 * a; c.scale(sc, sc)
        box(c, -w / 2 - 24, -52, w + 48, 84, 18, N["bg"], colr, 3, a)
        D.put_text(c, s, -w / 2, 12, f, col(colr, a))
        c.restore()


def _vline(x, y0, y1):
    p = skia.Path(); p.moveTo(x, y0); p.lineTo(x, y1)
    return p


def car_icon(c, x, y, a, grey=True):
    colr = N["text2"] if grey else N["cyan"]
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 70, y - 20, 140, 46), 14, 14))
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 40, y - 52, 80, 40), 14, 14))
    c.drawPath(p, D.paint(col(colr, 0.35 * a), 3))
    for dx in (-40, 40):
        c.drawCircle(x + dx, y + 30, 15, D.paint(col(N["bg"], a)))
        c.drawCircle(x + dx, y + 30, 15, D.paint(col(colr, 0.5 * a), 3))


def pn_pushback(self, c, t):
    t_le = self.w("LeCun", 2.6)
    km = io(t / 0.4)
    quoted = io((t - t_le - 0.6) / 0.4)
    # rack focus: Musk is sharp while his claim is named, then softens as LeCun's quote becomes active
    people.draw_bust(c, MUSK, "Elon Musk", 270, 860, t, t_in=-1.0, scale=0.6, parallax=math.sin(t * 0.7) * 4, blur=quoted,
                     glow=1 - io((t - 1.2) / 0.5))
    pinned_badge(c, 270, 360, "Superintelligence has arrived", N["amber"], km * (1 - 0.5 * quoted))
    enter = io((t - t_le + 0.4) / 0.6)
    people.draw_bust(c, LECUN, "Yann LeCun", 810 + (1 - enter) * 260, 860, t, t_in=t_le - 0.4, scale=0.6, glow=quoted,
                     parallax=-math.sin(t * 0.7) * 4, blur=(1 - quoted) if t >= t_le - 0.4 else 0.0)
    vs_line(c, t)
    words = LECUN_QUOTE.split()
    if quoted > 0:
        n = typed(t, word_span(self, "we", "self-driving"), len(words))
        hk = hl_k(self, "level-five", "self-driving")(t)
        people.quote_card(c, 70, 990, 940, words, n, "Yann LeCun on X", a=quoted, color=N["red"],
                          highlights=[(8, 10, hk, N["red"])])
    # the car with a greyed-out "Level 5" badge
    kc = io((t - self.w("level-five", 6.2) + 0.2) / 0.4)
    if kc > 0:
        car_icon(c, 540, 1360, kc)
        pinned_badge(c, 540, 1270, "Level 5", N["text2"], kc)
        c.drawLine(470, 1420, 610, 1300, D.paint(col(N["red"], 0.7 * kc), 4))


# ------------------------------------------------------------------ S6 both true (2D split)
def pn_both(self, c, t):
    t_both = self.w("Both", 0.1)
    t_sup = self.w("superhuman", 1.8)
    t_weak = self.w("weak", 4.6)
    swap = io((t - t_weak + 0.3) / 0.5)                   # rack focus: the machine side first, then the physical world
    act = io((t - t_sup + 0.4) / 0.4)
    people.draw_bust(c, MUSK, "Elon Musk", 270, 760, t, t_in=-1.0, scale=0.5, parallax=math.sin(t * 0.7) * 4, blur=swap)
    people.draw_bust(c, LECUN, "Yann LeCun", 810, 760, t, t_in=-1.0, scale=0.5, parallax=-math.sin(t * 0.7) * 4, blur=act * (1 - swap))
    vs_line(c, t, morph_t=t_both, y0=360, y1=800)
    # two terrains; the camera glides from the left one to the right one (see the board's push)
    base = 1330
    kl = io((t - t_sup + 0.4) / 1.0)
    kr = io((t - t_weak + 0.4) / 1.0)
    pk = skia.Path()
    pk.moveTo(40, base); pk.cubicTo(200, base - 40 * kl, 230, base - 380 * kl, 290, base - 420 * kl)
    pk.cubicTo(350, base - 380 * kl, 400, base - 60 * kl, 520, base)
    c.drawPath(pk, D.paint(col(N["cyan"], 0.15 * kl)))
    D.glow_stroke(c, pk, N["cyan"], 0.8 * kl, 4)
    hl = skia.Path()
    hl.moveTo(560, base); hl.cubicTo(680, base - 120 * kr, 900, base - 140 * kr, 1040, base)
    c.drawPath(hl, D.paint(col(N["amber"], 0.15 * kr)))
    c.drawPath(hl, D.paint(col(N["amber"], kr), 4))
    c.drawLine(40, base, 1040, base, D.paint(col(N["border"]), 3))
    txt(c, "machine-checkable", 280, base + 60, N["cyan"], kl, 34, "SemiBold", align="center")
    txt(c, "maths, code, proofs", 280, base + 104, N["text2"], kl, 30, align="center")
    txt(c, "physical world", 800, base + 60, N["amber"], kr, 34, "SemiBold", align="center")
    txt(c, "driving, robotics", 800, base + 104, N["text2"], kr, 30, align="center")
    fcall(self, c, 300, base - 420 * kl, 470, base - 300, "superhuman", io((t - t_sup) / 0.5), N["cyan"], HUDP, align="center")
    fcall(self, c, 800, base - 105 * kr, 820, base - 280, "still hard", io((t - t_weak) / 0.5), N["amber"], HUDP, align="center")


# ------------------------------------------------------------------ S7 verification flow
def gate(c, x, y, label, a, flash_red=0.0, flash_ok=0.0, t=0.0):
    colr = N["red"] if flash_red > 0.05 else N["cyan"]
    D.halo(c, x, y, 90, colr, (0.18 + 0.3 * max(flash_red, flash_ok)) * a)
    box(c, x - 18, y - 140, 36, 280, 18, N["panel"], colr, 3, a)
    txt(c, label, x, y + 190, N["text"], a, 30, "SemiBold", align="center")


def pn_verify_line(self, c, t):
    """The kinetic line under the flow: "writing the answer" struck through, then "proving it's right" highlighted."""
    kw = io((t - self.w("writing", 3.2) + 0.1) / 0.4)
    f = D.make_font(46, "SemiBold")
    w1 = f.measureText("writing the answer")
    if kw > 0:
        D.put_text(c, "writing the answer", 90, 1300, f, col(N["text2"], kw))
    hk = hl_k(self, "proving", "right.")(t)
    if hk > 0:
        c.drawLine(90, 1284, 90 + w1 * hk, 1284, D.paint(col(N["text2"], 0.8 * kw), 3))
        s2 = "proving it's right"
        w2 = f.measureText(s2)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(82, 1336, w2 * hk + 16, 62), 8, 8), D.paint(col(N["cyan"], 0.38)))
        D.put_text(c, s2, 90, 1384, f, col(N["text"], min(1.0, hk * 3)))


def pn_verify(self, c, t):
    pn_verify_line(self, c, t)
    k0 = io(t / 0.4)
    headline(c, "The lesson: verification", 450, k0)
    t_wr = self.w("writing", 3.2)
    t_pr = self.w("proving", 4.6)
    t_tests = self.w("verification", 2.0, 0.4)
    y = 1000
    # source -> three gates -> verified
    node_k = io((t - 0.3) / 0.4)
    box(c, 60, y - 70, 200, 140, 20, N["panel"], N["amber"], 2.5, node_k, shadow=True)
    txt(c, "AI writes", 160, y + 12, N["amber"], node_k, 34, "Bold", align="center")
    gates = [("tests", 420), ("types", 600), ("formal specs", 780)]
    for i, (g, gx) in enumerate(gates):
        kg = io((t - t_tests - i * 0.35 + 0.2) / 0.35) if t >= t_tests - 0.6 else 0.25 * node_k
        bounce = clamp((t - t_wr - 0.9) / 0.4) * (1 - clamp((t - t_wr - 1.5) / 0.5)) if i == 0 else 0.0
        gate(c, gx, y, g, max(kg, 0.25 * node_k), flash_red=bounce)
    kv = io((t - t_pr - 1.2) / 0.4)
    box(c, 880, y - 70, 160, 140, 20, N["panel"], N["cyan"], 2.5, max(0.3 * node_k, kv), shadow=True)
    txt(c, "verified", 960, y + 12, N["cyan"], max(0.3 * node_k, kv), 32, "Bold", align="center")
    # a wrong output bounces off the first gate in red
    if t >= t_wr:
        q = clamp((t - t_wr) / 1.2)
        x = lerp(260, 400, min(1, q * 1.6)) if q < 0.62 else lerp(400, 300, io((q - 0.62) / 0.38))
        a = 1 - clamp((t - t_wr - 1.6) / 0.4)
        if a > 0:
            box(c, x - 40, y - 34, 80, 68, 14, N["red"], None, 0, 0.85 * a)
            txt(c, "✗" if q > 0.62 else "", x, y + 12, N["bg"], a, 36, "Bold", align="center")
    # a correct one passes all gates and gets a check
    if t >= t_pr:
        q = io((t - t_pr) / 1.2)
        x = lerp(260, 880, q)
        box(c, x - 40, y - 34, 80, 68, 14, N["cyan"], None, 0, 0.9 * (1 - clamp((t - t_pr - 1.0) / 0.3)))   # absorbed
        if q >= 1:
            check_mark(c, 960, y - 150, 50, N["cyan"], io((t - t_pr - 1.2) / 0.35))
    fcall(self, c, 160, y - 70, 250, 660, "writing the answer", io((t - t_wr) / 0.5), N["amber"], HUDP, align="center")
    fcall(self, c, 960, y - 70, 830, 760, "proving it's right", io((t - t_pr) / 0.5), N["cyan"], HUDP, align="center")


# ------------------------------------------------------------------ S8 producer -> verifier
def pencil(c, x, y, s, colr, a):
    c.save(); c.translate(x, y); c.rotate(-45)
    box(c, -s * 0.18, -s * 0.6, s * 0.36, s * 0.95, 6, None, colr, 4, a)
    p = skia.Path(); p.moveTo(-s * 0.18, s * 0.35); p.lineTo(0, s * 0.62); p.lineTo(s * 0.18, s * 0.35)
    c.drawPath(p, D.paint(col(colr, a), 4))
    c.restore()


def magnifier(c, x, y, s, colr, a):
    c.drawCircle(x - s * 0.1, y - s * 0.1, s * 0.34, D.paint(col(colr, a), 5))
    c.drawLine(x + s * 0.15, y + s * 0.15, x + s * 0.45, y + s * 0.45, D.paint(col(colr, a), 7))
    check_mark(c, x - s * 0.1, y - s * 0.1, s * 0.34, colr, a)


def pn_shift(self, c, t):
    t_prod = self.w("producing", 2.6)
    t_chk = self.w("checking", 4.2)
    k0 = io(t / 0.4)
    headline(c, "Your job is shifting", 450, k0)
    m = io((t - t_chk + 0.2) / 0.7)                       # the morph: write -> verify
    cx, cy = 540, 980
    b = breathe(t)
    D.halo(c, cx, cy, 300 * b, lerp_col(N["amber"], N["cyan"], m), 0.22 * k0)
    c.drawCircle(cx, cy - 90, 80 * b, D.paint(col(N["text"], k0), 5))
    p = skia.Path(); p.moveTo(cx - 170, cy + 200); p.cubicTo(cx - 150, cy + 20, cx + 150, cy + 20, cx + 170, cy + 200)
    c.drawPath(p, D.paint(col(N["text"], k0), 5))
    # the badge on the shoulder: a pencil ("write") morphs into a magnifier with a check ("verify")
    bx, by = cx + 190, cy - 20
    r = 84 * (1 + 0.12 * math.sin(math.pi * m))
    colr = lerp_col(N["amber"], N["cyan"], m)
    c.drawCircle(bx, by, r, D.paint(col(N["bg"], k0)))
    c.drawCircle(bx, by, r, D.paint(col(colr, k0), 4))
    if m < 1:
        pencil(c, bx, by, 90 * (1 - m * 0.5), N["amber"], k0 * (1 - m))
    if m > 0:
        magnifier(c, bx, by, 110 * (0.5 + m * 0.5), N["cyan"], m)
    kp = io((t - t_prod) / 0.4)
    txt(c, "produce", 280, 1380, N["amber"], kp * (1 - 0.6 * m), 52, "Bold", align="center")
    c.drawLine(420, 1362, lerp(420, 660, io((t - t_chk) / 0.5)), 1362, D.paint(col(N["text2"], kp), 4))
    txt(c, "verify", 800, 1380, N["cyan"], m, 52, "Bold", align="center")


def lerp_col(a, b, k):
    return D.mix(a, b, clamp(k))


# ------------------------------------------------------------------ S9 summary diagram
CHAIN = [("Claim", "Musk", N["amber"]), ("Source", "Riemann proof with Claude", N["text"]),
         ("Verified", "Lean, 17M lines", N["cyan"]), ("Pushback", "LeCun", N["red"]), ("Lesson", "verify, don't just generate", N["cyan"])]


def pn_summary(self, c, t):
    k0 = io(t / 0.35)
    headline(c, "The whole story", 440, k0)
    t0, t1 = word_span(self, "Here's", "Save")
    span = max(1.2, t1 - t0)
    from .devscenes import light_leak
    light_leak(c, t, t1 + 0.1)
    for i, (title, sub, colr) in enumerate(CHAIN):
        ti = t0 + i * span / len(CHAIN)
        k = io((t - ti) / 0.4)
        y = 520 + i * 200
        if i:
            kk = io((t - ti + 0.2) / 0.3)
            c.drawLine(540, y - 64, 540, lerp(y - 64, y - 20, kk), D.paint(col(N["border"], kk), 4))
            p = skia.Path(); p.moveTo(528, y - 32); p.lineTo(540, y - 18); p.lineTo(552, y - 32)
            c.drawPath(p, D.paint(col(N["text2"], kk), 3))
        if k <= 0:
            continue
        box(c, 110, y - 10, 860, 130, 22, N["panel"], colr, 2.5, k, shadow=True)
        D.halo(c, 160, y + 55, 40 * breathe(t + i), colr, 0.25 * k)
        c.drawCircle(160, y + 55, 14, D.paint(col(colr, k)))
        txt(c, title, 200, y + 48, colr, k, 40, "Bold")
        txt(c, sub, 200, y + 96, N["text"], k, 32)


# ------------------------------------------------------------------ S3 overlay on the Blender tower (shot3d hook)
def tower_overlay(self, c, t, f):
    """Over the stack3d tower: the headline, the "17,000,000 lines" counter (skia, rolls with the stacking), then a cyan
    scanner line sweeping the tower bottom to top with "every step machine-checked"."""
    sp = self.sc.spec
    tw_ = dict(sp["params"]["tower"], **(sp.get("tower_fx") or {}))   # overlay timing lives outside the Blender params
    k0 = io(t / 0.4)
    headline(c, "Not a normal paper", 440, k0)
    t_n = self.cue_t(tw_.get("count_at"), 2.4)
    t_s = self.cue_t(tw_.get("scan_at"), 5.4)
    kc = io((t - t_n + 0.2) / 0.4)
    if kc > 0:
        v = roll(17_000_000, t, t_n, 1.6)
        box(c, 90, 470, 640, 120, 20, N["bg"], N["cyan"], 2.5, kc)
        txt(c, "{:,.0f}".format(v), 120, 552, N["cyan"], kc, 64, "Bold", mono=True)
        txt(c, "lines", 590, 552, N["text"], kc, 44, "SemiBold")
        txt(c, "175,187 files of Lean", 100, 640, N["text2"], kc, 32, mono=True)
    for src in sp.get("sources", []):                        # the source lower-third (same style as the dev scenes)
        t0 = self.cue_t(src.get("at"), 0)
        k = io((t - t0) / 0.35) * (1 - io((t - t0 - 2.0) / 0.35))
        if k > 0:
            ft = D.make_font(30, "SemiBold")
            w = ft.measureText(src["text"]) + 56
            x = 40 - (1 - k) * (w + 60)
            box(c, x, 1462, w, 56, 10, N["bg"], None, 0, 0.94 * k)
            c.drawRect(skia.Rect.MakeXYWH(x, 1462, 8, 56), D.paint(col(N["cyan"], k)))
            D.put_text(c, src["text"], x + 28, 1500, ft, col(N["text"], k))
    base = self.anchors.get("base")
    top = self.anchors.get("top")
    if t >= t_s and base and top:
        sd = float(tw_.get("scan_s", 1.6))
        q = io((t - t_s) / sd)
        yb, yt = base[f - 1][1] * self.H, top[f - 1][1] * self.H
        y = lerp(yb, yt - 20, q)
        D.halo(c, 540, y, 260, N["cyan"], 0.25)
        xc = base[f - 1][0] * self.W
        c.drawRect(skia.Rect.MakeXYWH(xc - 230, y - 3, 460, 6), D.paint(col(N["cyan"])))
        c.drawRect(skia.Rect.MakeXYWH(xc - 200, y, 400, max(0.0, yb - y)), D.paint(col(N["cyan"], 0.07)))
        from .devscenes import light_leak
        light_leak(c, t, t_s + sd)
        kl = io((t - t_s - 0.3) / 0.4)
        callout(c, xc + 230, y, 1000, min(1460, y + 150), "every step machine-checked", kl, N["cyan"], HUDP, align="right")


SCENES = dict(pn_hook=pn_hook, pn_timeline=pn_timeline, pn_check=pn_check, pn_pushback=pn_pushback, pn_both=pn_both,
              pn_verify=pn_verify, pn_shift=pn_shift, pn_summary=pn_summary)
