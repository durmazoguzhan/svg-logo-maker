#!/usr/bin/env python3
"""Pictures and measurements for a spot-UV (spot gloss varnish) card side.

identity.py calls these after it has rendered the print side and its varnish
separation at the same size. Both PNGs are the trimmed card, pixel for pixel.

    gloss(art_png, mask_png, out_png)    the card in light: matte stock, glossy varnish
    scene(gloss_png, out_jpg)            that card lying in perspective on a grey desk
    measure(mask_png, trim_w_mm)         share of the side varnished, closest approach to the trim

Needs Pillow and numpy; identity.py calls pyenv.ensure before it imports this.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

VARNISH = 128  # a mask pixel darker than this is varnish; the separation is pure black on white


def _noise(h: int, w: int, blur: float, seed: int) -> np.ndarray:
    grain = (np.random.default_rng(seed).random((h, w)) * 255).astype("uint8")
    return np.asarray(Image.fromarray(grain).filter(ImageFilter.GaussianBlur(blur)), float) / 255 - .5


def _lit(art: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Matte stock spreads the light evenly; varnish mirrors a window, so it is dark where it sees none and bright in
    the bands. A raised edge where the varnish starts catches the light on one side."""
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w]
    t = x / w + y / h * .62
    m = mask[..., None]
    matte = (art * (1.05 + .35 * np.exp(-((t - .55) / .45) ** 2))[..., None]
             + 9 * np.exp(-((t - .55) / .4) ** 2)[..., None] + _noise(h, w, .7, 1)[..., None] * 11)
    band = (np.exp(-((t - .62) / .105) ** 2) * 150 + np.exp(-((t - .93) / .05) ** 2) * 95
            + np.exp(-((t - 1.22) / .10) ** 2) * 120 + np.exp(-((t - .28) / .08) ** 2) * 70)
    gloss = art * .92 + (band * (1 + _noise(h, w, 24, 2) * .5))[..., None] * np.array([.86, .94, 1.])
    soft = np.asarray(Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2.2)), float) / 255
    gy, gx = np.gradient(soft)
    edge = -(gx + gy) * 420
    return np.clip(matte * (1 - m) + gloss * m + edge[..., None], 0, 255).astype("uint8")


def _varnish(mask_png: Path, size: tuple[int, int]) -> np.ndarray:
    im = Image.open(mask_png).convert("L")
    if im.size != size:
        im = im.resize(size, Image.NEAREST)
    return (np.asarray(im) < VARNISH).astype(float)


def gloss(art_png: Path, mask_png: Path, out_png: Path) -> None:
    art = Image.open(art_png).convert("RGB")
    Image.fromarray(_lit(np.asarray(art, float), _varnish(mask_png, art.size))).save(out_png)


def _perspective(dst, src) -> np.ndarray:
    rows = []
    for (X, Y), (x, y) in zip(dst, src):
        rows += [[X, Y, 1, 0, 0, 0, -x * X, -x * Y], [0, 0, 0, X, Y, 1, -y * X, -y * Y]]
    return np.linalg.solve(np.array(rows, float), np.array(src, float).reshape(8))


def scene(gloss_png: Path, out_jpg: Path, size: tuple[int, int] = (1900, 1250)) -> None:
    """The lit card laid on a desk at a slight angle, with a soft and a near shadow and the paper's white edge."""
    card = Image.open(gloss_png).convert("RGB")
    W, H = size
    y, x = np.mgrid[0:H, 0:W]
    g = 214 - 34 * (y / H) - 16 * (x / W)
    desk = np.clip(np.stack([g - 3, g, g + 6], -1) + _noise(H, W, 1, 3)[..., None] * 9, 0, 255).astype("uint8")
    bg = Image.fromarray(desk)
    cw, ch = card.size
    # the card's corners on the desk, as fractions of the picture: a quarter turn of perspective, longer side across
    quad = [(.174 * W, .152 * H), (.847 * W, .096 * H), (.895 * W, .768 * H), (.111 * W, .864 * H)]
    k = _perspective(quad, [(0, 0), (cw, 0), (cw, ch), (0, ch)])
    face = card.transform(size, Image.PERSPECTIVE, k, Image.BICUBIC)
    alpha = Image.new("L", card.size, 255).transform(size, Image.PERSPECTIVE, k, Image.BICUBIC)
    for (dx, dy), blur, strength in (((16, 34), 26, .55), ((3, 7), 5, .6)):
        shadow = Image.new("L", size, 0)
        shadow.paste(alpha, (dx, dy))
        shadow = shadow.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, s=strength: v * s)
        bg.paste(Image.new("RGB", size, "#1B222D"), (0, 0), shadow)
    edge = Image.new("L", size, 0)
    edge.paste(alpha, (2, 5))
    bg.paste(Image.new("RGB", size, "#DDE1E8"), (0, 0), edge)
    bg.paste(face, (0, 0), alpha)
    bg.save(out_jpg, quality=92)


def measure(mask_png: Path, trim_w_mm: float) -> tuple[float, float]:
    """(share of the side under varnish, closest distance in mm from varnish to the trim; 0 when it runs off)."""
    m = np.asarray(Image.open(mask_png).convert("L")) < VARNISH
    if not m.any():
        return 0.0, float("inf")
    h, w = m.shape
    ys, xs = np.nonzero(m)
    px = min(xs.min(), ys.min(), w - 1 - xs.max(), h - 1 - ys.max())
    return float(m.mean()), px * trim_w_mm / w
