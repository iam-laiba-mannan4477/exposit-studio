"""Lock-noir scenes for "Is HTTPS dying? Is RSA dead? The post-quantum switch, explained" (dev_scene kinds ln_*),
and the skia overlays drawn over its two Blender hero shots (params "lock": "vault" | "hybrid").

Deep charcoal #0D1117, a faint dotted grid (no hexagons) and a vignette. Teal = post-quantum / safe, amber =
classical / at risk, red only for broken / attack, cream text. Algorithm names in JetBrains Mono. Labels >= 30 px;
key text between x 70 and 900 and y 320-1450 (clear of both platforms' UI; the HUD owns y 228-300). Every scene has
three depth layers (a blurred far layer of dust, the subject, a near layer of drifting specks) that move against
the camera for a 2.5D parallax; numbers roll; callouts and source lower-thirds land on the spoken word; idle parts
breathe. No logos: company and agency names are plain text. Bound onto devscenes.Scene."""
from __future__ import annotations
import math
import random
import skia
from . import design as D
from .design import col, clamp, lerp, spring
from .devscenes import W, txt, box, io
from .hud import roll, callout

K = dict(bg="#0D1117", panel="#151B23", border="#2A313C", text="#F4F1EA", text2="#A9AFB8", teal="#2DD4BF",
         amber="#F5B942", red="#E5604D", grey="#6E7681")
HUDP = dict(bg=K["bg"], border=K["border"], text=K["text"], text2=K["text2"], orange=K["teal"], teal=K["teal"], red=K["red"])
CX = 540.0


# ------------------------------------------------------------------ the 3D-feeling camera (2.5D)
FOCAL = 1800.0


def persp(yaw=0.0, pitch=0.0, cx=CX, cy=960.0):
    """A projective matrix that turns the flat layer by yaw (about the vertical axis) and pitch (about the horizontal
    axis), in degrees, around (cx, cy), seen from FOCAL px away: the picture keeps its size at the pivot and
    foreshortens toward the far side, as a camera arcing around it would see it."""
    sy, sp = math.sin(math.radians(yaw)), math.sin(math.radians(pitch))
    cyw, cpt = math.cos(math.radians(yaw)), math.cos(math.radians(pitch))
    m = skia.Matrix.MakeAll(cyw, 0, 0, 0, cpt, 0, sy / FOCAL, -sp / FOCAL, 1)
    return skia.Matrix.Concat(skia.Matrix.Translate(cx, cy), skia.Matrix.Concat(m, skia.Matrix.Translate(-cx, -cy)))


# Each scene's move: (yaw from, yaw to, pitch from, pitch to, pivot y); never the same move twice in a row.
# Angles stay at or under 16 degrees and ease to (near) flat by the scene's last second, so labels stay readable.
MOVES = {"ln_hook": (0, 0, 14, 0, 900), "ln_padlock": (-14, 4, 0, 0, 1000), "ln_handshake": (12, -4, 0, 0, 800),
         "ln_estimates": (0, 0, -12, 2, 1050), "ln_vault": (-10, 6, 6, 0, 920), "ln_hybrid": (14, -2, 0, 0, 1030),
         "ln_gauges": (-16, 3, 0, 0, 900), "ln_timeline": (6, -10, 8, 0, 900), "ln_statements": (-8, 8, 0, 0, 850), "ln_takeaway": (0, 0, -10, 0, 900),
         "ln_summary": (18, 0, 6, 0, 900)}


def rig(fn, kind):
    """Wraps a scene: an arc/orbit over the scene (ease in-out), a pull-back reveal in the first second, and a
    parallax shift of the far and near layers against the yaw (depth())."""
    y0, y1, p0, p1, py = MOVES[kind]

    def run(self, c, t):
        settle = max(0.1, self.dur - (2.0 if kind == "ln_summary" else 0.8))   # flat (or nearly) by the end
        k = io(clamp(t / settle))
        self.yaw, self.pitch = lerp(y0, y1, k), lerp(p0, p1, k)
        z = lerp(1.07, 1.0, io(clamp(t / 1.0)))         # pull-back reveal
        c.save()
        c.concat(persp(self.yaw, self.pitch, CX, py))
        c.translate(CX, py); c.scale(z, z); c.translate(-CX, -py)
        fn(self, c, t)
        c.restore()
    return run


# ------------------------------------------------------------------ shared pieces
def breathe(t, period=2.6, amt=0.025):
    return 1.0 + amt * math.sin(2 * math.pi * t / period)


def mix_hex(a, b, k):
    k = clamp(k)
    ca, cb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(int(round(lerp(x, y, k))) for x, y in zip(ca, cb))


def speaking(self, t):
    """0..1: how much the voice is speaking at t (eased), for focus pulls."""
    sc = getattr(getattr(self, "ms", None), "sc", None)
    if sc is None:
        return 0.0
    best = 0.0
    for wd in sc.timing.get("words", []):
        s, e = sc.pad0 + wd["s"], sc.pad0 + wd["e"]
        if s - 0.25 <= t <= e + 0.25:
            best = max(best, clamp(min(t - (s - 0.25), (e + 0.25) - t) / 0.25))
    return best


def depth(self, c, t, seed=3):
    """The far and near parallax layers: soft out-of-focus dust behind (depth-of-field blur), sharp specks in front.
    They move against the camera's focus, so a push reads as depth. Focus pull: the far layer blurs further while
    the voice speaks (the foreground has the focus) and sharpens a little in the pauses."""
    z, fx, fy = getattr(self, "cam", (1.0, W / 2, 900.0))
    rnd = random.Random(seed)
    far = D.blur(D.paint(col(K["teal"], 0.10)), 4.0 + 7.0 * speaking(self, t))
    yaw = getattr(self, "yaw", 0.0)
    for _ in range(16):
        x, y, r = rnd.uniform(0, W), rnd.uniform(300, 1600), rnd.uniform(10, 26)
        dx = (x - fx) * (z - 1) * -0.5 + 14 * math.sin(t * 0.3 + x) + yaw * 9.0      # far: moves against the orbit
        c.drawCircle(x + dx, y - 10 * t * 0.3 % 40, r, far)
    for _ in range(10):
        x, y = rnd.uniform(0, W), rnd.uniform(300, 1600)
        dx = (x - fx) * (z - 1) * 0.6 - yaw * 6.0                                      # near: moves with it
        c.drawCircle(x + dx, y - (18 * t) % 120, 2.2, D.paint(col(K["text2"], 0.35)))


def kicker(c, n, s, a):
    txt(c, f"{n:02d} · {s.upper()}", 90, 380, K["teal"], a, 30, "SemiBold", mono=True)


def headline(c, s, y, a=1.0, colr=None, size=64, x=90.0, align="left"):
    txt(c, s, x, y, colr or K["text"], a, size, "Bold", align=align)


def highlighter(c, s, x, y, size, k, colr=None, weight="SemiBold", text_col=None, a=1.0, hot=None):
    """A line of text; `hot` (default: all of it) gets a highlighter stroke drawn left to right with progress k."""
    f = D.make_font(size, weight)
    hot = hot or s
    if hot in s and k > 0:
        x0 = x + f.measureText(s[:s.index(hot)])
        w = f.measureText(hot)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 - 8, y - size * 0.8, w * clamp(k) + 16, size * 1.05), 8, 8),
                    D.paint(col(colr or K["teal"], 0.32 * a)))
    D.put_text(c, s, x, y, f, col(text_col or K["text"], a))


def chip(c, x, y, s, colr, k=1.0, mono=True, size=30, fill_a=0.14):
    if k <= 0:
        return 0.0
    f = D.make_font(size, "SemiBold", mono=mono)
    w = f.measureText(s) + 32
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y - 24, w, 48), 24, 24)
    c.drawRRect(r, D.paint(col(colr, fill_a * k)))
    c.drawRRect(r, D.paint(col(colr, k), 2.5))
    D.put_text(c, s, x + 16, y + 11, f, col(colr, k))
    return w


def padlock(c, x, y, s, k, body=None, shackle_open=0.0, glow=None, a=1.0, t=0.0):
    """A padlock centred at (x, y) (body centre), scale s: a rounded body and a shackle that lifts by shackle_open."""
    if k <= 0:
        return
    body = body or K["text2"]
    bw, bh = 300 * s, 240 * s
    lift = 70 * s * shackle_open
    sh = skia.Path()
    r = 95 * s
    sh.moveTo(x - r, y - bh / 2 - lift)
    sh.lineTo(x - r, y - bh / 2 - 90 * s - lift)
    sh.arcTo(skia.Rect.MakeXYWH(x - r, y - bh / 2 - 90 * s - r - lift, 2 * r, 2 * r), 180, 180, False)
    sh.lineTo(x + r, y - bh / 2 - (10 * s if shackle_open < 0.5 else 30 * s) - lift)
    c.drawPath(sh, D.paint(col(body, k * a), 26 * s))
    if glow:
        D.halo(c, x, y, 260 * s, glow, 0.28 * k * a * breathe(t, 2.2, 0.08))
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - bw / 2, y - bh / 2, bw, bh), 36 * s, 36 * s)
    c.drawRRect(rr, D.paint(col(K["panel"], k * a)))
    c.drawRRect(rr, D.paint(col(body, k * a), 6 * s))


def keyhole(c, x, y, s, colr, a):
    c.drawCircle(x, y - 14 * s, 22 * s, D.paint(col(colr, a)))
    p = skia.Path(); p.moveTo(x - 12 * s, y); p.lineTo(x + 12 * s, y); p.lineTo(x + 7 * s, y + 46 * s); p.lineTo(x - 7 * s, y + 46 * s); p.close()
    c.drawPath(p, D.paint(col(colr, a)))


def gear(c, x, y, r, rot, colr, a, teeth=10):
    p = skia.Path()
    for i in range(teeth * 2):
        ang = rot + i * math.pi / teeth
        rr = r if i % 2 == 0 else r * 0.78
        for j, da in enumerate((-0.16, 0.16)):
            px, py = x + math.cos(ang + da) * rr, y + math.sin(ang + da) * rr
            (p.moveTo if i == 0 and j == 0 else p.lineTo)(px, py)
    p.close()
    c.drawPath(p, D.paint(col(colr, 0.18 * a)))
    c.drawPath(p, D.paint(col(colr, a), 5))
    c.drawCircle(x, y, r * 0.3, D.paint(col(colr, a), 5))


def qchip(c, x, y, s, a, t=0.0):
    """A ghosted quantum chip (red outline, pins, a faint flicker): the attacker that does not exist yet."""
    if a <= 0:
        return
    fl = 0.75 + 0.25 * math.sin(t * 17) * math.sin(t * 5.3)
    w = 220 * s
    box(c, x - w / 2, y - w / 2, w, w, 18 * s, K["red"], None, 0, 0.08 * a)
    p = D.paint(col(K["red"], a * fl), 4)
    p.setPathEffect(skia.DashPathEffect.Make([14.0, 8.0], (t * 40) % 22))
    c.drawRoundRect(skia.Rect.MakeXYWH(x - w / 2, y - w / 2, w, w), 18 * s, 18 * s, p)
    for i in range(5):
        o = -w / 2 + w * (i + 1) / 6
        for (x1, y1, x2, y2) in ((x + o, y - w / 2, x + o, y - w / 2 - 22 * s), (x + o, y + w / 2, x + o, y + w / 2 + 22 * s),
                                 (x - w / 2, y + o, x - w / 2 - 22 * s, y + o), (x + w / 2, y + o, x + w / 2 + 22 * s, y + o)):
            c.drawLine(x1, y1, x2, y2, D.paint(col(K["red"], 0.6 * a * fl), 4))
    txt(c, "Q", x, y + 30 * s, K["red"], a * fl, 90 * s, "Bold", mono=True, align="center")


def crack(c, x, y, size, k, seed=1):
    if k <= 0:
        return
    rnd = random.Random(seed)
    for b in range(4):
        ang = rnd.uniform(0, 2 * math.pi)
        px, py = x, y
        p = skia.Path(); p.moveTo(px, py)
        n = 5
        for j in range(int(n * clamp(k) + 1)):
            ang += rnd.uniform(-0.6, 0.6)
            px += math.cos(ang) * size / n; py += math.sin(ang) * size / n
            p.lineTo(px, py)
        c.drawPath(p, D.paint(col(K["red"], 0.95), 4))


def stamp(c, s, x, y, colr, t, t0, rot=-12, size=64):
    k = (t - t0) / 0.28
    if k <= 0:
        return
    sc = lerp(1.8, 1.0, io(clamp(k))) if k < 1 else 1.0
    a = clamp(k * 1.6)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc)
    f = D.make_font(size, "Bold", mono=True)
    w = f.measureText(s) + 50
    r = skia.Rect.MakeXYWH(-w / 2, -size * 0.75, w, size * 1.3)
    c.drawRoundRect(r, 10, 10, D.paint(col(colr, 0.12 * a)))
    c.drawRoundRect(r, 10, 10, D.paint(col(colr, a), 6))
    D.put_text(c, s, -w / 2 + 25, size * 0.36, f, col(colr, a))
    c.restore()


def card(c, x, y, w, h, k, border=None, t=0.0):
    dy = 3.0 * math.sin(t * 1.3 + x * 0.01 + y * 0.003)        # idle micro-motion: a slow float
    box(c, x, y + dy, w, h, 22, K["panel"], border or K["border"], 2.5, k, shadow=True)


# ------------------------------------------------------------------ S1 hook: two headline cards, MYTH / NOT YET
def ln_hook(self, c, t):
    depth(self, c, t, 1)
    for i, (s, word, colr) in enumerate((("HTTPS is dying", None, K["amber"]), ("RSA is dead", "RSA", K["amber"]))):
        t0 = 0.05 if i == 0 else self.w(word, 1.6) - 0.1
        k = (t - t0) / 0.32
        if k <= 0:
            continue
        sc = lerp(1.35, 1.0, spring(clamp(k))) if k < 1 else 1.0
        y = 560 + i * 380
        tilt = lerp(38, 0, spring(clamp(k / 1.4))) if k < 1.4 else 0.0      # slams in tilted back, lands flat
        c.save()
        c.concat(persp((-1 if i else 1) * tilt * 0.35, tilt, CX, y + 110))
        c.translate(CX, y + 110); c.scale(sc * breathe(t + i, 3.0, 0.006), sc); c.translate(-CX, -(y + 110))
        card(c, 90, y, 900, 220, clamp(k * 2), colr, t)
        txt(c, s, CX, y + 140, K["text"], clamp(k * 2), 86, "Bold", align="center")
        c.restore()
    t_h = self.w("Half", 2.6)
    stamp(c, "MYTH", 800, 600, K["red"], t, t_h, -10, 66)
    stamp(c, "NOT YET", 760, 985, K["amber"], t, self.w("wrong", t_h + 0.6) - 0.1, 8, 58)
    k = clamp((t - t_h) / 0.3)
    if k > 0:                                          # kinetic: at most 3 words at once, synced to the voice
        words = "Half of that" if t < self.ms.cue_t({"word": "is", "occurrence": 2}, t_h + 0.4) else "is wrong."
        txt(c, words, CX, 1390, K["text"], k, 76, "Bold", align="center")


# ------------------------------------------------------------------ S2 the padlock stays; the key exchange is the change
def ln_padlock(self, c, t):
    depth(self, c, t, 2)
    k0 = io(t / 0.4)
    t_a = self.w("anywhere.", 1.4)
    highlighter(c, "HTTPS isn't going anywhere", 90, 470, 52, (t - self.w("isn't", 0.6)) / 0.9, K["teal"], "Bold", hot="isn't going anywhere")
    t_c = self.w("changing", 2.4)
    open_k = io((t - t_c - 0.2) / 0.8)
    LY, LS = 1010, 1.28                                # shackle top = LY - 318 * LS = 603: 118 px under the headline
    padlock(c, CX, LY + 4 * math.sin(t * 1.1), LS, k0, K["text"], 0.0, K["teal"] if t < t_c else None, t=t)
    if open_k <= 0:
        keyhole(c, CX, LY + 8, LS, K["text2"], k0)
    else:                                              # zoom in: the body becomes a window onto the gear inside
        gear(c, CX, LY + 8, lerp(24, 96, open_k), t * 1.2, K["amber"], open_k)
        D.halo(c, CX, LY + 8, 180, K["amber"], 0.35 * open_k * breathe(t, 1.6, 0.1))
        callout(c, CX + 96, LY - 30, 640, 1330, "key exchange", clamp((t - self.w("agrees", t_c + 0.8)) / 0.4), K["amber"], HUDP, 34)
    chip(c, 90, 1330, "TLS", K["teal"], clamp((t - t_a) / 0.4))
    txt(c, "the padlock stays", 210, 1341, K["text2"], clamp((t - t_a) / 0.4), 32)


# ------------------------------------------------------------------ S3 the TLS handshake and what Shor's algorithm threatens
def ln_handshake(self, c, t):
    depth(self, c, t, 3)
    k0 = io(t / 0.35)
    headline(c, "Today's handshake", 470, k0)           # on screen from the first frame (final check: no empty frames)
    for x, lab in ((90, "browser"), (690, "server")):
        card(c, x, 560, 300, 200, k0)
        txt(c, lab, x + 150, 676, K["text"], k0, 40, "SemiBold", align="center")
    t_e = self.w("elliptic", 0.6)
    c.drawLine(395, 660, 685, 660, D.paint(col(K["amber"], 0.3 * k0), 3))

    def arc(q, j):                                     # a curved path above (out) or below (back) the link
        a, b2 = (395.0, 685.0) if j % 2 == 0 else (685.0, 395.0)
        x = lerp(a, b2, q)
        return x, 660 + (-1 if j % 2 == 0 else 1) * 150 * math.sin(math.pi * q)
    for j in range(2):                                 # each side sends its key share; trails follow
        for tr in range(7):
            q = io(clamp((t - t_e - j * 0.5 - tr * 0.035) / 0.8))
            if 0 < q < 1:
                x, y = arc(q, j)
                c.drawCircle(x, y, 18 - tr * 2.0, D.paint(col(K["amber"], (0.95 if tr == 0 else 0.35) * (1 - tr / 8))))
    km = io((t - t_e - 1.4) / 0.6)                     # the two halves combine in the middle into one shared secret
    if km > 0:
        for sgn in (-1, 1):
            p = skia.Path(); r = 30
            cx = CX + sgn * lerp(90, 0, km)
            p.addArc(skia.Rect.MakeXYWH(cx - r, 660 - r, 2 * r, 2 * r), 90 if sgn < 0 else 270, 180)
            p.close()
            c.drawPath(p, D.paint(col(K["amber"], km)))
        if km >= 1:
            D.halo(c, CX, 660, 70, K["amber"], 0.4 * breathe(t, 1.2, 0.2))
    ke = clamp((t - t_e) / 0.4)
    chip(c, 330, 860, "X25519 · elliptic curve", K["amber"], ke)
    t_r = self.w("RSA.", 2.6)
    kr = io((t - t_r + 0.3) / 0.5)
    if kr > 0:
        card(c, 230, 940, 620, 200, kr, K["amber"])
        txt(c, "certificate", 270, 1010, K["text2"], kr, 34)
        txt(c, "RSA-2048 signature", 270, 1080, K["amber"], kr, 44, "SemiBold", mono=True)
    t_q = self.w("quantum", 4.0)
    kq = io((t - t_q) / 0.6)
    qchip(c, 330, 1290, 0.7, kq, t)
    txt(c, "Shor's algorithm", 482, 1302, K["red"], kq, 34, "SemiBold", mono=True)
    t_b = self.w("both.", 5.5)
    kb = (t - t_b) / 0.5
    crack(c, 540, 660, 120, kb, 4)
    crack(c, 520, 1040, 150, kb - 0.2, 9)


# ------------------------------------------------------------------ S4 not today; estimates are falling (log scale)
EST = [("20M", 20e6, "2019", "Gidney & Ekerå"), ("<1M", 1e6, "2025", "Gidney"), ("<100k", 1e5, "2026", "Webster et al., 2026")]


def ln_estimates(self, c, t):
    depth(self, c, t, 4)
    k0 = io(t / 0.3)
    card(c, 90, 360, 900, 190, k0, K["red"])
    txt(c, "No quantum computer is known", CX, 440, K["text"], k0, 46, "Bold", align="center")
    txt(c, "to have factored RSA-2048", CX, 505, K["red"], k0, 46, "Bold", mono=True, align="center")
    t_e = self.w("estimates", 2.6)
    ka = io((t - t_e + 0.2) / 0.4)
    if ka <= 0:
        return
    # log axis 10^4 .. 10^8 physical qubits, bars from y 1300 up
    y0, y1 = 1300.0, 760.0
    ly = lambda v: y0 - (math.log10(v) - 4) / 4 * (y0 - y1)
    for e in range(4, 9):
        yy = ly(10 ** e)
        c.drawLine(140, yy, 990, yy, D.paint(col(K["border"], ka), 1.5))
        txt(c, f"10^{e}" if e < 6 else ("1M" if e == 6 else ("10M" if e == 7 else "100M")), 130, yy + 10, K["text2"], ka, 26, mono=True, align="right")
    txt(c, "physical qubits, estimated (RSA-2048, log scale)", 90, 650, K["text2"], ka, 30)
    words = ("twenty", "million", "hundred")
    for i, (lab, v, yr, who) in enumerate(EST):
        ti = self.w(words[i], t_e + 0.4 + 1.2 * i) - (0.3 if i == 1 else 0)
        if i == 2:
            ti -= 0.2
        kq = clamp((t - ti) / 0.6)
        q = spring(kq, 2.2) if kq < 1 else 1.0        # shrinks past its value and bounces back (squash)
        if kq <= 0:
            continue
        prev = EST[i - 1][1] if i > 0 else v
        vv = 10 ** lerp(math.log10(prev), math.log10(v), q)       # the bar shrinks from the last estimate
        x = 240 + i * 260
        top = ly(vv)
        colr = K["amber"] if i < 2 else K["red"]
        sq = 0.12 * math.sin(clamp((t - ti - 0.35) / 0.5) * math.pi) * (1 if t > ti + 0.35 else 0)
        r = skia.Rect.MakeLTRB(x - 85 * sq, top, x + 170 + 85 * sq, y0)    # squash: wider as it lands
        c.drawRoundRect(r, 10, 10, D.paint(col(colr, 0.22)))
        c.drawRoundRect(r, 10, 10, D.paint(col(colr, 0.95), 3))
        num = vv / 1e6
        s = f"{num:.0f}M" if num >= 1.5 else (f"{vv / 1e3:.0f}k")
        done = q >= 0.85
        txt(c, ("<" if i > 0 and done else "") + (lab.lstrip("<") if done else s), x + 85, top - 20, K["text"], 1, 44, "Bold", mono=True, align="center")
        txt(c, yr, x + 85, 1350, K["text"], 1, 34, "SemiBold", mono=True, align="center")
        txt(c, who, x + 85, 1395, K["text2"], 1, 28, align="center")
        tap = clamp((t - ti + 0.25) / 0.25) * (1 - clamp((t - ti - 0.6) / 0.3))   # a pointer taps the spoken year
        if tap > 0:
            press = 1 - 0.18 * math.sin(clamp((t - ti) / 0.2) * math.pi)
            px, py = x + 150, 1300
            c.save(); c.translate(px, py); c.scale(press, press)
            ptr = skia.Path(); ptr.moveTo(0, 0); ptr.lineTo(0, 44); ptr.lineTo(12, 33); ptr.lineTo(22, 54); ptr.lineTo(30, 50)
            ptr.lineTo(20, 30); ptr.lineTo(36, 30); ptr.close()
            c.drawPath(ptr, D.paint(col(K["text"], tap)))
            c.drawPath(ptr, D.paint(col(K["bg"], tap), 2.5))
            c.restore()
            if 0 <= t - ti < 0.45:
                c.drawCircle(px, py, lerp(6, 40, (t - ti) / 0.45), D.paint(col(K["text"], tap * (1 - (t - ti) / 0.45)), 3))
    txt(c, "estimates under each paper's assumptions", 90, 696, K["text2"], ka * 0.9, 26)


# ------------------------------------------------------------------ S5 harvest now, decrypt later (2D version of the Blender shot)
def _years(c, t, t0, k_end=1.0):
    """The time-warp: year markers rush toward the camera, ending on the unknown Q-day."""
    q = t - t0
    if q <= 0:
        return
    for i, yr in enumerate(("2027", "2028", "2029", "2030", "2031", "…")):
        p = q * 2.2 - i * 0.35
        if 0 < p < 1:
            s = lerp(0.4, 3.0, p ** 2)
            a = math.sin(math.pi * p)
            txt(c, yr, CX, 900 + 30 * s, K["text2"], a * k_end, 60 * s, "Bold", mono=True, align="center")


def harvest_labels(self, c, t, door_at, warp_at, qday_at, overlay=False):
    kicker(c, 2, "Threat", io(t / 0.3))
    highlighter(c, "harvest now, decrypt later", 90, 470, 50, (t - self.w("recorded", 0.5)) / 0.8, K["amber"], "Bold", hot="harvest now")
    kd = clamp((t - door_at) / 0.4)
    if kd > 0 and t < warp_at + 0.2:
        chip(c, 90, 1310, "today", K["amber"], kd)
        txt(c, "traffic recorded", 250, 1322, K["text2"], kd, 32)
    _years(c, t, warp_at)
    kq = clamp((t - qday_at) / 0.4)
    if kq > 0:
        chip(c, 90, 1310, "Q-day", K["red"], kq)
        txt(c, "future, date unknown", 260, 1322, K["text"], kq, 34, "SemiBold")


def ln_vault(self, c, t):
    depth(self, c, t, 5)
    t_r = self.w("recorded", 0.5)
    door_at = self.w("today", 1.6) + 0.3
    warp_at = self.w("decrypted", 2.4)
    qday_at = self.w("fix", 3.6) - 0.2
    # the vault: a room outline with shelves; amber packets stream in and stack
    k0 = io(t / 0.4)
    x0, y0, w, h = 190, 640, 700, 560
    box(c, x0, y0, w, h, 20, K["panel"], K["border"], 3, k0, shadow=True)
    for s in range(3):
        c.drawLine(x0 + 40, y0 + 160 + s * 150, x0 + w - 220, y0 + 160 + s * 150, D.paint(col(K["border"], k0), 4))
    n = int(clamp((t - t_r) / 2.0) * 15)
    for i in range(15):
        sx, sy = x0 + 60 + (i % 5) * 80, y0 + 120 + (i // 5) * 150
        if i < n:
            c.drawRoundRect(skia.Rect.MakeXYWH(sx, sy, 56, 38), 6, 6, D.paint(col(K["amber"], 0.9)))
        elif i == n and t > t_r:
            q = ((t - t_r) / 2.0 * 15) % 1
            c.drawRoundRect(skia.Rect.MakeXYWH(lerp(1080, sx, io(q)), lerp(400, sy, io(q)), 56, 38), 6, 6, D.paint(col(K["amber"], 0.9)))
    # the door: swings shut on "today", cracks open with red light at Q-day
    shut = io((t - door_at) / 0.6)
    crack_k = io((t - qday_at) / 0.6)
    dw = (w - 520) * 0 + 200
    open_k = 1 - shut + 0.35 * crack_k
    dx = x0 + w - dw
    c.save()
    c.translate(dx + dw, 0)
    c.scale(lerp(1.0, 0.18, clamp(open_k)), 1.0)
    c.translate(-(dx + dw), 0)
    box(c, dx, y0, dw, h, 16, "#1E2530", K["text2"], 4, k0)
    gear(c, dx + dw / 2, y0 + h / 2, 52, t * 0.4 + shut * 3, K["text2"], k0, 8)
    c.restore()
    if crack_k > 0:
        D.halo(c, dx + dw - 20, y0 + h / 2, 260, K["red"], 0.45 * crack_k)
        c.drawLine(dx + dw - 6, y0 + 40, dx + dw - 6, y0 + h - 40, D.paint(col(K["red"], crack_k), 8))
    harvest_labels(self, c, t, door_at, warp_at, qday_at)


# ------------------------------------------------------------------ S6 the hybrid lock (2D version of the Blender shot)
def hybrid_labels(self, c, t, slot_at, pry_at, overlay=False):
    kicker(c, 3, "Fix", io(t / 0.3))
    t_n = self.w("isn't", 0.3)
    kn = clamp((t - t_n) / 0.4)
    txt(c, "post-quantum ≠ quantum encryption", 90, 470, K["text"], kn, 44, "Bold")
    t_a = self.w("old", 2.8) - 0.6
    wx = chip(c, 90, 1345, "X25519", K["amber"], clamp((t - t_a) / 0.4))
    txt(c, "classical", 90 + (wx or 140) + 16, 1356, K["amber"], clamp((t - t_a) / 0.4), 30)
    t_m = self.w("ML-KEM,", 2.0)
    km = clamp((t - t_m) / 0.4)
    w = D.make_font(30, "SemiBold", mono=True).measureText("ML-KEM") + 32
    chip(c, 990 - w, 1345, "ML-KEM", K["teal"], km)
    txt(c, "post-quantum", 990 - w - 16, 1356, K["teal"], km, 30, align="right")
    ks = clamp((t - slot_at - 0.3) / 0.4)
    txt(c, "hybrid: X25519MLKEM768 · RFC 10024", CX, 1262, K["text2"], ks, 30, mono=True, align="center")
    t_b = self.w("safe.", 6.5)
    highlighter(c, "safe if either holds", 90, 560, 44, (t - t_b + 0.3) / 0.6, K["teal"], "SemiBold", hot="either holds", a=clamp((t - t_b + 0.6) / 0.3))


def ln_hybrid(self, c, t):
    depth(self, c, t, 6)
    t_m = self.w("ML-KEM,", 2.0)
    slot_at = self.w("old", 2.8) + 0.3
    pry_at = self.w("either", 6.0)
    k0 = io(t / 0.6)
    rot = lerp(-25, 0, io(t / 1.4))
    closed = io((t - slot_at - 0.2) / 0.35)
    c.save(); c.translate(CX, 1030); c.rotate(rot * 0.3); c.translate(-CX, -1030)
    padlock(c, CX, 1030, 1.2, k0, K["text"], 1 - closed, K["teal"] if closed > 0.5 else None, t=t)
    c.restore()
    for side, colr, t_in in ((-1, K["amber"], slot_at - 1.0), (1, K["teal"], min(t_m + 0.2, slot_at - 0.6))):
        q = io((t - t_in) / 0.8)
        if q <= 0:
            continue
        x = lerp(CX + side * 620, CX + side * 40, q)
        flick = 1.0
        if side < 0 and t > pry_at:                    # the attacker pries: the classical key flickers, the teal one holds
            flick = 0.45 + 0.55 * abs(math.sin((t - pry_at) * 22))
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 90 if side > 0 else x - 10, 1048, 100, 26), 8, 8, D.paint(col(colr, flick)))
        c.drawCircle(x + side * 110, 1061, 34, D.paint(col(colr, flick), 9))
    if closed > 0:
        q = (t - slot_at - 0.4) / 0.9
        if 0 < q < 1:
            c.drawCircle(CX, 1030, lerp(120, 420, q), D.paint(col(K["teal"], 1 - q), 6))
    kq = io((t - pry_at) / 0.4)
    if kq > 0:
        qchip(c, CX - 330, 760, 0.55, kq * 0.85, t)
        c.drawLine(CX - 270, 820, CX - 150, 980, D.paint(col(K["red"], kq * (0.5 + 0.5 * math.sin(t * 20))), 5))
    hybrid_labels(self, c, t, slot_at, pry_at)


# ------------------------------------------------------------------ S7 adoption gauges
def gauge(c, x, y, r, v, colr, a, width=30):
    rect = skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r)
    p = D.paint(col(K["border"], a), width); p.setStrokeCap(skia.Paint.kRound_Cap)
    path = skia.Path(); path.addArc(rect, 135, 270)
    c.drawPath(path, p)
    if v > 0:
        p2 = D.paint(col(colr, a), width); p2.setStrokeCap(skia.Paint.kRound_Cap)
        path2 = skia.Path(); path2.addArc(rect, 135, 270 * v)
        c.drawPath(path2, p2)


def ln_gauges(self, c, t):
    depth(self, c, t, 7)
    k0 = io(t / 0.35)
    kicker(c, 4, "Status", k0)
    t_s = self.w("seventy-three", 1.6)
    ks = clamp((t - t_s + 0.2) / 1.0)
    v = 73 * (spring(ks, 1.6) if ks < 1 else 1.0)    # the needle sweeps past 73 and settles
    gauge(c, CX, 790, 250, v / 100, K["teal"], k0)
    ang = math.radians(135 + 270 * v / 100)
    c.drawLine(CX, 790, CX + math.cos(ang) * 150, 790 + math.sin(ang) * 150, D.paint(col(K["text"], k0), 6))
    c.drawCircle(CX, 790, 14, D.paint(col(K["text"], k0)))
    for j in range(2):                                 # a ripple pulse on "seventy-three percent"
        q = (t - t_s - 0.9 - j * 0.25) / 0.9
        if 0 < q < 1:
            c.drawCircle(CX, 790, lerp(250, 400, q), D.paint(col(K["teal"], 0.6 * (1 - q)), 4))
    txt(c, f"{min(v, 73):.0f}%", CX, 1030, K["text"], k0, 96, "Bold", mono=True, align="center")
    txt(c, "of human connections to Cloudflare", CX, 1110, K["text"], k0, 36, "SemiBold", align="center")
    txt(c, "use a post-quantum key exchange", CX, 1156, K["text"], k0, 36, "SemiBold", align="center")
    txt(c, "Cloudflare, 3 Dec 2026", CX, 1198, K["text2"], k0, 28, align="center")
    t_o = self.w("exchange.", 4.6) - 0.2
    ko = io((t - t_o) / 0.5)
    if ko > 0:
        ko2 = clamp((t - t_o) / 0.8)
        v2 = 15 * (spring(ko2, 2.0) if ko2 < 1 else 1.0)
        gauge(c, 200, 1320, 85, v2 / 100, K["amber"], ko, 16)
        txt(c, f"~{min(v2, 15):.0f}%", 200, 1336, K["text"], ko, 44, "Bold", mono=True, align="center")
        txt(c, "origin servers · Cloudflare, 29 Sept 2026", 350, 1285, K["amber"], ko, 30, "SemiBold")
        txt(c, "the gap is behind the edge", 350, 1333, K["text2"], ko, 30)


# ------------------------------------------------------------------ S8 the NIST timeline
def ln_timeline(self, c, t):
    depth(self, c, t, 8)
    k0 = io(t / 0.35)
    kicker(c, 5, "Deadline", k0)
    t_n = self.w("Not", 1.2)
    highlighter(c, "Is RSA dead? Not yet.", 90, 480, 60, (t - t_n) / 0.5, K["amber"], "Bold", hot="Not yet.")
    y = 900
    x0, x1 = 220, 900
    yx = lambda yr: lerp(x0, x1, (yr - 2024) / 12)
    c.drawLine(x0, y, x1 * k0 + x0 * (1 - k0), y, D.paint(col(K["text2"], k0), 4))
    marks = [(2024, "FIPS 203 / 204", "ML-KEM, ML-DSA", K["teal"], None), (2030, "deprecated", "after 2030", K["amber"], "deprecates"),
             (2035, "disallowed", "after 2035", K["red"], "disallows")]
    for i, (yr, lab, sub, colr, word) in enumerate(marks):
        ti = self.w(word, 3.0 + i) if word else 0.4
        k = io((t - ti) / 0.45)
        if k <= 0:
            continue
        x = yx(yr)
        c.drawCircle(x, y, 16 * k, D.paint(col(colr, k)))
        up = i % 2 == 0
        txt(c, str(yr), x, y + (-60 if up else 90), colr, k, 44, "Bold", mono=True, align="center")
        txt(c, lab, x, y + (-120 if up else 140), K["text"], k, 34, "SemiBold", mono=(i == 0), align="center")
        txt(c, sub, x, y + (-165 if up else 182), K["text2"], k, 28, align="center")
    # RSA and ECC chips ride the timeline toward 2035
    t_m = self.w("deprecates", 3.0) - 0.4
    t_d = self.w("disallows", 5.0)
    yr = lerp(2024, 2030, io(clamp((t - 0.4) / max(0.1, t_m + 0.6 - 0.4)))) if t < t_m + 0.6 else \
        lerp(2030, 2035.6, io(clamp((t - t_m - 0.6) / max(0.1, t_d + 0.4 - t_m - 0.6))))
    px = yx(min(yr, 2035.6))                           # the playhead travels the timeline with the voice
    c.drawLine(px, y + 30, px, y + 420, D.paint(col(K["text"], 0.55 * k0), 2.5))
    tri = skia.Path(); tri.moveTo(px - 12, y + 44); tri.lineTo(px + 12, y + 44); tri.lineTo(px, y + 24); tri.close()
    c.drawPath(tri, D.paint(col(K["text"], k0)))
    grey = clamp((yr - 2030) / 0.6) * 0.5 + clamp((yr - 2035) / 0.6) * 0.5   # amber -> grey as they pass 2030, then 2035
    for j, (nm, dy) in enumerate((("RSA", 300), ("ECC", 380))):
        chip(c, px - 50 + 4 * math.sin(t * 2 + j), y + dy, nm, mix_hex(K["amber"], K["grey"], grey), k0)


# ------------------------------------------------------------------ S9 this week: the NSA's push (reported)
def ln_statements(self, c, t):
    depth(self, c, t, 9)
    k0 = io(t / 0.35)                                  # the spoken "In early December" is on screen before the card
    kicker(c, 5, "This week", k0)
    headline(c, "Early December", 470, k0)
    t_n = self.w("NSA", 0.6)
    k = io((t - min(t_n - 0.2, 0.3)) / 0.5)            # the card flips in early: no near-empty frames before "NSA"
    if k > 0:
        y, x = 640, 90
        flip = lerp(90, 0, spring(clamp(k / 0.8))) if k < 0.8 else 0.0    # flips in like a 3D card, edge-on first
        if flip <= 80:
            c.save()
            c.concat(persp(-flip, 0, CX, y + 150))
            card(c, x, y, 900, 300, min(1, k * 1.5), K["amber"], t)
            txt(c, "NSA · 2 Dec 2026", x + 40, y + 70, K["amber"], k, 32, "SemiBold", mono=True)
            txt(c, "national security systems:", x + 40, y + 145, K["text"], k, 38, "SemiBold")
            txt(c, "speed up the switch", x + 40, y + 200, K["text"], k, 38, "SemiBold")
            txt(c, "to post-quantum cryptography (reported)", x + 40, y + 260, K["text2"], k, 28)
            c.restore()


# ------------------------------------------------------------------ S10 the takeaway, on its own beat
def ln_takeaway(self, c, t):
    depth(self, c, t, 10)
    out = io(t / 0.5)                                  # the padlock stays; its key swaps from amber to teal
    t_l = self.w("locks", 1.6)
    sw = io((t - t_l) / 0.6)
    colr = K["teal"] if sw > 0.5 else K["amber"]
    padlock(c, CX, 900, 1.5, out, K["text"], 0.0, colr, t=t)
    keyhole(c, CX, 910, 1.5, colr, out)
    gb = (t - t_l - 0.3) / 0.8                         # the swap: a teal glow burst with short rays
    if 0 < gb < 1:
        D.halo(c, CX, 900, lerp(120, 420, gb), K["teal"], 0.6 * (1 - gb))
        for r in range(12):
            a = r * math.pi / 6 + 0.2
            r0, r1 = lerp(150, 260, gb), lerp(190, 360, gb)
            c.drawLine(CX + math.cos(a) * r0, 900 + math.sin(a) * r0, CX + math.cos(a) * r1, 900 + math.sin(a) * r1,
                       D.paint(col(K["teal"], 0.8 * (1 - gb)), 5))
    t_s = self.w("stays.", 0.5)
    txt(c, "HTTPS stays.", CX, 1300, K["text"], clamp((t - t_s + 0.3) / 0.4), 64, "Bold", align="center")
    txt(c, "Its locks are being changed.", CX, 1380, K["teal"], clamp((t - t_l + 0.2) / 0.4), 48, "SemiBold", align="center")


# ------------------------------------------------------------------ S11 one page to save
STEPS3 = [("1", "NOW", "Key exchange", "hybrid X25519 + ML-KEM (RFC 10024)", K["teal"]),
          ("2", "LATER", "Certificates", "post-quantum signatures (ML-DSA, FIPS 204)", K["amber"]),
          ("3", "2030 / 2035", "RSA and ECC", "deprecated after 2030, disallowed after 2035", K["red"])]


def ln_summary(self, c, t):
    k0 = io(t / 0.4)
    txt(c, "HTTPS and RSA:", 90, 380, K["text"], k0, 58, "Bold")
    txt(c, "the post-quantum switch", 90, 446, K["teal"], k0, 46, "SemiBold")
    txt(c, "3 steps", 90, 535, K["text2"], k0, 30, "SemiBold", mono=True)
    for i, (n, when, what, how, colr) in enumerate(STEPS3):
        k = io((t - 0.15 - i * 0.14) / 0.4)
        y = 560 + i * 140
        box(c, 90, y, 900, 122, 16, K["panel"], K["border"], 2, k)
        c.drawRect(skia.Rect.MakeXYWH(90, y, 8, 122), D.paint(col(colr, k)))
        c.drawCircle(158, y + 61, 30, D.paint(col(colr, 0.18 * k)))
        c.drawCircle(158, y + 61, 30, D.paint(col(colr, k), 3))
        txt(c, n, 158, y + 74, colr, k, 36, "Bold", mono=True, align="center")
        txt(c, f"{when} · {what}", 214, y + 50, colr, k, 30, "SemiBold", mono=True)
        txt(c, how, 214, y + 96, K["text"], k, 32)
    ka = io((t - 0.6) / 0.4)
    txt(c, "Adoption", 90, 1030, K["text2"], ka, 30, "SemiBold", mono=True)
    for i, (v, lab, sub1, sub2, colr) in enumerate(((73, "73%", "of human connections", "Cloudflare, 3 Dec 2026", K["teal"]),
                                                    (15, "~15%", "of origin servers", "Cloudflare, 29 Sept 2026", K["amber"]))):
        k = io((t - 0.7 - i * 0.15) / 0.4)
        gy = 1135 + i * 150                                # one row per number: gauge left, label right
        gauge(c, 185, gy, 62, v / 100 * min(1.0, k * 1.2), colr, k, 14)
        txt(c, lab, 185, gy + 14, K["text"], k, 34, "Bold", mono=True, align="center")
        txt(c, sub1, 290, gy - 4, K["text"], k, 32, "SemiBold")
        txt(c, sub2, 290, gy + 38, K["text2"], k, 26)
    kd = io((t - 1.0) / 0.4)
    txt(c, "Doesn't change", 90, 1470, K["text2"], kd, 30, "SemiBold", mono=True)
    txt(c, "HTTPS stays · RSA is not known to be broken", 90, 1522, K["text"], kd, 34, "SemiBold")
    txt(c, "Sources: NIST IR 8547, FIPS 203/204, IETF RFC 10024, Cloudflare", 90, 1600, K["text2"], k0, 26)


_RAW = dict(ln_hook=ln_hook, ln_padlock=ln_padlock, ln_handshake=ln_handshake, ln_estimates=ln_estimates, ln_vault=ln_vault,
              ln_hybrid=ln_hybrid, ln_gauges=ln_gauges, ln_timeline=ln_timeline, ln_statements=ln_statements, ln_takeaway=ln_takeaway, ln_summary=ln_summary)
SCENES = {k: rig(f, k) for k, f in _RAW.items()}


# ------------------------------------------------------------------ overlays on the two Blender hero shots (shot3d hook)
class _W:
    """Word timing for the overlays (the 3D scene has the same cue_t as a dev scene)."""
    def __init__(self, ms):
        self.ms = ms

    def w(self, word, default=0.0, off=0.0):
        return self.ms.cue_t({"word": word}, default) + off


def shot_overlay(self, c, t, f):
    kind = self.sc.spec["params"]["lock"]
    me = _W(self)
    if kind == "xray":                                 # S2 on the shared 3D padlock: the labels only
        k0 = io(t / 0.4)
        highlighter(c, "HTTPS isn't going anywhere", 90, 470, 52, (t - me.w("isn't", 0.6)) / 0.9, K["teal"], "Bold", hot="isn't going anywhere")
        t_c = me.w("changing", 2.4)
        callout(c, CX + 60, 1000, 640, 1330, "key exchange", clamp((t - me.w("agrees", t_c + 0.8)) / 0.4), K["amber"], HUDP, 34)
        t_a = me.w("anywhere.", 1.4)
        chip(c, 90, 1330, "TLS", K["teal"], clamp((t - t_a) / 0.4))
        txt(c, "the padlock stays", 210, 1341, K["text2"], clamp((t - t_a) / 0.4), 32)
    elif kind == "vault":
        harvest_labels(me, c, t, me.w("today", 1.6) + 0.3, me.w("decrypted", 2.4), me.w("fix", 3.6) - 0.2, True)
    elif kind == "hybrid":
        hybrid_labels(me, c, t, me.w("old", 2.8) + 0.3, me.w("either", 6.0), True)
    from .devscenes import light_leak
    for cue in self.sc.spec.get("leaks", []):
        light_leak(c, t, me.w(cue.get("word", ""), -9) if isinstance(cue, dict) else float(cue), K["teal"])
