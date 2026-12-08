"""The "paper-explainer" look: warm off-white paper with procedural grain and soft crumple shading, ink-black lines.

Everything is generated (numpy noise), no images. The background is built once per size and cached as an image;
a tiny per-frame drift of the grain layer keeps the page from looking frozen.
"""
from __future__ import annotations
import functools
import numpy as np
import skia

PAPER = "#F7F1E3"
INK = "#1B1A17"
RED = "#E5484D"
BLUE = "#2F6FEB"
YELLOW = "#FFD43B"


def _smooth_noise(h: int, w: int, cell: int, rng: np.random.Generator) -> np.ndarray:
    gh, gw = h // cell + 2, w // cell + 2
    g = rng.random((gh, gw)).astype(np.float32)
    ys = np.linspace(0, gh - 1.001, h, dtype=np.float32)
    xs = np.linspace(0, gw - 1.001, w, dtype=np.float32)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


@functools.lru_cache(maxsize=4)
def paper_image(w: int, h: int, seed: int = 7) -> skia.Image:
    rng = np.random.default_rng(seed)
    base = np.array([int(PAPER[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    # crumple: ridged multi-scale noise -> light/dark facets
    crumple = np.zeros((h, w), np.float32)
    for cell, amp in ((int(w / 1.6), 1.0), (int(w / 3.5), 0.45), (int(w / 9), 0.15)):
        n = _smooth_noise(h, w, max(cell, 8), rng)
        crumple += amp * (1 - np.abs(2 * n - 1))
    crumple = (crumple - crumple.mean()) / (crumple.std() + 1e-6)
    gy, gx = np.gradient(crumple)
    light = np.clip(-(gx * 0.7 + gy * 0.7) * w / 14, -1, 1)          # light from the top-left
    shade = 2.6 * light + 1.2 * crumple
    grain = rng.normal(0, 2.4, (h, w)).astype(np.float32)
    fibre = _smooth_noise(h, w, 3, rng) * 4 - 2
    # vignette, very soft
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2)
    vig = -18 * v
    val = base[None, None, :] + (shade + grain + fibre + vig)[..., None] * np.array([1.0, 0.97, 0.9], np.float32)
    rgba = np.empty((h, w, 4), np.uint8)
    rgba[..., :3] = np.clip(val, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255
    return skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)


def background(c: skia.Canvas, W: int, H: int, t: float = 0.0) -> None:
    img = paper_image(int(W), int(H))
    c.drawImage(img, 0, 0)
