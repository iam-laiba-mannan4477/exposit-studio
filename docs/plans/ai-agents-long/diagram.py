"""The architecture diagram that grows (the signature device). ONE fixed layout for the finished system (chapter 8), so
every chapter only reveals a subset of the same nodes and the cold-open montage / recap can show the whole thing.
World = 1920x1080 at zoom 1 (nodes 270x96, label >= 30 px). One colour per layer (kit.LAYER)."""
from __future__ import annotations
import math
import skia
from exposit.render import motion2 as M
from kit import *

CX = [200, 600, 1000, 1400, 1800, 2200]          # world 2400 x ~1150; the whole system fits the screen at zoom 0.78
RY = [200, 390, 580, 770, 960]
NW, NH = 340, 112
LABEL = 38

# id: (col, row, label, layer, icon, chapter it appears in)
NODES = {
    "users":   (0, 2, "Users",                 "core",      "users",         8),
    "apigw":   (1, 2, "API gateway + auth",    "infra",     "router",        8),
    "queue":   (0, 1, "Queue + workers",       "infra",     "list",          8),
    "svc":     (1, 1, "Agent service",         "core",      "server-cog",    8),
    "agent":   (2, 2, "Model",                 "core",      "network",         1),   # the MODEL box: this label everywhere
    "guard":   (2, 1, "Guardrails",            "security",  "shield",        6),
    "tools":   (2, 0, "Tools",                 "tools",     "settings",        1),
    "orders":  (3, 0, "get_order_status",      "tools",     "package",       4),
    "refund":  (1, 0, "issue_refund",          "tools",     "rotate-ccw",      4),
    "capappr": (0, 0, "Refund cap + approval", "tools",     "circle-check",    4),
    "mem":     (1, 3, "Memory",                "knowledge", "memory-stick",  1),
    "vec":     (2, 3, "Vector database",       "knowledge", "database",      3),
    "docs":    (3, 3, "Help pages",            "knowledge", "file-text",     3),
    "mgw":     (3, 2, "Model gateway",         "infra",     "split",         2),
    "hosted":  (4, 1, "Hosted models",         "infra",     "cloud",         2),
    "selfh":   (4, 3, "Self-hosted (GPUs)",    "infra",     "cpu",           2),
    "pg":      (1, 4, "Postgres",              "infra",     "database",      8),
    "redis":   (2, 4, "Redis cache",           "infra",     "database-zap",  8),
    "obj":     (3, 4, "Object storage",        "infra",     "hard-drive",    8),
    "evals":   (5, 2, "Evals in CI",           "obs",       "flask-conical", 7),
    "obs":     (5, 3, "Observability",         "obs",       "activity",      8),
}
# id: (from, to, layer, dashed). Straight arrows from border to border along the line between the centres.
EDGES = {
    "users>apigw":  ("users", "apigw", "infra", False),
    "apigw>svc":    ("apigw", "svc", "infra", False),             # the request path: users > API gateway > agent service
    "svc>agent":    ("svc", "agent", "core", False),              # the service runs the loop and calls the Model
    "svc>queue":    ("svc", "queue", "infra", False),             # long jobs go to the queue + workers
    "agent>tools":  ("agent", "tools", "tools", False),          # chapter 4: straight up (the guardrail slot sits on it)
    "agent>guard":  ("agent", "guard", "security", False),       # chapter 6: replaces agent>tools
    "guard>tools":  ("guard", "tools", "tools", False),
    "tools>orders": ("tools", "orders", "tools", False),
    "tools>refund": ("tools", "refund", "tools", False),
    "refund>cap":   ("refund", "capappr", "tools", False),
    "agent>mgw":    ("agent", "mgw", "infra", False),
    "mgw>hosted":   ("mgw", "hosted", "infra", False),
    "mgw>selfh":    ("mgw", "selfh", "infra", False),
    "agent>mem":    ("agent", "mem", "knowledge", False),
    "agent>vec":    ("agent", "vec", "knowledge", False),
    "docs>vec":     ("docs", "vec", "knowledge", False),
    "mem>pg":       ("mem", "pg", "infra", False),
    "vec>redis":    ("vec", "redis", "infra", False),
    "obj>docs":     ("obj", "docs", "infra", False),
    "selfh>obs":    ("selfh", "obs", "obs", True),
    "evals>obs":    ("evals", "obs", "obs", True),
}
FULL_EDGES = [e for e in EDGES if e != "agent>tools"]      # the finished system: the guardrail sits on the agent-to-tools line
# the finished diagram, layer by layer (the build order; also the montage and recap order)
BUILD = ["agent", "mem", "tools", "mgw", "hosted", "selfh", "docs", "vec", "orders", "refund", "capappr", "guard",
         "evals", "svc", "queue", "apigw", "users", "pg", "redis", "obj", "obs"]


def pos(n):
    col, row = NODES[n][:2]
    return CX[col], RY[row]


def _clip(c0, c1, hw, hh):
    """Point where the ray from centre c0 towards c1 leaves a box of half sizes hw, hh around c0."""
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    k = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return c0[0] + dx * k, c0[1] + dy * k


def route(a, b):
    pa, pb = pos(a), pos(b)
    g = 6
    return [_clip(pa, pb, NW / 2 + g, NH / 2 + g), _clip(pb, pa, NW / 2 + g + 10, NH / 2 + g + 10)]


def path_of(pts):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    return p


def edge_path(eid):
    a, b = EDGES[eid][:2]
    return path_of(route(a, b))


def draw_edge(c, eid, k, a=1.0, hl=0.0, width=6.0):
    """Arrow drawn on along its path (motion2.draw_on) with the head appearing at the end."""
    if k <= 0:
        return
    a_, b_, layer, dashed = EDGES[eid]
    col = LAYER[layer]
    path = edge_path(eid)
    pts = route(a_, b_)
    seg = M.draw_on(path, k)
    if hl > 0:
        c.drawPath(seg, paint(col, 0.45 * hl * a, stroke=width + 10, blur=9))
    c.drawPath(seg, paint(col, a * (0.85 + 0.15 * hl), stroke=width, dash=(18, 14) if dashed else None))
    if k > 0.92:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        L = 26 * clamp((k - 0.92) / 0.08)
        tri = skia.Path()
        tri.moveTo(x1, y1)
        tri.lineTo(x1 - L * math.cos(ang - 0.42), y1 - L * math.sin(ang - 0.42))
        tri.lineTo(x1 - L * math.cos(ang + 0.42), y1 - L * math.sin(ang + 0.42))
        tri.close()
        c.drawPath(tri, paint(col, a))


def point_on(eid, k):
    path = edge_path(eid)
    meas = skia.PathMeasure(path, False)
    pos_, _ = meas.getPosTan(meas.getLength() * clamp(k))
    return pos_.x(), pos_.y()


def packet(c, eid, k, color=None, r=11, a=1.0):
    x, y = point_on(eid, k)
    col = color or LAYER[EDGES[eid][2]]
    c.drawCircle(x, y, r * 2.1, paint(col, 0.35 * a, blur=7))
    c.drawCircle(x, y, r, paint(col, a))
    c.drawCircle(x, y, r * 0.45, paint("#FFFFFF", 0.9 * a))


AMBIENT_SPEED = 0.30            # edge lengths per second


def flow(c, eid, t, a=1.0, n=2):
    """Data packets that run along an arrow all the time (small; the story packets are bigger). Pure function of t."""
    if a <= 0.02:
        return
    col = LAYER[EDGES[eid][2]]
    h = sum(ord(ch) for ch in eid) % 97 / 97.0
    for j in range(n):
        k = (t * AMBIENT_SPEED + h + j / n) % 1.0
        if 0.12 < k < 0.9:
            x, y = point_on(eid, k)
            fade = min(1.0, (k - 0.12) / 0.1, (0.9 - k) / 0.1)
            c.drawCircle(x, y, 13, paint(col, 0.28 * a * fade, blur=5))
            c.drawCircle(x, y, 6, paint(col, 0.95 * a * fade))
            c.drawCircle(x, y, 2.5, paint("#FFFFFF", 0.9 * a * fade))


def draw_node(c, n, k=1.0, hl=0.0, dim=0.0, label=None, scale=1.0, a=1.0, sweep=0.0, breathe=0.0):
    """A node card: icon badge left, label right. k = appear progress (scale-in with a small overshoot)."""
    if k <= 0.01:
        return
    col = LAYER[NODES[n][3]]
    x, y = pos(n)
    hl = max(hl, breathe)
    s = scale * (0.82 + 0.18 * k) * (1 + 0.05 * breathe)
    al = clamp(k * 1.6) * a * (1 - 0.6 * dim)
    c.save()
    c.translate(x, y); c.scale(s, s)
    w, h = NW, NH
    rrect(c, -w / 2, -h / 2, w, h, 22, PANEL, col, al, 2.8 if hl < 0.01 else 4.0, glow=hl, glow_color=col)
    r = 32
    c.drawCircle(-w / 2 + 14 + r, 0, r, paint(col, 0.16 * al))
    icon(c, NODES[n][4], -w / 2 + 14 + r, 0, 40, col, al)
    lab = label or NODES[n][2]
    lx, mw = -w / 2 + 14 + 2 * r + 14, w - 28 - 2 * r - 14
    rows = wrap(lab, LABEL, mw)
    if len(rows) > 2:
        rows = wrap(lab, 34, mw)
    sz = LABEL if len(rows) == 1 else 34
    if len(rows) == 1:
        sz = design.fit_size(rows[0], mw, LABEL, 30, "SemiBold")
    for i, r_ in enumerate(rows[:2]):
        yy = (sz * 0.34) if len(rows) == 1 else (-sz * 0.12 + i * sz * 1.1)
        c.drawString(r_, lx, yy, font(sz), paint(TEXT, al))
    if 0 < sweep < 1:                                   # the layer's sweep: a bright band crosses the box as it arrives
        c.save()
        pth = skia.Path(); pth.addRoundRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 22, 22)
        c.clipPath(pth, True)
        bx = -w / 2 - 80 + sweep * (w + 160)
        band = skia.Path(); band.moveTo(bx, h / 2); band.lineTo(bx + 70, h / 2); band.lineTo(bx + 70 + h * 0.5, -h / 2); band.lineTo(bx + h * 0.5, -h / 2); band.close()
        c.drawPath(band, paint(col, 0.55 * math.sin(math.pi * sweep) * al))
        c.restore()
    c.restore()


def draw_layer_bg(c, layer, k, rect):
    """A faint tinted band behind a group of nodes (used to show the layer when it is added)."""
    if k <= 0:
        return
    x, y, w, h = rect
    rrect(c, x, y, w, h, 34, None, LAYER[layer], 0.5 * k, 2, glow=0.3 * k, glow_color=LAYER[layer])
