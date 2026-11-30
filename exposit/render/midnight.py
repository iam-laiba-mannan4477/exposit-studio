"""The skia layer over the Blender rolling-midnight globe (globe3d with params.midnight): the thin glowing midnight
line and its faint "already unlocked" wash, a cool teal atmosphere, unlock pulses with download arcs at major cities,
one region chip synced to the Earth's evaluated rotation, and the HUD (UTC clock, regions unlocked, a traffic graph
with one small bump per unlock).

Everything is derived from the anchors Blender wrote for each frame (anchors.json): the projected midnight meridian
("line_*"), the sphere's outline ("sil_*"), cities ("city_*"), region centroids ("region_*") and "progress", the
evaluated rotation as a fraction of the turn. The longitude under the line is start_lon - progress * turn, so the chip
and the pulses follow the rotation itself, never a guessed time."""
from __future__ import annotations
import math
import skia
from . import design as D
from .design import col, clamp, lerp

ORANGE, TEAL = "#FF8A3D", "#3DD6D0"


# ------------------------------------------------------------------ the pure logic (tested)
def line_lon(M: dict, progress: float) -> float:
    """Longitude under the midnight line for a rotation progress 0..1 (east positive)."""
    return float(M.get("start_lon", 176.5)) - progress * float(M.get("turn", 300.0))


def crossed(lon: float, M: dict, progress: float) -> bool:
    """True once the place's longitude has reached the line (the Earth turns east: longitudes reach it in descending order)."""
    return lon >= line_lon(M, progress) - 1e-9


CHIP_SPAN = 30.0                                       # degrees past the line a region's chip stays up


def unlocked(M: dict, progress: float) -> int:
    """How many regions have reached midnight."""
    return sum(1 for _, lon, _ in M.get("regions", []) if crossed(lon, M, progress))


def region_index(M: dict, progress: float) -> int:
    """Index of the region under the line now: the latest region whose centroid has reached the line and is at most
    CHIP_SPAN degrees past it; -1 when no region is under the line (before New Zealand, over an ocean)."""
    idx = unlocked(M, progress) - 1
    if idx >= 0 and M["regions"][idx][1] - line_lon(M, progress) > float(M.get("chip_span", CHIP_SPAN)):
        return -1
    return idx


def first_frame(lon: float, M: dict, progress: list[float]) -> int | None:
    """The first frame (0-based) at which this longitude is at or past the line."""
    for i, p in enumerate(progress):
        if crossed(lon, M, p):
            return i
    return None


def utc_hours(M: dict, progress: float) -> float:
    """UTC when it is (solar) midnight at the line's longitude: 12:00 at 180 deg, one hour per 15 deg westward;
    24+ means the next day (the line passed 0 deg)."""
    return 12.0 + (180.0 - line_lon(M, progress)) / 15.0


def utc_label(M: dict, progress: float) -> tuple[str, bool]:
    h = utc_hours(M, progress)
    m = int(round(h * 60))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}", h >= 24


# ------------------------------------------------------------------ drawing
def _pt(a, f, W, H):
    v = a[f]
    return v[0] * W, v[1] * H, v[2]


def draw(sc, c: skia.Canvas, t: float, f: int, pal: dict) -> None:
    """sc: the Blender3DScene (anchors, progress, W, H, fps); f: the 1-based frame shown."""
    M = sc.sc.spec["params"]["midnight"]
    W, H, A = sc.W, sc.H, sc.anchors
    i = f - 1
    prog = sc.progress
    p = prog[i] if prog else 0.0
    gx, gy, gz = _pt(A["globe"], i, W, H)
    sil = [_pt(A["sil_%02d" % k], i, W, H) for k in range(48)]
    disc = skia.Path()
    disc.moveTo(sil[0][0], sil[0][1])
    for x, y, _ in sil[1:]:
        disc.lineTo(x, y)
    disc.close()
    rad = sum(math.hypot(x - gx, y - gy) for x, y, _ in sil) / len(sil)
    edge_z = gz - 0.55                                     # nearer than this: on the side facing the camera

    def visible(z):
        return z < edge_z

    # 1. the atmosphere: a soft cool-teal rim (no other rim light)
    pa = D.paint(col(TEAL, 0.38), 26)
    pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16))
    c.drawPath(disc, pa)
    c.drawPath(disc, D.paint(col(TEAL, 0.55), 2.5))
    # 2. the midnight line (visible part) and the wash east of it
    line = [_pt(A[k], i, W, H) for k in sorted(x for x in A if x.startswith("line_"))]
    vis = [(x, y) for x, y, z in line if visible(z)]
    if len(vis) >= 2:
        vis.sort(key=lambda q: q[1])
        wash = skia.Path()
        wash.moveTo(*vis[0])
        for q in vis[1:]:
            wash.lineTo(*q)
        wash.lineTo(W + 200, vis[-1][1] + 400)
        wash.lineTo(W + 200, vis[0][1] - 400)
        wash.close()
        c.save()
        c.clipPath(disc, skia.ClipOp.kIntersect, True)
        xl = sum(q[0] for q in vis) / len(vis)
        wp = skia.Paint(AntiAlias=True)
        wp.setShader(skia.GradientShader.MakeLinear([skia.Point(xl, 0), skia.Point(xl + rad * 1.2, 0)],
                                                     [col(ORANGE, 0.15), col(ORANGE, 0.05)]))
        wp.setBlendMode(skia.BlendMode.kScreen)            # lightens only: the land under it stays visible
        c.drawPath(wash, wp)
        c.restore()
        lp = skia.Path()
        lp.moveTo(*vis[0])
        for q in vis[1:]:
            lp.lineTo(*q)
        g1 = D.paint(col(ORANGE, 0.55), 12)
        g1.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7))
        c.drawPath(lp, g1)                                 # the soft falloff
        c.drawPath(lp, D.paint(col(ORANGE), 3.0))          # the 2-3 px core
        c.drawPath(lp, D.paint(col("#FFE3CC", 0.9), 1.0))
    # 3. unlock pulses and download arcs at cities the line has reached
    top = (W / 2, gy - rad - 18)                           # the "download" point just above the globe
    for nm, lon, _lat in M.get("cities", []):
        f0 = first_frame(lon, M, prog)
        if f0 is None or i < f0:
            continue
        age = (i - f0) / sc.fps
        x, y, z = _pt(A["city_" + nm], i, W, H)
        if not visible(z):
            continue
        k = clamp(age / 0.6)
        if age < 0.6:
            c.drawCircle(x, y, 8 + 62 * k, D.paint(col(ORANGE, 0.9 * (1 - k)), 3))
            c.drawCircle(x, y, 8 + 34 * k, D.paint(col(ORANGE, 0.6 * (1 - k)), 2))
        c.drawCircle(x, y, 6, D.paint(col(ORANGE, 0.85)))
        if age < 1.2:                                      # 4 short teal arcs shoot up from the city
            for j in range(4):
                q = clamp((age - 0.08 * j) / 0.7)
                if q <= 0 or q >= 1:
                    continue
                ex, ey = lerp(top[0], top[0] + (j - 1.5) * 60, 0.5), top[1] + 20
                cx_, cy_ = (x + ex) / 2 + (j - 1.5) * 40, min(y, ey) - 120
                arc = skia.Path()
                arc.moveTo(x, y)
                arc.quadTo(cx_, cy_, ex, ey)
                part, _ = D.trim(arc, max(0.0, q - 0.35), q)
                c.drawPath(part, D.paint(col(TEAL, 0.9 * (1 - q * 0.6)), 3))
    # 4. ONE region chip, on the region whose centroid is under the line now
    ri = region_index(M, p)
    if ri >= 0:
        nm, lon, _ = M["regions"][ri]
        f0 = first_frame(lon, M, prog) or 0
        k = clamp((i - f0) / (0.25 * sc.fps))
        x, y, z = _pt(A["region_" + nm], i, W, H)
        f_ = D.make_font(36, "SemiBold")
        w = f_.measureText(nm) + 44
        h = 60.0
        bx = clamp(x - w * 0.35, 60, 1020 - w)
        by = clamp(y - 170, 560, 1400)
        c.drawLine(x, y, bx + w * 0.35, by + h, D.paint(col(ORANGE, 0.9 * k), 2))
        c.drawCircle(x, y, 7, D.paint(col(ORANGE, k)))
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by + (1 - k) * 12, w, h), h / 2, h / 2)
        c.drawRRect(rr, D.paint(col(pal["bg"], 0.9 * k)))
        c.drawRRect(rr, D.paint(col(ORANGE, k), 2.5))
        D.put_text(c, nm, bx + 22, by + (1 - k) * 12 + 42, f_, col(pal["text"], k))
    if sc.sc.spec.get("_cover"):
        return                                             # a cover shows the globe, not the HUD
    # 5. the HUD: UTC clock (top-left), regions unlocked (top-right), traffic graph (bottom)
    hh, nextday = utc_label(M, p)
    fm = D.make_font(46, "Medium", mono=True)
    fl = D.make_font(30, "Medium")
    D.put_text(c, "UTC", 70, 372, fl, col(pal["text2"]))
    D.put_text(c, hh, 140, 376, fm, col(pal["text"]))
    if nextday:
        D.put_text(c, "+1 day", 140 + fm.measureText(hh) + 14, 372, fl, col(ORANGE))
    nreg = len(M.get("regions", []))
    nun = unlocked(M, p)
    s1 = f"{nun}/{nreg}"
    fb = D.make_font(46, "SemiBold")
    D.put_text(c, s1, 1010 - fb.measureText(s1), 376, fb, col(ORANGE if nun else pal["text2"]))
    lab = "regions unlocked"
    D.put_text(c, lab, 1010 - fb.measureText(s1) - 16 - fl.measureText(lab), 372, fl, col(pal["text2"]))
    _traffic(c, M, prog, i, pal)


def _traffic(c, M, prog, i, pal):
    x0, x1, yb, hgt = 90.0, 990.0, 1528.0, 52.0
    n = max(2, len(prog))
    D.put_text(c, "traffic", x0, yb - hgt - 8, D.make_font(30, "Medium"), col(pal["text2"]))
    c.drawLine(x0, yb, x1, yb, D.paint(col(pal["border"]), 2))
    cross = [first_frame(lon, M, prog) for _, lon, _ in M.get("cities", [])]
    cross = [x for x in cross if x is not None]

    def level(j):
        v = 0.12
        for fc in cross:
            if j >= fc:
                v += 0.75 * math.exp(-(j - fc) / 9.0) * clamp((j - fc) / 3.0)
        return min(1.0, v)

    path = skia.Path()
    for j in range(0, i + 1):
        x = lerp(x0, x1, j / (n - 1))
        y = yb - hgt * level(j)
        path.moveTo(x, y) if j == 0 else path.lineTo(x, y)
    c.drawPath(path, D.paint(col(TEAL), 3))
    hx, hy = lerp(x0, x1, i / (n - 1)), yb - hgt * level(i)
    D.halo(c, hx, hy, 22, TEAL, 0.4)
    c.drawCircle(hx, hy, 5, D.paint(col(TEAL)))
