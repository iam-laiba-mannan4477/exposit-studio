"""Launch-control-room scenes for "How do you ship a 212 GB game to millions at midnight?" (dev_scene kinds ml_*),
in the midnight-launch template: clean neon-line diagrams on night navy-purple. No game art, no logos, no mascot.
General launch techniques are drawn as "how a launch like this works", not as anyone's internal architecture.

Rules every scene keeps: one headline (64-80 px), at most one supporting line (36-44 px), labels >= 30 px, at most 3
kinetic words at once, key text between y 320 and 1530 (the mission HUD owns y 228-300, see hud.py). Every number
rolls up; something moves when the voice says it happens; idle parts breathe. Bound onto devscenes.Scene."""
from __future__ import annotations
import functools, math
import skia
from . import assets, design as D
from .design import col, clamp, lerp, ease_out, spring
from .devscenes import W, H, txt, tw, box, io, chip
from .hud import roll, callout

L = dict(bg="#0D0B1A", panel="#1A1630", border="#2E2850", text="#F4F1EA", text2="#A9A3C2", orange="#FF8A3D",
         pink="#FF4F9A", teal="#3DD6D0", red="#E5604D")


def pal():
    return L


@functools.lru_cache(maxsize=2)
def land_dots(step: float = 3.0):
    """(lon, lat) of land points on a coarse grid (Natural Earth land, already in the studio's assets)."""
    from .motion import _land_cells, _is_land
    cells = _land_cells()
    out = []
    lat = -54.0
    while lat < 76:
        lon = -178.0
        while lon < 180:
            if _is_land(cells, lon, lat):
                out.append((lon, lat))
            lon += step
        lat += step * 0.8
    return tuple(out)


def map_xy(lon, lat, x0=40.0, y0=600.0, w=1000.0):
    x, y = assets.robinson(lon, lat)
    return x0 + (x + 1) / 2 * w, y0 + (0.51 - y) * w * 0.5


def breathe(t, period=2.4, amount=0.015):
    """An idle 1-2 % scale pulse."""
    return 1.0 + amount * math.sin(t * 2 * math.pi / period)


def node(c, x, y, label, icon=None, colr=None, a=1.0, w=None, sub=None, glow=0.0, size=34):
    colr = colr or L["teal"]
    w = w or tw(label, size, "SemiBold") + (110 if icon else 60)
    h = 96 if not sub else 132
    if glow > 0:
        D.halo(c, x, y, max(w, h) * 0.7, colr, 0.22 * glow * a)
    box(c, x - w / 2, y - h / 2, w, h, 20, L["panel"], colr, 3, a, shadow=True)
    tx = x - w / 2 + (82 if icon else 30)
    if icon:
        assets.draw_icon(c, icon, x - w / 2 + 44, y - (14 if sub else 0), 36, colr, a, 2.2)
    txt(c, label, tx, y + (size * 0.36 if not sub else -6), L["text"], a, size, "SemiBold")
    if sub:
        txt(c, sub, tx, y + 40, colr, a, 30, "Medium")
    return w, h


def arrow(c, x0, y0, x1, y1, k, colr, a=1.0, width=4.0):
    if k <= 0:
        return
    xe, ye = lerp(x0, x1, k), lerp(y0, y1, k)
    c.drawLine(x0, y0, xe, ye, D.paint(col(colr, a), width))
    if k > 0.97:
        ang = math.atan2(y1 - y0, x1 - x0)
        D.arrowhead(c, x1, y1, math.cos(ang), math.sin(ang), 18, col(colr, a))


def flow(c, x0, y0, x1, y1, t, colr, a=1.0, n=2, speed=0.8):
    """Data dots flowing along a line."""
    for j in range(n):
        q = (t * speed + j / n) % 1.0
        c.drawCircle(lerp(x0, x1, q), lerp(y0, y1, q), 6, D.paint(col(colr, a * (1 - abs(q - 0.5)))))


def server(c, x, y, a=1.0, red=0.0, shake=0.0, t=0.0):
    dx = shake * 10 * math.sin(t * 80)
    colr = D.mix(L["teal"], L["red"], red)
    if red > 0:
        D.halo(c, x + dx, y, 220, L["red"], 0.4 * red * a)
    box(c, x - 70 + dx, y - 90, 140, 180, 16, L["panel"], colr, 3, a, shadow=True)
    for i in range(4):
        c.drawLine(x - 46 + dx, y - 54 + i * 36, x + 46 + dx, y - 54 + i * 36, D.paint(col(colr, 0.8 * a), 3))
        blink = 0.5 + 0.5 * math.sin(t * 9 + i * 1.7)              # status LEDs breathe
        c.drawCircle(x + 34 + dx, y - 66 + i * 36, 5, D.paint(col(colr, a * (0.5 + 0.5 * blink))))


def headline(c, s, y, a=1.0, colr=None, size=68, x=90.0):
    txt(c, s, x, y, colr or L["text"], a, size, "Bold")


def counter(c, value, fmt, x, y, size, colr, a=1.0, align="left"):
    txt(c, fmt.format(value), x, y, colr, a, size, "Bold", align=align)


# ------------------------------------------------------------------ S1
def ml_hook(self, c, t):
    fire = self.w("So", 8.7, -0.1)                   # every console fires at one server
    hit = self.w("ship", 9.4)                        # it overloads
    tf = self.w("breaking", 10.3, -0.05)             # freeze-frame with the question
    tt = min(t, tf)
    # the two counters roll up on their words
    k212 = io(tt / 0.3)
    v = roll(212, tt, self.w("two", 1.2, -0.1), 1.5)
    counter(c, v, "{:.0f} GB", 90, 440, 84, L["text"], k212)
    txt(c, "download, up to", 90, 492, L["text2"], k212, 30, "Medium")
    t_sold = self.at(self.sp.get("sold_at"), 1e9)
    ks = io((tt - t_sold) / 0.4)
    if ks > 0:
        v2 = roll(32.5, tt, self.w("thirty-two", t_sold + 1.4, -0.1), 1.2)
        counter(c, v2, "{:.1f} M", 990, 440, 84, L["orange"], ks, align="right")
        txt(c, "sold before release", 990, 492, L["text2"], ks, 30, "Medium", align="right")
        txt(c, "Take-Two SEC filing", 990, 532, L["text2"], ks * 0.8, 30, align="right")
    # thousands of console dots across a dark map, lighting in a wave west to east
    dots = land_dots(2.2)
    for lon, lat in dots:
        k = clamp((tt - 0.2 - (lon + 180) / 360 * 2.4) / 0.35)
        if k <= 0:
            continue
        x, y = map_xy(lon, lat, 40, 610, 1000)
        tw_ = 0.75 + 0.25 * math.sin(tt * 3 + lon * 0.7 + lat)        # a soft twinkle
        c.drawCircle(x, y, 2.6, D.paint(col(L["teal"], 0.6 * k * tw_)))
    sx, sy = 540.0, 1330.0
    # the clock hits 00:00, then every dot fires at the one server
    clock = "23:59" if tt < fire else "00:00"
    cf = D.make_font(56, "Regular", mono=True)
    cw_ = cf.measureText(clock)
    box(c, 100, sy - 38, cw_ + 48, 76, 16, L["bg"], L["orange"] if tt >= fire else L["border"], 2, 1)   # beside the server
    D.put_text(c, clock, 124, sy + 18, cf, col(L["orange"] if tt >= fire else L["text2"]))
    if tt > fire:
        q = io((tt - fire) / 0.7)
        for lon, lat in dots[::4]:
            x, y = map_xy(lon, lat, 40, 610, 1000)
            hx, hy = lerp(x, sx, q), lerp(y, sy - 90, q)
            c.drawLine(lerp(x, sx, max(0.0, q - 0.25)), lerp(y, sy - 90, max(0.0, q - 0.25)), hx, hy, D.paint(col(L["teal"], 0.18), 1.5))
    red = io((tt - hit) / 0.3)
    shake = red * (1 - clamp((tt - hit - 0.6) / 0.4))
    server(c, sx, sy, 1.0, red=red, shake=shake, t=tt)
    callout(c, sx + 72, sy - 40, 820, sy - 140, "one server", io((tt - fire - 0.2) / 0.5), L["red"] if red > 0.5 else L["teal"], L, align="center")
    if t >= tf:                                      # the freeze: the frame stops, dims, flashes once
        k = clamp((t - tf) / 0.25)
        c.drawRect(skia.Rect.MakeWH(W, H), D.paint(col(L["bg"], 0.45 * k)))
        fl = 1 - clamp((t - tf) / 0.15)
        if fl > 0:
            c.drawRect(skia.Rect.MakeWH(W, H), D.paint(col("#FFFFFF", 0.18 * fl)))
        c.drawRect(skia.Rect.MakeXYWH(24, 24, W - 48, H - 48), D.paint(col(L["orange"], 0.6 * k), 3))


# ------------------------------------------------------------------ S2
DAYS = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19]


def ml_preload(self, c, t):
    k0 = io(t / 0.35)
    headline(c, "Preload window", 400, k0)
    txt(c, "Nov 10  →  Nov 19", 90, 456, L["text2"], k0, 38, "Medium")
    # the download bar fills; days light up one by one as it does
    t_end = self.w("before", 4.1, 0.1)
    fill = io((t - 0.4) / max(1.0, t_end - 0.4))
    x0, tile, gap, y = 90.0, 82.0, 8.0, 520.0
    for i, d in enumerate(DAYS):
        x = x0 + i * (tile + gap)
        launch = d == 19
        on = fill * 9 >= i - 0.01
        colr = L["orange"] if launch else L["teal"]
        kk = clamp(fill * 9 - i + 1) if not launch else clamp((t - t_end) / 0.3)
        s = 1.0 + 0.12 * (1 - abs(kk * 2 - 1)) if 0 < kk < 1 else 1.0          # each day pops as it lights
        rr = skia.Rect.MakeXYWH(x + tile / 2 * (1 - s), y + tile / 2 * (1 - s), tile * s, tile * s)
        c.drawRoundRect(rr, 12, 12, D.paint(col(colr, 0.25 * kk) if on or launch else col(L["panel"])))
        c.drawRoundRect(rr, 12, 12, D.paint(col(colr if (on or kk > 0) else L["border"], 1.0), 2.5))
        txt(c, str(d), x + tile / 2, y + 54, L["text"] if on or kk > 0 else L["text2"], 1, 32, "SemiBold", align="center")
    by = 660.0
    c.drawRoundRect(skia.Rect.MakeXYWH(90, by, 900, 18), 9, 9, D.paint(col(L["border"])))
    c.drawRoundRect(skia.Rect.MakeXYWH(90, by, 900 * fill, 18), 9, 9, D.paint(col(L["teal"])))
    for j in range(3):                               # bytes flowing inside the bar
        q = (t * 0.9 + j / 3) % 1.0
        if q < fill:
            c.drawCircle(90 + 900 * q, by + 9, 5, D.paint(col("#FFFFFF", 0.7)))
    txt(c, f"{fill * 100:.0f}%", 90, by + 64, L["teal"], k0, 36, "SemiBold")
    txt(c, f"{roll(212, t, 0.4, max(1.0, t_end - 0.4)):.0f} of 212 GB", 990, by + 64, L["text2"], k0, 30, align="right")
    callout(c, x0 + 9 * (tile + gap) + tile / 2, y - 4, 800, y - 50, "launch day",
            io((t - self.w("launch", 4.5)) / 0.5), L["orange"], L, align="center")
    # one curve that morphs from one midnight spike to the same bytes spread over the window
    gx0, gy0, gw, gh = 110.0, 880.0, 860.0, 380.0
    k = io((t - 0.6) / 0.5)
    c.drawLine(gx0, gy0 + gh, gx0 + gw, gy0 + gh, D.paint(col(L["border"], k), 3))
    c.drawLine(gx0, gy0, gx0, gy0 + gh, D.paint(col(L["border"], k), 3))
    txt(c, "traffic", gx0 + 14, gy0 + 30, L["text2"], k, 30)
    m = io((t - self.w("before", 4.0)) / 0.8)
    draw_in = io((t - 0.8) / 1.0)
    path = skia.Path()
    for i in range(61):
        xx = gx0 + gw * i / 60
        spike = (gh - 30) * math.exp(-((i - 56) / 2.2) ** 2)
        flat = gh * 0.26 * clamp(i / 6) * (1 - clamp((i - 57) / 3))
        yy = gy0 + gh - 4 - lerp(spike, flat, m)
        path.moveTo(xx, yy) if i == 0 else path.lineTo(xx, yy)
    part, _ = D.trim(path, 0.0, max(0.001, draw_in))
    colr = D.mix(L["red"], L["teal"], m)
    c.drawPath(part, D.paint(col(colr), 5))
    lab = "all at midnight" if m < 0.5 else "spread over the window"
    chip(c, gx0 + 20, gy0 + gh + 60, lab, L["red"] if m < 0.5 else L["teal"], k * abs(m * 2 - 1), fill=L["bg"])


# ------------------------------------------------------------------ S4
def ml_comcast(self, c, t):
    k0 = io(t / 0.35)
    t48 = self.w("forty-eight", 1.5, -0.1)
    counter(c, roll(48, t, t48, 0.9), "{:.0f} h", 90, 420, 84, L["orange"], k0)
    txt(c, "Comcast network traffic", 90, 476, L["text"], k0, 40, "SemiBold")
    gx0, gy0, gw, gh = 100.0, 640.0, 880.0, 560.0
    box(c, gx0 - 30, gy0 - 40, gw + 60, gh + 80, 20, L["panel"], L["border"], 2, 1, shadow=True)
    for i in range(5):
        yy = gy0 + gh * i / 4
        c.drawLine(gx0, yy, gx0 + gw, yy, D.paint(col(L["border"], 0.7), 2))
    txt(c, "traffic", gx0 + 14, gy0 + 34, L["text2"], k0, 30)
    q = io(clamp(0.15 + t / max(1.0, self.w("largest", 3.6) + 0.3)))   # breaks the top on "largest"
    path = skia.Path()
    path.moveTo(gx0, gy0 + gh * 0.82)
    bx_ = gx0 + gw
    for i in range(1, 61):
        xx = gx0 + gw * i / 60
        base = 0.82 - 0.05 * math.sin(i / 60 * math.pi * 6) - 0.1 * i / 60
        surge = max(0.0, (i - 34) / 26) ** 2 * 1.08                  # through the chart's top edge
        if base - surge <= 0 and bx_ == gx0 + gw:
            bx_ = xx                                                  # where it breaks through
        path.lineTo(xx, gy0 + gh * (base - surge))
    part, _ = D.trim(path, 0.0, max(0.001, q))
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(0, gy0 - 120, W, gh + 200))
    c.drawPath(part, D.paint(col(L["teal"]), 5))
    c.restore()
    tb = self.w("largest", 3.6)                       # the break-through: a flash where it crosses the top
    kb = clamp((t - tb) / 0.5)
    if kb > 0:
        D.halo(c, bx_, gy0 - 40, 120, L["orange"], 0.5 * (1 - kb * 0.6))
        for j in range(6):                            # debris from the chart's frame
            ang = -math.pi / 2 + (j - 2.5) * 0.35
            r = 20 + 90 * ease_out(kb)
            c.drawLine(bx_ + math.cos(ang) * r * 0.6, gy0 - 40 + math.sin(ang) * r * 0.6, bx_ + math.cos(ang) * r, gy0 - 40 + math.sin(ang) * r,
                       D.paint(col(L["orange"], 1 - kb), 3))
    bx0 = gx0 + gw * 0.58
    kc = io((t - t48) / 0.4)
    c.drawLine(bx0, gy0 + gh + 24, gx0 + gw, gy0 + gh + 24, D.paint(col(L["orange"], kc), 4))
    c.drawLine(bx0, gy0 + gh + 12, bx0, gy0 + gh + 36, D.paint(col(L["orange"], kc), 4))
    c.drawLine(gx0 + gw, gy0 + gh + 12, gx0 + gw, gy0 + gh + 36, D.paint(col(L["orange"], kc), 4))
    txt(c, "first 48 h of preloads", (bx0 + gx0 + gw) / 2, gy0 + gh + 74, L["orange"], kc, 30, "SemiBold", align="center")
    k = io((t - tb) / 0.4)
    box(c, 90, 1330, 900, 130, 18, L["bg"], L["orange"], 3, k)
    txt(c, "largest single event in", 120, 1384, L["text"], k, 38, "SemiBold")
    txt(c, "its network history", 120, 1434, L["orange"], k, 38, "SemiBold")
    txt(c, "Comcast, via Newsweek", 990, 1500, L["text2"], k * 0.8, 30, align="right")


# ------------------------------------------------------------------ S6
DELTA = {(2, 1), (9, 2), (5, 4), (11, 6), (1, 8), (7, 9), (12, 10)}


def ml_delta(self, c, t):
    k0 = io(t / 0.35)
    counter(c, roll(212, t, 0.1, 0.9), "{:.0f} GB", 90, 420, 76, L["text"], k0)
    txt(c, "the full game", 90, 470, L["text2"], k0, 36, "Medium")
    tp = self.w("patch", 2.6)
    gx, gy, cols_, rows_, cw = 90.0, 530.0, 14, 12, 40.0
    ship = self.w("deltas.", 1.2)
    glow = io((t - ship) / 0.5)
    for i in range(cols_):
        for j in range(rows_):
            on = (i, j) in DELTA
            x, y = gx + i * cw, gy + j * cw
            if on and t > tp:
                continue                               # it has flown out
            b = 0.5 + 0.5 * math.sin(t * 2.2 + i * 0.4 + j * 0.3)
            colr = L["orange"] if on and glow > 0 else L["border"]
            a = (0.35 + 0.65 * glow * (0.8 + 0.2 * b)) if on else 0.75 + 0.15 * b
            c.drawRect(skia.Rect.MakeXYWH(x + 3, y + 3, cw - 6, cw - 6), D.paint(col(colr, a)))
    # the changed tiles fly out and become the patch
    px, py, pw, ph = 690.0, 640.0, 320.0, 150.0
    landed = 0
    for n, (i, j) in enumerate(sorted(DELTA)):
        q = io((t - tp - 0.07 * n) / 0.6)
        if q >= 1:
            landed += 1
        if 0 < q < 1:
            sx, sy = gx + i * cw + cw / 2, gy + j * cw + cw / 2
            ex, ey = px + 40 + (n % 4) * 30, py + 30 + (n // 4) * 30
            c.drawRect(skia.Rect.MakeXYWH(lerp(sx, ex, q) - 16, lerp(sy, ey, q) - 16 - 60 * math.sin(q * math.pi), 32, 32), D.paint(col(L["orange"])))
    kp = io((t - tp) / 0.4)
    box(c, px, py, pw, ph, 18, L["panel"], L["orange"], 3, kp, shadow=True)
    counter(c, roll(1.07, t, tp + 0.2, 0.8), "{:.2f} GB", px + 30, py + 78, 52, L["orange"], kp)
    txt(c, "first patch (PS5)", px + 30, py + 122, L["text2"], kp, 30)
    callout(c, gx + 5 * cw + cw / 2, gy + 4 * cw + cw / 2, 820, 1080 - 640 + 480, "changed chunks", io((t - ship - 0.3) / 0.5) * (1 - io((t - tp) / 0.3)), L["orange"], L, align="center")
    k2 = io((t - tp - 1.0) / 0.5)
    arrow(c, px + pw / 2, py + ph + 10, px + pw / 2, 1080, k2, L["orange"])
    if k2 > 0.9:
        flow(c, px + pw / 2, py + ph + 10, px + pw / 2, 1080, t, L["orange"])
    node(c, px + pw / 2, 1150, "player", "monitor", L["orange"], io((t - tp - 1.3) / 0.4))
    ka = io((t - self.w("another", 5.3)) / 0.4)
    txt(c, "not another 212 GB", 90, 1440, L["text"], ka, 40, "SemiBold")


# ------------------------------------------------------------------ S7
def ml_licence(self, c, t):
    k0 = io(t / 0.35)
    headline(c, "The licence check", 400, k0, size=64)
    txt(c, "can't be preloaded", 90, 454, L["text2"], k0, 36, "Medium")
    gate_x, gate_y = 760.0, 900.0
    flick = self.w("struggled,", 5.5, -0.1)
    bad = t > flick
    ex = self.w("need", self.dur - 2.0, 0.0)          # the exception: done before the whip out
    fixed = t > ex + 0.5
    red = (0.5 + 0.5 * math.sin(t * 22)) if bad and not fixed else 0.0
    gcol = L["teal"] if fixed else (L["red"] if bad else L["teal"])
    for px in (gate_x - 120, gate_x + 120):
        box(c, px - 16, gate_y - 160, 32, 320, 8, L["panel"], gcol, 3, 1)
    c.drawRect(skia.Rect.MakeXYWH(gate_x - 120, gate_y - 170, 240, 14), D.paint(col(gcol)))
    txt(c, "licence check", gate_x, gate_y + 210, L["text"], 1, 32, "SemiBold", align="center")
    server(c, gate_x, 600, 1.0, red=red, t=t)
    c.drawLine(gate_x, 690, gate_x, gate_y - 170, D.paint(col(gcol, 0.5), 2))
    if not bad or fixed:
        flow(c, gate_x, 690, gate_x, gate_y - 170, t, L["teal"], 0.8)
    callout(c, gate_x - 72, 560, 250, 600, "PlayStation Network", io((t - self.w("Network", 5.1)) / 0.5), L["red"] if bad else L["teal"], L, align="center")
    # a console arrives at 100 %, the gate scans it
    walk = io(t / 1.6)
    cx = lerp(110, 470, walk)
    pct = roll(100, t, 0.0, 1.6)
    box(c, cx - 110, gate_y - 70, 220, 140, 18, L["panel"], L["teal"], 3, 1, shadow=True)
    assets.draw_icon(c, "monitor", cx, gate_y - 20, 50, L["teal"], 1, 2.2)
    c.drawRect(skia.Rect.MakeXYWH(cx - 80, gate_y + 34, 160 * pct / 100, 12), D.paint(col(L["teal"])))
    txt(c, f"{pct:.0f}% downloaded", cx, gate_y + 110, L["text2"], 1, 30, align="center")
    ts = self.w("licence", 1.9)
    if t > ts and not fixed:                          # the scanner sweep across the gate's opening
        q = ((t - ts) / 1.1) % 1.0
        sy = gate_y - 150 + 300 * (0.5 - 0.5 * math.cos(q * 2 * math.pi))
        sc_ = L["red"] if bad else L["teal"]
        c.drawLine(gate_x - 104, sy, gate_x + 104, sy, D.paint(col(sc_, 0.9), 3))
        D.halo(c, gate_x, sy, 90, sc_, 0.18)
    if bad and not fixed and t > flick + 0.3:         # a spinner waits
        a0 = (t * 360) % 360
        c.drawArc(skia.Rect.MakeXYWH(cx - 26, gate_y - 150, 52, 52), a0, 270, False, D.paint(col(L["orange"]), 5))
    # the exception: the offline-play toggle flips, and one console passes
    k = io((t - ex) / 0.35)
    if k > 0:
        tx, ty = 90.0, 1260.0
        box(c, tx, ty - 44, 470, 88, 44, L["panel"], L["teal"], 2, k)
        flip = io((t - ex - 0.3) / 0.3)
        tr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx + 22, ty - 22, 80, 44), 22, 22)
        c.drawRRect(tr, D.paint(col(D.mix(L["border"], L["teal"], flip), k)))
        c.drawCircle(tx + 44 + 36 * flip, ty, 17, D.paint(col(L["text"], k)))
        txt(c, "offline play: " + ("on" if flip > 0.5 else "off"), tx + 122, ty + 11, L["text"], k, 32, "Medium")
        q = io((t - ex - 0.6) / 0.9)
        if q > 0:
            px = lerp(cx, 1000, q)
            a = k * (1 - clamp((q - 0.85) / 0.15))
            box(c, px - 60, gate_y - 40, 120, 80, 14, L["panel"], L["teal"], 2, a)
            assets.draw_icon(c, "monitor", px, gate_y, 36, L["teal"], a, 2)


# ------------------------------------------------------------------ S8
LESSONS = [("1", "Move the bytes early", "cloud-download", "move"), ("2", "Stagger the spike", "clock", "stagger"),
           ("3", "Find the one dependency", "lock", "find")]


def _thumb(c, i, x, y, a, t):
    """A tiny reminder of the earlier scene: the preload calendar, the midnight globe, the licence gate."""
    box(c, x, y, 160, 130, 14, L["bg"], L["border"], 2, a)
    cx, cy = x + 80, y + 65
    if i == 0:
        for d in range(5):
            c.drawRoundRect(skia.Rect.MakeXYWH(x + 14 + d * 27, cy - 10, 22, 22), 4, 4, D.paint(col(L["orange"] if d == 4 else L["teal"], a)))
    elif i == 1:
        c.drawCircle(cx, cy, 44, D.paint(col(L["panel"], a)))
        c.drawCircle(cx, cy, 44, D.paint(col(L["teal"], a * 0.8), 2))
        xx = cx - 18 + 8 * math.sin(t * 2)
        c.drawLine(xx, cy - 40, xx, cy + 40, D.paint(col(L["orange"], a), 3))
    else:
        for px in (cx - 30, cx + 30):
            c.drawRect(skia.Rect.MakeXYWH(px - 5, cy - 40, 10, 80), D.paint(col(L["red"], a)))
        c.drawRect(skia.Rect.MakeXYWH(cx - 30, cy - 44, 60, 6), D.paint(col(L["red"], a)))


def ml_lesson(self, c, t):
    k0 = io(t / 0.35)
    headline(c, "The lesson", 400, k0)
    for i, (n, text, ic, word) in enumerate(LESSONS):
        t0 = self.w(word, 0.8 + 1.4 * i, -0.05)
        k = clamp((t - t0) / 0.28)
        if k <= 0:
            continue
        y = 500 + i * 300
        s = 1.0 + 0.18 * (1 - spring(k))                 # slams in: big, then lands
        land = clamp((t - t0 - 0.28) / 0.25)
        shake = (1 - land) * 6 * math.sin(t * 90) if k >= 1 else 0.0
        colr = L["red"] if i == 2 else L["orange"]
        cx, cy = 260 + 380, y + 95
        c.save()
        c.translate(cx + shake, cy)
        c.scale(s, s)
        c.translate(-cx, -cy)
        box(c, 260, y, 760, 190, 22, L["panel"], colr, 3, min(1.0, k * 1.5), shadow=True)
        c.drawCircle(260 + 80, y + 95, 46, D.paint(col(colr, k)))
        txt(c, n, 260 + 80, y + 114, L["bg"], k, 52, "Bold", align="center")
        assets.draw_icon(c, ic, 260 + 690, y + 95, 48, colr, k, 2.2)
        txt(c, text, 260 + 150, y + 110, L["text"], k, 40, "SemiBold")
        c.restore()
        # a line back to that step's earlier scene
        kl = io((t - t0 - 0.3) / 0.4)
        _thumb(c, i, 50, y + 30, kl, t)
        if kl > 0:
            c.drawLine(210, y + 95, lerp(210, 260, kl), y + 95, D.paint(col(colr, kl), 3))
            c.drawCircle(210, y + 95, 6, D.paint(col(colr, kl)))


# ------------------------------------------------------------------ S9 (save-worthy)
PIPE = [("Build & release", "build farm, CI", "workflow"), ("Origin", "the master copy", "server"),
        ("CDN edges", "copies near players", "network"), ("Preload window", "bytes move early", "cloud-download"),
        ("Rolling midnight unlock", "time zone by time zone", "clock"),
        ("Licence check", "single point of failure", "lock"), ("Player", "", "monitor")]


def ml_pipeline(self, c, t):
    top, step = 330.0, 168.0
    t_end = self.w("pipeline.", 1.2, 0.3)             # the whole pipeline is drawn by the end of line 9's first sentence
    per = max(0.12, (t_end - 0.1) / len(PIPE))
    for i, (name, sub, ic) in enumerate(PIPE):
        t0 = 0.1 + per * i
        k = clamp((t - t0) / (per * 1.6))
        y = top + i * step + 60
        spof = name == "Licence check"
        colr = L["red"] if spof else (L["orange"] if i in (0, 6) else L["teal"])
        if i > 0:
            arrow(c, 540, y - step + 60 + 66, 540, y - 66, io(k * 1.4), L["text2"], 1, 3)
        if k <= 0:
            continue
        c.save()                                       # each box draws itself left to right
        c.clipRect(skia.Rect.MakeXYWH(160, y - 80, 760 * io(k), 160))
        node(c, 540, y, name, ic, colr, 1.0, w=760, sub=sub or None, glow=(0.6 + 0.4 * math.sin(t * 4)) if spof else 0.0, size=36)
        c.restore()
    if t > t_end + 0.3:                               # one request travels the whole pipeline while it holds
        q = ((t - t_end - 0.3) / 3.0) % 1.0
        yy = lerp(top + 60, top + 6 * step + 60, q)
        c.drawCircle(540 + 400, yy, 7, D.paint(col(L["orange"])))
        D.halo(c, 540 + 400, yy, 26, L["orange"], 0.35)
    txt(c, "how a launch like this works", 540, 1525, L["text2"], io((t - t_end) / 0.4), 30, align="center")


# ------------------------------------------------------------------ S3 (2D CDN on the flat map)
CDN_ORIGIN = ("origin", -75.0, 39.5)
CDN_EDGES = [("London", -0.13, 51.5), ("Frankfurt", 8.68, 50.11), ("Tokyo", 139.69, 35.69), ("Sydney", 151.21, -33.87),
             ("Sao Paulo", -46.63, -23.55)]
MAP = (20.0, 800.0, 1040.0)                      # x0, y0, width of the Robinson map


def _cdn_players():
    """Dozens of players scattered around each edge (deterministic), as (lon, lat)."""
    out = []
    for k, (_, lon, lat) in enumerate(CDN_EDGES):
        for j in range(14):
            a = (j * 2.39996 + k) % (2 * math.pi)
            r = 4 + 9 * (((j * 7919 + k * 31) % 97) / 97)
            out.append((lon + math.cos(a) * r * 1.4, lat + math.sin(a) * r))
    return out


def _arc(x0, y0, x1, y1, lift=0.22):
    p = skia.Path()
    p.moveTo(x0, y0)
    d = math.hypot(x1 - x0, y1 - y0)
    p.quadTo((x0 + x1) / 2, (y0 + y1) / 2 - d * lift, x1, y1)
    return p


def _at(path, q):
    m = skia.PathMeasure(path, False)
    pos, _ = m.getPosTan(m.getLength() * clamp(q))
    return pos.x(), pos.y()


def ml_cdn(self, c, t):
    k0 = io(t / 0.35)
    kh = k0 * (1 - io((t - self.w("near", 4.5, -0.1)) / 0.3))   # the title gives way to the push-in
    headline(c, "CDN edges", 400, kh)
    txt(c, "copies near players", 90, 454, L["text2"], kh, 38, "Medium")
    for lon, lat in land_dots(2.2):                 # the dark flat map, gently twinkling
        x, y = map_xy(lon, lat, *MAP)
        c.drawCircle(x, y, 2.4, D.paint(col(L["border"], 0.9 + 0.1 * math.sin(t * 2 + lon))))
    ox, oy = map_xy(CDN_ORIGIN[1], CDN_ORIGIN[2], *MAP)
    edges = [(n, *map_xy(lon, lat, *MAP)) for n, lon, lat in CDN_EDGES]
    t_cdn = self.w("C", 1.95, 0.0)
    # ONE thick orange stream copies origin -> each edge in turn, with a "212 GB" tag riding the newest one
    tag = None
    for i, (n, ex, ey) in enumerate(edges):
        q = io((t - t_cdn - 0.18 * i) / 0.75)
        if q <= 0:
            continue
        arc = _arc(ox, oy, ex, ey)
        part, _ = D.trim(arc, 0.0, max(0.001, q))
        c.drawPath(part, D.paint(col(L["orange"], 0.35), 12))
        c.drawPath(part, D.paint(col(L["orange"]), 5))
        if q < 1:
            tag = _at(arc, q)
        else:                                        # the copy keeps trickling
            x, y = _at(arc, (t * 0.7 + i * 0.2) % 1.0)
            c.drawCircle(x, y, 5, D.paint(col(L["orange"], 0.8)))
    t_near = self.w("near", 4.5, 0.0)
    kp = io((t - t_near) / 0.5)
    # players pull from their NEAREST edge with short teal lines; one shows the slow way to the origin
    if kp > 0:
        for j, (lon, lat) in enumerate(_cdn_players()):
            px, py = map_xy(lon, lat, *MAP)
            n, ex, ey = min(edges, key=lambda e: (e[1] - px) ** 2 + (e[2] - py) ** 2)
            kj = clamp(kp * 1.6 - (j % 14) * 0.04)
            c.drawLine(px, py, lerp(px, ex, kj), lerp(py, ey, kj), D.paint(col(L["teal"], 0.55 * kj), 1.8))
            if kj >= 1:
                q = (t * 1.2 + j * 0.13) % 1.0
                c.drawCircle(lerp(ex, px, q), lerp(ey, py, q), 2.6, D.paint(col("#FFFFFF", 0.7)))
            c.drawCircle(px, py, 4.5, D.paint(col(L["teal"], kj)))
        sx, sy = map_xy(-3.7, 40.4, *MAP)            # one player in Spain: the slow way is a dashed line to the origin,
        slow = _arc(sx, sy, ox, oy, -0.18)           # bowed under the copy streams
        dp = D.paint(col(L["text2"], 0.6 * kp), 2.5)
        dp.setPathEffect(skia.DashPathEffect.Make([10, 10], -t * 30))
        c.drawPath(slow, dp)
        mx, my = _at(slow, 0.5)
        txt(c, "the slow way", mx, my + 44, L["text2"], kp, 30, "Medium", align="center")
        c.drawCircle(sx, sy, 7, D.paint(col(L["teal"], kp)))
    # the nodes (breathing), over the lines
    b = breathe(t, 2.0, 0.08)
    D.halo(c, ox, oy, 46 * b, L["orange"], 0.35 * k0)
    c.drawCircle(ox, oy, 15 * b, D.paint(col(L["orange"], k0)))
    for i, (n, ex, ey) in enumerate(edges):
        ke = io((t - t_cdn - 0.18 * i - 0.6) / 0.3)
        c.drawCircle(ex, ey, 12, D.paint(col(L["bg"], max(k0 * 0.5, ke))))
        c.drawCircle(ex, ey, 12 * (b if ke >= 1 else 1), D.paint(col(L["teal"], max(0.35 * k0, ke)), 3.5))
        if ke > 0:
            c.drawCircle(ex, ey, 5, D.paint(col(L["teal"], ke)))
    if tag:
        f = D.make_font(30, "Bold")
        w_ = f.measureText("212 GB") + 28
        box(c, tag[0] - w_ / 2, tag[1] - 62, w_, 44, 12, L["bg"], L["orange"], 2, 1)
        D.put_text(c, "212 GB", tag[0] - w_ / 2 + 14, tag[1] - 30, f, col(L["orange"]))
    # callouts on the spoken words
    callout(c, ox, oy, ox - 40, oy + 170, "origin", io((t - self.w("come", 1.3)) / 0.5), L["orange"], L, align="center")
    lx, ly = edges[0][1], edges[0][2]
    callout(c, lx, ly, lx - 120, ly - 110, "edge cache", io((t - self.w("edge", 3.67)) / 0.5) * (1 - io((t - t_near) / 0.3)), L["teal"], L, align="center")
    fx_, fy_ = edges[1][1], edges[1][2]
    callout(c, fx_, fy_, fx_ + 60, fy_ + 140, "nearest edge", io((t - t_near - 0.1) / 0.45), L["teal"], L, align="center")


SCENES = dict(ml_cdn=ml_cdn, ml_hook=ml_hook, ml_preload=ml_preload, ml_comcast=ml_comcast, ml_delta=ml_delta,
              ml_licence=ml_licence, ml_lesson=ml_lesson, ml_pipeline=ml_pipeline)
