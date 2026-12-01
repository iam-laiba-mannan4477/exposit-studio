"""Commentary illustrations of public figures (busts) for proof-noir Reels.

Rules: head-and-shoulders crop ABOVE the chest, background removed, no logos / badges / hands / props, placed on our
own background with a soft cyan rim light, an "Illustration" tag and a name card. Motion is limited to pop-in with a
slight overshoot, idle breathing (1-2 %), a small head tilt (<= 3 deg), parallax and a glow while quoted. No facial
animation, no mouth movement, no voice. Both people are drawn by the same function at the same size.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import skia
from PIL import Image
from scipy import ndimage

from . import design as D

ROOT = Path(__file__).resolve().parents[2]
PEOPLE = ROOT / "assets" / "people"
BUST_W, BUST_H = 560, 600          # every bust sprite has this size (fairness: same size for everyone)

NOIR = dict(bg="#0E0F13", cyan="#3DD6D0", amber="#F2B544", red="#E5604D", cream="#F4F1EA", panel="#171920",
            grid="#1B1E26")


def _fit(rgba: Image.Image) -> Image.Image:
    """Scale the cut-out so the bust fills BUST_W x BUST_H, bottom-aligned and centred."""
    k = min(BUST_W / rgba.width, (BUST_H - 60) / rgba.height)   # same height for everyone; width only as a cap
    im = rgba.resize((round(rgba.width * k), round(rgba.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (BUST_W, BUST_H), (0, 0, 0, 0))
    out.paste(im, ((BUST_W - im.width) // 2, BUST_H - im.height), im)
    return out


# crop boxes (source pixels): head and shoulders only, ABOVE the chest, so badges, lanyards, logos, hands, tablets,
# robots, rockets and screens are outside the box before the background is even removed
CROPS = {"musk": (548, 14, 858, 350), "lecun": (500, 28, 840, 332)}


def _cut(src: Path, box: tuple[int, int, int, int]) -> Image.Image:
    """rembg (U2-Net, CPU) on the crop, the largest blob only, a soft bottom fade."""
    from rembg import new_session, remove                 # optional dependency (requirements-optional.txt)
    crop = Image.open(src).convert("RGB").crop(box)
    cut = remove(crop, session=new_session("u2net")).convert("RGBA")
    a = np.asarray(cut).astype(np.float32)
    al = a[..., 3] / 255.0
    lab, n = ndimage.label(al > 0.5)
    if n:
        keep = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
        al *= ndimage.binary_dilation(keep, iterations=3)
    h = al.shape[0]
    al *= np.clip((h - 1 - np.arange(h)[:, None]) / 46.0, 0, 1)
    a[..., 3] = al * 255
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def style_pass(im: Image.Image) -> Image.Image:
    """ONE shared look for every bust so a cartoon and a painterly source match: a grade toward proof-noir (less
    saturation, cooler shadows, gentle contrast), a soft dark outline, then fit to the shared size."""
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3]
    lum = (rgb @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    rgb = lum + (rgb - lum) * 0.72                           # desaturate
    rgb = 0.5 + (rgb - 0.5) * 1.08                           # gentle contrast
    shadow = (1 - lum) ** 2
    rgb = rgb * (1 - 0.18 * shadow) + np.array([0.055, 0.06, 0.075]) * 0.18 * shadow * 4   # cool, deep shadows
    rgb = np.clip(rgb * np.array([0.97, 0.99, 1.02]), 0, 1)
    soft = ndimage.gaussian_filter(rgb, (1.2, 1.2, 0))       # soften: cartoon lines and paint strokes converge
    rgb = rgb * 0.55 + soft * 0.45
    ring = np.clip(ndimage.gaussian_filter(np.maximum(al, 0), 2.0) * 1.6, 0, 1)   # soft dark outline
    out_a = np.maximum(al, ring * 0.85)
    ink = np.array([0.05, 0.055, 0.07])
    w = np.where(out_a > 0, al / np.maximum(out_a, 1e-6), 0)[..., None]
    rgb = rgb * w + ink * (1 - w)
    out = np.dstack([rgb, out_a]) * 255
    im = Image.fromarray(out.astype(np.uint8), "RGBA")
    return _fit(im.crop(im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()))   # same size AND height


def silhouette() -> Image.Image:
    """A neutral, faceless silhouette bust (the Skeptic treatment) with the same proportions as the Musk cut."""
    s = skia.Surface(BUST_W, BUST_H)
    c = s.getCanvas()
    c.clear(0)
    cx = BUST_W / 2
    p = skia.Path()                                       # shoulders (proportions matched to the Musk cut)
    p.moveTo(cx - 250, BUST_H)
    p.cubicTo(cx - 240, BUST_H - 60, cx - 160, BUST_H - 85, cx - 75, BUST_H - 100)
    p.lineTo(cx + 75, BUST_H - 100)
    p.cubicTo(cx + 160, BUST_H - 85, cx + 240, BUST_H - 60, cx + 250, BUST_H)
    p.close()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 70, BUST_H - 170, 140, 110), 34, 34))   # neck
    p.addOval(skia.Rect.MakeXYWH(cx - 145, 68, 290, 410))                                            # head
    sh = skia.GradientShader.MakeLinear([skia.Point(0, 60), skia.Point(0, BUST_H)],
                                        [D.col("#4A505E"), D.col("#262A33")])
    pt = skia.Paint(AntiAlias=True, Shader=sh)
    c.drawPath(p, pt)
    fade = skia.GradientShader.MakeLinear([skia.Point(0, BUST_H - 46), skia.Point(0, BUST_H)],
                                          [D.col("#000000", 1), D.col("#000000", 0)])
    c.drawRect(skia.Rect.MakeXYWH(0, BUST_H - 46, BUST_W, 46), skia.Paint(Shader=fade, BlendMode=skia.BlendMode.kDstIn))
    arr = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    return Image.fromarray(arr, "RGBA")


def build(out_dir: Path | None = None) -> dict[str, Path]:
    """Writes musk_bust.png and lecun_bust.png (same cut, same style pass, same size). Stops if a source is missing;
    without lecun_source.png, LeCun falls back to the neutral silhouette."""
    out_dir = out_dir or PEOPLE
    res = {}
    for key in ("musk", "lecun"):
        src = PEOPLE / f"{key}_source.png"
        res[key] = out_dir / f"{key}_bust.png"
        if src.exists():
            style_pass(_cut(src, CROPS[key])).save(res[key])
        elif key == "lecun":
            silhouette().save(res[key])
        else:
            raise FileNotFoundError(f"{src} is missing")
    return res


_IMG: dict[str, skia.Image] = {}


def _image(path: Path) -> skia.Image:
    k = str(path)
    if k not in _IMG:
        _IMG[k] = skia.Image.open(k)
    return _IMG[k]


def draw_bust(c: skia.Canvas, sprite: Path, name: str, cx: float, base_y: float, t: float, *, t_in: float = 0.0,
              scale: float = 1.0, tilt: float = 0.0, glow: float = 0.0, parallax: float = 0.0, flip: bool = False,
              alpha: float = 1.0, blur: float = 0.0) -> None:
    """One bust at (cx, base_y = bottom of the bust) with the allowed motion only.
    pop-in with a slight overshoot from t_in, breathing 1.5 %, tilt in degrees (clamped to 3), glow 0..1 while quoted,
    parallax in px against the background, plus the "Illustration" tag and the name card. blur 0..1: rack focus (the
    person who is not speaking goes softly out of focus)."""
    k = D.clamp((t - t_in) / 0.55)
    if k <= 0:
        return
    pop = D.spring(k, 1.4) if k < 1 else 1.0
    breathe = 1.0 + 0.015 * math.sin((t - t_in) * 2 * math.pi / 3.6)
    s = scale * max(0.0, pop) * breathe
    tilt = max(-3.0, min(3.0, tilt))
    img = _image(sprite)
    w, h = img.width(), img.height()
    a = alpha * D.clamp(k * 2.2)
    c.save()
    c.translate(cx + parallax, base_y)
    c.scale(s, s)
    # backplate: a soft disc of light behind the head (our background, not the source photo)
    D.halo(c, 0, -h * 0.58, 250, NOIR["cyan"], (0.10 + 0.22 * glow) * a)
    c.save()
    c.rotate(tilt, 0, -h * 0.15)
    if flip:
        c.scale(-1, 1)
    # cyan rim light: the sprite's alpha, tinted and blurred, offset outwards behind the bust
    rim = skia.Paint(ColorFilter=skia.ColorFilters.Blend(D.col(NOIR["cyan"]), skia.BlendMode.kSrcIn),
                     ImageFilter=skia.ImageFilters.Blur(7 + 6 * glow + 8 * blur, 7 + 6 * glow + 8 * blur),
                     Alpha=round(255 * a * (0.55 + 0.35 * glow) * (1 - 0.5 * blur)))
    c.saveLayer(skia.Rect.MakeXYWH(-w, -h - 60, 2 * w, h + 60), None)
    for dx in (-5, 5):
        c.drawImageRect(img, skia.Rect.MakeXYWH(-w / 2 + dx, -h - 3, w, h), skia.SamplingOptions(skia.FilterMode.kLinear), rim)
    fade = skia.GradientShader.MakeLinear([skia.Point(0, -h * 0.30), skia.Point(0, -h * 0.08)],
                                          [D.col("#000000", 1), D.col("#000000", 0)])
    c.drawRect(skia.Rect.MakeXYWH(-w, -h * 0.30, 2 * w, h * 0.30 + 10), skia.Paint(Shader=fade, BlendMode=skia.BlendMode.kDstIn))
    c.restore()
    bp = skia.Paint(Alpha=round(255 * a * (1 - 0.25 * blur)))
    if blur > 0.01:
        bp.setImageFilter(skia.ImageFilters.Blur(9 * blur, 9 * blur))
    c.drawImageRect(img, skia.Rect.MakeXYWH(-w / 2, -h, w, h), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), bp)
    c.restore()
    c.restore()
    # name card and "Illustration" tag (not scaled by the pop, so the text stays sharp; fade in after the pop)
    kc = D.ease_out(D.clamp((t - t_in - 0.25) / 0.4)) * alpha * (1 - 0.35 * blur)
    if kc > 0:
        f = D.make_font(40, "Bold")
        tw = f.measureText(name) + 56
        x, y = cx + parallax - tw / 2, base_y + 18 + (1 - kc) * 14
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, tw, 66), 14, 14)
        c.drawRRect(rr, D.paint(D.col(NOIR["panel"], 0.95 * kc)))
        c.drawRRect(rr, D.paint(D.col(NOIR["cyan"] if glow > 0.05 else "#3A3F4B", kc), 2))
        D.put_text(c, name, x + 28, y + 46, f, D.col(NOIR["cream"], kc))
        ft = D.make_font(30, "SemiBold")
        lw = ft.measureText("Illustration") + 28
        lx, ly = cx + parallax + w * scale / 2 - lw - 30, base_y - h * scale + 40
        rt = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(lx, ly, lw, 44), 8, 8)
        c.drawRRect(rt, D.paint(D.col("#000000", 0.6 * kc)))
        c.drawRRect(rt, D.paint(D.col(NOIR["cream"], 0.45 * kc), 1.5))
        D.put_text(c, "Illustration", lx + 14, ly + 31, ft, D.col(NOIR["cream"], 0.9 * kc))


def quote_card(c: skia.Canvas, x: float, y: float, w: float, words: list[str], n_shown: float, source: str,
               a: float = 1.0, color: str = NOIR["amber"], highlights: list | None = None) -> float:
    """A quote card that types in word by word (n_shown words visible, the next one fading in). Returns its height.
    highlights: [(first word index, last word index, progress 0..1, colour)]: a highlighter stroke drawn left to right
    behind those words as they are spoken."""
    f = D.make_font(44, "SemiBold")
    full = D.wrap_font(" ".join(words), f, w - 72, balance=False)
    lh = 58
    hgt = 56 + lh * len(full) + 64
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, hgt), 20, 20)
    c.drawRRect(rr, D.paint(D.col(NOIR["panel"], 0.96 * a)))
    c.drawRRect(rr, D.paint(D.col(color, 0.9 * a), 2.5))
    c.drawRect(skia.Rect.MakeXYWH(x, y + 26, 6, hgt - 52), D.paint(D.col(color, a)))
    boxes = []                                            # each word's box, for the highlighter
    i = 0
    for row, line in enumerate(full):
        cx_ = x + 36
        for wd in line.split(" "):
            wl = f.measureText(wd)
            boxes.append((cx_, y + 56 + row * lh, wl))
            cx_ += f.measureText(wd + " ")
            i += 1
    for i0, i1, k, hc in highlights or []:
        if k <= 0:
            continue
        rows = {}
        for j in range(i0, min(i1, len(boxes) - 1) + 1):
            bx, by, bw = boxes[j]
            r0 = rows.setdefault(by, [bx, bx + bw])
            r0[0], r0[1] = min(r0[0], bx), max(r0[1], bx + bw)
        total = sum(r[1] - r[0] for r in rows.values()) or 1
        left = total * D.clamp(k)
        for by, (rx0, rx1) in sorted(rows.items()):
            wseg = min(rx1 - rx0, left)
            if wseg <= 0:
                break
            left -= wseg
            rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx0 - 8, by + 4, wseg + 16, lh - 6), 8, 8)
            c.drawRRect(rr, D.paint(D.col(hc, 0.38 * a)))
    i = 0
    for row, line in enumerate(full):
        cx_ = x + 36
        for wd in line.split(" "):
            k = D.clamp(n_shown - i)
            if k > 0:
                D.put_text(c, wd, cx_, y + 56 + 40 + row * lh, f, D.col(NOIR["cream"], a * k))
            cx_ += f.measureText(wd + " ")
            i += 1
    fs = D.make_font(30, "Medium")
    D.put_text(c, source, x + 36, y + hgt - 30, fs, D.col(color, 0.9 * a))
    return hgt


def noir_background(c: skia.Canvas, W: float, H: float, t: float, drift: float = 0.0) -> None:
    c.clear(D.col(NOIR["bg"]))
    g = D.paint(D.col(NOIR["grid"]), 1.2)
    off = (drift * 0.3) % 60
    for i in range(-1, int(W / 60) + 2):
        c.drawLine(i * 60 - off, 0, i * 60 - off, H, g)
    for j in range(0, int(H / 60) + 2):
        c.drawLine(0, j * 60, W, j * 60, g)
