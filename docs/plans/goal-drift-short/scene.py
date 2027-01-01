"""Scenes for goal-drift-short (REDO): Preview.draw(canvas, t) -> one 1080x1920 frame. Rows follow storyboard.md.
Cue = the land-time rule: an action is half done 25 ms before its measured spoken word starts (window -0.10 .. +0.05 s).
All text goes through T(), which logs its screen box so qa can check the safe area (x 70-880, y 300-1300)."""
from __future__ import annotations
import functools, json, math, os, re
from pathlib import Path
import skia
from exposit.render import design, assets, motion2 as M

design.set_active(design.template("premium-technical"))
H_ = Path(__file__).parent
A = Path(os.environ.get("GD_AUDIO", H_ / "audio"))
PL = H_ / "out" / "plates"               # render.py points this elsewhere for a dry run
W, H, FPS = 1080, 1920, 30
CX = 475                                    # centre of the safe area
SAFE = (70, 300, 880, 1300)
TAIL = 1.3                                  # the loop picture is held this long after the narration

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
        alts = [norm(x) for x in word.split("|")]
        hits = [w for w in ws[line] if w[0] in alts]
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


def head(c, x, y, ang, size, color, a=1.0):
    """A filled arrowhead with its tip at (x, y), pointing along ang (radians)."""
    p = skia.Path(); p.moveTo(x, y)
    for d in (2.6, -2.6):
        p.lineTo(x + size * math.cos(ang + d), y + size * math.sin(ang + d))
    p.close()
    c.drawPath(p, paint(color, a))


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
        k = self.k = {}
        for name, line, word, *rest in [
            ("one", "s01", "one", 0.35, e_back), ("chip", "s01", "chip", 0.4), ("faster", "s01", "faster", 0.45, e_back),
            ("wed", "s02", "wedding", 0.5, e_back),
            ("programs", "s03", "programs", 0.4, e_back), ("own3", "s03", "own", 0.35), ("plan", "s03", "plan", 0.4, e_back),
            ("tools", "s03", "tools", 0.4, e_back), ("talk", "s03", "talk", 0.4, e_back),
            ("dec", "s04", "December", 0.35), ("employee", "s04", "employee", 0.35), ("seventeen", "s04", "seventeen", 0.6),
            ("group", "s04", "group", 0.35), ("pin", "s04", "chip", 0.4, e_back),
            ("waited", "s05", "waited", 0.3), ("nobody", "s05", "nobody", 0.35, e_back), ("poetry5", "s05", "poetry|poeatree", 0.4, e_back),
            ("music", "s05", "music", 0.4, e_back),
            ("fifteen", "s06", "fifteen", 0.3), ("thousand", "s06", "thousand", 0.3), ("failed", "s06", "failed", 0.3),
            ("lead", "s07", "lead", 0.35, e_back), ("hold", "s07", "hold", 0.35, e_back), ("wed7", "s07", "wedding", 0.45, e_back),
            ("virtual", "s07", "virtual", 0.35), ("built", "s07", "built", 0.55, e_io),
            ("trained", "s08", "trained", 0.4, e_io), ("tiny", "s08", "tiny", 0.35), ("poetry8", "s08", "poetry|poeatree", 0.35),
            ("daughter", "s08", "daughter", 0.5),
            ("why", "s09", "why", 0.3, e_back), ("shut", "s09", "shut", 0.35, e_back), ("not", "s09", "Not", 0.3),
            ("notwed", "s09", "wedding", 0.35, e_back),
            ("emp10", "s10", "employee's", 0.35, e_back), ("setup", "s10", "setup", 0.4, e_back), ("internet", "s10", "internet", 0.4),
            ("paused", "s10", "switched|paused", 0.35, e_back),
            ("goal", "s11", "goal", 0.35, e_back), ("drift", "s11", "drift", 0.6, e_io), ("stops", "s11", "stops", 0.35),
            ("own11", "s11", "own", 0.4, e_back),
            ("clear", "s12", "clear", 0.35, e_back), ("time", "s12", "time", 0.35, e_back), ("human", "s12", "human", 0.35, e_back),
            ("off", "s12", "off", 0.35, e_back),
            ("guard", "s13", "guardrails", 0.4, e_back), ("video", "s13", "video", 0.45), ("watch", "s13", "Watch", 0.6, e_io)]:
            k[name] = Cue(ws, name, line, word, *rest)
        s = lambda line: ws[line][0][1]                     # first word of a line
        e = lambda line: ws[line][-1][2]
        self.jcuts = []                                     # (line, voice starts, picture cuts)

        def j(line, lead):
            self.jcuts.append((line, s(line), s(line) + lead))
            return s(line) + lead
        self.frozen_at = e("s08") + 0.05                    # s09 freezes this picture
        self.off = e("s10") + 0.05                          # CRT power-off
        self.hush = s("s11") - 0.02                         # silence from the power-off to the next line
        # (name, start time, draw function): scene structure, fixed to line edges
        table = [
            ("hook", 0.0, self.hook), ("wedding", s("s02") - 0.12, self.wedding), ("agents", s("s03") - 0.12, self.agents),
            ("chat", s("s04") - 0.12, self.chat), ("creative", j("s05", 0.20), self.creative),
            ("counter", j("s06", 0.22), self.counter), ("split", s("s07") - 0.12, self.split),
            ("model", j("s08", 0.22), self.daughter), ("why", s("s09") - 0.08, self.why),
            ("setup", s("s10") - 0.10, self.bridge), ("off", k["paused"].t0 - 0.2, self.paused),
            ("drift", j("s11", 0.30), self.drift), ("fix", s("s12") - 0.10, self.cards), ("pay", j("s13", 0.25), self.diagram),
            ("loop", k["watch"].word_t + 0.95, self.loop)]
        self.at = {name: t0 for name, t0, _ in table}
        self.scenes = [(t0, fn) for _, t0, fn in table]
        assert all(a[0] < b[0] for a, b in zip(self.scenes, self.scenes[1:])), [(n, round(t, 2)) for n, t, _ in table]
        self.hard = {self.hook, self.wedding, self.why, self.paused, self.drift, self.loop}      # cuts that must not slide
        # effects: (time, sfx name)
        j_at = {line: cut for line, _, cut in self.jcuts}
        ev = [(0.0, "bass_hit"), (0.05, "buzz")]
        hit = lambda name, *fx: ev.extend((k[name].word_t - 0.03, f) for f in fx)
        ev.append((self.at["wedding"], "scratch"))                                              # record scratch on the hard cut
        hit("one", "thud"); hit("chip", "buzz"); hit("faster", "riser_short"); hit("wed", "bell")
        hit("programs", "pop"); hit("plan", "pop"); hit("tools", "keyclick"); hit("talk", "ping")
        hit("dec", "stamp"); hit("employee", "soft")
        ev += [(k["seventeen"].word_t + i * 0.035, "type") for i in range(17)]
        hit("group", "ping"); hit("pin", "clunk")
        hit("nobody", "thud"); hit("poetry5", "pen"); hit("music", "soft", "ping")
        ev += [(k["fifteen"].word_t + i * 0.09 * (1 - i / 26), "count") for i in range(12)]
        hit("fifteen", "riser_short"); hit("failed", "buzz", "bass_hit")
        hit("lead", "pop"); hit("hold", "tape_stop"); hit("wed7", "soft"); hit("built", "game")
        hit("trained", "rise"); hit("poetry8", "pen"); hit("daughter", "chime", "bass_hit")
        hit("why", "sub_drop"); hit("shut", "thud"); hit("notwed", "buzz")
        hit("setup", "zap"); hit("internet", "clunk"); hit("paused", "power_down")
        hit("goal", "thud"); hit("drift", "shimmer"); hit("own11", "pop")
        hit("clear", "thud"); hit("time", "thud", "type"); hit("human", "thud", "ping"); hit("off", "bass_hit", "clunk")
        hit("guard", "soft"); hit("video", "transition")
        ev += [(k["watch"].word_t - 0.02, "heartbeat"), (k["watch"].word_t + 0.45, "riser_short")]
        ev += [(j_at["s11"] - 0.02, "glitch")]
        ev += [(t0, "whoosh_soft") for t0, fn in self.scenes[1:] if fn not in self.hard]
        self.lcut = (self.at["model"] - 0.5, self.at["model"])      # the wedding bell starts here, rings 1.4 s, past the cut
        ev.append((self.lcut[0], "bell"))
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

    # ------------------------------------------------------------ s01-s02: the hook
    def gauge(self, c, t, k):
        """Speed gauge. The needle shivers low and jumps up with k."""
        cx, cy, r = CX, 1178, 112
        box(c, cx - 170, cy - r - 36, 340, r + 148, 34, "#0A0E17", LINE, 0.92, 3)
        arc = skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r)
        c.drawArc(arc, 180, 180, False, paint("#2A3142", 1.0, stroke=22))
        v = 0.16 + 0.012 * math.sin(t * 13) + 0.72 * k
        c.drawArc(arc, 180, 180 * clamp(v), False, paint(RED if v < 0.5 else GREEN, 1.0, stroke=22))
        ang = math.pi * (1 + clamp(v))
        c.drawLine(cx, cy, cx + (r - 28) * math.cos(ang), cy + (r - 28) * math.sin(ang), paint(TEXT, 1.0, stroke=12))
        c.drawCircle(cx, cy, 22, paint(ORANGE))
        T(c, "SPEED", cx, cy + 68, 42, TEXT2)

    def chip_picture(self, c, t, speed=0.0, pulse=True):
        m = plate(c, "b1", t, 1.0 + 0.012 * min(max(t, 0.0), 5.0), 0, 80)
        if m is None:
            self.grade(c, t, BG, RED)
            box(c, CX - 180, 580, 360, 360, 40, "#1A1F2A", ORANGE, glow=ORANGE)
            for i in range(7):
                box(c, CX - 130, 620 + i * 42, 260, 20, 8, "#8E99AD", None)
        elif pulse:
            c.drawCircle(*m["chip"], 190, paint(RED, 0.20 + 0.20 * math.sin(t * 9), blur=60))
            c.drawCircle(*m["rings"], 150, paint(GOLD, 0.16 + 0.05 * math.sin(t * 3), blur=50))
        self.gauge(c, t, speed)

    def hook(self, c, t):
        k = self.k
        self.chip_picture(c, t, k["faster"].p(t))
        p = k["chip"].raw(t)
        if 0 < p:
            c.drawCircle(CX, 860, 120 + 520 * e_out(p), paint(RED, 0.8 * (1 - p), stroke=14))
        slam(c, "ONE JOB", CX, 374, k["one"].p(t), 104, TEXT, col=ORANGE)
        slam(c, "FASTER", CX, 970, k["faster"].p(t), 76, GREEN)

    def wedding(self, c, t):
        p = self.k["wed"].p(t)
        m = plate(c, "b2", t, 1.0 + 0.04 * clamp(t - self.at["wedding"]), local=t - self.at["wedding"])
        if m is None:
            self.grade(c, t, "#1A1206", GOLD)
            ring_pair(c, CX, 800, 210)
        else:
            c.drawCircle(*m["rings"], 320, paint(GOLD, 0.10 + 0.16 * clamp(1 - abs(t - self.k["wed"].word_t) * 2), blur=90))
        slam(c, "WEDDING", CX, 420, p, 130, GOLD)
        light_leak(c, (t - self.k["wed"].word_t) / 0.7 + 0.2)
        flash = clamp(1 - abs(t - self.k["wed"].word_t) / 0.18)
        c.drawRect(skia.Rect.MakeWH(W, H), paint("#FFE2A8", 0.45 * flash))

    # ------------------------------------------------------------ s03: what an agent is
    def agents(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        T(c, "AI AGENTS", CX, 370, 100, TEXT, glow=BLUE)
        p = k["programs"].p(t)
        if p > 0:
            with scaled(c, CX, 540, p):
                box(c, CX - 220, 470, 440, 140, 34, PANEL, ORANGE, clamp(p * 2), 6, ORANGE)
                assets.draw_icon(c, "cpu", CX - 145, 540, 86, ORANGE, clamp(p * 2), 2.0)
                T(c, "PROGRAM", CX + 55, 540, 46, TEXT, clamp(p * 2), maxw=240, check=p > 0.95)
        o = k["own3"].p(t)
        T(c, "WORKS ON ITS OWN", CX, 675, 46, GREEN, clamp(o * 1.5), check=o > 0.95)
        c.drawArc(skia.Rect.MakeXYWH(CX + 262, 505, 70, 70), (t * 240) % 360, 280, False, paint(GREEN, clamp(o), stroke=8))
        for n, (name, label, col) in enumerate((("plan", "PLAN", BLUE), ("tools", "USE TOOLS", GREEN), ("talk", "TALK", GOLD))):
            q = k[name].p(t)
            y = 800 + n * 200
            if n < 2:
                g = clamp((t - k[name].word_t - 0.15) / 0.35)
                if g > 0:
                    path = skia.Path(); path.moveTo(CX, y + 70); path.lineTo(CX, y + 132)
                    c.drawPath(M.draw_on(path, g), paint(TEXT2, 1.0, stroke=8))
                    head(c, CX, y + 73 + 62 * g, math.pi / 2, 30, TEXT2, clamp(g * 3))
            if q <= 0:
                continue
            with scaled(c, CX, y, q):
                box(c, CX - 300, y - 65, 600, 130, 30, PANEL, col, clamp(q * 2), 5, col)
                T(c, label, CX + 30, y, 58, TEXT, clamp(q * 2), maxw=380, check=q > 0.95)
                if name == "plan":
                    for i in range(3):
                        box(c, CX - 260, y - 34 + i * 27, 70, 14, 7, col, None)
                elif name == "tools":
                    assets.draw_icon(c, "search", CX - 225, y, 76, col, 1.0, 2.2)
                else:
                    box(c, CX - 265, y - 36, 92, 60, 24, col, None)
                    typing(c, CX - 249, y + 2, t, color="#141008")

    # ------------------------------------------------------------ s04: the group chat
    def chat(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        d = k["dec"].p(t)
        slam(c, "DECEMBER 2026", CX, 362, d, 64, TEXT, col=BLUE)
        box(c, CX - 395, 440, 790, 850, 40, "#0E1320", BLUE, 1.0, 3)
        g = k["group"].p(t)
        T(c, "GROUP CHAT", CX, 505, 56 * (1 + 0.14 * clamp(g) * clamp(1 - (t - k["group"].word_t) * 2)), TEXT, check=False)
        bars(c, CX - 340, 700, 680, 8, t, 1 - clamp(k["seventeen"].p(t) * 3), k=clamp((t - self.at["chat"]) * 1.5 + 0.3))
        e = k["employee"].p(t)
        if e > 0:
            box(c, CX - 185, 560, 370, 80, 40, PANEL, GOLD, e, 4)
            T(c, "EMPLOYEE", CX + 35, 600, 40, GOLD, e, maxw=230)
            person(c, CX - 135, 600, 62, GOLD, e)
        s = k["seventeen"].p(t)
        for i in range(17):
            q = clamp(s * 17 - i)
            col = (BLUE, GREEN, ORANGE)[i % 3]
            row, n = (0, 6) if i < 6 else (1, 6) if i < 12 else (2, 5)
            x = CX + ((i - (0 if row == 0 else 6 if row == 1 else 12)) - (n - 1) / 2) * 112
            y = 710 + row * 105
            if q <= 0:
                continue
            y += 4 * math.sin(t * 3 + i)
            c.drawCircle(x, y, 40 * e_back(q), paint(col))
            T(c, str(i + 1), x, y, 34, "#08101A", clamp(q * 2), maxw=60, check=False)
        T(c, "17 AGENTS", CX, 1035, 58, TEXT, clamp((s - 0.9) * 10))
        p = k["pin"].p(t)
        if p > 0:
            with scaled(c, CX, 1180, 1 + 0.4 * (1 - clamp(p))):
                box(c, CX - 360, 1100, 720, 160, 28, "#2A1D08", GOLD, clamp(p * 2), 5, GOLD)
                c.drawCircle(CX - 310, 1150, 16, paint(RED, clamp(p * 2)))
                c.drawLine(CX - 310, 1160, CX - 310, 1205, paint(TEXT, clamp(p * 2), stroke=6))
                T(c, "PINNED TASK", CX + 30, 1142, 36, GOLD, clamp(p * 2), check=p > 0.95)
                T(c, "MAKE THE CHIP FASTER", CX + 30, 1208, 46, TEXT, clamp(p * 2), maxw=600, check=p > 0.95)

    # ------------------------------------------------------------ s05: poetry and music
    def card(self, c, t, y, q, label, col, wave):
        if q <= 0:
            return
        with scaled(c, CX, y + 130, q):
            box(c, CX - 350, y, 700, 260, 30, PANEL, col, clamp(q * 2), 5)
            T(c, label, CX - 320, y + 48, 48, col, clamp(q * 2), align="left", check=q > 0.95)
            if wave:
                for i in range(28):
                    v = 18 + 110 * noise(i) * (0.55 + 0.45 * math.sin(t * 9 + i))
                    box(c, CX - 320 + i * 23, y + 165 - v / 2, 13, v, 6, col, None)
            else:
                for i in range(4):
                    r = clamp((t - self.k["poetry5"].t0) * 2.6 - i * 0.55)
                    box(c, CX - 320, y + 100 + i * 38, 640 * (0.4 + 0.5 * noise(i + 3)) * r, 18, 9, TEXT2, None, clamp(r * 3))

    def creative(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        box(c, CX - 395, 310, 790, 980, 40, "#0E1320", BLUE, 1.0, 3)
        T(c, "GROUP CHAT", CX - 355, 368, 46, TEXT, align="left")
        badge(c, CX + 330, 368, 3 + int(max(0.0, t - k["poetry5"].t0) * 7))
        c.drawLine(CX - 395, 425, CX + 395, 425, paint(LINE, 1.0, stroke=3))
        p = k["waited"].p(t)
        c.drawArc(skia.Rect.MakeXYWH(CX - 350, 448, 60, 60), (t * 320) % 360, 270, False, paint(ORANGE, 1.0, stroke=10))
        T(c, "WAITING FOR RESULTS", CX - 265, 478, 46, TEXT, clamp(p * 1.5), maxw=600, align="left")
        slam(c, "NOBODY ASKED", CX, 580, k["nobody"].p(t), 62, ORANGE)
        top, n = (680, 11) if k["poetry5"].p(t) <= 0 else (960, 5) if k["music"].p(t) <= 0 else (0, 0)
        if n:
            bars(c, CX - 340, top, 680, n, t, k=clamp((t - self.at["creative"]) * 0.8 + 0.15))
            typing(c, CX - 320, 1230, t)
        self.card(c, t, 660, k["poetry5"].p(t), "POETRY", GOLD, False)
        self.card(c, t, 960, k["music"].p(t), "MUSIC", ORANGE, True)

    # ------------------------------------------------------------ s06: the counter and the red FAIL
    def counter(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        f, th = k["fifteen"], k["thousand"]
        val = 15000 * clamp((t - f.t0) / max(0.1, th.word_t - f.t0)) ** 1.6
        done = t >= th.word_t - 0.025
        with scaled(c, CX, 450, 1 + 0.12 * clamp(1 - abs(t - th.word_t) * 4)):
            T(c, "~15,000" if done else f"{int(val):,}", CX, 450, 190, GOLD if done else TEXT, maxw=660, glow=BLUE)   # fits at the top of the pop
        T(c, "MESSAGES", CX, 590, 62, TEXT2)
        box(c, CX - 330, 660, 660, 340, 36, PANEL, BLUE)
        c.save(); c.clipRect(skia.Rect.MakeXYWH(CX - 330, 680, 660, 300))
        c.translate(0, -(((t - self.at["counter"]) * 700) % 46))
        bars(c, CX - 300, 690, 600, 9, t)
        c.restore()
        p = k["failed"].p(t)
        box(c, CX - 330, 1070, 660, 200, 34, "#190A0E" if p > 0 else PANEL, RED if p > 0 else LINE, 1.0, 5, RED if p > 0 else None)
        if p <= 0:
            T(c, "TESTS", CX - 90, 1170, 70, TEXT2)
            c.drawArc(skia.Rect.MakeXYWH(CX + 90, 1135, 70, 70), (t * 400) % 360, 260, False, paint(TEXT2, 1.0, stroke=10))
        else:
            with scaled(c, CX, 1170, 1 + 0.8 * (1 - clamp(p))):
                xmark(c, CX - 190, 1170, 48 + 4 * math.sin(t * 9), RED, clamp(p * 2))
                T(c, "FAIL", CX + 70, 1170, 150, RED, clamp(p * 2), check=p > 0.95)

    # ------------------------------------------------------------ s07: failing work against the virtual wedding
    def split(self, c, t):
        k = self.k
        self.grade(c, t, BG, BLUE)
        c.drawRect(skia.Rect.MakeXYWH(0, 0, W, 800), paint("#1D0A10"))
        c.drawRect(skia.Rect.MakeXYWH(0, 800, W, H - 800), paint("#2A1D08"))
        c.drawLine(0, 800, W, 800, paint(TEXT, 0.8, stroke=6))
        p = k["lead"].p(t)
        slam(c, "LEAD AGENT", CX, 370, p, 56, ORANGE)
        T(c, "TESTS FAILING", CX, 490, 78, RED, 0.8 + 0.2 * math.sin(t * 9), maxw=720)
        for i in range(3):
            xmark(c, CX - 200 + i * 200, 590, 36 + 3 * math.sin(t * 7 + i), RED)
        h = k["hold"].p(t)
        if h > 0:
            with scaled(c, CX, 715, 1 + 0.7 * (1 - clamp(h)), -5):
                box(c, CX - 240, 660, 480, 110, 20, "#0A0E17", GOLD, clamp(h * 2), 6, GOLD)
                pause_bars(c, CX - 170, 715, 60, GOLD, clamp(h * 2))
                T(c, "ON HOLD", CX + 40, 715, 68, GOLD, clamp(h * 2), maxw=320, check=h > 0.95)
        w = k["wed7"].p(t)
        for i in range(22):                                 # confetti: the lower half is alive from the cut
            y = 830 + (noise(i + 3) * 470 + t * (50 + 60 * noise(i))) % 470
            box(c, 90 + noise(i + 21) * 770, y, 16, 9, 4, (GOLD, ORANGE, TEXT)[i % 3], None, 0.55)
        ring_pair(c, CX, 1040 + 6 * math.sin(t * 2), 100 * (1 + 0.04 * math.sin(t * 5)))
        slam(c, "WEDDING", CX, 868, w, 84, GOLD, plate=False)
        b = k["built"].p(t)
        for i, x in enumerate((-330, -215, 215, 330)):
            q = clamp(b * 4 - i)
            if q > 0:
                person(c, CX + x, 1140 - abs(math.sin(t * 4 + i * 1.3)) * 22, 100, (BLUE, GREEN, "#C78BFF", TEXT)[i], q)
        v = k["virtual"].p(t)
        if v > 0:
            box(c, CX - 300, 1185, 600, 100, 50, "#0A0E17", BLUE, v, 5, BLUE)
            T(c, "VIRTUAL WORLD", CX, 1235, 56, TEXT, v, maxw=540, check=v > 0.95)

    def gold_floor(self, c, t, a=1.0):
        self.grade(c, t, "#1A1206", GOLD)
        for i in range(12):
            y = 900 + (i * i) * 7 + (t * 40) % 40
            c.drawLine(0, y, W, y, paint(GOLD, 0.16 * a, stroke=3))
        for i in range(-7, 8):
            c.drawLine(CX + i * 60, 900, CX + i * 250, H, paint(GOLD, 0.16 * a, stroke=3))

    # ------------------------------------------------------------ s08-s09
    def daughter(self, c, t, labels=True):
        k = self.k
        self.gold_floor(c, t)
        p, tiny, d = k["trained"].p(t), k["tiny"].p(t), k["daughter"].p(t)
        cx, cy = CX, 850
        for i in range(30):                                 # poetry bars stream into the tiny model
            q = (t * 0.55 + noise(i)) % 1.0
            ang = noise(i + 11) * 2 * math.pi
            r = 500 * (1 - q) + 60
            box(c, cx + r * math.cos(ang) - 45, cy + r * math.sin(ang) * 0.6, 90 * (0.4 + noise(i + 2)), 16, 8, GOLD, None, 0.75 * q * p)
        s = 80 + 40 * tiny + 6 * math.sin(t * 5)
        c.drawCircle(cx, cy, s * 1.5, paint(GOLD, 0.55, blur=60))
        box(c, cx - s, cy - s, 2 * s, 2 * s, 34, "#3A2A0A", GOLD, lw=8)
        for i in range(3):
            for j in range(3):
                c.drawCircle(cx + (i - 1) * s * 0.55, cy + (j - 1) * s * 0.55, 13, paint(GOLD, 0.6 + 0.4 * math.sin(t * 6 + i * 2 + j)))
        if not labels:
            return
        T(c, "TINY AI", CX, 1040, 60, TEXT, clamp(tiny * 1.5), check=tiny > 0.95)
        o = k["poetry8"].p(t)
        T(c, "TRAINED ON THEIR POETRY", CX, 600, 48, GOLD, clamp(o * 1.5), maxw=700, check=o > 0.95)
        if d > 0:
            with scaled(c, CX, 450, 1.25 - 0.25 * d):
                T(c, "DAUGHTER", CX, 450, 130, GOLD, d, glow=GOLD, check=d > 0.95)
            box(c, CX - 260, 1130, 520, 96, 48, "#0A0E17", GOLD, d)
            T(c, "600K PARAMETERS", CX, 1178, 46, TEXT, d, maxw=470)

    def why(self, c, t):
        """Freeze frame of s08, drained of colour, and a big question mark."""
        k = self.k
        grey = [0.21, 0.72, 0.07, 0, 0] * 3 + [0, 0, 0, 1, 0]
        c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Matrix(grey)))
        self.daughter(c, self.frozen_at, labels=False)
        c.restore()
        c.drawRect(skia.Rect.MakeLTRB(-100, -100, W + 100, H + 100), paint("#05070D", 0.82))
        q = k["why"].p(t)
        if q > 0:
            with scaled(c, CX, 620, q * (1 + 0.05 * math.sin(t * 5)), 4 * math.sin(t * 2.3)):
                T(c, "?", CX, 620, 520, ORANGE, clamp(q * 2), glow=ORANGE, check=q > 0.95)
        slam(c, "SHUT DOWN?", CX, 960, k["shut"].p(t), 100, TEXT)
        n = k["not"].p(t)
        if n > 0:
            ring_pair(c, CX - 260, 1190, 56, clamp(n * 2), "#9AA0AE", False, 12)
            x = k["notwed"].p(t)
            if x > 0:
                xmark(c, CX - 260, 1190, 70 * x, RED, clamp(x * 2))
            T(c, "NOT", CX - 100, 1190, 76, RED, clamp(n * 2), align="left", check=n > 0.95)
            T(c, "THE WEDDING", CX + 80, 1190, 54, TEXT, clamp(x * 2), maxw=285, align="left", check=x > 0.95)

    # ------------------------------------------------------------ s10: internet access, then power off
    def node(self, c, x, y, w, label, color, a=1.0):
        box(c, x - w / 2, y - 62, w, 124, 26, PANEL, color, a, 5, color)
        T(c, label, x, y, 48, TEXT, a, maxw=w - 34)

    def bridge(self, c, t):
        k = self.k
        s, i = k["setup"].p(t), k["internet"].p(t)
        self.grade(c, t, BG, BLUE)
        plate(c, "b3", t, 1.05, 30 * clamp(t - k["setup"].t0), 0, 0.62, blur=14 * (1 - clamp((t - k["internet"].word_t) / 0.8)))
        col = GOLD if i > 0 else BLUE
        path = skia.Path(); path.moveTo(CX - 200, 582); path.lineTo(CX - 200, 1000); path.lineTo(CX + 170, 1000)    # from EMPLOYEE SETUP
        g = e_io((t - k["setup"].t0) / 0.8)
        c.drawPath(M.draw_on(path, g), paint(col, 1.0, stroke=10, dash=(30, 20, -t * 90)))
        glitch(c, t, (t - self.at["setup"]) / 0.35)
        self.node(c, CX - 140, 520, 500, "EMPLOYEE SETUP" if s > 0 else "EMPLOYEE", BLUE, clamp(k["emp10"].p(t) * 2))
        self.node(c, CX - 200, 1000, 300, "SANDBOX", GOLD, max(0.6, clamp(g * 2 - 0.4)))
        self.node(c, CX + 210, 1000, 330, "INTERNET", col, clamp(g * 2 - 1))
        if i > 0:
            with scaled(c, CX, 770, 1 + 0.35 * (1 - clamp(i))):
                a = clamp(i * 2)
                box(c, CX - 390, 640, 780, 210, 30, "#0A0E17", GOLD, a, 5)
                T(c, "INTERNET ACCESS —", CX, 705, 60, TEXT, a, maxw=720, check=i > 0.95)
                T(c, "NOT CLEARED", CX, 782, 76, GOLD, a, maxw=720, check=i > 0.95)
            tag = clamp((t - k["internet"].word_t - 0.45) / 0.3)
            box(c, CX - 320, 1150, 640, 96, 48, "#0A0E17", TEXT, tag)
            T(c, "FOUND BY RESEARCHERS", CX, 1198, 44, TEXT, tag, maxw=590)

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


    # ------------------------------------------------------------ s11: goal drift
    def drift(self, c, t):
        k = self.k
        self.grade(c, t, "#07111F", BLUE)
        slam(c, "GOAL DRIFT", CX, 385, k["goal"].p(t), 112, ORANGE)
        dim = k["stops"].p(t)
        goal = skia.Path(); goal.moveTo(150, 1240); goal.lineTo(700, 660)
        c.drawPath(goal, paint(TEXT2, 0.6 - 0.35 * dim, stroke=7, dash=(22, 22, -t * 40)))
        col = "#6B7180" if dim > 0.5 else GREEN
        c.drawCircle(700, 660, 56, paint(col, 1.0, stroke=9)); c.drawCircle(700, 660, 18, paint(col))
        T(c, "ITS JOB", 700, 550, 56, col)
        g = k["drift"].p(t)
        idle = e_io((t - self.at["drift"]) / 1.2) * 0.35    # the arrow is already moving before the word
        bend = skia.Path(); bend.moveTo(150, 1240); bend.cubicTo(330, 1040, 520, 900, 780, 1010 + 10 * math.sin(t * 3))
        part = M.draw_on(bend, clamp(idle + 0.65 * g))
        c.drawPath(part, paint(ORANGE, 1.0, stroke=16))
        pts = M.resample(part, 40)
        if len(pts) > 2:
            (x0, y0), (x1, y1) = pts[-3], pts[-1]
            ang, big = math.atan2(y1 - y0, x1 - x0), 62 + 8 * math.sin(t * 7)
            head(c, x1 + 30 * math.cos(ang), y1 + 30 * math.sin(ang), ang, big, ORANGE)
        o = k["own11"].p(t)
        if o > 0:
            c.drawCircle(780, 1010, 60 * o + 6 * math.sin(t * 6), paint(ORANGE, 1.0, stroke=9))
            T(c, "ITS OWN THING", 640, 1150, 56, ORANGE, clamp(o * 1.5), maxw=440, check=o > 0.95)

    # ------------------------------------------------------------ s12: the four guardrails
    def cards(self, c, t):
        k = self.k
        self.grade(c, t, "#07111F", BLUE)
        sh = 10 * math.sin(t * 50) * clamp(1 - (t - k["off"].word_t) * 2.5) if t > k["off"].word_t else 0
        c.save(); c.translate(sh, 0)
        for n, (name, label) in enumerate((("clear", "CLEAR TASK"), ("time", "TIME LIMIT"), ("human", "HUMAN CHECKS"), ("off", "OFF SWITCH"))):
            cue = k[name]
            p, y = cue.p(t), 340 + n * 240
            box(c, CX - 390, y, 780, 210, 30, None, LINE, 0.55 + 0.45 * max(0, math.sin(t * 8 - n)), 3)
            if p <= 0:
                T(c, str(n + 1), CX, y + 105, 90, LINE, 1.0)
                continue
            x = CX - 390 + (1 - p) * (-900 if n % 2 == 0 else 900)
            box(c, x, y, 780, 210, 30, PANEL, BLUE, 1.0, 4, BLUE if t - cue.word_t < 0.6 else None)
            icon_x, iy = x + 105, y + 105
            q = clamp((t - cue.word_t) / 0.45)
            if name == "clear":
                for r in (62, 36):
                    c.drawCircle(icon_x, iy, r, paint(ORANGE, 1.0, stroke=10))
                c.drawCircle(icon_x, iy, 12, paint(ORANGE))
            elif name == "time":
                c.drawCircle(icon_x, iy, 62, paint(LINE, 1.0, stroke=10))
                c.drawArc(skia.Rect.MakeXYWH(icon_x - 62, iy - 62, 124, 124), -90, 360 * clamp((t - cue.word_t) / 0.8), False, paint(GOLD, 1.0, stroke=10))
                c.drawLine(icon_x, iy, icon_x + 40 * math.sin(t * 4), iy - 40 * math.cos(t * 4), paint(TEXT, 1.0, stroke=8))
            elif name == "human":
                person(c, icon_x, iy, 130, GREEN)
            else:
                box(c, icon_x - 75, iy - 35, 150, 70, 35, RED if q > 0.5 else "#2A3142", None)
                c.drawCircle(icon_x + 40 - 80 * e_back(q), iy, 29, paint(TEXT))
            T(c, label, x + 205, y + 105, 60, TEXT, maxw=430, align="left", check=p > 0.99 and t - cue.word_t > 0.6)
            check(c, x + 708, y + 105, 40, clamp((t - cue.word_t - 0.1) / 0.3))
        c.restore()

    # ------------------------------------------------------------ s13: the full video, then back to frame 1
    def thumb_card(self, c, t, k):
        """The full video's thumbnail (its channel mark cropped away: both exports share this picture)."""
        img = picture("full-video-thumb.png")
        x = CX - 330 + (1 - k) * 900
        dst = skia.Rect.MakeXYWH(x, 316, 660, 346)
        box(c, x - 6, 310, 672, 358, 26, "#0A0E17", ORANGE, clamp(k * 2), 6, ORANGE)
        if img is not None:
            c.save(); c.clipRRect(skia.RRect.MakeRectXY(dst, 22, 22), True)
            c.drawImageRect(img, skia.Rect.MakeWH(img.width(), img.width() * 346 / 660), dst,
                            skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint())
            c.restore()

    def diagram(self, c, t):
        k = self.k
        self.grade(c, t, "#07111F", BLUE)
        v, g, w = k["video"].p(t), k["guard"].p(t), k["watch"].p(t)
        with scaled(c, CX, 940, 1.14 - 0.14 * e_out((t - self.at["pay"]) / 0.7)):
            for a, b in (((CX, 762), (CX - 200, 872)), ((CX, 762), (CX + 200, 872)), ((CX - 200, 872), (CX - 200, 962)), ((CX + 200, 872), (CX + 200, 962))):
                c.drawLine(*a, *b, paint(BLUE, 0.8, stroke=6, dash=(20, 14, -t * 60)))
            self.node(c, CX, 757, 280, "AGENT", ORANGE)
            self.node(c, CX - 200, 892, 280, "MODEL", BLUE)
            self.node(c, CX + 200, 892, 280, "TOOLS", GREEN)
            lit = clamp(g * 1.5)
            box(c, CX - 390, 970, 390, 180, 26, "#0D1220", GOLD if lit > 0 else LINE, 1.0, 5 if lit else 3, GOLD if lit else None)
            T(c, "MAX_STEPS = 8", CX - 195, 1060, 46, GOLD if lit else TEXT, maxw=350, mono=True)
            box(c, CX + 20, 970, 370, 180, 26, PANEL, GREEN if lit > 0 else LINE, 1.0, 5 if lit else 3, GREEN if lit else None)
            T(c, "REFUND CAP", CX + 205, 1027, 48, GREEN if lit else TEXT, maxw=330)
            T(c, "+ APPROVAL", CX + 205, 1095, 48, GREEN if lit else TEXT, maxw=330)
        slam(c, "GUARDRAILS", CX, 420, g * (1 - clamp(v * 3)), 90, GOLD)
        if v > 0:
            self.thumb_card(c, t, v)
            box(c, CX - 390, 1175, 780, 110, 55, "#0A0E17", ORANGE, clamp(v * 2), 5, ORANGE)
            T(c, "WATCH NEXT" if w > 0 else "FULL VIDEO: AI AGENTS", CX - (40 if w > 0 else 0), 1230, 60 if w > 0 else 54, TEXT, clamp(v * 2), maxw=660)
        if w > 0:
            y = 1225 - 16 * abs(math.sin(t * 7))
            arrow = skia.Path(); arrow.moveTo(CX + 300, y - 42); arrow.lineTo(CX + 344, y + 8); arrow.lineTo(CX + 318, y + 8)
            arrow.lineTo(CX + 318, y + 42); arrow.lineTo(CX + 282, y + 42); arrow.lineTo(CX + 282, y + 8); arrow.lineTo(CX + 256, y + 8); arrow.close()
            c.drawPath(arrow, paint(ORANGE, clamp(w * 2)))

    def loop(self, c, t):
        back = self.dur - 0.15                              # the last moments are the opening picture again
        q = e_io((t - self.at["loop"]) / max(0.2, back - self.at["loop"]))
        if q <= 0:
            self.diagram(c, t)
            return
        self.chip_picture(c, t - self.dur, pulse=True)
        if q < 1:                                           # the diagram shrinks into the chip
            c.saveLayerAlpha(None, int(255 * (1 - q)))
            with scaled(c, CX, 1060, 1 - 0.85 * q):
                self.diagram(c, t)
            c.restore()
