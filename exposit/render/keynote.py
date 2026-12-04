"""Cloud-keynote scenes for "AWS re:Invent 2026: everything that matters, in 60 seconds" (dev_scene kinds ck_*), and
the overlays drawn over its two Blender shots (params "keynote": "control" | "compute").

The visual story is "the governed agent": one glowing agent core in the centre; each announcement adds a layer around
it, so the video builds one picture. Navy dotted grid, amber highlights, cyan for data and flow, green = GA,
amber outline = Preview / Gated preview, grey = Coming, cream text. Product names in JetBrains Mono, as plain text:
no logos, no keynote photos, no faces. Labels >= 30 px; key text between y 320 and 1530 (the HUD owns y 228-300);
numbers roll up; callouts appear on the spoken word; idle parts breathe. Bound onto devscenes.Scene."""
from __future__ import annotations
import math
import skia
from . import design as D
from .design import col, clamp, lerp, spring
from .devscenes import W, txt, box, io
from .hud import roll, callout
from .proof import word_span, hl_k, check_mark, breathe

K = dict(bg="#0B1626", panel="#122238", border="#24364F", text="#F4F1EA", text2="#A9B4C2", amber="#FF9F1C",
         cyan="#3DD6D0", green="#7FB77E", grey="#8A94A3", red="#E5604D", blue="#7F95B2")
HUDP = dict(bg=K["bg"], border=K["border"], text=K["text"], text2=K["text2"], orange=K["amber"], teal=K["cyan"], red=K["red"])
CX, CY = 540.0, 880.0                                    # where the agent core lives


# ------------------------------------------------------------------ shared pieces
def chip(c, x, y, status, k=1.0, align="left"):
    """A status chip: GA (green fill), Preview / Gated preview (amber outline), Announced (grey-blue), Coming (grey).
    Returns its width."""
    if k <= 0 or not status:
        return 0.0
    f = D.make_font(30, "SemiBold")
    w = f.measureText(status) + 32
    x0 = x - (w if align == "right" else w / 2 if align == "center" else 0)
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y - 23, w, 46), 23, 23)
    if status == "GA":
        c.drawRRect(r, D.paint(col(K["green"], k)))
        D.put_text(c, status, x0 + 16, y + 11, f, col(K["bg"], k))
    elif status == "Announced":                            # neutral: announced, no official availability status
        c.drawRRect(r, D.paint(col(K["blue"], 0.22 * k)))
        c.drawRRect(r, D.paint(col(K["blue"], k), 2))
        D.put_text(c, status, x0 + 16, y + 11, f, col("#C9D6E8", k))
    elif status == "Coming":
        c.drawRRect(r, D.paint(col(K["grey"], 0.18 * k)))
        c.drawRRect(r, D.paint(col(K["grey"], k), 2))
        D.put_text(c, status, x0 + 16, y + 11, f, col(K["grey"], k))
    else:                                                  # Preview / Gated preview
        c.drawRRect(r, D.paint(col(K["bg"], 0.9 * k)))
        p = D.paint(col(K["amber"], k), 2.5)
        if status.startswith("Gated"):
            p.setPathEffect(skia.DashPathEffect.Make([10.0, 6.0], 0.0))
        c.drawRRect(r, p)
        D.put_text(c, status, x0 + 16, y + 11, f, col(K["amber"], k))
    return w


def product(c, name, x, y, k, status=None, size=40, colr=None, align="left"):
    """A product name in mono with its status chip after it."""
    if k <= 0:
        return
    f = D.make_font(size, "Regular", mono=True)
    w = f.measureText(name)
    x0 = x - (w if align == "right" else w / 2 if align == "center" else 0)
    if align == "center" and status:
        x0 -= (D.make_font(30, "SemiBold").measureText(status) + 52) / 2
    D.put_text(c, name, x0, y, f, col(colr or K["text"], k))
    chip(c, x0 + w + 20, y - size * 0.32, status, k)


def core(c, x, y, r, t, k=1.0, label=None, colr=None):
    """The glowing AI-agent core: a soft halo, a bright disc, a hexagon outline and three orbiting dots."""
    if k <= 0:
        return
    colr = colr or K["amber"]
    s = breathe(t, 2.4, 0.03)
    D.halo(c, x, y, r * 2.6 * s, colr, 0.35 * k)
    c.drawCircle(x, y, r * s, D.paint(col(colr, 0.85 * k)))
    c.drawCircle(x, y, r * 0.62 * s, D.paint(col("#FFE2B0", 0.9 * k)))
    hp = skia.Path()
    for i in range(6):
        a = math.pi / 6 + i * math.pi / 3 + t * 0.25
        (hp.moveTo if i == 0 else hp.lineTo)(x + math.cos(a) * r * 1.35, y + math.sin(a) * r * 1.35)
    hp.close()
    c.drawPath(hp, D.paint(col(colr, 0.7 * k), 3))
    for i in range(3):
        a = t * 1.3 + i * 2 * math.pi / 3
        c.drawCircle(x + math.cos(a) * r * 1.75, y + math.sin(a) * r * 0.9 * 1.75, 6, D.paint(col(K["cyan"], 0.9 * k)))
    if label:
        txt(c, label, x, y + r * 1.35 + 70, K["text"], k, 44, mono=True, align="center")


def headline(c, s, y, a=1.0, colr=None, size=64, x=90.0, align="left"):
    txt(c, s, x, y, colr or K["text"], a, size, "Bold", align=align)


def kicker(c, n, s, a):
    """The small step kicker above a headline: "02 · CONTROL"."""
    txt(c, f"{n:02d} · {s.upper()}", 90, 380, K["amber"], a, 30, "SemiBold", mono=True)


def highlight(c, x, y, w, k, colr=None, a=0.38):
    """A highlighter stroke behind a word (x, baseline y, width), drawn left to right as it is spoken."""
    if k <= 0:
        return
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 8, y - 44, w * k + 16, 58), 8, 8), D.paint(col(colr or K["amber"], a)))


def say(c, s, x, y, a, size=40, colr=None, hot=None, hot_k=0.0, weight="SemiBold", hot_col=None):
    """One line of text; the substring `hot` gets a highlighter stroke with progress hot_k."""
    f = D.make_font(size, weight)
    if hot and hot in s and hot_k > 0:
        x0 = x + f.measureText(s[:s.index(hot)])
        highlight(c, x0, y, f.measureText(hot), hot_k, hot_col)
    D.put_text(c, s, x, y, f, col(colr or K["text"], a))


def leader_label(self, c, t, tx, ty, lx, ly, text, word, colr=None, align="left", default=1.0):
    t0 = self.w(word, default)
    callout(c, tx, ty, lx, ly, text, io((t - t0) / 0.45), colr or K["amber"], HUDP, align=align)


# ------------------------------------------------------------------ S1 hook: five days on a calendar strip
DAYS = [("MON", "30", "NOV"), ("TUE", "1", "DEC"), ("WED", "2", "DEC"), ("THU", "3", "DEC"), ("FRI", "4", "DEC")]


def ck_hook(self, c, t):
    if t < 0.2:                                            # black, then the strip
        return
    k0 = io((t - 0.2) / 0.4)
    txt(c, "AWS re:Invent 2026", 90, 520, K["amber"], k0, 36, "SemiBold", mono=True)
    t_five = self.w("five", 1.8)
    t_hap = self.w("happened", 1.0)
    # the 5-day strip flips in quickly, one tile at a time
    x0, tw_, gap, y0, th = 70.0, 176.0, 15.0, 640.0, 270.0
    for i, (wd, dn, mo) in enumerate(DAYS):
        ti = 0.3 + i * 0.16
        k = clamp((t - ti) / 0.3)
        if k <= 0:
            continue
        x = x0 + i * (tw_ + gap)
        lit = clamp((t - t_five - i * 0.08) / 0.25)       # on "five days" the tiles light in sequence
        sy = spring(k)
        c.save(); c.translate(x + tw_ / 2, y0 + th / 2); c.scale(1.0, max(0.02, sy) * breathe(t + i, 3.0, 0.006)); c.translate(-(x + tw_ / 2), -(y0 + th / 2))
        box(c, x, y0, tw_, th, 18, K["panel"], K["amber"] if lit > 0 else K["border"], 2.5, min(1.0, k * 1.5), shadow=True)
        c.drawRect(skia.Rect.MakeXYWH(x, y0, tw_, 58), D.paint(col(K["amber"] if lit > 0 else K["border"], (0.25 + 0.6 * lit) * k)))
        txt(c, wd, x + tw_ / 2, y0 + 42, K["text"], k, 30, "SemiBold", mono=True, align="center")
        txt(c, dn, x + tw_ / 2, y0 + 175, K["amber"] if lit > 0 else K["text"], k, 88, "Bold", align="center")
        txt(c, mo, x + tw_ / 2, y0 + 235, K["text2"], k, 30, "SemiBold", mono=True, align="center")
        c.restore()
    # the counter rolls up on "five days" (only what the official page states: Nov 30 - Dec 4)
    kc = io((t - t_five + 0.1) / 0.4)
    if kc > 0:
        v = roll(5, t, t_five, 0.7)
        txt(c, "{:.0f}".format(max(1.0, v)), 90, 1110, K["amber"], kc, 120, "Bold", mono=True)
        txt(c, "days", 190, 1110, K["text"], kc, 56, "Bold")
        txt(c, "Nov 30 - Dec 4, Las Vegas", 90, 1170, K["text2"], kc, 32)
    for j, (n, label, at) in enumerate(self.sp.get("counters", [])):   # optional extra counters (verified figures only)
        tj = self.at(at, 2.5)
        kj = io((t - tj) / 0.4)
        if kj > 0:
            txt(c, "{:,.0f}".format(roll(float(n), t, tj, 0.9)) + label, 560, 1110 + j * 70, K["text"], kj, 48, "Bold", mono=True)
    # "the whole week in one minute": a thin bar sweeps under the strip
    t_w = self.w("whole", 3.9)
    kw = io((t - t_w) / 0.9)
    if kw > 0:
        c.drawRoundRect(skia.Rect.MakeXYWH(70, 950, 940 * kw, 8), 4, 4, D.paint(col(K["cyan"], 0.9)))
        txt(c, "the whole week, 1 minute", 1010, 1010, K["cyan"], io((t - t_w - 0.3) / 0.3), 30, "SemiBold", align="right")


# ------------------------------------------------------------------ S2 model: Ergo
STATS = [("1.1", "T", "parameters", "trillion", 1), ("55", "B", "active", "parameters,", 1),
         ("1", "M", "token context", "parameters,", 1), ("$1", "", "per 1M input tokens", "dollar", 1)]


def ck_model(self, c, t):
    k0 = io(t / 0.35)
    kicker(c, 1, "Model", k0)
    t_e = self.w("Ergo", 1.2)
    core(c, CX, 700, 70, t, 1.0)
    ke = io((t - t_e) / 0.4)
    if ke > 0:                                             # the core "lights up": a ring flash on the name
        q = clamp((t - t_e) / 0.8)
        c.drawCircle(CX, 700, 70 + q * 220, D.paint(col(K["amber"], 0.6 * (1 - q)), 4))
    # open weights: a tag and a download arrow into a tray (no logo)
    t_o = self.w("open", 2.0)
    ko = io((t - t_o) / 0.4)
    if ko > 0:
        box(c, 640, 560, 330, 60, 30, K["bg"], K["cyan"], 2.5, ko)
        txt(c, "open weights", 805, 601, K["cyan"], ko, 32, "SemiBold", align="center")
        y = 640 + ((t - t_o) * 70) % 60
        c.drawLine(900, 650, 900, y + 40, D.paint(col(K["cyan"], 0.8 * ko), 4))
        p = skia.Path(); p.moveTo(886, y + 30); p.lineTo(900, y + 46); p.lineTo(914, y + 30)
        c.drawPath(p, D.paint(col(K["cyan"], ko), 4))
        c.drawLine(860, 712, 940, 712, D.paint(col(K["cyan"], ko), 4))
        txt(c, "Hugging Face + Bedrock", 990, 790, K["text2"], ko, 30, align="right")
    # four stat tiles roll up on their words
    for i, (num, unit, label, word, occ) in enumerate(STATS):
        ti = self.w(word, 3.0 + i * 0.8) + (0.5 if i == 2 else 0.0) + (-0.1 if i < 2 else 0.0)
        if i == 1:
            ti = self.w("trillion", 3.0) + 0.45
        k = io((t - ti) / 0.4)
        if k <= 0:
            continue
        x, y = 90 + (i % 2) * 460, 980 + (i // 2) * 200
        box(c, x, y, 440, 180, 20, K["panel"], K["amber"] if i in (0, 3) else K["border"], 2.5, k, shadow=True)
        if num == "$1":
            v = "${:.0f}".format(max(0.0, roll(1, t, ti, 0.6)))
        elif num == "1.1":
            v = "{:.1f}".format(roll(1.1, t, ti, 0.8))
        else:
            v = "{:.0f}".format(roll(float(num), t, ti, 0.8))
        txt(c, v + unit, x + 30, y + 92, K["amber"] if i in (0, 3) else K["text"], k, 72, "Bold", mono=True)
        txt(c, label, x + 30, y + 146, K["text2"], k, 30)
    product(c, "Amazon Ergo", CX, 885, io((t - t_e) / 0.4), self.sp.get("status", "Announced"), 40, align="center")


# ------------------------------------------------------------------ S4 security: Continuum, find -> validate -> fix
STEPS4 = [("Find", "risky query in handler()", "find", "cyan"), ("Validate", "risk confirmed", "validate", "red"),
          ("Recommend", "next steps recommended", "recommend", "green")]


def ck_security(self, c, t):
    k0 = io(t / 0.35)
    kicker(c, 3, "Security", k0)
    headline(c, "Find. Validate. Recommend.", 470, k0, size=56)
    t_c = self.w("Continuum", 1.0)
    product(c, "AWS Continuum", 90, 580, io((t - t_c) / 0.4), self.sp.get("status", "Preview"), 40)
    for i, (title, sub, word, tone) in enumerate(STEPS4):
        ti = self.w(word, 1.6 + i * 0.6)
        y = 700 + i * 250
        k = io((t - (t_c + 0.15 * i)) / 0.45)              # the flow appears with the name, each step lights on its word
        if k <= 0:
            continue
        on = clamp((t - ti) / 0.35)
        colr = K[tone]
        box(c, 90, y, 900, 180, 22, K["panel"], colr if on > 0 else K["border"], 2.5, k, shadow=True)
        if on > 0:
            D.halo(c, 180, y + 90, 80, colr, 0.25 * on)
        c.drawCircle(180, y + 90, 44, D.paint(col(colr if on > 0 else K["border"], k), 4))
        if i == 0 and on > 0:                              # a magnifier
            c.drawCircle(174, y + 84, 18, D.paint(col(colr, on), 4))
            c.drawLine(187, y + 97, 200, y + 110, D.paint(col(colr, on), 5))
        elif i == 1 and on > 0:                            # a flag
            c.drawLine(168, y + 64, 168, y + 118, D.paint(col(colr, on), 4))
            p = skia.Path(); p.moveTo(168, y + 64); p.lineTo(204, y + 76); p.lineTo(168, y + 88); p.close()
            c.drawPath(p, D.paint(col(colr, on)))
        elif i == 2:
            check_mark(c, 180, y + 90, 46, colr, on)
        txt(c, title, 260, y + 78, colr if on > 0 else K["text"], k, 48, "Bold")
        txt(c, sub, 260, y + 132, K["text2"] if on <= 0 else K["text"], k, 32, mono=True)
        if i == 0 and 0 < t - ti < 1.1:                    # the scan line sweeps the first card
            q = io((t - ti) / 1.0)
            c.drawRect(skia.Rect.MakeXYWH(lerp(110, 960, q), y + 12, 6, 156), D.paint(col(K["cyan"], 0.9)))
        if i < 2:                                          # the arrow down to the next step
            ka = clamp((t - self.w(STEPS4[i + 1][2], 2.0) + 0.3) / 0.3)
            c.drawLine(540, y + 184, 540, y + 184 + 62 * ka, D.paint(col(K["text2"], k), 4))
            if ka > 0.95:
                p = skia.Path(); p.moveTo(526, y + 232); p.lineTo(540, y + 248); p.lineTo(554, y + 232)
                c.drawPath(p, D.paint(col(K["text2"], k), 4))


# ------------------------------------------------------------------ S5 data: DuckDB + Athena | Aurora branching
def cylinder(c, x, y, w, h, colr, k, fill_a=0.14):
    if k <= 0:
        return
    e = w * 0.22
    r = skia.Rect.MakeXYWH(x, y, w, e)
    body = skia.Path()
    body.addRect(skia.Rect.MakeXYWH(x, y + e / 2, w, h))
    c.drawPath(body, D.paint(col(colr, fill_a * k)))
    c.drawOval(skia.Rect.MakeXYWH(x, y + h, w, e), D.paint(col(K["panel"], k)))
    c.drawOval(skia.Rect.MakeXYWH(x, y + h, w, e), D.paint(col(colr, k), 3))
    c.drawLine(x, y + e / 2, x, y + h + e / 2, D.paint(col(colr, k), 3))
    c.drawLine(x + w, y + e / 2, x + w, y + h + e / 2, D.paint(col(colr, k), 3))
    c.drawOval(r, D.paint(col(K["panel"], k)))
    c.drawOval(r, D.paint(col(colr, k), 3))


def duck_bolt(c, x, y, s, k, colr):
    """An abstract query bolt with a rounded head (a nod to a duck's silhouette; not DuckDB's logo)."""
    if k <= 0:
        return
    c.drawCircle(x + 26 * s, y - 20 * s, 18 * s, D.paint(col(colr, k)))
    p = skia.Path()
    p.moveTo(x - 40 * s, y); p.lineTo(x + 8 * s, y - 10 * s); p.lineTo(x - 2 * s, y + 6 * s)
    p.lineTo(x + 46 * s, y + 2 * s); p.lineTo(x - 6 * s, y + 26 * s); p.lineTo(x + 4 * s, y + 10 * s); p.close()
    c.drawPath(p, D.paint(col(colr, k)))


def ck_data(self, c, t):
    k0 = io(t / 0.35)
    kicker(c, 4, "Data", k0)
    headline(c, "Faster queries. Safe copies.", 470, k0, size=56)
    c.drawLine(540, 560, 540, 1440, D.paint(col(K["border"], k0), 2))
    # left: DuckDB bolt speeds up an Athena bar
    t_d = self.w("DuckDB's", 1.0)
    t_a = self.w("Athena", 2.4)
    t_2 = self.w("twice", 3.2)
    kd = io((t - t_d) / 0.4)
    core(c, CX, 1000, 80, t, 1 - kd, "data")          # the agent core holds the frame until the first product lands
    txt(c, "Athena", 90, 600, K["text"], kd, 40, mono=True)
    chip(c, 90, 660, "Preview", kd)
    for r, (name, v) in enumerate((("engine v3", 1.0), ("DuckDB engine", 2.0))):
        y = 780 + r * 160
        kk = io((t - t_a - r * 0.3) / 0.4)
        txt(c, name, 90, y, K["text2"], kk, 30, mono=True)
        grow = 1.0 if r == 0 else lerp(1.0, 2.0, io((t - t_2) / 0.7))
        box(c, 90, y + 20, 200 * grow * kk, 54, 12, K["cyan"] if r else K["grey"], None, 0, kk)
        if r:
            txt(c, "{:.1f}x".format(grow) if grow < 1.99 else "2x", 110 + 200 * grow, y + 62, K["cyan"], kk, 36, "Bold", mono=True)
    fly = io((t - t_d) / 0.9)
    duck_bolt(c, lerp(-60, 300, fly), 1000 - 40 * math.sin(fly * math.pi), 1.2, kd * (1 - io((t - t_2 - 0.6) / 0.4)), K["amber"])
    hk = clamp((t - t_2) / 0.6)
    say(c, "up to twice as fast", 90, 1130, kd, 32, K["text"], "twice as fast", hk)
    txt(c, "vs Athena engine v3", 90, 1185, K["text2"], kd, 30)
    txt(c, "DuckDB's makers joined AWS", 90, 1260, K["text2"], kd, 30)
    # right: Aurora branches a production database
    t_b = self.w("branch", 5.0)
    t_m = self.w("safe", 6.0)
    kb = io((t - t_b + 0.6) / 0.4)
    txt(c, "Aurora", 600, 600, K["text"], kb, 40, mono=True)
    chip(c, 600, 660, "Preview", kb)
    split = io((t - t_b) / 1.0)
    cylinder(c, 620, 780, 160, 230, K["green"], kb)
    txt(c, "production", 700, 1090, K["green"], kb, 30, "SemiBold", align="center")
    if split > 0:
        x2 = lerp(620, 830, split)
        cylinder(c, x2, lerp(780, 830, split), 150, 210, K["cyan"], split, 0.2)
        c.drawLine(780, 900, x2 + 10, lerp(900, 930, split), D.paint(col(K["cyan"], split), 3))
        txt(c, "branch", x2 + 75, 1120, K["cyan"], split, 30, "SemiBold", align="center")
        a = t * 3.1                                       # the agent plays with the branch
        ax, ay = x2 + 75 + math.cos(a) * 50, 900 + math.sin(a * 1.3) * 60
        c.drawCircle(ax, ay, 12, D.paint(col(K["amber"], split)))
        D.halo(c, ax, ay, 34, K["amber"], 0.4 * split)
    km = io((t - t_m + 0.3) / 0.4)
    if km > 0:                                             # production stays green and untouched while the agent tests
        box(c, 600, 1180, 380, 90, 18, K["panel"], K["green"], 2.5, km)
        txt(c, "prod untouched", 790, 1238, K["green"], km, 34, "SemiBold", align="center", mono=True)
        check_mark(c, 700, 1005, 50, K["green"], clamp((t - t_m) / 0.4))
    say(c, "safe testing", 600, 1340, km, 32, K["text"], "safe testing", clamp((t - t_m) / 0.5))
    txt(c, "writable branch copy", 600, 1395, K["text2"], km, 30, mono=True)


# ------------------------------------------------------------------ S7 partners
def building(c, x, y, k, doors):
    if k <= 0:
        return
    box(c, x - 70, y - 90, 140, 120, 6, K["panel"], K["text2"], 2.5, k)
    p = skia.Path(); p.moveTo(x - 84, y - 88); p.lineTo(x, y - 140); p.lineTo(x + 84, y - 88)
    c.drawPath(p, D.paint(col(K["text2"], k), 2.5))
    dw = 26 * (1 - doors)
    c.drawRect(skia.Rect.MakeXYWH(x - 26, y - 40, 26 - dw, 70), D.paint(col(K["amber"], k)))
    c.drawRect(skia.Rect.MakeXYWH(x + dw, y - 40, 26 - dw, 70), D.paint(col(K["amber"], k)))
    c.drawRect(skia.Rect.MakeXYWH(x - 26, y - 40, 52, 70), D.paint(col(K["amber"], k), 2))


def ck_partners(self, c, t):
    k0 = io(t / 0.35)
    kicker(c, 6, "Partners", k0)
    core(c, CX, 820, 56, t, 1.0)
    t_o = self.w("OpenAI's", 0.8)
    t_c = self.w("Claude", 3.0)
    for i, (t0, y, name, lines) in enumerate(
            ((t_o, 990, "OpenAI", [("cyber security models", self.sp.get("s_openai", "Announced"), self.sp.get("openai_note", "Daybreak access required"))]),
             (t_c, 1250, "Anthropic", [("Claude on-premises", self.sp.get("s_claude", "Announced"), "via AWS AI Factories")]))):
        k = io((t - t0 + 0.2) / 0.6)
        if k <= 0:
            continue
        x = lerp(-900 if i == 0 else 1100, 90, spring(k) if k < 1 else 1.0)
        h = 190
        box(c, x, y, 900, h, 22, K["panel"], K["amber"], 2.5, min(1, k * 1.5), shadow=True)
        c.drawLine(540, 820 + 70, x + 450, y, D.paint(col(K["amber"], 0.6 * k), 3))     # docked to the core
        txt(c, name, x + 30, y + 54, K["text2"], k, 30, "SemiBold")
        for j, (prod, st, sub) in enumerate(lines):
            yy = y + 100 + j * 112
            product(c, prod, x + 30, yy, k, st, 38)
            txt(c, sub, x + 30, yy + 42, K["text2"], k, 30)
        if i == 1:
            kd = io((t - t0 - 0.6) / 0.6)
            building(c, x + 790, y + 160, k, kd)
            txt(c, "inside your data center", x + 880, y + h + 50, K["amber"], kd, 30, "SemiBold", align="right")


# ------------------------------------------------------------------ S8 pattern: the governed agent
LAYERS = [("model", K["amber"]), ("control", K["amber"]), ("security", K["red"]), ("data", K["cyan"]),
          ("compute", K["text2"]), ("partners", K["green"])]


def ck_pattern(self, c, t):
    zoom = io(t / 1.4)                                     # the camera pulls back (speed ramp: ease in-out)
    s = lerp(2.2, 1.0, zoom)
    c.save(); c.translate(CX, CY); c.scale(s, s); c.translate(-CX, -CY)
    for i, (name, colr) in enumerate(LAYERS):
        k = io((t - 0.15 - i * 0.18) / 0.5)
        r = 120 + i * 58
        a0 = t * (0.25 + 0.05 * i) * (1 if i % 2 else -1)
        p = D.paint(col(colr, 0.75 * k), 4)
        p.setPathEffect(skia.DashPathEffect.Make([r * 0.9, r * 0.15], 0.0))
        c.save(); c.rotate(math.degrees(a0), CX, CY)
        c.drawCircle(CX, CY, r, p)
        c.restore()
        if k > 0:
            ang = -2.6 + i * 0.5
            lx, ly = CX + math.cos(ang) * r, CY + math.sin(ang) * r
            txt(c, name, lx, ly - 14, colr, k, 30, "SemiBold", mono=True, align="center")
    core(c, CX, CY, 70, t, 1.0)
    c.restore()
    t_b = self.w("betting", 1.6)
    t_g = self.w("guardrails", 4.0)
    say(c, "Don't trust the model.", 90, 1390, io((t - t_b) / 0.35), 56, K["text"], weight="Bold")
    kg = io((t - self.w("building", 3.4)) / 0.35)
    say(c, "Build the guardrails.", 90, 1470, kg, 56, K["amber"], "guardrails.", clamp((t - t_g) / 0.4), "Bold", K["cyan"])


# ------------------------------------------------------------------ S9 one-page summary
ROWS = [("Model", "1 Dec", [("Amazon Ergo", "Announced")]),
        ("Control", "1 Dec", [("IAM agent identity", "Preview"), ("Greenlight", "Preview"), ("Bedrock Gateway", "Gated preview")]),
        ("Security", "1 Dec", [("AWS Continuum", "Preview")]),
        ("Data", "1-2 Dec", [("Athena on DuckDB", "Preview"), ("Aurora branching", "Preview"), ("AWS Context", "GA")]),
        ("Compute", "1 Dec", [("Trainium3SR", "Limited preview"), ("Graviton5 · Nitro v7", "Announced")]),
        ("Partners", "1-2 Dec", [("OpenAI cyber security models", "Announced"), ("Claude on-premises", "Announced")])]


def ck_summary(self, c, t):
    rows = self.sp.get("rows") or ROWS
    k0 = io(t / 0.35)
    txt(c, "re:Invent 2026", 90, 420, K["amber"], k0, 72, "Bold")
    txt(c, "everything that matters, on one page", 90, 475, K["text2"], k0, 30)
    t0, t1 = word_span(self, "Here's", "page.")
    span = max(1.2, t1 - t0)
    y = 540
    for i, (group, day, items) in enumerate(rows):
        k = io((t - t0 - i * span / len(rows)) / 0.4)
        h = 58 + 46 * len(items)
        if k > 0:
            box(c, 70, y, 940, h - 14, 18, K["panel"], K["border"], 2, k)
            c.drawRect(skia.Rect.MakeXYWH(70, y, 8, h - 14), D.paint(col(K["amber"], k)))
            txt(c, group.upper(), 100, y + 44, K["amber"], k, 30, "SemiBold", mono=True)
            txt(c, day, 985, y + 44, K["text2"], k, 30, align="right")      # the day tag: the date it was announced
            for j, (name, st) in enumerate(items):
                product(c, name, 100, y + 90 + j * 46, k, st, 32)
        y += h
    leg = io((t - t1) / 0.4)
    if leg > 0:
        x = 90
        for j, st in enumerate(("GA", "Preview", "Limited preview", "Gated preview", "Announced")):   # two rows: fits 1080
            if j == 3:
                x = 90
            x += chip(c, x, 1490 if j < 3 else 1546, st, leg) + 12


# ------------------------------------------------------------------ overlays on the two Blender shots (shot3d hook)
def _sources(self, c, t):
    for src in self.sc.spec.get("sources", []):
        t0 = self.cue_t(src.get("at"), 0)
        k = io((t - t0) / 0.35) * (1 - io((t - t0 - 2.0) / 0.35))
        if k > 0:
            ft = D.make_font(30, "SemiBold")
            w = ft.measureText(src["text"]) + 56
            x = 40 - (1 - k) * (w + 60)
            box(c, x, 1462, w, 56, 10, K["bg"], None, 0, 0.94 * k)
            c.drawRect(skia.Rect.MakeXYWH(x, 1462, 8, 56), D.paint(col(K["amber"], k)))
            D.put_text(c, src["text"], x + 28, 1500, ft, col(K["text"], k))


def _anchor(self, name, f):
    a = self.anchors.get(name)
    return (a[f - 1][0] * self.W, a[f - 1][1] * self.H) if a else None


def shot_overlay(self, c, t, f):
    sp = self.sc.spec
    kind = sp["params"]["keynote"]
    fx = sp.get("fx") or {}
    k0 = io(t / 0.4)
    if kind == "control":
        kicker(c, 2, "Control", k0)
        headline(c, "Rules around the agent", 470, k0)
        labels = [("IAM agent identity", "Preview", "identity"), ("Greenlight", "Preview", "rules"), ("Bedrock Gateway", "Gated preview", "spend cap")]
        for i, (name, st, sub) in enumerate(labels):
            t_i = self.cue_t(fx.get("ring_at", [])[i] if i < len(fx.get("ring_at", [])) else None, 1.5 + i)
            k = io((t - t_i) / 0.4)
            if k <= 0:
                continue
            y = 1150 + i * 105
            a = _anchor(self, f"ring{i}", f)
            if a:
                callout(c, a[0], a[1], 90, y - 10, sub, k, K["amber"] if i != 2 else K["cyan"], HUDP)
            product(c, name, 90, y + 50, k, st, 34)
        t_r = self.cue_t(fx.get("rogue_at"), 6.0)          # a rogue action hits the fence and bounces off in red
        q = (t - t_r) / 1.0
        fence = _anchor(self, "ring1", f) or (760, 900)
        if 0 <= q <= 1.2:
            if q < 0.5:
                x, y = lerp(1100, fence[0] + 20, io(q / 0.5)), lerp(620, fence[1] - 10, io(q / 0.5))
            else:
                b = io((q - 0.5) / 0.7)
                x, y = lerp(fence[0] + 20, 1120, b), lerp(fence[1] - 10, fence[1] + 260, b)
            a = 1 - clamp((q - 1.0) / 0.2)
            c.drawLine(x, y, x + 60, y - 28, D.paint(col(K["red"], a), 6))
            c.drawCircle(x, y, 12, D.paint(col(K["red"], a)))
            if q >= 0.5:
                D.halo(c, fence[0] + 20, fence[1] - 10, 90, K["red"], 0.5 * (1 - clamp((q - 0.5) / 0.5)))
                txt(c, "blocked", fence[0] + 40, fence[1] - 70, K["red"], a, 32, "SemiBold", mono=True)
        hk = clamp((t - self.cue_t(fx.get("bypass_at"), 5.0)) / 0.5)
        say(c, "rules agents can't bypass", 90, 560, k0, 32, K["text"], "can't bypass", hk)
    elif kind == "compute":
        kicker(c, 5, "Compute", k0)
        headline(c, "New silicon", 470, k0)
        for i, name in enumerate(("Trainium3SR", "Graviton5", "Nitro v7")):
            t_i = self.cue_t(fx.get("chip_at", [])[i] if i < len(fx.get("chip_at", [])) else None, 1.2 + i * 0.5) + 0.35
            k = io((t - t_i) / 0.4)
            a = _anchor(self, f"chip{i}", f)
            if a and k > 0:
                y = 600 + i * 125
                callout(c, a[0], a[1], 90, y, name, k, K["amber"], HUDP)
                chip(c, 90 + D.make_font(30, "SemiBold").measureText(name) + 56, y, "Limited preview" if i == 0 else "Announced", clamp((k - 0.5) / 0.5))
                subs = fx.get("chip_sub") or []
                if i < len(subs):
                    txt(c, subs[i], 90, y + 52, K["text2"], k, 30)     # one word under each chip
        t_g = self.cue_t(fx.get("gpu_at"), 4.0) if fx.get("gpu_at") else None
        kg = io((t - t_g) / 0.4) if t_g is not None else 0
        if kg > 0:
            v = roll(2_000_000, t, t_g, 1.4)
            box(c, 70, 1230, 940, 200, 22, K["bg"], K["amber"], 2.5, 0.95 * kg)
            txt(c, "+{:,.0f}".format(v), 110, 1330, K["amber"], kg, 80, "Bold", mono=True)
            txt(c, "Nvidia GPUs", 110, 1392, K["text"], kg, 36, "SemiBold")
            txt(c, "2027-28", 980, 1392, K["text2"], kg, 30, align="right")
    _sources(self, c, t)


# ------------------------------------------------------------------ S3 / S6 2D versions (no Blender)
def ck_control(self, c, t):
    """Three rings lock around the agent core on their words (identity, rules, spend cap); a rogue arrow bounces off."""
    k0 = io(t / 0.35)
    kicker(c, 2, "Control", k0)
    headline(c, "Rules around the agent", 470, k0)
    core(c, CX, 820, 56, t, 1.0)
    rings = [("IAM agent identity", "Preview", "identity", "IAM", K["text"]), ("Greenlight", "Preview", "rules", "Greenlight", K["amber"]),
             ("Bedrock Gateway", "Gated preview", "spend cap", "Bedrock", K["cyan"])]
    for i, (name, st, sub, word, colr) in enumerate(rings):
        ti = self.w(word, 1.5 + i)
        k = io((t - ti) / 0.4)
        if k <= 0:
            continue
        r = 120 + i * 60
        rr = lerp(r * 1.8, r, k)
        p = D.paint(col(colr, 0.85 * k), 5)
        if st.startswith("Gated"):
            p.setPathEffect(skia.DashPathEffect.Make([18.0, 10.0], 0.0))
        c.drawCircle(CX, 820, rr, p)
        txt(c, sub, CX + rr * 0.72 + 8, 820 + (rr * 0.72 + 30 if i == 0 else -rr * 0.72), colr, k, 28, "SemiBold", mono=True)
        product(c, name, 90, 1150 + i * 105 + 50, k, st, 34)
    t_r = self.w("can't", 6.0) - 0.2
    q = (t - t_r) / 1.0
    fx, fy = CX + 180 * 0.7, 820 - 180 * 0.7
    if 0 <= q <= 1.2:
        if q < 0.5:
            x, y = lerp(1060, fx + 20, io(q / 0.5)), lerp(560, fy - 10, io(q / 0.5))
        else:
            bq = io((q - 0.5) / 0.7)
            x, y = lerp(fx + 20, 1060, bq), lerp(fy - 10, fy + 240, bq)
        a = 1 - clamp((q - 1.0) / 0.2)
        c.drawLine(x, y, x + 60, y - 28, D.paint(col(K["red"], a), 6))
        c.drawCircle(x, y, 12, D.paint(col(K["red"], a)))
        if q >= 0.5:
            D.halo(c, fx + 20, fy - 10, 90, K["red"], 0.5 * (1 - clamp((q - 0.5) / 0.5)))
            txt(c, "blocked", fx + 40, fy - 70, K["red"], a, 32, "SemiBold", mono=True)
    hk = clamp((t - self.w("can't", 5.0)) / 0.5)
    say(c, "rules agents can't bypass", 90, 560, k0, 32, K["text"], "can't bypass", hk)


def ck_compute(self, c, t):
    """Three chip cards slide into a rack on their words, each with its status and a label under it."""
    k0 = io(t / 0.35)
    kicker(c, 5, "Compute", k0)
    headline(c, "New silicon", 470, k0)
    subs = self.sp.get("chip_sub") or ["", "", ""]
    sts = self.sp.get("chip_status") or ["Limited preview", "Announced", "Announced"]
    box(c, 70, 620, 940, 840, 26, K["bg"], K["border"], 2.5, k0)
    for i, (name, word) in enumerate((("Trainium3SR", "Trainium"), ("Graviton5", "Graviton"), ("Nitro v7", "Nitro"))):
        ti = self.w(word, 1.2 + i * 0.5)
        k = io((t - ti) / 0.45)
        if k <= 0:
            continue
        y = 660 + i * 260
        x = lerp(1100, 110, spring(k) if k < 1 else 1.0)
        box(c, x, y, 860, 220, 20, K["panel"], K["amber"] if i == 0 else K["border"], 2.5, min(1, k * 1.5), shadow=True)
        for j in range(8):                                 # chip pins
            c.drawRect(skia.Rect.MakeXYWH(x + 40 + j * 22, y + 30, 10, 26), D.paint(col(K["text2"], 0.6 * k)))
        txt(c, name, x + 30, y + 115, K["text"], k, 48, "Bold", mono=True)
        chip(c, x + 830, y + 47, sts[i], clamp((k - 0.5) / 0.5), align="right")
        txt(c, subs[i] if i < len(subs) else "", x + 30, y + 175, K["amber"] if i == 0 else K["text2"], k, 34, "SemiBold")


SCENES = dict(ck_hook=ck_hook, ck_model=ck_model, ck_security=ck_security, ck_data=ck_data, ck_partners=ck_partners,
              ck_pattern=ck_pattern, ck_summary=ck_summary, ck_control=ck_control, ck_compute=ck_compute)
