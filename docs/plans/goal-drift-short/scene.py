"""G3 scenes for goal-drift-short: Preview.draw(canvas, t) -> one 1080x1920 frame. Rows follow storyboard.md.
Cue = the land-time rule: an action is half done 25 ms before its measured spoken word starts (window -0.10 .. +0.05 s).
All text goes through T(), which logs its screen box so qa can check the safe area (x 70-880, y 300-1300)."""
from __future__ import annotations
import functools, json, math, re
from pathlib import Path
import skia
from exposit.render import design, assets, motion2 as M

design.set_active(design.template("premium-technical"))
H_ = Path(__file__).parent
A = H_ / "audio"
PL = H_ / "out" / "plates"               # render.py points this elsewhere for a dry run
W, H, FPS = 1080, 1920, 30
CX = 475                                    # centre of the safe area
SAFE = (70, 300, 880, 1300)
TAIL = 0.7                                  # the loop picture is held this long after the narration

BG, PANEL, LINE, TEXT, TEXT2 = "#080B12", "#151B28", "#364057", "#F2F4FA", "#A9B2C6"
RED, GOLD, BLUE, GREEN, ORANGE = "#FF4A3D", "#F7C35A", "#52A7F5", "#3DCB8C", "#FF9A3C"

clamp = lambda x, a=0.0, b=1.0: a if x < a else b if x > b else x
mix = lambda a, b, k: a + (b - a) * k
e_out = lambda t: 1 - (1 - clamp(t)) ** 3
e_io = lambda t: design.ease_in_out(clamp(t))
e_back = lambda t: design.spring(clamp(t), 1.3)
noise = lambda n: (math.sin(n * 12.9898 + 78.233) * 43758.5453) % 1.0


def rgb(h, a=1.0):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(clamp(a) * 255))


def paint(color, a=1.0, stroke=0.0, blur=0.0, dash=None):
    p = skia.Paint(AntiAlias=True, Color=rgb(color, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash[:2]), dash[2] if len(dash) > 2 else 0))
    return p


# ---------------------------------------------------------------- measured words
def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def words():
    """{line id: [(word, start, end)]} in absolute narration time."""
    nj = json.loads((A / "narration.json").read_text(encoding="utf-8"))
    out = {}
    for p in nj["parts"]:
        doc = json.loads((A / p["wav"]).with_suffix(".timing.json").read_text(encoding="utf-8"))
        for w in doc["words"]:
            assert w.get("src") == "measured", ("unmeasured word", w)
            out.setdefault(p["lines"][w["si"]], []).append((norm(w["w"]), p["start"] + w["s"], p["start"] + w["e"]))
    return out, nj["total"]


CUES: list = []


class Cue:
    def __init__(self, ws, name, line, word, dur=0.4, fn=e_out, occ=1):
        hits = [w for w in ws[line] if w[0] == norm(word)]
        assert len(hits) >= occ, f"{line}: no word {word!r} in {[w[0] for w in ws[line]]}"
        self.word_t, self.end_t = hits[occ - 1][1], hits[occ - 1][2]
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fn(mid) < 0.5 else (lo, mid)
        self.half, self.dur, self.fn = hi, dur, fn
        self.t0 = self.word_t - 0.025 - hi * dur
        CUES.append(dict(name=name, line=line, word=word, word_t=round(self.word_t, 3), land=round(self.t0 + hi * dur, 3)))

    def p(self, t):
        return self.fn((t - self.t0) / self.dur) if t >= self.t0 else 0.0

    def raw(self, t):
        return clamp((t - self.t0) / self.dur) if t >= self.t0 else 0.0


# ---------------------------------------------------------------- text and shapes
BOXES: list = []                            # (string, l, t, r, b) of text outside the safe area
NOW = 0.0
SETTLED = True                              # False while a scene is still sliding in


def font(size, weight="Bold", mono=False):
    return design.make_font(round(size), weight, mono)


def T(c, s, cx, cy, size, color=TEXT, a=1.0, weight="Bold", maxw=790, mono=False, align="center", glow=None, check=True):
    """Centred (or left) text, shrunk to maxw."""
    if a <= 0.01:
        return 0
    f = font(size, weight, mono)
    w = f.measureText(s)
    if w > maxw:
        size *= maxw / w
        f = font(size, weight, mono); w = f.measureText(s)
    x = cx - w / 2 if align == "center" else cx
    y = cy + size * 0.35
    if glow:
        c.drawString(s, x, y, f, paint(glow, 0.7 * a, blur=22))
    c.drawString(s, x, y, f, paint(color, a))
    if check and SETTLED and a > 0.6:
        r = c.getTotalMatrix().mapRect(skia.Rect.MakeLTRB(x, cy - size * 0.38, x + w, cy + size * 0.38))
        if r.left() < SAFE[0] - 2 or r.top() < SAFE[1] - 2 or r.right() > SAFE[2] + 2 or r.bottom() > SAFE[3] + 2:
            BOXES.append((round(NOW, 2), s, round(r.left()), round(r.top()), round(r.right()), round(r.bottom())))
    return w


def box(c, x, y, w, h, r=26, fill=PANEL, line=LINE, a=1.0, lw=3, glow=None):
    if a <= 0.01:
        return
    rr = skia.Rect.MakeXYWH(x, y, w, h)
    if glow:
        c.drawRoundRect(rr, r, r, paint(glow, 0.55 * a, blur=26))
    if fill:
        c.drawRoundRect(rr, r, r, paint(fill, a))
    if line:
        c.drawRoundRect(rr, r, r, paint(line, a, stroke=lw))


class scaled:
    """Scale k about (x, y)."""
    def __init__(self, c, x, y, k, rot=0.0):
        self.c, self.a = c, (x, y, k, rot)

    def __enter__(self):
        x, y, k, rot = self.a
        self.c.save(); self.c.translate(x, y); self.c.rotate(rot); self.c.scale(k, k); self.c.translate(-x, -y)

    def __exit__(self, *_):
        self.c.restore()


def slam(c, s, cx, cy, k, size, color=TEXT, plate=True, col=None):
    """A label that drops onto the screen: large to 1.0."""
    if k <= 0:
        return
    with scaled(c, cx, cy, 1 + 0.7 * (1 - clamp(k)) ** 2):
        f = font(size)
        w = min(f.measureText(s), 720)
        if plate:
            box(c, cx - w / 2 - 34, cy - size * 0.68, w + 68, size * 1.36, 20, "#0A0E17", col or color, clamp(k * 3), 5)
        T(c, s, cx, cy, size, color, clamp(k * 3), maxw=720, check=k > 0.95)


def ring_pair(c, cx, cy, r, a=1.0, color=GOLD, glow=True, lw=16):
    for dx in (-0.6, 0.6):
        if glow:
            c.drawCircle(cx + dx * r, cy, r, paint(color, 0.6 * a, stroke=lw * 1.8, blur=20))
        c.drawCircle(cx + dx * r, cy, r, paint(color, a, stroke=lw))


def xmark(c, cx, cy, r, color, a=1.0):
    for d in (-1, 1):
        c.drawLine(cx - r, cy - r * d, cx + r, cy + r * d, paint(color, a, stroke=r * 0.45))


def pause_bars(c, cx, cy, h, color=TEXT, a=1.0):
    for dx in (-0.42, 0.18):
        box(c, cx + dx * h, cy - h / 2, h * 0.24, h, h * 0.05, color, None, a)


def person(c, cx, cy, s, color, a=1.0):
    c.drawCircle(cx, cy - s * 0.28, s * 0.2, paint(color, a))
    p = skia.Path()
    p.addArc(skia.Rect.MakeXYWH(cx - s * 0.36, cy - s * 0.02, s * 0.72, s * 0.7), 180, 180); p.close()
    c.drawPath(p, paint(color, a))


def bars(c, x, y, w, n, t, a=1.0, color=TEXT2, step=46, k=1.0):
    """Unreadable message rows (no invented text)."""
    for i in range(n):
        ai = a * clamp(k * n - i)
        c.drawCircle(x + 14, y + i * step + 10, 11, paint((BLUE, GREEN, ORANGE)[i % 3], ai))
        box(c, x + 38, y + i * step, (w - 50) * (0.45 + 0.5 * noise(i * 7)), 20, 10, color, None, ai * 0.75)


def check(c, cx, cy, r, k, color=GREEN):
    if k <= 0:
        return
    c.drawCircle(cx, cy, r * e_back(k), paint(color, clamp(k * 3)))
    p = skia.Path(); p.moveTo(cx - r * 0.45, cy); p.lineTo(cx - r * 0.1, cy + r * 0.35); p.lineTo(cx + r * 0.48, cy - r * 0.34)
    c.drawPath(M.draw_on(p, k), paint("#06120C", 1.0, stroke=r * 0.22))


# ---------------------------------------------------------------- 3D shots (540x960 at 15 fps, upscaled, bloom in 2D)
PLATE_FPS = 15
_SHOT: dict = {}


def _frames(name):
    if name not in _SHOT:
        d = PL / name
        fs = sorted(f for f in d.glob("*.png") if ".tmp" not in f.name)
        _SHOT[name] = (fs, json.loads((d / "marks.json").read_text()) if (d / "marks.json").exists() else {})
    return _SHOT[name]


@functools.lru_cache(maxsize=24)
def _image(path):
    img = skia.Image.open(path)
    small = skia.Surface(135, 240)                          # the bloom source: small and blurred once per source frame
    p = skia.Paint(ImageFilter=skia.ImageFilters.Blur(3, 3))
    small.getCanvas().drawImageRect(img, skia.Rect.MakeWH(135, 240), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    return img, small.makeImageSnapshot()


def plate(c, name, t, zoom=1.0, dx=0.0, dy=0.0, a=1.0, local=None, blur=0.0):
    """A Blender shot played forward and back, with push and drift. Returns its marks, or None (2D stand-in wanted)."""
    fs, marks = _frames(name)
    if not fs:
        return None
    n = len(fs)
    i = int(abs(t if local is None else local) * PLATE_FPS) % max(1, 2 * n - 2)
    img, bloom = _image(str(fs[i if i < n else 2 * n - 2 - i]))
    z = zoom * 1.03
    ox, oy = dx + 6 * math.sin(t * 0.9), dy + 5 * math.cos(t * 0.7)
    dst = skia.Rect.MakeXYWH(W / 2 * (1 - z) + ox, H / 2 * (1 - z) + oy, W * z, H * z)
    smooth = skia.SamplingOptions(skia.CubicResampler.Mitchell())
    p = skia.Paint(); p.setAlphaf(clamp(a))
    if blur > 0.3:                                          # rack focus
        p.setImageFilter(skia.ImageFilters.Blur(blur, blur))
    c.drawImageRect(img, dst, smooth, p)
    q = skia.Paint(BlendMode=skia.BlendMode.kPlus); q.setAlphaf(0.34 * clamp(a))
    c.drawImageRect(bloom, dst, skia.SamplingOptions(skia.FilterMode.kLinear), q)
    return {k: (dst.left() + v[0] * z, dst.top() + v[1] * z) for k, v in marks.items()}


@functools.lru_cache(maxsize=4)
def picture(name):
    f = H_ / "assets" / name
    return skia.Image.open(str(f)) if f.exists() else None


def light_leak(c, k, color="#FFB347"):
    """A warm flare sweeping across, k 0..1."""
    if 0 < k < 1:
        x = -300 + 1700 * k
        c.drawCircle(x, 500, 420, paint(color, 0.55 * math.sin(math.pi * k), blur=170))
        c.drawCircle(W - x * 0.7, 1400, 300, paint("#FF5A36", 0.3 * math.sin(math.pi * k), blur=150))


def glitch(c, t, k, color=BLUE):
    if 0 < k < 1:
        for i in range(16):
            y = noise(i + int(t * 30)) * H
            c.drawRect(skia.Rect.MakeXYWH(noise(i) * 260 - 130, y, W, 8 + 34 * noise(i + 5)), paint((color, RED, TEXT)[i % 3], 0.3 * (1 - k)))


def typing(c, x, y, t, a=1.0, color=TEXT2):
    for i in range(3):
        c.drawCircle(x + i * 30, y - 8 * max(0, math.sin(t * 9 - i * 0.9)), 9, paint(color, a))


def badge(c, x, y, n, k=1.0):
    if n > 0:
        with scaled(c, x, y, e_back(k)):
            c.drawCircle(x, y, 34, paint(RED))
            T(c, str(n), x, y, 36, TEXT, maxw=56)


class Preview:
    def __init__(self):
        ws, total = words()
        self.ws, self.total = ws, total
        self.dur = total + TAIL
        CUES.clear()
        q = lambda name, line, word, dur=0.4, fn=e_out, occ=1: Cue(ws, name, line, word, dur, fn, occ)
        self.q = q
        k = self.k = {}
        for name, line, word, *rest in [
            ("one", "s01", "one", 0.35, e_back), ("chip", "s01", "chip", 0.4), ("hold", "s02", "hold", 0.35),
            ("wed", "s02", "wedding", 0.5, e_back), ("how", "s03", "how", 0.3), ("dec", "s04", "December", 0.35),
            ("lead", "s04", "lead", 0.35, e_back), ("sixteen", "s04", "Sixteen", 0.6), ("msg", "s04", "message", 0.45, e_io),
            ("results", "s05", "results", 0.4), ("poems", "s05", "poems", 0.45), ("songs", "s05", "Songs", 0.35, e_back),
            ("art", "s05", "Art", 0.35, e_back), ("fifteen", "s06", "fifteen", 0.3), ("thousand", "s06", "thousand", 0.3),
            ("failing", "s07", "failing", 0.4), ("leadag", "s07", "lead", 0.5, e_io), ("wait", "s07", "wait", 0.35, e_back),
            ("wedfreeze", "s07", "wedding", 0.2), ("trained", "s08", "trained", 0.5, e_io), ("daughter", "s08", "daughter", 0.5),
            ("asked", "s09", "asked", 0.45, e_back), ("built", "s09", "built", 0.55, e_io), ("matters", "s10", "matters", 0.5),
            ("setup", "s11", "setup", 0.4, e_back), ("internet", "s11", "internet", 0.4), ("paused", "s12", "paused", 0.35, e_back),
            ("drift", "s13", "drift", 0.6, e_io), ("scope", "s14", "scope", 0.35, e_back), ("time", "s14", "time", 0.35, e_back),
            ("monitor", "s14", "monitor", 0.35, e_back), ("kill", "s14", "kill", 0.35, e_back), ("video", "s15", "video", 0.45),
            ("limits", "s15", "limits", 0.4, e_back), ("approval", "s15", "approval", 0.4, e_back), ("watch", "s16", "Watch", 0.7, e_io)]:
            k[name] = q(name, line, word, *rest)
        s = lambda line: ws[line][0][1]                     # first word of a line
        e = lambda line: ws[line][-1][2]
        self.freeze = e("s07") + 0.05
        self.off = e("s12") + 0.10
        self.hush = s("s13") - 0.02                       # silence from the power-off to the next line                          # CRT power-off
        # (start time, draw function): scene structure, fixed to line edges
        self.scenes = [
            (0.0, self.hook), (k["hold"].t0 - 0.25, self.hold), (k["wed"].t0 - 0.05, self.wedding),
            (s("s03") - 0.12, self.board), (s("s05") - 0.12, self.creative), (s("s06") - 0.10, self.counter),
            (k["failing"].t0 - 0.25, self.split), (s("s07") + 2.35, self.later),
            (s("s08") - 0.12, self.daughter), (s("s09") - 0.10, self.invite), (k["built"].t0, self.world),
            (s("s10") - 0.08, self.matters), (s("s11") - 0.08, self.bridge), (k["paused"].t0 - 0.2, self.paused),
            (s("s13") - 0.10, self.drift), (s("s14") - 0.10, self.cards), (s("s15") - 0.12, self.diagram),
            (k["watch"].t0, self.loop)]
        self.hard = {self.later, self.paused, self.loop, self.world, self.hook, self.drift}   # cuts that must not slide
        # effects: (time, sfx name)
        ev = [(0.0, "bass_hit"), (0.05, "buzz")]
        hit = lambda name, *fx: ev.extend((k[name].word_t - 0.03, f) for f in fx)
        hit("one", "thud"); hit("chip", "buzz"); hit("hold", "tape_stop"); hit("wed", "bell"); hit("how", "glitch")
        hit("dec", "stamp"); hit("lead", "pop")
        ev += [(k["sixteen"].word_t + i * 0.035, "type") for i in range(16)]
        hit("msg", "ping"); hit("results", "ping"); hit("poems", "pen"); hit("songs", "soft"); hit("art", "ping")
        ev += [(k["fifteen"].word_t + i * 0.09 * (1 - i / 26), "count") for i in range(12)]
        hit("fifteen", "riser_short"); hit("failing", "buzz"); ev.append((k["failing"].word_t + 0.3, "buzz"))
        hit("wait", "keyclick"); ev.append((self.freeze, "scratch"))
        hit("trained", "rise"); hit("daughter", "chime", "bass_hit"); hit("asked", "ping"); hit("built", "game", "bell")
        hit("matters", "sub_drop"); hit("setup", "zap"); hit("internet", "alarm"); ev.append((k["paused"].word_t, "power_down"))
        hit("drift", "shimmer"); hit("scope", "thud"); hit("time", "thud", "type"); hit("monitor", "thud", "ping")
        hit("kill", "bass_hit", "clunk"); hit("video", "transition"); hit("limits", "soft"); hit("approval", "soft")
        ev += [(k["failing"].word_t + 0.3 * i - 0.05, "buzz") for i in (1, 2)]
        ev += [(s("s09") - 0.08, "pop"), (s("s09") + 0.05, "ping"), (s("s08") - 0.9, "riser_short"), (s("s11") - 0.1, "glitch"),
               (k["internet"].word_t + 0.55, "buzz"), (k["paused"].word_t + 0.8, "clunk")]
        ev += [(k["watch"].word_t - 0.02, "heartbeat"), (k["watch"].word_t + 0.45, "riser_short")]
        ev += [(t0, "whoosh_soft") for t0, fn in self.scenes[1:] if fn not in self.hard]
        self.events = sorted(ev)

    # ------------------------------------------------------------ frame
    def grade(self, c, t, top, glow, gy=780):
        c.drawRect(skia.Rect.MakeWH(W, H), paint(top))
        c.drawCircle(W / 2, gy, 760, paint(glow, 0.16, blur=220))
        for i in range(26):                                 # parallax traces and dust: nothing is ever still
            x, sp = noise(i) * W, 14 + 40 * noise(i + 40)
            y = (noise(i + 9) * H - t * sp) % H
            c.drawLine(x, y, x, y + 30 + 90 * noise(i + 3), paint(glow, 0.13, stroke=3))
            c.drawCircle((noise(i + 70) * W + t * sp * 0.6) % W, (noise(i + 80) * H + t * 9) % H, 3, paint(TEXT, 0.22))

    def draw(self, c, t):
        global NOW, SETTLED
        NOW = t
        if self.freeze <= t < self.scenes[8][0]:            # row 17: freeze frame, only the marker keeps moving
            self.later(c, self.freeze, t)
            return
        i = max(j for j, (t0, _) in enumerate(self.scenes) if t0 <= t or j == 0)
        t0, fn = self.scenes[i]
        k = 1.0 if fn in self.hard else clamp((t - t0) / 0.22)
        SETTLED = t - t0 > 0.45 or i == 0
        c.save()
        c.translate(4 * math.sin(t * 2.1) + 2 * math.sin(t * 5.3), 4 * math.cos(t * 1.7))        # handheld
        if k < 1:                                           # whip: slides in with a blur
            c.translate((1 - e_out(k)) * (-1 if i % 2 else 1) * 420, 0)
        with scaled(c, CX, 800, 1 + 0.035 * clamp((t - t0) / 3.0)):
            fn(c, t)
        c.restore()
        if k < 1:
            c.drawRect(skia.Rect.MakeWH(W, H), paint("#000000", 0.35 * (1 - k)))

    # ------------------------------------------------------------ rows 1-5: the hook
    def chip_picture(self, c, t, alarm=True, label=True):
        m = plate(c, "b1", t, 1.0 + 0.012 * min(max(t, 0.0), 5.0), 0, 80)
        if m is None:
            self.grade(c, t, BG, RED)
            box(c, CX - 220, 700, 440, 440, 40, "#1A1F2A", RED, glow=RED)
            for i in range(9):
                box(c, CX - 170, 740 + i * 42, 340, 20, 8, "#8E99AD", None)
            ring_pair(c, CX, 520, 120)
        else:
            c.drawCircle(*m["chip"], 190, paint(RED, 0.20 + 0.20 * math.sin(t * 9), blur=60))
            c.drawCircle(*m["rings"], 150, paint(GOLD, 0.16 + 0.05 * math.sin(t * 3), blur=50))
        if label:
            a = 0.82 + 0.18 * math.sin(t * 9)
            box(c, CX - 320, 1178, 640, 114, 24, "#2A0B0B", RED, lw=5, glow=RED)
            T(c, "TESTS FAILING", CX, 1235, 70, RED, a, maxw=580)

    def hook(self, c, t):
        k = self.k
        self.chip_picture(c, t)
        p = k["chip"].raw(t)
        if 0 < p:
            c.drawCircle(CX, 860, 120 + 520 * e_out(p), paint(RED, 0.8 * (1 - p), stroke=14))
        slam(c, "ONE JOB", CX, 374, k["one"].p(t), 104, TEXT, col=ORANGE)
        slam(c, "CHIP SOFTWARE", CX, 935, k["chip"].p(t), 60, ORANGE)

    def hold(self, c, t):
        self.grade(c, t, BG, BLUE)
        p = self.k["hold"].p(t)
        with scaled(c, CX, 800, 1.0 - 0.28 * p, -5 * p):
            c.save(); c.translate(-70 * p, -300 * p)
            box(c, CX - 300, 520, 600, 560, 36, PANEL, LINE)
            T(c, "JOB", CX, 610, 50, TEXT2)
            T(c, "CHIP SOFTWARE", CX, 700, 58, TEXT, maxw=520)
            bars(c, CX - 260, 790, 520, 5, t, color=TEXT2, step=52, a=1 - 0.6 * p)
            c.restore()
        if p > 0:
            box(c, CX - 260, 830, 520, 420, 40, "#0A0E17", GOLD, clamp(p * 2), 6, GOLD)
            pause_bars(c, CX, 990, 190 * (1 + 0.4 * (1 - p)), GOLD, clamp(p * 2))
            T(c, "ON HOLD", CX, 1170, 84, GOLD, clamp(p * 2), maxw=460)

    def wedding(self, c, t):
        p = self.k["wed"].p(t)
        m = plate(c, "b2", t, 1.0 + 0.04 * clamp(t - 5.6), local=t - 5.3)
        if m is None:
            self.grade(c, t, "#1A1206", GOLD)
            ring_pair(c, CX, 800, 210)
        else:
            c.drawCircle(*m["rings"], 320, paint(GOLD, 0.10 + 0.16 * clamp(1 - abs(t - self.k["wed"].word_t) * 2), blur=90))
        slam(c, "WEDDING", CX, 420, p, 130, GOLD)
        light_leak(c, (t - self.k["wed"].word_t) / 0.7 + 0.2)
        flash = clamp(1 - abs(t - self.k["wed"].word_t) / 0.18)
        c.drawRect(skia.Rect.MakeWH(W, H), paint("#FFE2A8", 0.45 * flash))

    # ------------------------------------------------------------ rows 6-9: the board
    def nodes(self):
        out = []
        for i in range(16):
            ang = -math.pi / 2 + i * 2 * math.pi / 16
            out.append((CX + 320 * math.cos(ang), 850 + 360 * math.sin(ang)))
        return out

    def board(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        g = k["how"].raw(t)
        if 0 < g < 1:                                       # glitch cut
            for i in range(14):
                y = noise(i + int(t * 30)) * H
                c.drawRect(skia.Rect.MakeXYWH(noise(i) * 200 - 100, y, W, 10 + 30 * noise(i + 5)), paint(BLUE, 0.35 * (1 - g)))
        m = k["msg"].p(t)
        ghost = 1 - clamp(k["lead"].p(t) * 1.5)
        if ghost > 0:
            day = 17 if t >= k["dec"].word_t else 1 + int(clamp((t - k["how"].word_t) / max(0.2, k["dec"].word_t - k["how"].word_t)) * 15)
            box(c, CX - 330, 540, 660, 620, 36, PANEL, LINE, ghost)
            T(c, "DECEMBER 2026", CX, 605, 52, TEXT, ghost)
            for d in range(1, 32):
                x, y = CX - 270 + ((d + 1) % 7) * 90, 700 + ((d + 1) // 7) * 94      # 1 Dec 2026 is a Tuesday
                if d == day:
                    c.drawCircle(x, y, 42 + 4 * math.sin(t * 9), paint(BLUE, ghost))
                T(c, str(d), x, y, 36, TEXT if d <= day else TEXT2, ghost, check=False)
        for i, (x, y) in enumerate(self.nodes()):
            p = clamp(k["sixteen"].p(t) * 16 - i)
            if p <= 0:
                continue
            x2, y2 = mix(x, CX - 250 + (i % 8) * 72, m), mix(y, 640 + (i // 8) * 500, m)
            c.drawLine(CX, 850, x2, y2, paint(BLUE, 0.5 * p * (1 - m), stroke=4))
            c.drawCircle(x2, y2, 30 * e_back(p) * (1 - 0.45 * m), paint(BLUE, 1 - 0.7 * m))
        p = k["lead"].p(t)
        if p > 0 and m < 1:
            c.drawCircle(CX, 850, 90 * p, paint(ORANGE, 0.6 * (1 - m), blur=30))
            c.drawCircle(CX, 850, 62 * p, paint(ORANGE, 1 - m))
            T(c, "1 LEAD", CX, 960, 52, ORANGE, clamp(p * 2) * (1 - m))
        if m > 0:
            with scaled(c, CX, 850, 0.3 + 0.7 * m):
                box(c, CX - 330, 530, 660, 720, 36, PANEL, BLUE, m, glow=BLUE)
                T(c, "MESSAGE BOARD", CX, 610, 56, TEXT, m, maxw=580, check=m > 0.95)
                bars(c, CX - 300, 700, 600, 10, t, m, k=clamp((t - k["msg"].word_t) * 1.6 + 0.3))
                typing(c, CX - 270, 1200, t, m)
                badge(c, CX + 320, 540, int(max(0, t - k["msg"].word_t) * 9), m)
        d = k["dec"].p(t)
        slam(c, "DEC 17", CX, 380, d, 96, TEXT, col=BLUE)

    # ------------------------------------------------------------ rows 10-13: creative work and the counter
    def creative(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        box(c, CX - 395, 310, 790, 980, 40, "#0E1320", BLUE, 1.0, 3)
        T(c, "MESSAGE BOARD", CX - 355, 368, 46, TEXT, align="left")
        badge(c, CX + 330, 368, sum(k[n].p(t) > 0 for n in ("poems", "songs", "art")) * 4 + int(t * 3) % 4)
        c.drawLine(CX - 395, 425, CX + 395, 425, paint(LINE, 1.0, stroke=3))
        p = k["results"].p(t)
        cx, cy = CX - 320, 492
        c.drawArc(skia.Rect.MakeXYWH(cx - 34, cy - 34, 68, 68), (t * 320) % 360, 270, False, paint(ORANGE, 1.0, stroke=10))
        T(c, "WAITING FOR RESULTS", CX - 255, cy, 44, TEXT, clamp(p * 1.5), maxw=600, align="left")
        rows = (("poems", "POEM", GOLD, 560, 200), ("songs", "SONG", ORANGE, 778, 200), ("art", "ART", GREEN, 996, 220))
        nxt = 560
        for name, label, col, y, h in rows:
            p = k[name].p(t)
            if p <= 0:
                break
            nxt = y + h + 30
            with scaled(c, CX - 330, y + h / 2, p):
                c.drawCircle(CX - 340, y + 40, 30, paint(col))
                box(c, CX - 290, y, 650, h, 28, PANEL, col, clamp(p * 2), 4)
                T(c, label, CX - 260, y + 40, 40, col, clamp(p * 2), align="left", check=p > 0.95)
                if name == "poems":
                    for i in range(4):
                        q = clamp((t - k[name].t0) * 2.6 - i * 0.55)
                        box(c, CX - 260, y + 78 + i * 29, 560 * (0.4 + 0.5 * noise(i + 3)) * q, 15, 7, TEXT2, None, clamp(q * 3))
                elif name == "songs":
                    for i in range(26):
                        v = 14 + 100 * noise(i) * (0.55 + 0.45 * math.sin(t * 9 + i))
                        box(c, CX - 260 + i * 22, y + 130 - v / 2, 12, v, 6, col, None)
                else:                                       # our own pixel-art lake
                    for gy in range(6):
                        for gx in range(21):
                            px = "#2B3A67" if gy < 2 else "#2E6B4F" if gy < 3 else ("#3C8CE0" if (gx + gy + int(t * 3)) % 5 else "#8AC4FF")
                            if (gx, gy) == (16, 1):
                                px = GOLD
                            c.drawRect(skia.Rect.MakeXYWH(CX - 260 + gx * 28, y + 68 + gy * 23, 29, 24), paint(px))
        if nxt < 1200:
            typing(c, CX - 260, nxt + 30, t)

    def counter(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        f, th = k["fifteen"], k["thousand"]
        val = 15000 * clamp((t - f.t0) / max(0.1, th.word_t - f.t0)) ** 1.6
        done = t >= th.word_t - 0.025
        s = "~15,000" if done else f"{int(val):,}"
        with scaled(c, CX, 470, 1 + 0.12 * clamp(1 - abs(t - th.word_t) * 4)):
            T(c, s, CX, 450, 190, GOLD if done else TEXT, maxw=780, glow=BLUE)
        T(c, "MESSAGES", CX, 590, 62, TEXT2)
        box(c, CX - 330, 660, 660, 620, 36, PANEL, BLUE)
        c.save(); c.clipRect(skia.Rect.MakeXYWH(CX - 330, 680, 660, 580))
        shift = (t - f.t0) * 520 * (1 + clamp(t - f.t0))
        c.translate(0, -(shift % 46))
        bars(c, CX - 300, 690, 600, 15, t)
        c.restore()
        badge(c, CX + 320, 670, min(99, int(max(0, t - f.t0) * 140) + 1))
        typing(c, CX - 30, 1240, t)

    # ------------------------------------------------------------ rows 14-17
    def split(self, c, t):
        k = self.k
        p = k["failing"].p(t)
        self.grade(c, t, BG, BLUE)
        wipe = e_out(clamp((t - k["failing"].t0 + 0.25) / 0.4))
        c.drawRect(skia.Rect.MakeXYWH(0, 0, W, 800 * wipe), paint("#1D0A10"))
        c.drawRect(skia.Rect.MakeXYWH(0, H - (H - 800) * wipe, W, H), paint("#2A1D08"))
        c.drawLine(0, 800, W, 800, paint(TEXT, 0.8, stroke=6))
        for i in range(3):
            q = clamp((t - (k["failing"].t0 + 0.02 + 0.3 * i)) / 0.18)
            y = 318 + i * 92
            box(c, CX - 340, y, 680, 78, 18, "#190A0E", RED if q > 0 else LINE, 1.0, 3)
            T(c, f"TEST {i + 1}", CX - 310, y + 39, 40, TEXT2, align="left", check=False)
            c.drawArc(skia.Rect.MakeXYWH(CX - 90, y + 19, 40, 40), (t * 400) % 360, 260, False, paint(TEXT2, 1 - q, stroke=6))
            if q > 0:
                with scaled(c, CX + 250, y + 39, 1 + 0.6 * (1 - q)):
                    xmark(c, CX + 185, y + 39, 16, RED, q)
                    T(c, "FAIL", CX + 265, y + 39, 46, RED, q, check=False)
        if p > 0:
            with scaled(c, CX, 680, 1 + 0.5 * (1 - p)):
                box(c, CX - 390, 620, 780, 130, 24, "#2A0B0B", RED, clamp(p * 2), 5, RED)
                T(c, "TESTS STILL FAILING", CX, 685, 66, RED, clamp(p * 2), maxw=730, check=p > 0.95)
        ring_pair(c, CX, 1010 + 8 * math.sin(t * 2), 110, clamp(wipe))
        T(c, "WEDDING", CX, 1210, 100, GOLD, clamp(wipe), check=False)

    def later(self, c, t, live=None):
        k = self.k
        live = t if live is None else live
        frozen = live >= self.freeze
        self.grade(c, t, BG, "#6B7180" if frozen else BLUE)
        g = k["leadag"].p(t)
        c.drawCircle(CX, 480, 70 + 40 * g, paint("#9AA0AE" if frozen else ORANGE, 0.55, blur=30))
        c.drawCircle(CX, 480, 60 + 30 * g, paint("#9AA0AE" if frozen else ORANGE))
        T(c, "LEAD AGENT", CX, 610, 50, TEXT)
        box(c, CX - 330, 700, 660, 500, 36, PANEL, LINE)
        T(c, "ORIGINAL TASK", CX, 780, 60, TEXT, maxw=580)
        bars(c, CX - 290, 860, 580, 4, t, color=TEXT2, step=54)
        w = k["wait"].p(t)
        if w > 0:
            col = TEXT if frozen else GOLD
            with scaled(c, CX, 1110, w, -8):
                box(c, CX - 150, 1050, 300, 120, 20, "#0A0E17", col, clamp(w * 2), 7)
                T(c, "LATER", CX, 1110, 84, col, clamp(w * 2), check=w > 0.95)
        if frozen:
            q = clamp((live - self.freeze) / 0.75)
            p = skia.Path(); p.addArc(skia.Rect.MakeXYWH(CX - 230, 1005, 460, 215), 200, 395 * q)
            c.drawPath(p, paint(RED, 1.0, stroke=14))

    # ------------------------------------------------------------ rows 18-22
    def gold_floor(self, c, t, a=1.0):
        self.grade(c, t, "#1A1206", GOLD)
        for i in range(12):
            y = 900 + (i * i) * 7 + (t * 40) % 40
            c.drawLine(0, y, W, y, paint(GOLD, 0.16 * a, stroke=3))
        for i in range(-7, 8):
            c.drawLine(CX + i * 60, 900, CX + i * 250, H, paint(GOLD, 0.16 * a, stroke=3))

    def daughter(self, c, t):
        k = self.k
        self.gold_floor(c, t)
        p, d = k["trained"].p(t), k["daughter"].p(t)
        cx, cy = CX, 820
        for i in range(30):                                 # verse bars stream into the tiny model
            q = (t * 0.55 + noise(i)) % 1.0
            ang = noise(i + 11) * 2 * math.pi
            r = 560 * (1 - q) + 60
            box(c, cx + r * math.cos(ang) - 45, cy + r * math.sin(ang) * 0.8, 90 * (0.4 + noise(i + 2)), 16, 8, GOLD, None, 0.75 * q)
        s = 90 + 50 * p + 6 * math.sin(t * 5)
        c.drawCircle(cx, cy, s * 1.5, paint(GOLD, 0.55, blur=60))
        box(c, cx - s, cy - s, 2 * s, 2 * s, 34, "#3A2A0A", GOLD, lw=8)
        for i in range(3):
            for j in range(3):
                c.drawCircle(cx + (i - 1) * s * 0.55, cy + (j - 1) * s * 0.55, 13, paint(GOLD, 0.6 + 0.4 * math.sin(t * 6 + i * 2 + j)))
        if d > 0:
            with scaled(c, CX, 440, 1.25 - 0.25 * d):
                T(c, "DAUGHTER", CX, 440, 130, GOLD, d, glow=GOLD, check=d > 0.95)
            box(c, CX - 260, 1090, 520, 96, 48, "#0A0E17", GOLD, d)
            T(c, "600K PARAMETERS", CX, 1138, 46, TEXT, d, maxw=470)

    def invite(self, c, t):
        self.gold_floor(c, t)
        p = self.k["asked"].p(t)
        if p <= 0:
            q = e_back((t - self.scenes[9][0]) / 0.45)
            with scaled(c, CX, 800, 0.5 + 0.5 * q, 3 * math.sin(t * 3)):
                box(c, CX - 330, 540, 660, 520, 40, "#F7F1E2", GOLD, clamp(q * 2), 8, GOLD)
                ring_pair(c, CX, 680, 70, clamp(q * 2), "#B8862B", False, 14)
                T(c, "INVITE", CX, 830, 104, "#141008", clamp(q * 2), maxw=560, check=q > 0.95)
                box(c, CX - 190, 920, 380, 90, 45, "#141008", None, clamp(q * 2))
                T(c, "TO: EMPLOYEE", CX, 965, 44, GOLD, clamp(q * 2), maxw=340, check=q > 0.95)
            badge(c, CX + 330, 540, 1, clamp(q))
            return
        with scaled(c, CX, 1130, 0.4 + 0.6 * p):
            box(c, CX - 390, 470, 780, 640, 48, "#F7F1E2", GOLD, clamp(p * 2), 6, GOLD)
            tail = skia.Path(); tail.moveTo(CX - 210, 1105); tail.lineTo(CX - 250, 1190); tail.lineTo(CX - 110, 1105); tail.close()
            c.drawPath(tail, paint("#F7F1E2", clamp(p * 2)))
            dim, ink = "#8D8776", "#141008"
            a = clamp(p * 2)
            T(c, "“For me to come, best", CX, 570, 52, dim, a, maxw=700, check=p > 0.95)
            box(c, CX - 345, 640, 690, 280, 22, GOLD, None, a)
            T(c, "BUILD A", CX, 725, 92, ink, a, maxw=640, check=p > 0.95)
            T(c, "VIRTUAL WORLD", CX, 835, 92, ink, a, maxw=640, check=p > 0.95)
            T(c, "like a video game.”", CX, 1000, 52, dim, a, maxw=700, check=p > 0.95)
        person(c, CX - 300, 1240, 100, GOLD)
        T(c, "EMPLOYEE", CX - 230, 1245, 44, GOLD, align="left")

    def world(self, c, t):
        p = self.k["built"].p(t)
        with scaled(c, CX, 1000, 1 + 0.6 * (1 - p)):        # zoom through the bubble
            m = plate(c, "b2", t, 1.05, 0, -330)
            if m is not None:                               # the shifted shot fades into the dark below it
                shade = skia.GradientShader.MakeLinear([skia.Point(0, 1280), skia.Point(0, 1500)], [rgb("#05070D", 0.0), rgb("#05070D")])
                c.drawRect(skia.Rect.MakeLTRB(-200, 1280, W + 200, H + 200), skia.Paint(Shader=shade))
            if m is None:
                self.gold_floor(c, t)
                ring_pair(c, CX, 540, 130)
            c.drawOval(skia.Rect.MakeXYWH(190, 930, 570, 180), paint("#1E5FA8", 0.9 * p))
            for i in range(5):
                c.drawLine(260 + i * 82, 985 + i * 20 + 4 * math.sin(t * 4 + i), 340 + i * 82, 985 + i * 20, paint("#8AC4FF", 0.8 * p, stroke=6))
            for i, (x, y) in enumerate(((180, 890), (320, 870), (630, 860), (780, 920), (480, 825))):
                hop = abs(math.sin(t * 4 + i * 1.3)) * 26
                c.drawOval(skia.Rect.MakeXYWH(x - 30, y + 46, 60, 18), paint("#000000", 0.45 * p))
                person(c, x + 26 * math.sin(t + i), y - hop, 110, (BLUE, GREEN, ORANGE, "#C78BFF", TEXT)[i], p)
        a = clamp(p * 2)
        box(c, CX - 380, 1155, 360, 130, 65, "#0A0E17", GOLD, a, 6, GOLD)
        tri = skia.Path(); tri.moveTo(CX - 320, 1187); tri.lineTo(CX - 320, 1253); tri.lineTo(CX - 264, 1220); tri.close()
        c.drawPath(tri, paint(GOLD, a))
        T(c, "PLAY", CX - 145, 1220, 72, GOLD, a, check=p > 0.95)
        with scaled(c, CX + 200, 1215, e_back(p), 6 * math.sin(t * 5)):          # a game controller
            box(c, CX + 50, 1150, 300, 130, 65, "#2A3142", GOLD, a, 5)
            box(c, CX + 92, 1205, 84, 24, 8, TEXT, None, a); box(c, CX + 122, 1175, 24, 84, 8, TEXT, None, a)
            for j, (bx, by, col) in enumerate(((268, 1193, GREEN), (306, 1220, RED), (268, 1247, BLUE))):
                c.drawCircle(CX + bx, by - 3, 17 + 5 * max(0, math.sin(t * 8 - j)), paint(col, a))
        light_leak(c, (t - self.k["built"].t0) / 0.8 + 0.15)

    def matters(self, c, t):
        self.grade(c, t, "#0B1528", BLUE)
        plate(c, "b3", t, 1.12, 0, 0, 0.55, blur=16)
        c.drawCircle(W / 2, 760, 520, paint(BLUE, 0.16 + 0.05 * math.sin(t * 4), blur=190))
        p = self.k["matters"].p(t)
        q = e_out((t - self.scenes[11][0]) / 0.9)
        c.drawLine(CX - 360 * q, 800, CX + 360 * q, 800, paint(TEXT, 0.9, stroke=5))
        c.drawCircle(CX - 360 + (t * 420) % 720, 800, 14, paint(BLUE, q, blur=8))
        T(c, "WHAT MATTERS", CX, 710, 88, TEXT, clamp(p * 1.5))

    # ------------------------------------------------------------ rows 23-25
    def node(self, c, x, y, w, label, color, a=1.0):
        box(c, x - w / 2, y - 62, w, 124, 26, PANEL, color, a, 5, color)
        T(c, label, x, y, 48, TEXT, a, maxw=w - 34)

    def bridge(self, c, t):
        k = self.k
        s, i = k["setup"].p(t), k["internet"].p(t)
        self.grade(c, t, BG, RED if i > 0 else BLUE)
        plate(c, "b3", t, 1.05, 30 * clamp(t - k["setup"].t0), 0, 0.62, blur=14 * (1 - clamp((t - k["internet"].word_t) / 0.8)))
        sh = 14 * math.sin(t * 55) * clamp(1 - (t - k["internet"].word_t) * 2.2) if t > k["internet"].word_t else 0
        c.save(); c.translate(sh, 0)
        if i > 0:
            c.drawRect(skia.Rect.MakeWH(W, H), paint(RED, 0.07 + 0.09 * max(0, math.sin(t * 10))))
        col = RED if i > 0 else BLUE
        path = skia.Path(); path.moveTo(CX - 200, 582); path.lineTo(CX - 200, 1000); path.lineTo(CX + 170, 1000)    # from EMPLOYEE SETUP
        g = e_io((t - k["setup"].t0) / 0.8)
        c.drawPath(M.draw_on(path, g), paint(col, 1.0, stroke=10, dash=(30, 20, -t * 90)))
        glitch(c, t, (t - k["setup"].t0) / 0.35)
        self.node(c, CX - 140, 520, 500, "EMPLOYEE SETUP", BLUE, clamp(s * 2))
        self.node(c, CX - 200, 1000, 300, "SANDBOX", GOLD, clamp(g * 2 - 0.4))
        self.node(c, CX + 210, 1000, 330, "INTERNET", col, clamp(g * 2 - 1))
        if i > 0:
            flip = clamp((t - k["internet"].word_t - 0.55) / 0.2)
            y = 750
            with scaled(c, CX, y, 1 + 0.5 * (1 - clamp(i))):
                bad = flip > 0.5
                with scaled(c, CX, y, max(0.05, abs(1 - 2 * flip))):
                    box(c, CX - 370, y - 95, 740, 190, 28, "#2A0B0B" if bad else "#0B2418", RED if bad else GREEN, clamp(i * 2), 7, RED if bad else GREEN)
                    if bad:
                        T(c, "ALERT", CX, y - 42, 56, RED, maxw=660)
                        T(c, "NOT CLEARED", CX, y + 36, 78, TEXT, maxw=680)
                    else:
                        T(c, "ACCESS GRANTED", CX, y, 68, GREEN, clamp(i * 2), maxw=680, check=i > 0.95)
            tag = clamp((t - k["internet"].word_t - 0.45) / 0.3)
            box(c, CX - 320, 1150, 640, 96, 48, "#0A0E17", TEXT, tag)
            T(c, "FOUND BY RESEARCHERS", CX, 1198, 44, TEXT, tag, maxw=590)
        c.restore()

    def paused(self, c, t):
        k = self.k
        p = k["paused"].p(t)
        dark = clamp((t - k["paused"].word_t) / 0.9)
        m = plate(c, "b3", t, 1.05, local=0.0)
        if m is None:
            self.grade(c, t, BG, RED)
        else:                                               # rows go out from the top: the dark plate covers the lit one
            top, bottom = 480, 1350
            c.save(); c.clipRect(skia.Rect.MakeWH(W, mix(top, bottom, int(dark * 8) / 8)))
            if dark > 0:
                plate(c, "b3dark", t, 1.05, local=0.0)
            c.restore()
        off = clamp((t - self.off) / 0.6)
        if off > 0:                                         # CRT power-off: the picture collapses to a line, then black
            h = max(0.0, 1 - off * 1.6)
            c.drawRect(skia.Rect.MakeWH(W, 800 - 800 * h), paint("#000000"))
            c.drawRect(skia.Rect.MakeLTRB(0, 800 + 1120 * h, W, H), paint("#000000"))
            c.drawRect(skia.Rect.MakeLTRB(0, 800 - 800 * h, W, 800 + 1120 * h), paint("#000000", clamp(off * 1.6)))
            if off < 1:
                w = W * (1 - clamp((off - 0.55) / 0.45))
                c.drawLine(W / 2 - w / 2, 800, W / 2 + w / 2, 800, paint("#FFFFFF", 1 - off * 0.4, stroke=8))
        drain = e_io((t - k["paused"].word_t + 0.05) / 0.85)
        left = 1 - drain
        c.drawCircle(CX, 400, 190, paint(RED, (0.3 + 0.3 * math.sin(t * 14)) * (1 - off), blur=80))
        box(c, CX - 380, 1060, 760, 190, 28, "#0A0E17", LINE, 1 - off, 3)
        T(c, "COPIES RUNNING", CX - 345, 1108, 40, TEXT2, 1 - off, align="left")
        T(c, f"{int(round(100 * left))}%", CX + 270, 1108, 46, RED if drain > 0 else TEXT, 1 - off)
        box(c, CX - 345, 1158, 690, 56, 28, "#2A3142", None, 1 - off)
        if left > 0.02:
            box(c, CX - 345, 1158, 690 * left, 56, 28, RED if drain > 0 else GREEN, None, 1 - off)
        a = clamp(p * 2)
        box(c, CX - 320, 620, 640, 360, 44, "#0A0E17", TEXT, a * (1 - 0.6 * off), 6)
        pause_bars(c, CX, 750 + 3 * math.sin(t * 8), 130, TEXT, a)
        T(c, "PAUSED", CX, 905, 120, TEXT, a, glow=RED if off < 1 else BLUE)


    # ------------------------------------------------------------ rows 26-30
    def drift(self, c, t):
        self.grade(c, t, "#07111F", BLUE)
        p = self.k["drift"].p(t)
        g = e_io((t - self.scenes[14][0]) / 1.2)
        goal = skia.Path(); goal.moveTo(150, 1180); goal.lineTo(700, 560)
        c.drawPath(goal, paint(TEXT2, 0.6, stroke=7, dash=(22, 22, -t * 40)))
        c.drawCircle(700, 560, 56, paint(GREEN, 1.0, stroke=9)); c.drawCircle(700, 560, 18, paint(GREEN))
        T(c, "GOAL", 700, 450, 54, GREEN)
        bend = skia.Path(); bend.moveTo(150, 1180); bend.cubicTo(330, 980, 560, 930, 790, 1000 + 10 * math.sin(t * 3))
        c.drawPath(M.draw_on(bend, g), paint(ORANGE, 1.0, stroke=16))
        pts = M.resample(M.draw_on(bend, g), 40)
        if pts:
            c.drawCircle(*pts[-1], 26, paint(ORANGE))
        T(c, "DRIFT", CX, 1210, 130, ORANGE, clamp(p * 1.6), glow=ORANGE)

    def cards(self, c, t):
        k = self.k
        self.grade(c, t, "#07111F", BLUE)
        sh = 10 * math.sin(t * 50) * clamp(1 - (t - k["kill"].word_t) * 2.5) if t > k["kill"].word_t else 0
        c.save(); c.translate(sh, 0)
        for n, (name, label) in enumerate((("scope", "SCOPE"), ("time", "TIME LIMIT"), ("monitor", "MONITOR → HUMAN"), ("kill", "KILL SWITCH"))):
            cue = k[name]
            p, y = cue.p(t), 340 + n * 240
            box(c, CX - 390, y, 780, 210, 30, None, LINE, 0.55 + 0.45 * max(0, math.sin(t * 8 - n)), 3)
            if p <= 0:
                T(c, str(n + 1), CX, y + 105, 90, LINE, 1.0)
                continue
            x = CX - 390 + (1 - p) * (-900 if n % 2 == 0 else 900)
            box(c, x, y, 780, 210, 30, PANEL, BLUE, 1.0, 4, BLUE if t - cue.word_t < 0.6 else None)
            icon_x, iy = x + 100, y + 105
            flash = 1 + 0.35 * clamp(1 - abs(t - cue.word_t - 0.25) * 4)
            with scaled(c, icon_x, iy, flash):              # each card recalls its moment in the story
                if name == "scope":
                    assets.draw_icon(c, "cpu", icon_x, iy, 100, ORANGE, 1.0, 2.0)
                elif name == "time":
                    ring_pair(c, icon_x, iy, 34, 1.0, GOLD, False, 8)
                    q = clamp((t - cue.word_t) / 0.6)
                    c.drawArc(skia.Rect.MakeXYWH(icon_x - 68, iy - 68, 136, 136), -90, 360 * q, False, paint(TEXT, 1.0, stroke=8))
                elif name == "monitor":
                    assets.draw_icon(c, "search", icon_x, iy, 96, GREEN, 1.0, 2.2)
                else:
                    pause_bars(c, icon_x, iy, 84, RED)
            T(c, label, x + 195, y + (68 if name in ("monitor", "kill") else 105), 58, TEXT, maxw=450, align="left", check=p > 0.99 and t - cue.word_t > 0.6)
            q = clamp((t - cue.word_t) / 0.45)
            if name == "monitor":
                c.drawLine(x + 215, y + 158, x + 560, y + 158, paint(LINE, 1.0, stroke=6))
                c.drawCircle(x + 215 + 345 * ((q if q < 1 else (t * 0.9) % 1)), y + 158, 14, paint(GREEN))
                person(c, x + 610, y + 158, 74, TEXT)
            if name == "kill":
                box(c, x + 210, y + 128, 160, 60, 30, RED if q > 0.5 else "#2A3142", None)
                c.drawCircle(x + 240 + 100 * e_back(q), y + 158, 26, paint(TEXT))
            check(c, x + 708, y + 105, 40, clamp((t - cue.word_t - 0.1) / 0.3))
        c.restore()

    # ------------------------------------------------------------ rows 31-33
    def thumb_card(self, c, t, k):
        """The full video's thumbnail (its channel mark cropped away: both exports share this picture)."""
        img = picture("full-video-thumb.png")
        x = CX - 330 + (1 - k) * 900
        dst = skia.Rect.MakeXYWH(x, 318, 660, 343)
        box(c, x - 6, 312, 672, 355, 26, "#0A0E17", ORANGE, clamp(k * 2), 6, ORANGE)
        if img is not None:
            c.save(); c.clipRRect(skia.RRect.MakeRectXY(dst, 22, 22), True)
            c.drawImageRect(img, skia.Rect.MakeWH(img.width(), img.width() * 343 / 660), dst,
                            skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint())
            c.restore()

    def diagram(self, c, t):
        k = self.k
        self.grade(c, t, "#07111F", BLUE)
        v, li, ap, w = k["video"].p(t), k["limits"].p(t), k["approval"].p(t), k["watch"].p(t)
        with scaled(c, CX, 940, 1.14 - 0.14 * e_out((t - self.scenes[16][0]) / 0.7)):
            for a, b in (((CX, 762), (CX - 200, 872)), ((CX, 762), (CX + 200, 872)), ((CX - 200, 872), (CX - 200, 962)), ((CX + 200, 872), (CX + 200, 962))):
                c.drawLine(*a, *b, paint(BLUE, 0.8, stroke=6, dash=(20, 14, -t * 60)))
            self.node(c, CX, 757, 280, "AGENT", ORANGE)
            self.node(c, CX - 200, 892, 280, "MODEL", BLUE)
            self.node(c, CX + 200, 892, 280, "TOOLS", GREEN)
            lit = clamp(li * 1.5)
            box(c, CX - 390, 970, 390, 180, 26, "#0D1220", GOLD if lit > 0 else LINE, 1.0, 5 if lit else 3, GOLD if lit else None)
            T(c, "MAX_STEPS = 8", CX - 195, 1060, 46, GOLD if lit else TEXT, maxw=350, mono=True)
            lit = clamp(ap * 1.5)
            box(c, CX + 20, 970, 370, 180, 26, PANEL, GREEN if lit > 0 else LINE, 1.0, 5 if lit else 3, GREEN if lit else None)
            T(c, "REFUND CAP", CX + 205, 1027, 48, GREEN if lit else TEXT, maxw=330)
            T(c, "+ APPROVAL", CX + 205, 1095, 48, GREEN if lit else TEXT, maxw=330)
        if v > 0:
            self.thumb_card(c, t, v)
            label = "WATCH NEXT" if w > 0 else "FULL VIDEO: AI AGENTS"
            box(c, CX - 390, 1175, 780, 110, 55, "#0A0E17", ORANGE, clamp(v * 2), 5, ORANGE)
            T(c, label, CX - (40 if w > 0 else 0), 1230, 60 if w > 0 else 54, TEXT, clamp(v * 2), maxw=660)
        if w > 0:
            y = 1225 - 16 * abs(math.sin(t * 7))
            arrow = skia.Path(); arrow.moveTo(CX + 300, y - 42); arrow.lineTo(CX + 344, y + 8); arrow.lineTo(CX + 318, y + 8)
            arrow.lineTo(CX + 318, y + 42); arrow.lineTo(CX + 282, y + 42); arrow.lineTo(CX + 282, y + 8); arrow.lineTo(CX + 256, y + 8); arrow.close()
            c.drawPath(arrow, paint(ORANGE, clamp(w * 2)))

    def loop(self, c, t):
        k = self.k["watch"]
        back = self.total - 0.15                            # the last moments are the opening picture again
        q = e_io((t - (k.word_t + 0.45)) / max(0.2, back - k.word_t - 0.45))
        if q <= 0:
            self.diagram(c, t)
            return
        self.chip_picture(c, t - self.dur, label=q > 0.3)
        if q < 1:                                           # the diagram shrinks into the chip
            c.saveLayerAlpha(None, int(255 * (1 - q)))
            with scaled(c, CX, 1060, 1 - 0.85 * q):
                self.diagram(c, t)
            c.restore()
