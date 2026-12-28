"""Professional thumbnails and covers (standing rule, AGENTS.md section 7): realistic tech hardware rendered in one
Cycles frame (thumb_scene.py: glass chat window, AI processor, rack servers, database) with glowing arrows and a
reflective floor; then a condensed headline (Anton), small labels and the brand mark in PIL. No cartoon objects and no
outlines.

  render(spec, out_png, cache_dir) -> meta   (also written to <out>.json for qc_final.thumbnail_click)
  spec_for(brief, title, portrait, target)   a production's spec (director.write_cover)
  preview_sheet(pngs, out)                   each image 160 px wide, as a viewer's phone shows it
spec = {"words": [["AI", "white"], ["AGENTS", "orange"]], "subline": "", "variant": "front"|"angled",
        "size": [1280, 720] | [1080, 1920], "target": "youtube"|"instagram" (picks the brand),
        "objects": [{"kind": "app"|"agent"|"tools"|"data", "label": "APP"}],
        "chat": [["user"|"agent", text]], "terminal": [lines]}   # optional screen contents"""
from __future__ import annotations
import hashlib, json, subprocess, time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from . import blender3d as B

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FONT = FONTS / "Anton-Regular.ttf"
UI_FONT, MONO = FONTS / "Inter-SemiBold.otf", FONTS / "JetBrainsMono-Regular.ttf"
SCENE = Path(__file__).with_name("thumb_scene.py")
BRANDS = {"youtube": "Tech with Laiba", "instagram": "TechHub"}   # by target; AGENTS.md section 7
KINDS = ("app", "agent", "tools", "data")
SAMPLES, LIMIT = 144, 1500
CHAT = [["user", "Where is my order?"], ["agent", "Let me check that."], ["agent", "It arrives Friday."]]
TERMINAL = ["POST /tools/get_order", '{ "order_id": 1042 }', "200 OK", "status: shipped"]

# Where each object stands (scene units; 16:9 spans 13.2 across, 9:16 spans 19.2 down) and how the camera looks.
SCENES = {
    "front": {"camera": {"pos": [0, -22, 5.4], "target": [0, 0, 2.2], "span": 13.2, "fstop": 0.5}, "floor": 0.0,
              "app": {"pos": [-4.9, 0, 1.76], "scale": 0.94, "turn": 14}, "agent": {"pos": [0, 0, 1.98], "scale": 1.08, "tilt": -8},
              "tools": {"pos": [4.85, 0.2, 1.3], "scale": 0.97, "turn": -16}, "data": {"pos": [2.55, -2.2, 0.55], "scale": 0.7}},
    "angled": {"camera": {"pos": [-5.6, -18.8, 1.0], "target": [0.1, -0.4, 2.2], "span": 13.6, "fstop": 0.3}, "floor": 0.0,
               "app": {"pos": [-4.75, 1.4, 1.8], "scale": 0.98, "turn": 30}, "agent": {"pos": [-0.25, -1.9, 1.96], "scale": 1.0, "turn": -26, "tilt": -5},
               "tools": {"pos": [6.15, 0.9, 1.33], "scale": 1.02, "turn": -38}, "data": {"pos": [2.05, -3.0, 0.5], "scale": 0.62}},
    "portrait": {"camera": {"pos": [0, -34, 8.6], "target": [0, 0, 5.3], "span": 16.8, "fstop": 0.6}, "floor": -0.4,
                 "app": {"pos": [0, 0.5, 6.42], "scale": 0.76}, "agent": {"pos": [0, 0, 3.32], "scale": 0.9, "tilt": -6},
                 "tools": {"pos": [2.75, -0.6, 0.86], "scale": 0.78, "turn": -12}, "data": {"pos": [-2.7, -0.8, 0.36], "scale": 1.0}},
}


def font(size):
    return ImageFont.truetype(str(FONT), int(size))


def clean_spec(spec: dict) -> dict:
    words = [[str(w).upper(), c] for w, c in spec["words"]]
    if not 1 <= sum(len(w.split()) for w, _ in words) <= 3:
        raise ValueError("a thumbnail headline has 1 to 3 words")
    objs = [dict(o) for o in spec["objects"]]
    kinds = [o["kind"] for o in objs]
    if "agent" not in kinds or len(set(kinds)) != len(kinds) or not set(kinds) <= set(KINDS):
        raise ValueError(f"objects are distinct kinds of {KINDS} and include the agent (the hero): {kinds}")
    for o in objs:
        o["label"] = str(o.get("label", "")).upper()
        if len(o["label"].split()) > 1:
            raise ValueError(f"labels are one word: {o['label']}")
    size = list(spec.get("size", (1280, 720)))
    target = spec.get("target", "youtube")
    variant = spec.get("variant", "front")
    if variant not in ("front", "angled"):
        raise ValueError(f"variant is front or angled: {variant}")
    return dict(spec, words=words, objects=objs, size=size, target=target, variant=variant,
                brand=spec.get("brand") or BRANDS[target], subline=spec.get("subline", "").upper())


def scene_args(spec: dict) -> dict:
    """Objects, links and camera for this spec (without the file paths)."""
    w, h = spec["size"]
    portrait = h > w
    s = SCENES["portrait" if portrait else spec["variant"]]
    have = {o["kind"] for o in spec["objects"]}
    at = {k: s[k]["pos"] for k in have}
    links = []

    def add(a, b, color, start, end):
        if a in have and b in have:
            links.append({"a": [at[a][i] + start[i] for i in range(3)], "b": [at[b][i] + end[i] for i in range(3)], "color": color})

    if portrait:
        add("app", "agent", "orange", (0, -0.9, -0.75), (0, -0.6, 1.62))
        add("agent", "tools", "orange", (1.62, -0.5, -0.25), (0.25, -0.2, 1.72))
        add("agent", "data", "blue", (-1.1, -0.5, -1.7), (0.15, -0.1, 0.98))
    else:                                                  # left to right: APP -> AGENT -> TOOLS, a thin line to DATA
        add("app", "agent", "orange", (1.75, -0.3, 0.2), (-2.05, -0.3, -0.02))
        add("agent", "tools", "orange", (2.05, -0.3, 0.0), (-1.72, -0.5, 0.66))
        add("agent", "data", "blue", (1.6, -0.4, -0.05) if spec["variant"] == "angled" else (1.75, -0.4, -0.75), (0.0, 0.0, 0.57))
    return {"w": w, "h": h, "samples": SAMPLES, "camera": s["camera"], "floor": s["floor"], "links": links,
            "objects": [dict(s[o["kind"]], kind=o["kind"]) for o in spec["objects"]]}


# ================================================================== screen pictures
def _ui_chat(path, turns):
    im = Image.new("RGB", (1280, 944), (11, 18, 34))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1280, 112], fill=(24, 33, 54))
    for i, col in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        d.ellipse([40 + i * 52, 40, 72 + i * 52, 72], fill=col)
    d.rounded_rectangle([250, 26, 1220, 88], radius=31, fill=(12, 19, 36), outline=(52, 66, 100), width=2)
    f = ImageFont.truetype(str(UI_FONT), 34)
    d.text((290, 57), "store.example/support", font=f, fill=(150, 165, 196), anchor="lm")
    big = ImageFont.truetype(str(UI_FONT), 62)
    y = 180
    for who, text in turns[:3]:
        w = d.textlength(text, font=big)
        x = 1220 - w - 90 if who == "user" else 60
        d.rounded_rectangle([x, y, x + w + 90, y + 148], radius=42, fill=(38, 108, 240) if who == "user" else (34, 46, 74))
        d.text((x + 45, y + 74), text, font=big, fill=(245, 248, 255), anchor="lm")
        y += 184
    d.rounded_rectangle([60, 770, 1220, 890], radius=60, fill=(20, 29, 50), outline=(60, 78, 118), width=3)
    d.text((120, 830), "Type a message", font=ImageFont.truetype(str(UI_FONT), 46), fill=(112, 128, 160), anchor="lm")
    d.ellipse([1112, 782, 1208, 878], fill=(255, 140, 26))
    d.polygon([(1140, 808), (1190, 830), (1140, 852), (1150, 830)], fill=(20, 16, 10))
    im.save(path)


def _ui_terminal(path, lines):
    im = Image.new("RGB", (1360, 710), (7, 11, 20))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1360, 104], fill=(22, 30, 48))
    d.text((48, 54), "API", font=ImageFont.truetype(str(UI_FONT), 54), fill=(120, 190, 255), anchor="lm")
    d.ellipse([1270, 36, 1306, 72], fill=(53, 240, 138))
    f = ImageFont.truetype(str(MONO), 76)
    y = 190
    for i, line in enumerate(lines[:4]):
        col = (53, 240, 138) if line.startswith("200") else (255, 170, 60) if i == 0 else (196, 212, 240)
        d.text((48, y), line, font=f, fill=col, anchor="lm")
        y += 134
    im.save(path)


def _ui_doc(path):
    im = Image.new("RGB", (600, 800), (214, 224, 244))
    d = ImageDraw.Draw(im)
    d.rectangle([60, 60, 380, 110], fill=(40, 96, 200))
    for i in range(12):
        d.rectangle([60, 170 + i * 48, 540 - (i * 67) % 160, 188 + i * 48], fill=(104, 122, 160))
    im.save(path)


# ================================================================== the 3D frame
def render_scene(spec: dict, cache_dir: Path, log=print) -> tuple[Image.Image, dict]:
    """The rendered frame and each object's box in it. Cached by the scene, the screens and the script."""
    path = B.info().get("path")
    if not path:
        raise RuntimeError("Blender is not available")
    args = scene_args(spec)
    screens = {"chat": spec.get("chat") or CHAT, "terminal": spec.get("terminal") or TERMINAL}
    key = hashlib.sha1((json.dumps([args, screens], sort_keys=True) + SCENE.read_text(encoding="utf-8")).encode()).hexdigest()[:16]
    cache_dir = Path(cache_dir).resolve(); cache_dir.mkdir(parents=True, exist_ok=True)
    png, meta = cache_dir / f"{key}.png", cache_dir / f"{key}.boxes.json"
    if not (png.exists() and meta.exists()):
        tex = {k: str(cache_dir / f"{key}-{k}.png") for k in ("chat", "terminal", "doc")}
        _ui_chat(tex["chat"], screens["chat"]); _ui_terminal(tex["terminal"], screens["terminal"]); _ui_doc(tex["doc"])
        part = cache_dir / f"{key}.part.png"
        aj = cache_dir / f"{key}.args.json"
        aj.write_text(json.dumps(dict(args, out=str(part), meta=str(meta), font=str(FONT), textures=tex)), encoding="utf-8")
        cmd = [path, "-b", "--factory-startup", "--threads", str(B.THREADS), "--python-exit-code", "1", "-P", str(SCENE), "--", str(aj)]
        from ..heavy import heavy
        t0 = time.time()
        with B._lock, heavy("blender thumbnail"), open(cache_dir / f"{key}.log", "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
            while proc.poll() is None:
                if B._rss(proc.pid) > B.MAX_RSS_MB * 1e6 or time.time() - t0 > LIMIT:
                    proc.kill(); proc.wait(timeout=30)
                    raise RuntimeError("Blender thumbnail render aborted (memory or time limit)")
                time.sleep(0.5)
        if proc.returncode or not part.exists():
            raise RuntimeError(f"Blender thumbnail render failed, see {cache_dir / (key + '.log')}")
        part.rename(png)
        log(f"thumbnail 3D: {time.time() - t0:.0f}s")
    return Image.open(png).convert("RGB"), json.loads(meta.read_text(encoding="utf-8"))


# ================================================================== 2D layers
def _glow(size, shapes, color, blur, strength=1.0):
    """A coloured halo behind `shapes`, a grey mask."""
    a = shapes.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", size, color)
    g.putalpha(a)
    return g


def grade(render: Image.Image, unit) -> Image.Image:
    """Bloom around the bright parts (two radii) and a darker top, so the headline has a calm ground."""
    lum = render.convert("L").point(lambda v: 0 if v < 165 else min(255, int((v - 165) * 2.8)))
    bright = Image.new("RGB", render.size)
    bright.paste(render, mask=lum)
    img = ImageChops.screen(render, bright.filter(ImageFilter.GaussianBlur(7 * unit)))
    wide = bright.filter(ImageFilter.GaussianBlur(30 * unit)).point(lambda v: int(v * 0.75))
    img = ImageChops.screen(img, wide)
    W, H = img.size
    top = 0.34 if W > H else 0.36
    ramp = Image.new("L", (1, H))
    for y in range(H):
        ramp.putpixel((0, y), int(205 * max(0.0, 1 - y / (H * top)) ** 0.8))
    img.paste(Image.new("RGB", img.size, (3, 5, 12)), mask=ramp.resize(img.size))
    return img.convert("RGBA")


def arrow_light(img, links, unit):
    """The soft light falloff around each orange arrow (the arrow itself is 3D)."""
    for ln in links:
        if ln["color"] != "orange":
            continue
        for width, blur, k in ((46, 34, 0.62), (20, 11, 0.5)):
            m = Image.new("L", img.size)
            ImageDraw.Draw(m).line([tuple(ln["a"]), tuple(ln["b"])], fill=int(255 * k), width=int(width * unit))
            light = Image.new("RGB", img.size)
            light.paste((255, 120, 10), mask=m.filter(ImageFilter.GaussianBlur(blur * unit)))
            img = ImageChops.screen(img, light)
        body = Image.new("L", img.size)                    # the arrow itself: only its orange pixels, along its line
        ImageDraw.Draw(body).line([tuple(ln["a"]), tuple(ln["b"])], fill=255, width=int(64 * unit))
        hue, sat, val = img.convert("HSV").split()
        orange = ImageChops.multiply(ImageChops.multiply(hue.point(lambda v: 255 if 10 <= v <= 32 else 0),
                                                         sat.point(lambda v: 255 if v > 110 else 0)),
                                     val.point(lambda v: 255 if v > 170 else 0))
        brighter = Image.merge("HSV", (hue, sat, val.point(lambda v: min(255, int(v * 1.12))))).convert("RGB")
        img = Image.composite(brighter, img, ImageChops.multiply(body, orange))
    return img


def word(size, s, color, f, xy, unit):
    """A headline word: outer glow, thin dark edge, gradient face and a slight bevel. No cartoon outline."""
    fill = Image.new("L", size)
    ImageDraw.Draw(fill).text(xy, s, font=f, fill=255, anchor="ls")
    edge = Image.new("L", size)
    ImageDraw.Draw(edge).text(xy, s, font=f, fill=255, anchor="ls", stroke_width=max(2, round(f.size * 0.017)), stroke_fill=255)
    box = fill.getbbox()
    orange = color == "orange"
    layer = _glow(size, ImageChops.offset(edge, 0, int(8 * unit)), (0, 0, 0, 255), 12 * unit, 1.2)
    halo = (255, 124, 6, 255) if orange else (120, 168, 255, 255)
    layer.alpha_composite(_glow(size, edge, halo, 34 * unit, 1.5 if orange else 1.0))
    layer.alpha_composite(_glow(size, edge, halo, 11 * unit, 0.35 if orange else 0.5))
    dark = Image.new("RGBA", size, (20, 10, 4, 255) if orange else (6, 10, 24, 255)); dark.putalpha(edge)
    layer.alpha_composite(dark)
    stops = ((255, 214, 92), (255, 160, 24), (240, 96, 0)) if orange else ((255, 255, 255), (240, 245, 255), (192, 206, 234))
    ramp = Image.new("RGB", (1, size[1]))
    for y in range(size[1]):
        k = min(1.0, max(0.0, (y - box[1]) / max(1, box[3] - box[1]))) * 2
        lo, hi, t = (stops[0], stops[1], k) if k < 1 else (stops[1], stops[2], k - 1)
        ramp.putpixel((0, y), tuple(int(p + (q - p) * t) for p, q in zip(lo, hi)))
    face = ramp.resize(size).convert("RGBA")
    d = max(2, int(f.size * 0.014))
    for shift, col, a in ((d, (255, 255, 255, 255), 0.85), (-d, (70, 34, 0, 255) if orange else (70, 86, 130, 255), 0.75)):
        rim = ImageChops.subtract(fill, ImageChops.offset(fill, 0, shift)).filter(ImageFilter.GaussianBlur(0.8))
        face.paste(Image.new("RGBA", size, col), mask=rim.point(lambda v: int(v * a)))
    face.putalpha(fill)
    layer.alpha_composite(face)
    return layer, box


def small_text(img, s, f, xy, color, unit):
    """Clean text: a soft shadow, no stroke. Returns its box."""
    m = Image.new("L", img.size)
    ImageDraw.Draw(m).text((xy[0], xy[1] + 2 * unit), s, font=f, fill=255, anchor="ls")
    img.alpha_composite(_glow(img.size, m, (0, 0, 0, 255), 5 * unit, 2.2))
    d = ImageDraw.Draw(img)
    d.text(xy, s, font=f, fill=color, anchor="ls")
    return list(d.textbbox(xy, s, font=f, anchor="ls"))


def headline(img, spec, unit):
    """Landscape: one line across the top. Portrait: the white words, then the orange word(s), stacked."""
    W, H = img.size
    portrait = H > W
    lines = [[w] for w in spec["words"]] if portrait else [spec["words"]]
    if portrait and len(lines) == 3:
        lines = [spec["words"][:2], spec["words"][2:]]
    maxw = W - (130 if portrait else 110)
    cap = 235 if portrait else 176
    boxes = []
    y = 255 if portrait else 24
    for ln in lines:
        s = cap
        while s > 40 and font(s).getlength(" ".join(w for w, _ in ln)) > maxw:
            s -= 2
        f = font(s)
        base = y - f.getbbox("H", anchor="ls")[1]
        x = (W - f.getlength(" ".join(w for w, _ in ln))) / 2
        for text, color in ln:
            layer, box = word(img.size, text, color, f, (x, base), unit)
            img.alpha_composite(layer)
            boxes.append({"text": text, "box": list(box), "cap": box[3] - box[1]})
            x += f.getlength(text + " ")
        y = base + 24 * unit
    if spec["subline"]:
        f = font(64 if portrait else 46)
        box = small_text(img, spec["subline"], f, ((W - f.getlength(spec["subline"])) / 2, y + f.size), (228, 236, 255, 255), unit)
        boxes.append({"text": spec["subline"], "box": box, "cap": box[3] - box[1], "sub": True})
    return boxes


def labels(img, spec, scene, unit):
    """A label centred under each object (its box in the render); the database is centred on its cylinder, not on the
    box that includes the documents. In the duration corner a label sits higher instead of moving sideways."""
    W, H = img.size
    portrait = H > W
    out = []
    for o in spec["objects"]:
        if not o["label"]:
            continue
        x0, y0, x1, y1 = scene["boxes"][o["kind"]]
        f = font(44 if portrait else 38)
        w = f.getlength(o["label"])
        cx = (x0 + x1) / 2
        base = min(y1 + f.size * 1.15, (1660 if portrait else H - 22))
        if o["kind"] == "data":                              # the blue line ends on the cylinder's axis
            cx = next((ln["b"][0] for ln in scene.get("links", []) if ln["color"] == "blue"), cx)
        if portrait and o["kind"] == "app":                  # the hero sits close below: the label goes beside
            cx, base = x1 + 24 + w / 2, (y0 + y1) / 2 + f.size * 0.4
        if portrait and o["kind"] == "tools":                # keep clear of the duration corner
            cx = min(cx, W * 0.80 - w / 2 - 6)
        elif not portrait and cx + w / 2 > W * 0.80:
            base = min(base, H * 0.84 - 3)
        x = min(max(cx - w / 2, 20), W - 20 - w)
        box = small_text(img, o["label"], f, (x, base), (236, 242, 255, 255), unit)
        out.append({"text": o["label"], "box": box, "cap": box[3] - box[1]})
    return out


def brand_mark(img, spec, unit):
    """Small, top left (16:9) or bottom centre (9:16). Instagram: the badge; YouTube: text."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    f = font(36 if H > W else 26)
    w = f.getlength(spec["brand"])
    badge = spec["target"] == "instagram"
    total = w + (f.size * 2.6 if badge else 0)
    x, base = ((W - total) / 2, 1664) if H > W else (26, H - 24)
    if not badge:
        return {"text": spec["brand"], "box": small_text(img, spec["brand"], f, (x, base), (178, 196, 232, 255), unit)}
    mid, h = base - f.size * 0.42, f.size * 0.72
    box = [x, mid - h, x + total, mid + h]
    d.rounded_rectangle(box, radius=h, fill=(8, 14, 32, 255), outline=(255, 148, 24, 255), width=2)
    nodes = [(x + f.size * 0.75, mid + f.size * 0.22), (x + f.size * 1.45, mid + f.size * 0.22), (x + f.size * 1.1, mid - f.size * 0.3)]
    d.line(nodes + nodes[:1], fill=(255, 190, 84, 255), width=2)
    for nx, ny in nodes:
        d.ellipse([nx - 4, ny - 4, nx + 4, ny + 4], fill=(255, 190, 84, 255))
    d.text((x + f.size * 1.9, base), spec["brand"], font=f, fill=(236, 242, 255, 255), anchor="ls")
    return {"text": spec["brand"], "box": box}


def compose(spec: dict, render: Image.Image, scene: dict) -> tuple[Image.Image, dict]:
    W, H = spec["size"]
    unit = 1.25 if H > W else 1.0
    objects = scene["boxes"]
    img = arrow_light(grade(render.convert("RGB"), unit).convert("RGB"), scene.get("links", []), unit).convert("RGBA")
    head = headline(img, spec, unit)
    lab = labels(img, spec, scene, unit)
    brand = brand_mark(img, spec, unit)
    meta = {"size": [W, H], "headline": head, "labels": lab, "brand": brand,
            "objects": [objects[o["kind"]] for o in spec["objects"]]}
    return img.convert("RGB"), meta


STOP = {"a", "an", "the", "how", "what", "why", "is", "are", "do", "does", "your", "to", "of", "and", "or", "in", "on",
        "for", "with", "it", "its", "from", "that", "this", "when", "where", "you", "we"}


def spec_for(brief: dict, title: str, portrait: bool, target: str, brand: str = "") -> dict:
    """The production's spec: brief["thumbnail"] (words, subline, layout, objects, links) when given. Without it, up to
    three words of the headline (the last one orange) and an unlabelled chat -> core -> result flow."""
    own = dict((brief or {}).get("thumbnail") or {})
    if "words" not in own:
        words = [w.strip(".,:;!?\"'()") for w in title.split()]
        words = [w for w in words if w and w.lower() not in STOP][:3] or title.split()[:2]
        own["words"] = [[w, "orange" if i == len(words) - 1 else "white"] for i, w in enumerate(words)]
    if "objects" not in own:
        own["objects"] = [{"kind": k, "label": lb} for k, lb in (("app", "APP"), ("agent", "AGENT"), ("tools", "TOOLS"))]
    own["size"] = [1080, 1920] if portrait else [1280, 720]
    own.update(target=target, brand=brand or BRANDS[target])     # the target decides, never the brief
    return own


def render(spec: dict, out, cache_dir, log=print, meta_out=None) -> dict:
    """meta_out: where the layout data for the QC goes (default: next to the image)."""
    spec = clean_spec(spec)
    img, meta = compose(spec, *render_scene(spec, cache_dir, log))
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    Path(meta_out or out.with_suffix(".json")).write_text(json.dumps(meta), encoding="utf-8")
    return meta


def preview_sheet(pngs, out, width=160):
    ims = [Image.open(p).convert("RGB") for p in pngs]
    ims = [i.resize((width, round(i.height * width / i.width)), Image.LANCZOS) for i in ims]
    pad = 12
    sheet = Image.new("RGB", (len(ims) * (width + pad) + pad, max(i.height for i in ims) + 2 * pad), (255, 255, 255))
    for k, i in enumerate(ims):
        sheet.paste(i, (pad + k * (width + pad), pad))
    sheet.save(out)
