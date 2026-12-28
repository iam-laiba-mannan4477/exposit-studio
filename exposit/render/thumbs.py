"""Click-worthy thumbnails and covers (standing rule, AGENTS.md section 7): 1-3 huge ALL-CAPS words (white + glowing
orange), 2-4 glossy 3D objects (one frame of Blender, thumb_scene.py) with one bright hero, thick glowing arrows,
one-word labels, a navy grid background and a small brand mark away from the bottom-right corner.

  render(spec, out_png, cache_dir) -> meta   (also written to <out>.json for qc_final.thumbnail_click)
  spec_for(brief, title, portrait, target)   a production's spec (director.write_cover)
  preview_sheet(pngs, out)                   each image 160 px wide, as a viewer's phone shows it
spec = {"words": [["AI", "white"], ["AGENTS", "orange"]], "subline": "", "layout": "flow"|"guarded"|"ring",
        "size": [1280, 720] | [1080, 1920], "target": "youtube"|"instagram" (picks the brand),
        "objects": [{"slot", "kind", "label"}], "links": [["slot", "slot"]]}"""
from __future__ import annotations
import hashlib, json, math, subprocess, time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from . import blender3d as B

FONT = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "ArchivoBlack-Regular.ttf"
SCENE = Path(__file__).with_name("thumb_scene.py")
BRANDS = {"youtube": "Tech with Laiba", "instagram": "TechHub"}   # by target; AGENTS.md section 7
KINDS = ("chat", "core", "tools", "db", "shield", "approve", "think", "result")
SAMPLES, LIMIT = 48, 900

# slot -> (x, y, radius) in canvas pixels. "hero" is the large bright object; "side" labels sit beside the object.
LAYOUTS = {
    "flow": {False: {"left": (195, 405, 122), "hero": (625, 402, 152), "right": (1095, 368, 120), "below": (880, 575, 68)},
             True: {"left": (540, 762, 112), "hero": (540, 1145, 178), "right": (850, 1445, 108), "below": (230, 1445, 108)}},
    "guarded": {False: {"left": (105, 428, 76), "guard": (318, 428, 68), "hero": (590, 420, 124), "right": (895, 428, 86),
                        "check": (1165, 428, 78), "below": (805, 628, 60)},
                True: {"left": (230, 845, 105), "guard": (850, 845, 105), "hero": (540, 1135, 160), "right": (230, 1440, 108),
                       "check": (850, 1440, 105), "below": (905, 1125, 72)}},
    "ring": {False: {"hero": (640, 372, 134), "n1": (225, 395, 108), "n2": (1055, 395, 108), "n3": (640, 590, 58)},
             True: {"hero": (540, 1100, 188), "n1": (255, 800, 130), "n2": (825, 800, 130), "n3": (540, 1425, 118)}},
}
SIDE_LABEL = {"below"}


def font(size):
    return ImageFont.truetype(str(FONT), int(size))


def clean_spec(spec: dict) -> dict:
    words = [[str(w).upper(), c] for w, c in spec["words"]]
    if not 1 <= sum(len(w.split()) for w, _ in words) <= 3:
        raise ValueError("a thumbnail headline has 1 to 3 words")
    layout = spec.get("layout", "flow")
    objs = [dict(o) for o in spec["objects"]]
    for o in objs:
        if o["kind"] not in KINDS or o["slot"] not in LAYOUTS[layout][False]:
            raise ValueError(f"unknown kind or slot: {o}")
        o["label"] = str(o.get("label", "")).upper()
        if len(o["label"].split()) > 1:
            raise ValueError(f"labels are one word: {o['label']}")
    return dict(spec, words=words, layout=layout, objects=objs, size=list(spec.get("size", (1280, 720))),
                target=spec.get("target", "youtube"),
                brand=spec.get("brand") or BRANDS[spec.get("target", "youtube")], subline=spec.get("subline", "").upper())


def placed(spec: dict) -> list[dict]:
    portrait = spec["size"][1] > spec["size"][0]
    slots = LAYOUTS[spec["layout"]][portrait]
    return [dict(o, x=slots[o["slot"]][0], y=slots[o["slot"]][1], r=slots[o["slot"]][2]) for o in spec["objects"]]


# ================================================================== the 3D layer
def render_objects(spec: dict, cache_dir: Path, log=print) -> Image.Image:
    """One transparent frame with all objects. Cached by the objects and the script."""
    path = B.info().get("path")
    if not path:
        raise RuntimeError("Blender is not available")
    args = {"w": spec["size"][0], "h": spec["size"][1], "samples": SAMPLES,
            "objects": [{k: o[k] for k in ("kind", "x", "y", "r")} for o in placed(spec)]}
    key = hashlib.sha1((json.dumps(args, sort_keys=True) + SCENE.read_text(encoding="utf-8")).encode()).hexdigest()[:16]
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    png = (cache_dir / f"{key}.png").resolve()
    if not png.exists():
        part = png.with_name(f"{key}.part.png")
        aj = png.with_suffix(".json"); aj.write_text(json.dumps(dict(args, out=str(part))), encoding="utf-8")
        cmd = [path, "-b", "--factory-startup", "--threads", str(B.THREADS), "--python-exit-code", "1", "-P", str(SCENE), "--", str(aj)]
        from ..heavy import heavy
        t0 = time.time()
        with B._lock, heavy("blender thumbnail"), open(png.with_suffix(".log"), "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
            while proc.poll() is None:
                if B._rss(proc.pid) > B.MAX_RSS_MB * 1e6 or time.time() - t0 > LIMIT:
                    proc.kill(); proc.wait(timeout=30)
                    raise RuntimeError("Blender thumbnail render aborted (memory or time limit)")
                time.sleep(0.5)
        if proc.returncode or not part.exists():
            raise RuntimeError(f"Blender thumbnail render failed, see {png.with_suffix('.log')}")
        part.rename(png)
        log(f"thumbnail 3D: {time.time() - t0:.0f}s")
    return Image.open(png).convert("RGBA")


# ================================================================== 2D layers
def _glow(size, shapes, color, blur, strength=1.0):
    """A coloured halo behind `shapes`, a grey mask."""
    a = shapes.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", size, color)
    g.putalpha(a)
    return g


def background(W, H, hero):
    small = Image.new("RGB", (W // 8, H // 8))
    px = small.load()
    hx, hy, hr = hero["x"] / 8, hero["y"] / 8, hero["r"] / 8
    for y in range(small.height):
        for x in range(small.width):
            d = math.hypot(x - hx, y - hy) / (hr * 3.4)
            v = math.hypot(x / small.width - 0.5, y / small.height - 0.5)
            k = max(0.0, 1 - d) ** 2
            base = (10 - 5 * v, 18 - 9 * v, 48 - 22 * v)
            px[x, y] = tuple(int(max(0, b + k * g)) for b, g in zip(base, (18, 52, 128)))
    img = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    grid = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(grid)
    for x in range(W // 2 % 64, W, 64):
        d.line([(x, 0), (x, H)], fill=(90, 140, 255, 26), width=2)
    for y in range(32, H, 64):
        d.line([(0, y), (W, y)], fill=(90, 140, 255, 26), width=2)
    img.alpha_composite(grid)
    halo = Image.new("L", (W, H))                          # the warm light around the hero
    r = hero["r"] * 1.05
    ImageDraw.Draw(halo).ellipse([hero["x"] - r, hero["y"] - r, hero["x"] + r, hero["y"] + r], fill=170)
    img.alpha_composite(_glow((W, H), halo, (255, 132, 20, 255), hero["r"] * 0.42))
    return img


def _head(d, tip, ang, s, fill):
    d.polygon([tip, (tip[0] - s * math.cos(ang - 0.62), tip[1] - s * math.sin(ang - 0.62)),
               (tip[0] - s * math.cos(ang + 0.62), tip[1] - s * math.sin(ang + 0.62))], fill=fill)


def _paths(spec, objs, unit, avoid=()):
    """Each link as a list of points that stops short of both objects and of the label boxes in `avoid`."""
    by = {o["slot"]: o for o in objs}
    out = []
    for a, b in spec.get("links", []):
        p, q = by[a], by[b]
        if spec["layout"] == "ring":                       # an arc of the ellipse through the outer nodes
            h = by["hero"]
            ring = [o for o in objs if o["slot"] != "hero"]
            cx, cy = h["x"], h["y"]
            rx = max(abs(o["x"] - cx) for o in ring)
            ry = max(abs(o["y"] - cy) for o in ring)
            ang = lambda o: math.atan2((o["y"] - cy) / ry, (o["x"] - cx) / rx)
            t0, t1 = ang(p), ang(q)
            if t1 <= t0:
                t1 += 2 * math.pi
            pts = [(cx + rx * math.cos(t0 + (t1 - t0) * i / 200), cy + ry * math.sin(t0 + (t1 - t0) * i / 200)) for i in range(201)]
        else:
            pts = [(p["x"] + (q["x"] - p["x"]) * i / 200, p["y"] + (q["y"] - p["y"]) * i / 200) for i in range(201)]
        pts = [pt for pt in pts if math.dist(pt, (p["x"], p["y"])) > p["r"] * 1.06 + 4 * unit
               and math.dist(pt, (q["x"], q["y"])) > q["r"] * 1.06 + 4 * unit]
        def on_label(pt, m=24 * unit):                     # the margin is about half an arrow head
            return any(x0 - m < pt[0] < x1 + m and y0 - m < pt[1] < y1 + m for x0, y0, x1, y1 in avoid)
        while pts and on_label(pts[0]):
            pts.pop(0)
        while pts and on_label(pts[-1]):
            pts.pop()
        if len(pts) > 1:
            out.append(pts)
    return out


def arrows(size, paths, unit):
    k = 3                                                  # drawn large and scaled down: smooth edges
    mask = Image.new("L", (size[0] * k, size[1] * k))
    d = ImageDraw.Draw(mask)
    w = 20 * unit * k
    for path in paths:
        pts = [(x * k, y * k) for x, y in path]
        length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        head = min(w * 2.3, max(w * 1.3, length * 0.7))
        tip = pts[-1]
        body = [p for p in pts if math.dist(p, tip) > head * 0.6]
        base = next((p for p in reversed(pts) if math.dist(p, tip) >= head * 0.8), pts[0])
        if len(body) > 1:                                  # one filled outline: no seams along curves
            half = min(w, head * 0.55) / 2
            left, right = [], []
            for i, (x, y) in enumerate(body):
                (ax, ay), (bx2, by2) = body[max(0, i - 1)], body[min(len(body) - 1, i + 1)]
                n = math.hypot(bx2 - ax, by2 - ay) or 1
                nx, ny = -(by2 - ay) / n * half, (bx2 - ax) / n * half
                left.append((x + nx, y + ny)); right.append((x - nx, y - ny))
            d.polygon(left + right[::-1], fill=255)
            x, y = body[0]
            d.ellipse([x - half, y - half, x + half, y + half], fill=255)
        _head(d, tip, math.atan2(tip[1] - base[1], tip[0] - base[0]), head, 255)
    mask = mask.resize(size, Image.LANCZOS)
    layer = _glow(size, mask, (255, 120, 0, 255), 16 * unit, 2.2)
    solid = Image.new("RGBA", size, (255, 152, 26, 255))
    solid.putalpha(mask)
    layer.alpha_composite(solid)
    core = Image.new("RGBA", size, (255, 224, 140, 255))
    core.putalpha(mask.filter(ImageFilter.MinFilter(int(9 * unit) // 2 * 2 + 1)))
    layer.alpha_composite(core)
    return layer


def bloom(render: Image.Image, unit):
    """Light spill from the bright parts of the 3D frame."""
    lum = render.convert("L").point(lambda v: 0 if v < 150 else min(255, (v - 150) * 3))
    bright = Image.new("RGB", render.size)
    bright.paste(render.convert("RGB"), mask=ImageChops.multiply(lum, render.getchannel("A")))
    return bright.filter(ImageFilter.GaussianBlur(14 * unit))


def word(size, s, color, f, xy, unit, glow=True):
    """One headline word with drop shadow, thick dark outline and, in orange, a gradient and a glow."""
    fill = Image.new("L", size)
    ImageDraw.Draw(fill).text(xy, s, font=f, fill=255, anchor="ls")
    stroke = max(3, int(f.size * 0.075))
    out = Image.new("L", size)
    ImageDraw.Draw(out).text(xy, s, font=f, fill=255, anchor="ls", stroke_width=stroke, stroke_fill=255)
    layer = _glow(size, ImageChops.offset(out, 0, int(10 * unit)), (0, 0, 0, 255), 9 * unit, 1.3)
    if color == "orange" and glow:
        layer.alpha_composite(_glow(size, out, (255, 128, 0, 255), 22 * unit, 1.5))
    dark = Image.new("RGBA", size, (6, 8, 22, 255)); dark.putalpha(out)
    layer.alpha_composite(dark)
    box = fill.getbbox()
    if color == "orange":
        ramp = Image.new("RGB", (1, size[1]))
        for y in range(size[1]):
            k = min(1.0, max(0.0, (y - box[1]) / max(1, box[3] - box[1])))
            ramp.putpixel((0, y), (255, int(228 - 116 * k), int(92 - 92 * k)))
        face = ramp.resize(size).convert("RGBA")
    else:
        face = Image.new("RGBA", size, (255, 255, 255, 255))
    face.putalpha(fill)
    layer.alpha_composite(face)
    return layer, box


def headline(img, spec, unit):
    """Landscape: one line across the top. Portrait: the white words, then the orange word(s), stacked."""
    W, H = img.size
    portrait = H > W
    lines = [[w] for w in spec["words"]] if portrait else [spec["words"]]
    if portrait and len(lines) == 3:
        lines = [spec["words"][:2], spec["words"][2:]]
    maxw = W - (110 if portrait else 70)
    cap = (250 if portrait else 176)
    sizes = []
    for ln in lines:
        s = cap
        while s > 40 and font(s).getlength(" ".join(w for w, _ in ln)) > maxw:
            s -= 2
        sizes.append(s)
    boxes = []
    y = 270 if portrait else 22
    for ln, s in zip(lines, sizes):
        f = font(s)
        base = y + -f.getbbox("H", anchor="ls")[1]
        x = (W - f.getlength(" ".join(w for w, _ in ln))) / 2
        for text, color in ln:
            layer, box = word(img.size, text, color, f, (x, base), unit)
            img.alpha_composite(layer)
            boxes.append({"text": text, "box": list(box), "cap": box[3] - box[1]})
            x += f.getlength(text + " ")
        y = base + 30 * unit
    if spec["subline"]:
        s = 70 if portrait else 46
        while font(s).getlength(spec["subline"]) > maxw:
            s -= 2
        f = font(s)
        base = y + 4 * unit + -f.getbbox("H", anchor="ls")[1]
        layer, box = word(img.size, spec["subline"], "white", f, ((W - f.getlength(spec["subline"])) / 2, base), unit, glow=False)
        img.alpha_composite(layer)
        boxes.append({"text": spec["subline"], "box": list(box), "cap": box[3] - box[1], "sub": True})
    return boxes


def labels(img, spec, objs, unit):
    """Draws the one-word labels on `img`; returns their boxes."""
    boxes = []
    for o in objs:
        if not o["label"]:
            continue
        portrait = img.height > img.width
        hero = o["slot"] == "hero"
        f = font((54 if hero else 44) if portrait else (46 if hero else 36))
        w = f.getlength(o["label"])
        side = (spec["layout"], o["slot"]) == ("flow", "left") if portrait else o["slot"] in SIDE_LABEL
        if side:
            xy = (o["x"] + o["r"] * 1.25, o["y"] + f.size * 0.35)
        else:
            xy = (o["x"] - w / 2, min(img.height - 16, o["y"] + o["r"] * 1.08 + f.size * 0.9))
        layer, box = word(img.size, o["label"], "orange" if hero else "white", f, xy, unit, glow=False)
        img.alpha_composite(layer)
        boxes.append({"text": o["label"], "box": list(box), "cap": box[3] - box[1]})
    return boxes


def brand_mark(img, spec):
    """Bottom left (16:9) or bottom centre (9:16). Instagram: the badge (outlined pill, network icon); YouTube: text."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    f = font(34 if H > W else 26)
    w = f.getlength(spec["brand"])
    badge = spec["target"] == "instagram"
    total = w + (f.size * 2.6 if badge else 0)
    x, base = ((W - total) / 2 if H > W else 26), (1669 if H > W else H - 26)
    if badge:
        mid, h = base - f.size * 0.36, f.size * 0.68
        box = [x, mid - h, x + total, mid + h]
        d.rounded_rectangle(box, radius=h, fill=(8, 14, 38, 255), outline=(255, 152, 26, 255), width=3)
        nodes = [(x + f.size * 0.75, mid + f.size * 0.22), (x + f.size * 1.45, mid + f.size * 0.22), (x + f.size * 1.1, mid - f.size * 0.3)]
        d.line(nodes + nodes[:1], fill=(255, 196, 90, 255), width=3)
        for nx, ny in nodes:
            d.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=(255, 196, 90, 255))
        x += f.size * 1.9
    d.text((x, base), spec["brand"], font=f, fill=(214, 226, 255, 255), anchor="ls", stroke_width=3, stroke_fill=(5, 8, 22, 255))
    if not badge:
        box = list(d.textbbox((x, base), spec["brand"], font=f, anchor="ls"))
    return {"text": spec["brand"], "box": box}


def compose(spec: dict, render: Image.Image) -> tuple[Image.Image, dict]:
    W, H = spec["size"]
    unit = 1.25 if H > W else 1.0
    objs = placed(spec)
    hero = next((o for o in objs if o["slot"] == "hero"), objs[0])
    img = background(W, H, hero)
    boxes_only = labels(Image.new("RGBA", (W, H)), spec, objs, unit)
    paths = _paths(spec, objs, unit, [b["box"] for b in boxes_only])
    img.alpha_composite(arrows((W, H), paths, unit))
    under = Image.new("L", (W, H))                         # a soft dark pool so each object separates from the grid
    d = ImageDraw.Draw(under)
    for o in objs:
        d.ellipse([o["x"] - o["r"], o["y"] + o["r"] * 0.55, o["x"] + o["r"], o["y"] + o["r"] * 1.05], fill=170)
    img.alpha_composite(_glow((W, H), under, (0, 2, 14, 255), 16 * unit))
    img.alpha_composite(render)
    rgb = ImageChops.screen(img.convert("RGB"), bloom(render, unit))
    img = rgb.convert("RGBA")
    head = headline(img, spec, unit)
    lab = labels(img, spec, objs, unit)
    brand = brand_mark(img, spec)
    meta = {"size": [W, H], "headline": head, "labels": lab, "brand": brand,
            "objects": [[o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"]] for o in objs]}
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
        own.update(layout="flow", links=[["left", "hero"], ["hero", "right"]],
                   objects=[{"slot": "left", "kind": "chat"}, {"slot": "hero", "kind": "core"}, {"slot": "right", "kind": "result"}])
    own["size"] = [1080, 1920] if portrait else [1280, 720]
    own.update(target=target, brand=brand or BRANDS[target])     # the target decides, never the brief
    return own


def render(spec: dict, out, cache_dir, log=print, meta_out=None) -> dict:
    """meta_out: where the layout data for the QC goes (default: next to the image)."""
    spec = clean_spec(spec)
    img, meta = compose(spec, render_objects(spec, cache_dir, log))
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
