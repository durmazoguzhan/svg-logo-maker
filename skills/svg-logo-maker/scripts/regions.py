"""Regions of a rendered logo: which parts sit inside which, told apart by colour alone.

Shared by sketches.py (a shape set off the centre of the shape around it) and by the scripts that turn a coloured
logo into one ink (gallery.py, identity.py): a part that only its colour separates from the part around it melts into
that part when everything is painted one colour, so such a logo needs its own one-ink drawing.
"""
from __future__ import annotations

import numpy as np

LEAST = 0.004  # a part smaller than this share of the picture is an anti-aliased sliver, not a part


def labels(keys: np.ndarray) -> tuple[np.ndarray, int]:
    """4-connected regions of equal key; returns the label image and the number of labels."""
    h, w = keys.shape
    lab = np.full((h, w), -1, dtype=np.int32)
    n = 0
    for y0 in range(h):
        for x0 in range(w):
            if lab[y0, x0] >= 0:
                continue
            k, stack = keys[y0, x0], [(y0, x0)]
            lab[y0, x0] = n
            while stack:
                y, x = stack.pop()
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < h and 0 <= xx < w and lab[yy, xx] < 0 and keys[yy, xx] == k:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
            n += 1
    return lab, n


def filled(mask: np.ndarray) -> np.ndarray:
    """The mask with everything it encloses."""
    lab, _ = labels(np.pad(~mask, 1, constant_values=True).astype(np.int8))
    return (lab != lab[0, 0])[1:-1, 1:-1]


def colour_keys(rgba: np.ndarray) -> np.ndarray:
    """One key per flat colour; every transparent pixel shares the key -1."""
    rgb = rgba[..., :3].astype(int)
    keys = (rgb[..., 0] // 24) * 10000 + (rgb[..., 1] // 24) * 100 + rgb[..., 2] // 24
    if rgba.shape[-1] == 4:
        keys = np.where(rgba[..., 3] < 128, -1, keys)
    return keys


def nested(keys: np.ndarray) -> tuple[np.ndarray, list[tuple[int, int, np.ndarray]]]:
    """(label image, [(inner, outer, inner with what it encloses)]) for every part that one other part surrounds."""
    lab, n = labels(keys)
    h, w = keys.shape
    area = np.bincount(lab.ravel(), minlength=n)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    least, pairs = LEAST * h * w, []
    for i in range(n):
        if area[i] < least or i in border:
            continue
        shape = filled(lab == i)  # an outlined shape counts with what its outline holds
        ring = np.pad(shape, 2)
        ring = np.logical_or.reduce([ring[2 + dy:2 + dy + h, 2 + dx:2 + dx + w]
                                     for dy in range(-2, 3) for dx in range(-2, 3)]) & ~shape
        near = lab[ring]
        near = near[area[near] >= least]  # anti-aliased edge pixels form slivers of their own
        if not len(near):
            continue
        around = np.bincount(near, minlength=n)
        j = int(around.argmax())
        if j not in border and around[j] >= 0.9 * around.sum():
            pairs.append((i, j, shape))
    return lab, pairs


def colour_only_parts(rgba: np.ndarray) -> int:
    """How many opaque parts sit inside another opaque part: one ink would melt each into the part around it."""
    keys = colour_keys(rgba)
    lab, pairs = nested(keys)
    key_of = np.zeros(int(lab.max()) + 1, dtype=keys.dtype)
    key_of[lab.ravel()] = keys.ravel()  # every pixel of a label has the same key
    return sum(1 for i, j, _ in pairs if key_of[i] != -1 and key_of[j] != -1)


def one_ink_losses(svg_text: str, width: int = 200) -> int | None:
    """colour_only_parts of an SVG, or None when no rasteriser or no image library is at hand to measure it."""
    import io
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    try:
        from PIL import Image
    except ImportError:
        return None
    with tempfile.TemporaryDirectory(prefix="slm-rg-") as d:
        src, out = Path(d, "m.svg"), Path(d, "m.png")
        src.write_text(svg_text)
        if shutil.which("resvg"):
            cmd = ["resvg", str(src), str(out), "--width", str(width)]
        elif shutil.which("rsvg-convert"):
            cmd = ["rsvg-convert", "-w", str(width), str(src), "-o", str(out)]
        else:
            return None
        subprocess.run(cmd, capture_output=True, timeout=60)
        if not out.exists():
            return None
        return colour_only_parts(np.asarray(Image.open(io.BytesIO(out.read_bytes())).convert("RGBA")))


ONE_INK_HELP = ("give its one-ink drawing, with real holes where colour told parts apart: finalists.py writes "
                "<name>-ink.svg, and a sketch's final-N-lockup.svg is one")
