#!/usr/bin/env python3
"""Put a logo and its identity pieces into photographs of real objects.

Two kinds of scene:

* Photo mockups from mockups-design.com, mrmockup.com and psdsuckers.com (catalogue: assets/scenes/psd-items.json,
  with each source's licence). Their licences allow commercial use of a finished mockup but forbid passing on the
  PSD, so a PSD is downloaded onto this machine only when the call says --allow-download, kept in a cache
  (${CLAUDE_PLUGIN_DATA}/mockups or ${XDG_CACHE_HOME:-~/.cache}/svg-logo-maker/mockups, then <source>/<item>) and
  never copied into the output. Scenes come in two tiers: the sector's own objects first, then universal ones. The design is placed in
  the PSD's own smart object, so the PSD's shadows, highlights and texture layers stay on top. Needs psd-tools.
* Two offline scenes committed under assets/scenes/ (catalogue.json), used when nothing is cached and as the
  fallback without psd-tools or network. Their JSON gives each surface's corners and a finish; the design is
  warped on and lit by the photo's own luminance.

    python3 mockup.py --brand logos/brand.json --out out/mockups                     # cached + offline only
    python3 mockup.py --brand logos/brand.json --allow-download --count 10 --out out/mockups
    python3 mockup.py --brand logos/brand.json --scenes md-mug-round,md-iphone --allow-download --out out/mockups
    python3 mockup.py --brand logos/brand.json --psd ~/Downloads/some-mockup.psd --out out/mockups
    python3 mockup.py --concepts logos/concepts.json --quick --out out/mockups        # gallery set per concept
    python3 mockup.py --list

Without --allow-download it prints which chosen scenes need a download and their total size, then renders what
is cached plus the offline scenes. Paper surfaces print the flat identity PNGs (business-card-front.png,
business-card-back.png, letterhead.png, envelope.png) from --identity-dir; a missing one gets a plain placeholder.

What it does not do: it does not design the identity pieces, does not upload anything, and places smart objects
that use Photoshop's preset warps (arc, flag...) flat; custom Bezier warps are followed. Needs Pillow and numpy; SVG logos need resvg,
rsvg-convert, Inkscape or ImageMagick.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_text  # noqa: E402
from pyenv import ensure  # noqa: E402

ensure("numpy", "PIL")
# psd-tools is optional: when the system Python lacks it and the private environment has it, run there instead
ensure("psd_tools")
try:
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFont
except ImportError as exc:  # degrade, never block: say what is missing and how to get it
    missing = "numpy" if "numpy" in str(exc) else "Pillow"
    skill_scripts = Path(__file__).resolve().parent
    sys.stderr.write(
        f"mockup.py: photo mockups need Pillow and numpy ({missing} is missing).\n"
        f"  bash {skill_scripts}/setup.sh        (private environment, about 150 MB, nothing else changes)\n"
        "  or: python3 -m pip install Pillow numpy 'psd-tools[composite]'\n"
        "Everything else in svg-logo-maker works without them.\n")
    sys.exit(3)
try:
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
except ImportError:
    PSDImage = None

SKILL = Path(__file__).resolve().parent.parent
SCENES = SKILL / "assets" / "scenes"
LUMA = np.array([0.2126, 0.7152, 0.0722])

# Free-text sector -> the catalogue's categories. First match wins; order puts specific words before broad ones.
SECTOR_WORDS = [
    ("beauty", "beauty cosmetic skincare skin salon spa nail makeup barber perfume"),
    ("health", "clinic health medical pharmacy dental dentist care hospital doctor therapy vet wellness"),
    ("fitness", "gym fitness sport yoga pilates training crossfit athletic running climb"),
    ("coffee", "coffee cafe café espresso roaster roastery barista tea house"),
    ("bakery", "bakery bakehouse bread pastry patisserie cake donut bagel"),
    ("food", "restaurant food bar bistro pizza kitchen catering wine beer juice burger diner grill"),
    ("furniture", "furniture mobilya woodwork joinery joiner carpenter carpentry marangoz cabinetmaker upholstery"),
    ("education", "school education academy university college course learning tutor kindergarten library"),
    ("fashion", "fashion apparel clothing boutique streetwear jewel textile wear denim tailor shoe"),
    ("realestate", "real estate property realty homes architecture construction interior building"),
    ("finance", "bank finance fintech insurance payment accounting invest wealth law legal consult"),
    ("hospitality", "hotel travel resort hostel tourism hospitality inn airbnb event"),
    ("logistics", "delivery logistics transport courier moving freight shipping fleet"),
    ("retail", "shop store retail market grocery ecommerce goods honey craft organic florist"),
    ("tech", "software app saas tech startup digital dev ai cloud data platform web code studio agency"),
]


def die(msg: str, code: int = 2):
    sys.stderr.write(f"mockup.py: {msg}\n")
    sys.exit(code)


# ---------------------------------------------------------------------------------------------------------------
# colour and brand input

def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        die(f"not a hex colour: #{h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rel_lum(rgb) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def mix(a, b, t: float):
    """t of colour a over colour b, as an opaque colour (text drawn with alpha would punch through the card)."""
    return tuple(int(round(x * t + y * (1 - t))) for x, y in zip(a, b))


def contrast(a, b) -> float:
    la, lb = sorted((rel_lum(a), rel_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def sector_category(text: str | None) -> str:
    t = (text or "").lower()
    for cat, words in SECTOR_WORDS:
        if any(re.search(r"\b" + re.escape(w), t) for w in words.split()):
            return cat
    return "general"


class Brand:
    def __init__(self):
        self.name = "Brand"
        self.tagline = ""
        self.sector = ""
        self.paper_standard = "iso"
        self.palette = {}
        self.files = {}
        self.fonts = {}
        self.contact = {}
        self.base = Path.cwd()
        self.notes = []
        self.texts = kit_text.load({})[0]

    @classmethod
    def from_args(cls, a):
        b = cls()
        if a.brand:
            p = Path(a.brand).resolve()
            if not p.exists():
                die(f"brand file not found: {p}")
            data = json.loads(p.read_text())
            b.base = p.parent
            b.name = data.get("name", b.name)
            b.tagline = data.get("tagline", "")
            b.sector = data.get("sector", "")
            b.paper_standard = data.get("paper_standard", "iso")
            b.palette = {k: hex_rgb(v) for k, v in data.get("palette", {}).items()}
            for k, v in (data.get("logo") or {}).items():
                if v and not str(v).startswith("..."):
                    b.files[k] = (b.base / v).resolve()
            for role, spec in (data.get("type") or {}).items():
                if isinstance(spec, dict):
                    b.fonts[role] = spec
                    if spec.get("file"):
                        spec["file"] = str((b.base / spec["file"]).resolve())
            b.contact = data.get("contact") or {}
            b.texts, said = kit_text.load(data)
            b.notes += said
        if a.lockup:
            b.files["lockup"] = Path(a.lockup).resolve()
        if a.icon:
            b.files["icon"] = Path(a.icon).resolve()
        if a.lockup_reversed:
            b.files["lockup_reversed"] = Path(a.lockup_reversed).resolve()
        if a.mono:
            b.files["mono_dark"] = Path(a.mono).resolve()
        if a.icon_mono:
            b.files["icon_mono"] = Path(a.icon_mono).resolve()
        if a.palette:
            for part in a.palette.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    b.palette[k.strip()] = hex_rgb(v)
        if a.name:
            b.name = a.name
        if a.sector:
            b.sector = a.sector
        if a.tagline:
            b.tagline = a.tagline
        if a.lang and not a.brand:
            b.texts = kit_text.load({"lang": a.lang})[0]
        if "lockup" not in b.files:
            die("no logo: give --brand with logo.lockup, or --lockup FILE")
        for k, f in list(b.files.items()):
            if not f.exists():
                b.notes.append(f"{k} file not found ({f}); falling back")
                del b.files[k]
        if "lockup" not in b.files:
            die("the lockup file does not exist")
        b.palette.setdefault("ink", (27, 27, 27))
        b.palette.setdefault("paper", (250, 248, 244))
        if "accent" not in b.palette:
            b.palette["accent"] = b.palette["ink"]
            b.notes.append("no accent colour; using ink")
        if "accent2" not in b.palette:
            b.palette["accent2"] = b.palette["accent"]
        return b


# ---------------------------------------------------------------------------------------------------------------
# logo rasterising

class Rasteriser:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.cache = {}
        self.tool = next((t for t in ("resvg", "rsvg-convert", "inkscape", "magick", "convert") if shutil.which(t)),
                         None)

    def render(self, path: Path, width: int) -> Image.Image:
        key = (str(path), width)
        if key in self.cache:
            return self.cache[key]
        if path.suffix.lower() != ".svg":
            im = Image.open(path).convert("RGBA")
            im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
        else:
            if not self.tool:
                die("SVG logos need an SVG rasteriser: install resvg (recommended), librsvg (rsvg-convert), "
                    "Inkscape or ImageMagick, or pass PNG logos.", 69)
            out = self.tmp / f"r{len(self.cache)}.png"
            cmd = {
                "resvg": ["resvg", str(path), str(out), "--width", str(width)],
                "rsvg-convert": ["rsvg-convert", "-w", str(width), str(path), "-o", str(out)],
                "inkscape": ["inkscape", "--export-type=png", f"--export-filename={out}", "-w", str(width),
                             str(path)],
                "magick": ["magick", "-background", "none", "-density", "600", str(path), "-resize", f"{width}x",
                           str(out)],
                "convert": ["convert", "-background", "none", "-density", "600", str(path), "-resize", f"{width}x",
                            str(out)],
            }[self.tool]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode or not out.exists():
                die(f"{self.tool} could not render {path}: {r.stderr.strip()[:300]}")
            im = Image.open(out).convert("RGBA")
        bbox = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if bbox:
            im = im.crop(bbox)
        self.cache[key] = im
        return im


def knock_out(im: Image.Image, bg_rgb, tol: float = 60.0) -> Image.Image:
    """Make the pixels whose colour is close to bg_rgb transparent."""
    a = np.asarray(im).astype(np.float32)
    dist = np.linalg.norm(a[..., :3] - np.array(bg_rgb, np.float32), axis=2)
    keep = np.clip((dist - tol * 0.5) / (tol * 0.5), 0, 1)
    a[..., 3] *= keep
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def one_colour(im: Image.Image, bg_rgb, rgb, tol: float = 60.0) -> Image.Image:
    """The logo in one colour for a background it would vanish on, keeping its inner shapes.

    Parts in the background's own colour (an accent badge on an accent panel) become the new colour, and whatever
    they enclose (the bolt inside the badge) is cut out, so a badge reads as a badge and not a blank blob.
    """
    a = np.asarray(im).astype(np.float32)
    opaque = a[..., 3] > 127
    near_bg = opaque & (np.linalg.norm(a[..., :3] - np.array(bg_rgb, np.float32), axis=2) < tol)
    alpha = a[..., 3].copy()
    if near_bg.sum() > 0.05 * max(1, opaque.sum()):
        # copy(): an image made from an array can share its read-only buffer, and floodfill then changes nothing
        m = Image.fromarray(np.pad(np.where(near_bg, 255, 0).astype(np.uint8), 1)).copy()
        ImageDraw.floodfill(m, (0, 0), 128)
        enclosed = (np.asarray(m)[1:-1, 1:-1] == 0)
        alpha[enclosed] = 0
    out = Image.new("RGBA", im.size, tuple(rgb) + (255,))
    out.putalpha(Image.fromarray(alpha.clip(0, 255).astype(np.uint8)))
    return out


def recolour(im: Image.Image, rgb) -> Image.Image:
    solid = Image.new("RGBA", im.size, tuple(rgb) + (255,))
    solid.putalpha(im.getchannel("A"))
    return solid


class LogoSet:
    """The logo in the versions surfaces ask for, rendered once at the size each request needs."""

    def __init__(self, brand: Brand, rast: Rasteriser):
        self.b = brand
        self.r = rast

    def get(self, kind: str, on_rgb, width: int, prefer: str = "auto") -> Image.Image:
        """kind: lockup|icon. on_rgb: the colour it sits on. prefer: auto|mono-ink|mono-paper|mono-accent."""
        b = self.b
        src = b.files.get(kind) or b.files["lockup"]
        if prefer.startswith("mono-"):
            return self.one_ink(kind, src, on_rgb, b.palette[prefer[5:]], width)
        if rel_lum(on_rgb) < 0.18:
            rev = b.files.get(f"{kind}_reversed") or (b.files.get("lockup_reversed") if kind == "lockup" else None)
            if rev is not None:
                return self.r.render(rev, width)
        im = self.r.render(src, width)
        # the full-colour logo is drawn for light paper: keep it there even if one light detail is faint
        if rel_lum(on_rgb) > 0.6 or self._readable(im, on_rgb):
            return im
        best = max((b.palette["ink"], b.palette["paper"], (255, 255, 255)), key=lambda c: contrast(on_rgb, c))
        return self.one_ink(kind, src, on_rgb, best, width)

    def one_ink(self, kind: str, src: Path, on_rgb, rgb, width: int) -> Image.Image:
        """The logo in one colour: its own one-ink drawing when given, which keeps the holes the colours stood for."""
        shape = self.b.files.get("icon_mono" if kind == "icon" else "mono_dark")
        if shape is not None:
            return recolour(self.r.render(shape, width), rgb)
        return one_colour(self.r.render(src, width), on_rgb, rgb)

    def _readable(self, im, on_rgb) -> bool:
        a = np.asarray(im).reshape(-1, 4)
        a = a[a[:, 3] > 200]
        if len(a) == 0:
            return False
        lum = np.array([rel_lum(tuple(c)) for c in a[:: max(1, len(a) // 4000), :3]])
        bl = rel_lum(on_rgb)
        ratio = (np.maximum(lum, bl) + 0.05) / (np.minimum(lum, bl) + 0.05)
        # every part must stand out: an accent dot on an accent panel would silently vanish
        return float(np.mean(ratio >= 2.0)) >= 0.97



# ---------------------------------------------------------------------------------------------------------------
# fonts and the placeholder identity pieces

def find_font(brand: Brand, role: str, bold: bool = False):
    spec = brand.fonts.get(role) or {}
    cands = []
    if spec.get("file"):
        cands.append(spec["file"])
    fam = spec.get("family")
    if fam and shutil.which("fc-match"):
        style = ":bold" if bold or int(spec.get("weight", 400)) >= 600 else ""
        r = subprocess.run(["fc-match", "-f", "%{file}", fam + style], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout:
            cands.append(r.stdout.strip())
    for name in (("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf") if bold else
                 ("DejaVuSans.ttf", "Arial.ttf", "arial.ttf")):
        for d in ("/usr/share/fonts/truetype/dejavu", "/Library/Fonts", "/System/Library/Fonts/Supplemental",
                  "C:/Windows/Fonts"):
            cands.append(os.path.join(d, name))
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def font(path, size):
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


PIECE_RATIO = {  # width / height of the real piece, without bleed
    ("iso", "card"): 85 / 55, ("us", "card"): 3.5 / 2,
    ("iso", "letterhead"): 210 / 297, ("us", "letterhead"): 8.5 / 11,
    ("iso", "envelope"): 220 / 110, ("us", "envelope"): 9.5 / 4.125,
}


class Identity:
    """Flat identity pieces: the user's PNGs when present, else a plain placeholder drawn here."""

    FILES = {"card-front": "business-card-front.png", "card-back": "business-card-back.png",
             "letterhead": "letterhead.png", "envelope": "envelope.png"}

    def __init__(self, brand: Brand, logos: LogoSet, identity_dir: Path | None):
        self.b, self.logos, self.dir = brand, logos, identity_dir
        self.cache = {}
        self.placeholders = set()
        self.f_disp = find_font(brand, "display", bold=True)
        self.f_text = find_font(brand, "text")

    def get(self, shows: str, width: int) -> Image.Image:
        key = (shows, width)
        if key in self.cache:
            return self.cache[key]
        f = self.dir / self.FILES[shows] if self.dir else None
        if f and f.exists():
            im = Image.open(f).convert("RGBA")
            im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
        else:
            self.placeholders.add(shows)
            im = getattr(self, "_draw_" + shows.replace("-", "_"))(width)
        self.cache[key] = im
        return im

    def pattern(self, ground: str, w: int, h: int, across: float) -> Image.Image | None:
        """identity.py's seamless tile repeated over w x h, about `across` marks wide; None before the identity is built."""
        f = self.dir / "pattern" / f"pattern-{ground}.png" if self.dir else None
        if not (f and f.exists()):
            return None
        tile = Image.open(f).convert("RGBA")
        tw = max(8, round(w * 2 / across))
        tile = tile.resize((tw, max(8, round(tile.height * tw / tile.width))), Image.LANCZOS)
        im = Image.new("RGBA", (w, h))
        for x in range(0, w, tile.width):
            for y in range(0, h, tile.height):
                im.paste(tile, (x, y))
        return im

    def _ratio(self, piece):
        return PIECE_RATIO[(self.b.paper_standard if self.b.paper_standard in ("iso", "us") else "iso", piece)]

    def _paste_logo(self, canvas, kind, bg, box_w, cx, cy, anchor="mm", prefer="auto", max_h=None):
        lg = self.logos.get(kind, bg, max(8, int(box_w)), prefer)
        if max_h and lg.height > max_h:
            lg = lg.resize((max(1, int(lg.width * max_h / lg.height)), int(max_h)), Image.LANCZOS)
        x = {"l": cx, "m": cx - lg.width // 2, "r": cx - lg.width}[anchor[0]]
        y = {"t": cy, "m": cy - lg.height // 2, "b": cy - lg.height}[anchor[1]]
        canvas.alpha_composite(lg, (int(x), int(y)))
        return lg.size

    def _draw_card_front(self, w):
        h = round(w / self._ratio("card"))
        p = self.b.palette
        im = Image.new("RGBA", (w, h), p["paper"] + (255,))
        self._paste_logo(im, "lockup", p["paper"], w * 0.52, w // 2, h // 2, max_h=h * 0.36)
        return im

    def _draw_card_back(self, w):
        h = round(w / self._ratio("card"))
        p = self.b.palette
        bg = p["accent"] if max(contrast(p["accent"], p["paper"]), contrast(p["accent"], p["ink"])) >= 4.5 \
            else p["ink"]
        fg = text_on(bg, p)
        im = Image.new("RGBA", (w, h), bg + (255,))
        d = ImageDraw.Draw(im)
        m = int(w * 0.075)
        self._paste_logo(im, "icon", bg, w * 0.13, m, m, "lt", max_h=h * 0.2)
        c = self.b.contact
        name = c.get("person") or self.b.name
        lines = [x for x in (c.get("phone"), c.get("email"), c.get("web")) if x]
        if not lines:
            lines = [self.b.tagline or self.b.name]
        f1, f2, f3 = font(self.f_disp, int(h * 0.085)), font(self.f_text, int(h * 0.05)), font(self.f_text,
                                                                                               int(h * 0.052))
        y = h - m - len(lines) * int(h * 0.075)
        d.text((m, y - int(h * 0.2)), name, font=f1, fill=fg)
        if c.get("role"):
            d.text((m, y - int(h * 0.09)), c["role"], font=f2, fill=mix(fg, bg, 0.75))
        for i, line in enumerate(lines):
            d.text((m, y + i * int(h * 0.075)), line, font=f3, fill=fg)
        return im

    def _draw_letterhead(self, w):
        h = round(w / self._ratio("letterhead"))
        p = self.b.palette
        im = Image.new("RGBA", (w, h), p["paper"] + (255,))
        d = ImageDraw.Draw(im)
        m = int(w * 0.11)
        lw, lh = self._paste_logo(im, "lockup", p["paper"], w * 0.3, m, int(h * 0.06), "lt", max_h=h * 0.05)
        d.rectangle([m, int(h * 0.06) + lh + int(h * 0.02), m + int(w * 0.08), int(h * 0.06) + lh + int(h * 0.02)
                     + max(2, int(h * 0.0025))], fill=p["accent"])
        ft = font(self.f_text, max(8, int(h * 0.0125)))
        ink = p["ink"]
        y = int(h * 0.2)
        t = self.b.texts
        d.text((m, y), kit_text.day(t, date.today(), self.b.paper_standard != "us"), font=ft, fill=ink)
        y += int(h * 0.045)
        maxw = w - 2 * m
        lead = int(h * 0.021)
        for body in t["letter_body"]:
            line = ""
            for word in body.split():
                longer = (line + " " + word).strip()
                if d.textlength(longer, font=ft) > maxw:
                    d.text((m, y), line, font=ft, fill=mix(ink, p["paper"], 0.88))
                    y += lead
                    line = word
                else:
                    line = longer
            d.text((m, y), line, font=ft, fill=mix(ink, p["paper"], 0.88))
            y += 2 * lead
        d.text((m, y + lead), t["letter_closing"], font=ft, fill=ink)
        c = self.b.contact
        foot = "   ".join(x for x in (c.get("address"), c.get("phone"), c.get("email"), c.get("web")) if x) or \
            self.b.name
        fs = font(self.f_text, max(7, int(h * 0.0105)))
        d.text((m, h - int(h * 0.05)), foot, font=fs, fill=mix(ink, p["paper"], 0.78), anchor="ls")
        return im

    def _draw_envelope(self, w):
        h = round(w / self._ratio("envelope"))
        p = self.b.palette
        im = Image.new("RGBA", (w, h), p["paper"] + (255,))
        d = ImageDraw.Draw(im)
        m = int(h * 0.1)
        lw, lh = self._paste_logo(im, "lockup", p["paper"], w * 0.2, m, m, "lt", max_h=h * 0.13)
        c = self.b.contact
        fs = font(self.f_text, max(7, int(h * 0.04)))
        if c.get("address"):
            d.text((m, m + lh + int(h * 0.04)), c["address"], font=fs, fill=mix(p["ink"], p["paper"], 0.8))
        return im


# ---------------------------------------------------------------------------------------------------------------
# geometry

def homography(src, dst):
    """3x3 matrix mapping src points to dst points (4 pairs)."""
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(a, dtype=float))
    h = vt[-1].reshape(3, 3)
    return h / h[2, 2]


def sample_bilinear(img, x, y):
    """img HxWxC float premultiplied; x,y float arrays in pixel units. Outside -> 0."""
    h, w = img.shape[:2]
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    out = np.zeros(x.shape + (img.shape[2],), dtype=np.float32)
    pad = np.pad(img, ((1, 1), (1, 1), (0, 0)))
    xi, yi = np.clip(x0 + 1, 0, w + 1), np.clip(y0 + 1, 0, h + 1)
    xj, yj = np.clip(x0 + 2, 0, w + 1), np.clip(y0 + 2, 0, h + 1)
    out = (pad[yi, xi] * (1 - fx) * (1 - fy) + pad[yi, xj] * fx * (1 - fy) + pad[yj, xi] * (1 - fx) * fy
           + pad[yj, xj] * fx * fy)
    return out


def quad_size(q):
    q = np.array(q, float)
    w = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]))
    h = max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1]))
    return w, h


def blur(a, r):
    if r <= 0:
        return a
    # separable Gaussian in numpy: Pillow's GaussianBlur refuses float images
    rad = max(1, int(math.ceil(r * 3)))
    k = np.exp(-0.5 * (np.arange(-rad, rad + 1) / r) ** 2)
    k /= k.sum()
    a = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (rad, rad)
        p = np.pad(a, pad, mode="edge")
        n = a.shape[axis]
        acc = np.zeros_like(a)
        for i, w in enumerate(k):
            acc += w * (p[i:i + n] if axis == 0 else p[:, i:i + n])
        a = acc
    return a


def text_on(bg, p):
    """Paper or ink for type on `bg`. White stands for paper in the comparison because LogoSet.get may pick white for
    the logo: on a mid-tone accent the slightly darker paper loses to ink by a hair, and dark type beside a white logo
    looks like a mistake."""
    light = (255, 255, 255)
    if contrast(bg, light) < contrast(bg, p["ink"]):
        return p["ink"]
    return p["paper"] if contrast(bg, p["paper"]) >= 4.5 or contrast(bg, light) < 4.5 else light


# ---------------------------------------------------------------------------------------------------------------
# content: what a surface shows, as a flat RGBA image in the surface's own proportions

def build_content(surf, brand: Brand, logos: LogoSet, ident: Identity, px_w: int) -> Image.Image:
    shows = surf["shows"]
    aspect = surf["aspect"]
    p = brand.palette
    if shows in Identity.FILES:
        im = ident.get(shows, px_w)
        if abs(im.width / im.height - aspect) / aspect > 0.04:
            im = im.resize((px_w, round(px_w / aspect)), Image.LANCZOS)
        return im
    w, h = px_w, max(1, round(px_w / aspect))
    material = tuple(surf.get("material_rgb") or ((245, 245, 245) if surf.get("material", "light") == "light"
                                                   else (25, 25, 25)))
    if shows in ("lockup", "icon"):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fill = surf.get("fill", 0.62)
        prefer = surf.get("logo", "auto")
        lg = logos.get(shows, material, max(8, int(w * fill)), prefer)
        max_h = h * surf.get("max_h", 0.8)
        if lg.height > max_h:
            lg = lg.resize((max(1, int(lg.width * max_h / lg.height)), int(max_h)), Image.LANCZOS)
        ax, ay = surf.get("anchor", [0.5, 0.5])
        im.alpha_composite(lg, (int(ax * w - lg.width / 2), int(ay * h - lg.height / 2)))
        return im
    if shows == "pattern":
        ground = surf.get("panel_fill", "accent")
        return ident.pattern(ground, w, h, float(surf.get("across", 4))) \
            or Image.new("RGBA", (w, h), p[ground] + (255,))
    if shows == "panel" and surf.get("panel_text"):
        # a wayfinding or door plate: brand colour, icon, one line of text
        bg = p[surf.get("panel_fill", "accent")]
        fg = text_on(bg, p)
        im = Image.new("RGBA", (w, h), bg + (255,))
        ic = logos.get("icon", bg, int(h * 0.55))
        if ic.height > h * 0.55:
            ic = ic.resize((max(1, int(ic.width * h * 0.55 / ic.height)), int(h * 0.55)), Image.LANCZOS)
        x = int(h * 0.25)
        im.alpha_composite(ic, (x, (h - ic.height) // 2))
        d = ImageDraw.Draw(im)
        tx = x + ic.width + int(h * 0.22)
        size = int(h * 0.3)
        f = font(ident.f_disp, size)
        line = brand.texts["panels"].get(surf["panel_text"], surf["panel_text"])
        while size > 8 and d.textlength(line, font=f) > w - tx - h * 0.3:
            size -= 2
            f = font(ident.f_disp, size)
        d.text((tx, h // 2), line, font=f, fill=fg, anchor="lm")
        return im
    if shows == "panel":
        bg = p[surf.get("panel_fill", "accent")]
        im = Image.new("RGBA", (w, h), bg + (255,))
        kind = surf.get("panel_logo", "lockup")
        if kind == "none":
            return im
        fill = surf.get("fill", 0.62)
        lg = logos.get(kind, bg, max(8, int(w * fill)))
        max_h = h * surf.get("max_h", 0.6)
        if lg.height > max_h:
            lg = lg.resize((max(1, int(lg.width * max_h / lg.height)), int(max_h)), Image.LANCZOS)
        ax, ay = surf.get("anchor", [0.5, 0.5])
        im.alpha_composite(lg, (int(ax * w - lg.width / 2), int(ay * h - lg.height / 2)))
        return im
    if shows == "app-screen":
        return draw_app_screen(brand, logos, w, h)
    if shows == "web-hero":
        return draw_web_hero(brand, logos, ident, w, h)
    die(f"unknown surface content: {shows}")


def draw_app_screen(brand, logos, w, h):
    """A launch screen: brand colour field, the icon centred, the name under it."""
    p = brand.palette
    bg = p["accent"]
    im = Image.new("RGBA", (w, h), bg + (255,))
    # a soft vertical gradient keeps a flat field from looking like a paste-up
    g = np.linspace(1.06, 0.9, h)[:, None, None]
    arr = np.clip(np.asarray(im).astype(np.float32)[..., :3] * g, 0, 255)
    im = Image.fromarray(np.dstack([arr, np.full((h, w), 255, np.float32)]).astype(np.uint8), "RGBA")
    icon = logos.get("icon", bg, int(w * 0.34))
    if icon.height > h * 0.22:
        icon = icon.resize((int(icon.width * h * 0.22 / icon.height), int(h * 0.22)), Image.LANCZOS)
    im.alpha_composite(icon, ((w - icon.width) // 2, int(h * 0.44 - icon.height / 2)))
    fg = text_on(bg, p)
    d = ImageDraw.Draw(im)
    f = font(find_font(brand, "display", True), int(w * 0.075))
    d.text((w / 2, h * 0.44 + icon.height / 2 + h * 0.05), brand.name, font=f, fill=fg, anchor="mt")
    return im


def draw_web_hero(brand, logos, ident, w, h):
    """A landing page above the fold: nav with the lockup, the tagline large, one button, a brand panel."""
    p = brand.palette
    im = Image.new("RGBA", (w, h), p["paper"] + (255,))
    d = ImageDraw.Draw(im)
    m = int(w * 0.06)
    nav_h = int(h * 0.12)
    lg = logos.get("lockup", p["paper"], int(w * 0.16))
    if lg.height > nav_h * 0.5:
        lg = lg.resize((int(lg.width * nav_h * 0.5 / lg.height), int(nav_h * 0.5)), Image.LANCZOS)
    im.alpha_composite(lg, (m, (nav_h - lg.height) // 2))
    fn = font(ident.f_text, int(h * 0.032))
    x = w - m
    for item in reversed(brand.texts["web_nav"]):
        x -= int(d.textlength(item, font=fn))
        d.text((x, nav_h // 2), item, font=fn, fill=p["ink"], anchor="lm")
        x -= int(w * 0.04)
    head = brand.tagline or brand.name
    size = int(h * 0.085)
    while True:
        # shrink the headline until the whole tagline fits in three lines: a cut sentence reads as a bug
        fh = font(ident.f_disp, size)
        lines, line = [], ""
        for wd in head.split():
            t = (line + " " + wd).strip()
            if line and d.textlength(t, font=fh) > w * 0.46:
                lines.append(line)
                line = wd
            else:
                line = t
        lines.append(line)
        if len(lines) <= 3 or size <= int(h * 0.04):
            break
        size -= max(1, size // 12)
    y = int(h * 0.3)
    for ln in lines[:3]:
        d.text((m, y), ln, font=fh, fill=p["ink"])
        y += int(size * 1.24)
    fb = font(ident.f_text, int(h * 0.034))
    bh = int(h * 0.085)
    bw = max(int(w * 0.15), int(d.textlength(brand.texts["web_button"], font=fb) + bh * 1.3))
    y += int(h * 0.04)
    d.rounded_rectangle([m, y, m + bw, y + bh], radius=bh // 2, fill=p["accent"])
    tcol = text_on(p["accent"], p)
    d.text((m + bw / 2, y + bh / 2), brand.texts["web_button"], font=fb, fill=tcol, anchor="mm")
    px0 = int(w * 0.56)
    d.rounded_rectangle([px0, int(h * 0.2), w - m, h - int(h * 0.1)], radius=int(h * 0.03), fill=p["accent"])
    icon = logos.get("icon", p["accent"], int((w - m - px0) * 0.4))
    if icon.height > h * 0.35:
        icon = icon.resize((int(icon.width * h * 0.35 / icon.height), int(h * 0.35)), Image.LANCZOS)
    im.alpha_composite(icon, ((px0 + w - m - icon.width) // 2, (int(h * 0.2) + h - int(h * 0.1) - icon.height)
                              // 2))
    return im


# ---------------------------------------------------------------------------------------------------------------
# the compositor

def place(scene: np.ndarray, surf, content: Image.Image, ss: int, rng) -> np.ndarray:
    """Warp `content` onto `surf` in `scene` (HxWx3 float 0..1) and light it with the scene. Returns the new scene."""
    H, W = scene.shape[:2]
    q = np.array(surf["quad"], float)
    bleed = float(surf.get("bleed", 1.0 if surf["shows"] in Identity.FILES else 0.0))
    if bleed:
        # hand-read corners sit a pixel inside the paper edge; a little bleed hides the white hairline
        cen = q.mean(0)
        d = np.linalg.norm(q - cen, axis=1, keepdims=True)
        q = cen + (q - cen) * (1 + bleed / np.maximum(d, 1))
    warp = surf.get("warp", "flat")
    sag = float(surf.get("sag", 0.0))  # pixels a horizontal line drops at the middle of a cylinder
    arc = math.radians(float(surf.get("arc", 70)))  # visible angle of a cylinder's label
    x0, y0 = np.floor(q.min(0)).astype(int) - 2
    x1, y1 = np.ceil(q.max(0)).astype(int) + 2
    if warp == "cylinder":
        y0 -= int(abs(sag)) + 2
        y1 += int(abs(sag)) + 2
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    bw, bh = x1 - x0, y1 - y0
    # sample positions of the supersampled grid, in scene pixel coordinates
    gx = x0 + (np.arange(bw * ss) + 0.5) / ss
    gy = y0 + (np.arange(bh * ss) + 0.5) / ss
    X, Y = np.meshgrid(gx, gy)
    Hm = homography(q, [(0, 0), (1, 0), (1, 1), (0, 1)])
    den = Hm[2, 0] * X + Hm[2, 1] * Y + Hm[2, 2]
    U = (Hm[0, 0] * X + Hm[0, 1] * Y + Hm[0, 2]) / den
    V = (Hm[1, 0] * X + Hm[1, 1] * Y + Hm[1, 2]) / den
    if warp == "cylinder":
        s_th = np.clip((2 * U - 1) * math.sin(arc / 2), -1, 1)
        th = np.arcsin(s_th)
        f = (np.cos(th) - math.cos(arc / 2)) / max(1e-6, 1 - math.cos(arc / 2))
        V = V - (sag / max(1.0, quad_size(q)[1])) * f
        U = 0.5 + th / arc
        inside_u = np.abs(2 * (0.5 + s_th / (2 * math.sin(arc / 2))) - 1) <= 1
    sc_crop = scene[y0:y1, x0:x1]
    lum_crop = sc_crop @ LUMA
    finish = surf.get("finish", "ink")
    if finish == "fabric" or surf.get("displace"):
        # fabric folds bend a print: shift the design along the surface's own luminance gradient
        L = blur(lum_crop, 3.0)
        gyy, gxx = np.gradient(L)
        k = float(surf.get("displace", 6.0))
        dx = np.repeat(np.repeat(gxx, ss, 0), ss, 1) * k
        dy = np.repeat(np.repeat(gyy, ss, 0), ss, 1) * k
        U = U + dx / max(1.0, quad_size(q)[0])
        V = V + dy / max(1.0, quad_size(q)[1])
    c = np.asarray(content, dtype=np.float32) / 255.0
    c[..., :3] *= c[..., 3:4]  # premultiply so edges do not fringe
    ch_, cw_ = c.shape[:2]
    samp = sample_bilinear(c, U * cw_ - 0.5, V * ch_ - 0.5)
    inside = (U >= 0) & (U <= 1) & (V >= 0) & (V <= 1)
    if warp == "cylinder":
        inside &= inside_u
    samp *= inside[..., None]
    # back to scene resolution: box filter over the supersample
    samp = samp.reshape(bh, ss, bw, ss, 4).mean(axis=(1, 3))
    alpha = samp[..., 3:4]
    rgb = np.where(alpha > 1e-4, samp[..., :3] / np.maximum(alpha, 1e-4), 0)
    # the surface mask (the quad itself) gives the reference light, the content alpha gives where ink goes
    qmask = quad_mask(q, x0, y0, bw, bh)
    sel = qmask > 0.5
    if sel.sum() < 20:
        return scene
    occl = surf.get("occlusion")
    if occl:
        # hands and objects in front of a paper surface: keep ink only where the scene still looks like the paper
        # hue weighs more than brightness: a shadow on the paper keeps its hue, a fingertip highlight does not
        ref_rgb = np.median(sc_crop[sel], axis=0)
        ref_l = max(1e-3, float(ref_rgb @ LUMA))
        hue = sc_crop / np.maximum(lum_crop, 1e-3)[..., None]
        dist = 4.0 * np.linalg.norm(hue - ref_rgb / ref_l, axis=2) + 0.5 * np.abs(lum_crop - ref_l) / ref_l
        keep = np.clip((float(occl) - dist) / 0.06, 0, 1)
        keep = blur(keep, 1.0)
        alpha = alpha * keep[..., None]
    soft = float(surf.get("soften", 0.5))
    if soft > 0:
        rgb = np.dstack([blur(rgb[..., i], soft) for i in range(3)])
        alpha = blur(alpha[..., 0], soft * 0.6)[..., None]
    out = apply_finish(finish, sc_crop, lum_crop, sel, rgb, alpha, surf, samp, rng)
    res = scene.copy()
    res[y0:y1, x0:x1] = out
    return res


def quad_mask(q, x0, y0, w, h):
    im = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(im).polygon([((x - x0) * 4, (y - y0) * 4) for x, y in q], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), dtype=np.float32) / 255.0


def apply_finish(finish, sc, lum, sel, rgb, alpha, surf, samp, rng):
    opacity = float(surf.get("opacity", 1.0))
    a = np.clip(alpha * opacity, 0, 1)
    if finish == "ink":
        # ink on paper: the paper's own light, normalised so its bright end is 1, multiplies the design
        ref = np.percentile(lum[sel], float(surf.get("ref_pct", 96)))
        light = np.clip(sc / max(ref, 1e-3), 0, 1.04)
        lit = rgb * light
    elif finish in ("light-ink", "fabric"):
        med = float(np.median(lum[sel]))
        ref = np.percentile(lum[sel], 96)
        dark_material = med < 0.35
        if dark_material or finish == "light-ink":
            # light ink on a dark material: keep the material's relative shading, not its absolute darkness
            rel = np.clip(lum / max(med, 1e-3), 0.25, 1.6) ** float(surf.get("shade_gamma", 0.75))
            lit = rgb * rel[..., None] * float(surf.get("ink_level", 0.93))
        else:
            light = np.clip(sc / max(ref, 1e-3), 0, 1.04)
            lit = rgb * light
        if finish == "fabric":
            hp = lum - blur(lum, 2.0)
            lit = lit * (1 + float(surf.get("weave", 2.0)) * hp[..., None])
            a = a * float(surf.get("ink_density", 0.94))
    elif finish == "screen":
        # an emissive display: no shading from the scene, only its reflections laid over the top
        base = np.percentile(lum[sel], 20)
        glare = np.clip(blur(lum, 2.0) - base, 0, 1)[..., None] * float(surf.get("glare", 0.55))
        lit = 1 - (1 - rgb * float(surf.get("brightness", 0.94))) * (1 - glare)
    elif finish == "emboss":
        # blind emboss: no ink; a raised shape lit by the scene's light from the top-left
        hgt = blur(samp[..., 3] if samp.ndim == 3 else alpha[..., 0], float(surf.get("emboss_radius", 1.6)))
        gy, gx = np.gradient(hgt)
        shade = -(gx * 0.7 + gy * 0.7) * float(surf.get("emboss_strength", 3.2))
        out = np.clip(sc * (1 + shade[..., None]), 0, 1)
        return out
    elif finish == "foil":
        ref = np.percentile(lum[sel], 96)
        shade = np.clip(lum / max(ref, 1e-3), 0, 1.1)[..., None]
        foil = np.array(hex_rgb(surf.get("foil_colour", "#C9A45C")), float) / 255
        h, w = lum.shape
        yy, xx = np.mgrid[0:h, 0:w]
        band = np.exp(-(((xx / max(w, 1)) * 0.8 + (yy / max(h, 1)) * 0.6 - 0.65) / 0.18) ** 2)[..., None]
        lit = foil * (0.45 + 0.55 * shade ** 2) + band * 0.35 * shade
        hgt = blur(alpha[..., 0], 1.2)
        gy, gx = np.gradient(hgt)
        lit = lit * (1 + (-(gx + gy) * 1.6)[..., None])
    else:
        die(f"unknown finish: {finish}")
    out = sc * (1 - a) + lit * a
    gloss = float(surf.get("gloss", 0))
    if gloss > 0:
        # a glazed or varnished surface reflects the room over the print: put the photo's highlights back on top
        hi = np.percentile(lum[sel], 88)
        spec = np.clip((lum - hi) / max(1e-3, 1 - hi), 0, 1)[..., None] * gloss
        out = out + (1 - out) * spec * a
    # the photo's grain over the printed area, so the design is not cleaner than the paper it sits on
    noise_sd = float(np.std((lum - blur(lum, 1.0))[sel]))
    out = out + rng.normal(0, max(noise_sd, 0.004), out.shape[:2])[..., None] * a
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------------------------------------------------------
# photo mockups from PSD files (mockups-design.com)

PSD_ITEMS = "psd-items.json"
UA = "Mozilla/5.0 (svg-logo-maker mockup fetch)"
# layers the mockup authors ask you to delete: a full-canvas "Delete this layer" slide turns the result white
HIDE_NAMES = re.compile(r"delete|read ?me|instruction", re.I)


def cache_root() -> Path:
    if os.environ.get("CLAUDE_PLUGIN_DATA"):
        return Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "mockups"
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "svg-logo-maker" / "mockups"


def item_slug(item) -> str:
    return re.sub(r"[^a-z0-9]+", "-", item["page"].rstrip("/").split("/")[-1].lower())


def item_dir(item) -> Path:
    return cache_root() / item.get("source", "mockups-design") / item_slug(item)


def cached_psds(item) -> list[Path]:
    d = item_dir(item)
    if not d.is_dir():
        return []
    # is_file() follows links, so a link to a deleted file counts as not downloaded and is fetched again
    files = [p for p in d.rglob("*")
             if p.suffix.lower() in (".psd", ".psb") and "__MACOSX" not in p.parts and p.is_file()]
    # a loose .psb next to a .psd is usually a linked smart-object source, not a scene
    return sorted(files, key=lambda p: (p.suffix.lower() != ".psd", str(p)))


def load_psd_items():
    p = SCENES / PSD_ITEMS
    return json.loads(p.read_text())["items"] if p.exists() else []


class _SameHostOnly(urllib.request.HTTPRedirectHandler):
    """Follow redirects only within the item's own site: a hop to another host is another site's licence."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urlparse
        if urlparse(newurl).hostname != urlparse(req.full_url).hostname:
            raise RuntimeError(f"the download moved to another site ({urlparse(newurl).hostname}); not used")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _http(url, jar, referer=None):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), _SameHostOnly())
    req = urllib.request.Request(url, headers={"User-Agent": UA, **({"Referer": referer} if referer else {})})
    return op.open(req, timeout=300)


def _unescape(url: str) -> str:
    return url.replace("&#038;", "&").replace("&amp;", "&")


def _zip_response_mockups_design(item, jar):
    """mockups-design.com: item page -> its download page -> the nonce link, which answers with the zip.

    Adapted from fetch_mockup() in brand-studio's psd_mockup.py, MIT License, Copyright (c) 2026 Shadowtor.
    """
    page = _http(item["page"], jar).read().decode("utf-8", "replace")
    m = re.search(r'href="(https://mockups-design\.com/download/\d+/[^"]{0,300})"', page)
    if not m:
        raise RuntimeError("no download link on the item page (the site layout may have changed)")
    step1 = _unescape(m.group(1))
    html = _http(step1, jar, item["page"]).read().decode("utf-8", "replace")
    n = re.search(r'href="(https://mockups-design\.com/download/\d+/\?[^"]{0,300}dlm-dp-dl-nonce=[^"]{1,100})"', html)
    if not n:
        raise RuntimeError("the download page has no file link (the site layout may have changed)")
    return _http(_unescape(n.group(1)), jar, step1)


def _zip_response_mrmockup(item, jar):
    """mrmockup.com: item page -> /download/<id>/ -> a waiting page whose link carries mm_go=1."""
    page = _http(item["page"], jar).read().decode("utf-8", "replace")
    m = re.search(r'href="(https://mrmockup\.com/download/\d+/[^"]{0,300})"', page)
    if not m:
        raise RuntimeError("no download link on the item page (the site layout may have changed)")
    r = _http(_unescape(m.group(1)), jar, item["page"])
    wait_page, html = r.geturl(), r.read().decode("utf-8", "replace")
    n = re.search(r'(https://mrmockup\.com/download/\d+/?\?[^"\'\s<>]{0,200}mm_go=1[^"\'\s<>]{0,200})', html)
    if not n:
        raise RuntimeError("the waiting page has no file link (the site layout may have changed)")
    time.sleep(6)  # the site shows a six-second countdown before the link: keep its pace
    return _http(_unescape(n.group(1)), jar, wait_page)


def _zip_response_psdsuckers(item, jar):
    """psdsuckers.com, its own items only: /download/<slug>/ answers with the zip; a hop elsewhere is refused."""
    return _http(f"https://www.psdsuckers.com/download/{item_slug(item)}/", jar, item["page"])


FETCHERS = {"mockups-design": _zip_response_mockups_design, "mrmockup": _zip_response_mrmockup,
            "psdsuckers": _zip_response_psdsuckers}


def fetch_item(item) -> Path:
    """Download one item's zip through its site's own free download steps and unpack its PSDs into the cache."""
    import http.cookiejar
    import zipfile
    dest = item_dir(item)
    if cached_psds(item):
        return dest
    source = item.get("source", "mockups-design")
    if source not in FETCHERS:
        raise RuntimeError(f"no download route for source {source!r}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = FETCHERS[source](item, http.cookiejar.CookieJar())
    tmp = dest.with_suffix(".zip.part")
    total = int(r.headers.get("Content-Length") or 0)
    got, last = 0, time.time()
    with open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if time.time() - last > 5:
                print(f"    {item['id']}: {got / 1e6:.0f}/{total / 1e6:.0f} MB", flush=True)
                last = time.time()
    with open(tmp, "rb") as f:
        if f.read(2) != b"PK":
            tmp.unlink()
            raise RuntimeError("the site did not return a zip file")
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(tmp) as z:  # untrusted archive: refuse path traversal, unpack only the PSDs
        root = dest.resolve()
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if root not in target.parents and target != root:
                raise RuntimeError("unsafe path in the archive")
            if info.filename.lower().endswith((".psd", ".psb")) and "__MACOSX" not in info.filename:
                z.extract(info, dest)
    tmp.unlink()
    if not cached_psds(item):
        raise RuntimeError("the zip held no PSD file")
    return dest


DESIGN_NAMES = re.compile(r"design|project|logo|artwork|print|your|label|cover|front|back|place|screen|smart ?object|image here", re.I)
SKIP_NAMES = re.compile(r"\b(laces?|colou?rs?|shadows?|backgrounds?|highlights?|textures?|masks?|base|delete)\b", re.I)


def find_design_layers(psd):
    """Every visible smart object that carries the printed design; a name saying design or logo beats the skip list.

    Adapted from find_design_layers() in brand-studio's psd_mockup.py, MIT License, Copyright (c) 2026 Shadowtor.
    """
    override = getattr(psd, "_slm_design_pattern", None)
    if override:
        return [l for l in psd.descendants() if l.kind == "smartobject" and l.is_visible()
                and re.search(override, l.name, re.I)]
    # mockups-design.com files keep every printable smart object inside a group named Design or Designs
    grouped = [l for l in psd.descendants() if l.kind == "smartobject" and l.is_visible()
               and l.parent is not None and getattr(l.parent, "name", "") and
               re.fullmatch(r"\s*designs?\s*\d*\s*", l.parent.name, re.I) and not SKIP_NAMES.search(l.name)]
    if grouped:
        return grouped
    under_mockup = other_print_layers(psd, [])
    if under_mockup:
        return under_mockup
    strong = re.compile(r"design|logo|artwork|project|your|screen|smart ?object|image here", re.I)
    cand = [l for l in psd.descendants() if l.kind == "smartobject" and l.is_visible()
            and (strong.search(l.name) or not SKIP_NAMES.search(l.name))]
    named = [l for l in cand if DESIGN_NAMES.search(l.name)]
    return named or cand[:1]


PRINT_BLENDS = {"MULTIPLY", "LINEAR_BURN", "DARKEN", "COLOR_BURN"}


def other_print_layers(psd, design):
    """Smart objects under the Mockup group that are not the main design (sleeves, a neck label, a door panel).

    They carry the site's sample artwork, so each must be filled or hidden, never left as it is.
    """
    ids = {id(l) for l in design}
    out = []
    for l in psd.descendants():
        if l.kind != "smartobject" or not l.is_visible() or id(l) in ids or SKIP_NAMES.search(l.name):
            continue  # colour, lace and shadow smart objects shape the object itself; leave them as they are
        # a clipped or multiplied smart object is a print on an object, wherever the author grouped it
        if design and (l.clipping or l.blend_mode.name in PRINT_BLENDS):
            out.append(l)
            continue
        p = l.parent
        while p is not None and getattr(p, "name", None) is not None:
            if re.fullmatch(r"\s*mockups?\s*\d*\s*", p.name, re.I):
                out.append(l)
                break
            p = getattr(p, "parent", None)
    return out


def cylinder_map(img: Image.Image, deg: float) -> Image.Image:
    """Wrap a flat image round a vertical cylinder seen over +-deg: columns crowd toward the edges.

    Adapted from cylinder_map() in brand-studio's psd_mockup.py, MIT License, Copyright (c) 2026 Shadowtor.
    """
    a = np.asarray(img)
    h, w = a.shape[:2]
    tm = math.radians(deg)
    t = (np.arange(w) + 0.5) / w
    # screen column t shows the design column at the arc angle whose sine is t: inverse of the projection
    theta = np.arcsin(np.clip((t - 0.5) * 2 * math.sin(tm), -1, 1))
    src = np.clip(((0.5 + theta / (2 * tm)) * w).astype(int), 0, w - 1)
    return Image.fromarray(a[:, src, :])


def _bernstein(t):
    mt = 1 - t
    return np.stack([mt ** 3, 3 * t * mt ** 2, 3 * t ** 2 * mt, t ** 3])


def _bernstein_d(t):
    mt = 1 - t
    return np.stack([-3 * mt ** 2, 3 * mt ** 2 - 6 * t * mt, 6 * t * mt - 3 * t ** 2, 3 * t ** 2])


def smart_object_mesh(so):
    """The 4x4 Bezier control points of a custom warp, or None when the smart object is placed flat."""
    w = so.warp or {}
    env = w.get(b"customEnvelopeWarp")
    if not env:
        return None
    style = getattr(w.get(b"warpStyle"), "enum", b"")
    if style not in (b"warpCustom", "warpCustom"):
        return None
    m = env[b"meshPoints"]
    xs, ys = list(m[b"Hrzn"].values), list(m[b"Vrtc"].values)
    if len(xs) != 16 or len(ys) != 16:
        return None
    return np.array(xs, float).reshape(4, 4), np.array(ys, float).reshape(4, 4)


def warp_to_canvas(art: Image.Image, quad, mesh, size) -> Image.Image:
    """Place `art` on a canvas of `size`: the smart object's Bezier warp (if any), then its perspective box.

    Photoshop applies the custom warp inside the smart object's frame and then maps the warped shape's bounding
    box onto the transform box; inverting that per pixel (Newton steps on the Bezier patch) keeps curved labels,
    cups and fabric folds on the object instead of a flat sticker on top of it.
    """
    W, H = size
    q = np.array(quad, float)
    if mesh is None:
        px, py = np.array([[0, 1, 2, 3]] * 4, float) / 3, np.array([[0] * 4, [1] * 4, [2] * 4, [3] * 4], float) / 3
    else:
        px, py = mesh
    # the bounding box of the warped patch, in the mesh's own frame, is what the transform box describes
    t = np.linspace(0, 1, 33)
    bu, bv = _bernstein(t), _bernstein(t)
    gx = np.einsum("iu,ij,jv->uv", bv, px, bu)
    gy = np.einsum("iu,ij,jv->uv", bv, py, bu)
    x0, x1, y0, y1 = gx.min(), gx.max(), gy.min(), gy.max()
    hm = homography([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], q)  # mesh frame -> canvas
    hinv = np.linalg.inv(hm)
    bx0, by0 = np.floor(q.min(0)).astype(int) - 2
    bx1, by1 = np.ceil(q.max(0)).astype(int) + 2
    bx0, by0, bx1, by1 = max(bx0, 0), max(by0, 0), min(bx1, W), min(by1, H)
    # (u, v) is smooth across the surface: solve it on a coarse grid and interpolate, sixteen times less work
    step = 4
    cx = bx0 + 0.5 + step * np.arange((bx1 - bx0 + step - 1) // step + 2)
    cy = by0 + 0.5 + step * np.arange((by1 - by0 + step - 1) // step + 2)
    X, Y = np.meshgrid(cx, cy)
    den = hinv[2, 0] * X + hinv[2, 1] * Y + hinv[2, 2]
    mx = ((hinv[0, 0] * X + hinv[0, 1] * Y + hinv[0, 2]) / den).ravel()
    my = ((hinv[1, 0] * X + hinv[1, 1] * Y + hinv[1, 2]) / den).ravel()
    # start from the bounding-box guess, then Newton on B(u, v) = (mx, my)
    u = (mx - x0) / max(x1 - x0, 1e-6)
    v = (my - y0) / max(y1 - y0, 1e-6)
    for _ in range(10):
        uc, vc = np.clip(u, -0.2, 1.2), np.clip(v, -0.2, 1.2)
        Bu, Bv, dBu, dBv = _bernstein(uc), _bernstein(vc), _bernstein_d(uc), _bernstein_d(vc)
        pxu, pyu = px @ Bu, py @ Bu        # (4, N): each row's curve at u
        pxd, pyd = px @ dBu, py @ dBu
        fx = (Bv * pxu).sum(0) - mx
        fy = (Bv * pyu).sum(0) - my
        xu, yu = (Bv * pxd).sum(0), (Bv * pyd).sum(0)
        xv, yv = (dBv * pxu).sum(0), (dBv * pyu).sum(0)
        det = xu * yv - xv * yu
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        du = (fx * yv - fy * xv) / det
        dv = (fy * xu - fx * yu) / det
        u, v = uc - du, vc - dv
        if float(np.abs(du).max(initial=0)) < 1e-5 and float(np.abs(dv).max(initial=0)) < 1e-5:
            break  # a flat placement converges in one step
    uv = np.dstack([u.reshape(X.shape), v.reshape(X.shape)]).astype(np.float32)
    fx_, fy_ = np.meshgrid((np.arange(bx0, bx1) + 0.5 - cx[0]) / step, (np.arange(by0, by1) + 0.5 - cy[0]) / step)
    x0i = np.clip(np.floor(fx_).astype(int), 0, uv.shape[1] - 2)
    y0i = np.clip(np.floor(fy_).astype(int), 0, uv.shape[0] - 2)
    tx, ty = (fx_ - x0i)[..., None], (fy_ - y0i)[..., None]
    fine = (uv[y0i, x0i] * (1 - tx) * (1 - ty) + uv[y0i, x0i + 1] * tx * (1 - ty)
            + uv[y0i + 1, x0i] * (1 - tx) * ty + uv[y0i + 1, x0i + 1] * tx * ty)
    u, v = fine[..., 0], fine[..., 1]
    a = np.asarray(art.convert("RGBA"), dtype=np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    ah, aw = a.shape[:2]
    samp = sample_bilinear(a, u * aw - 0.5, v * ah - 0.5)
    inside = (u >= -0.001) & (u <= 1.001) & (v >= -0.001) & (v <= 1.001)
    samp *= inside[..., None]
    alpha = samp[..., 3:4]
    rgb = np.where(alpha > 1e-4, samp[..., :3] / np.maximum(alpha, 1e-4), 0)
    out = np.zeros((H, W, 4), np.uint8)
    out[by0:by1, bx0:bx1] = (np.dstack([rgb, alpha]) * 255 + 0.5).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def guess_shows(name: str, sw: int, sh: int, group: str) -> str:
    n = name.lower()
    if re.search(r"screen|display|iphone|phone|app", n):
        return "app-screen" if sh > sw else "web-hero"
    if group == "digital":
        return "app-screen" if sh > sw else "web-hero"
    if group == "" and 1.45 <= sw / max(sh, 1) <= 1.9:
        group = "stationery"  # a PSD of unknown kind with a card-shaped smart object is most likely a card
    if group == "stationery":
        if "back" in n:
            return "card-back"
        if re.search(r"envelope|dl\b", n):
            return "envelope"
        if re.search(r"letter|a4|paper", n):
            return "letterhead"
        r = sw / max(sh, 1)
        if 1.4 <= r <= 1.9:
            return "card-front"
        if 0.6 <= r <= 0.8:
            return "letterhead"
        if r > 1.9:
            return "envelope"
    return "lockup"


def psd_surfaces(item, layers, extra):
    """Pair each print layer with what it shows: the item's own list first, then a guess from name and shape.

    `extra` are secondary print layers: a neck label gets the icon, anything else is hidden unless the item says.
    """
    spec = item.get("surfaces") or []
    out = []
    seen = {}
    secondary = {id(l) for l in extra}
    for i, layer in enumerate(list(layers) + list(extra)):
        so = layer.smart_object
        b = so.warp.get(b"bounds", {}) if so.warp else {}
        tb = list(so.transform_box)
        xs, ys = tb[0::2], tb[1::2]
        sw = int(b.get(b"Rght", max(xs) - min(xs)))
        sh = int(b.get(b"Btom", max(ys) - min(ys)))
        parent = getattr(getattr(layer, "parent", None), "name", "") or ""
        s = next((x for x in spec if (x.get("match") or x.get("group_match"))
                  and re.search(x.get("match", "."), layer.name, re.I)
                  and re.search(x.get("group_match", "."), parent, re.I)), None)
        if s is None and i < len(spec) and not spec[i].get("match") and id(layer) not in secondary:
            s = spec[i]
        s = dict(s or {})
        if s.get("skip"):
            s["shows"] = "none"
        if id(layer) in secondary and "shows" not in s:
            s.update({"shows": "icon", "fill": 0.28, "max_h": 0.6} if re.search(r"inside|label|tag|neck", layer.name,
                                                                                 re.I) else {"shows": "none"})
        group = item.get("group", "")
        shows = s.get("shows") or guess_shows(layer.name, sw, sh, group)
        if group == "apparel" and shows == "lockup" and id(layer) not in secondary:
            # a chest print sits high on the shirt, not in the middle of the smart object's tall canvas
            for k, v in (("anchor", [0.5, 0.25]), ("fill", 0.42), ("max_h", 0.2)):
                s.setdefault(k, v)
        # two card surfaces in one scene read as a front and a back
        if shows == "card-front" and seen.get("card-front") and "shows" not in s:
            shows = "card-back"
        seen[shows] = True
        s.update({"shows": shows, "aspect": sw / max(sh, 1), "layer": layer, "sw": sw, "sh": sh,
                  "quad": [(tb[0], tb[1]), (tb[2], tb[3]), (tb[4], tb[5]), (tb[6], tb[7])]})
        out.append(s)
    return out


def _treat(art: Image.Image, s) -> Image.Image:
    """Per-surface stand-ins for Photoshop effects psd-tools does not draw: a darker extrusion copy, a soft shadow."""
    if s.get("shade") is not None:
        a = np.asarray(art).astype(np.float32)
        a[..., :3] *= float(s["shade"])
        art = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    if s.get("blur"):
        from PIL import ImageFilter
        art = art.filter(ImageFilter.GaussianBlur(float(s["blur"])))
    if s.get("alpha") is not None:
        a = np.asarray(art).astype(np.float32)
        a[..., 3] *= float(s["alpha"])
        art = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    return art


def _set_fill(layer, rgb):
    """Change a colour-fill or shape layer's colour (a mug's glaze, a backdrop) to one of the brand's."""
    from psd_tools.constants import Tag
    data = layer.tagged_blocks.get_data(Tag.SOLID_COLOR_SHEET_SETTING)
    if data is None or b"Clr " not in data:
        return
    clr = data[b"Clr "]
    for key, v in zip((b"Rd  ", b"Grn ", b"Bl  "), rgb):
        if key in clr:
            clr[key] = type(clr[key])(float(v)) if not isinstance(clr[key], float) else float(v)


def _set_clipping(layer):
    try:
        layer.clipping = True
    except AttributeError:  # older psd-tools exposes it only on the record
        layer._record.clipping = 1


def render_psd(psd_path: Path, item, brand, logos, ident, out: Path, long_edge: int, quality: int):
    """Place the brand in every design smart object of one PSD and save the flattened result as JPEG.

    The layer handling (hide the authors' delete slide, read the transform box and smart-object bounds, clip to the
    smart object's mask, insert the design as a pixel layer above it) is adapted from build() in brand-studio's
    psd_mockup.py, MIT License, Copyright (c) 2026 Shadowtor.
    """
    psd = PSDImage.open(psd_path)
    for layer in psd.descendants():
        if HIDE_NAMES.search(layer.name) and layer.kind in ("pixel", "type", "smartobject", "shape"):
            layer.visible = False
    for pat in item.get("hide", []):
        for layer in psd.descendants():
            if re.search(pat, layer.name, re.I):
                layer.visible = False
    for pat, colour in (item.get("recolour") or {}).items():
        rgb = brand.palette.get(colour) or (hex_rgb(colour) if colour.startswith("#") else (255, 255, 255))
        for layer in psd.descendants():
            if layer.kind in ("solidcolorfill", "shape") and re.search(pat, layer.name, re.I):
                _set_fill(layer, rgb)
    if item.get("design"):
        psd._slm_design_pattern = item["design"]
    layers = find_design_layers(psd)
    if not layers:
        names = ", ".join(f"{l.kind}:{l.name!r}" for l in psd.descendants())
        raise RuntimeError(f"no design smart object found; layers: {names[:400]}")
    extra = other_print_layers(psd, layers)
    notes = []
    for s in psd_surfaces(item, layers, extra):
        layer, sw, sh, q = s["layer"], s["sw"], s["sh"], s["quad"]
        if s["shows"] == "none":
            layer.visible = False
            continue
        if s["shows"] in ("lockup", "icon", "panel"):
            # the saved preview shows the author's sample artwork, not the object, so it cannot tell the object's
            # colour; most mockup objects are light (a multiplied print only shows on light), dark ones say so
            mat = s.get("material") or item.get("material") or "#F2F2F2"
            s.setdefault("material_rgb", brand.palette.get(mat) or hex_rgb(mat))
        art = build_content(s, brand, logos, ident, sw)
        if art.size != (sw, sh):
            art = art.resize((sw, sh), Image.LANCZOS)
        if s.get("cylinder"):
            art = cylinder_map(art, float(s["cylinder"]))
        art = _treat(art, s)
        canvas = warp_to_canvas(art, q, smart_object_mesh(layer.smart_object), psd.size)
        if layer.has_mask() and not getattr(layer.mask, "disabled", False):
            m = layer.mask.topil()
            if m is not None:
                # outside its own box a mask shows its background colour, often white: filling with black there
                # would hide the whole design
                full = Image.new("L", psd.size, int(getattr(layer.mask, "background_color", 0) or 0))
                full.paste(m, (layer.mask.left, layer.mask.top))
                canvas.putalpha(ImageChops.multiply(canvas.getchannel("A"), full))
        new = PixelLayer.frompil(canvas, psd, name="svg-logo-maker design", top=0, left=0)
        new.blend_mode = layer.blend_mode
        new.opacity = layer.opacity
        if layer.clipping:
            # the smart object was clipped to the object's body (a cup, a bag): the design must be clipped the same
            _set_clipping(new)
        parent = layer.parent
        parent.insert(list(parent).index(layer) + 1, new)
        layer.visible = False
        notes.append(f"{layer.name}={s['shows']}")
    img = psd.composite(force=True).convert("RGB")
    if long_edge and max(img.size) > long_edge:
        k = long_edge / max(img.size)
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    img.save(out, quality=quality, optimize=True)
    return notes


# ---------------------------------------------------------------------------------------------------------------
# catalogue and the run

def load_catalogue():
    cat_path = SCENES / "catalogue.json"
    if not cat_path.exists():
        die(f"scene catalogue missing: {cat_path}")
    return json.loads(cat_path.read_text())


def load_scene(sid):
    p = SCENES / f"{sid}.json"
    if not p.exists():
        die(f"unknown scene '{sid}' (see --list)")
    sc = json.loads(p.read_text())
    for s in sc["surfaces"]:
        if "aspect" not in s:
            w, h = quad_size(s["quad"])
            s["aspect"] = w / h
    return sc


def all_scenes(cat):
    """Offline scenes and PSD items in one list, so one ranking picks across both."""
    out = [dict(s, kind="offline") for s in cat["scenes"]]
    for i, it in enumerate(load_psd_items()):
        if it.get("survey_error") or it.get("unusable"):
            continue  # unreachable at the last survey, or renders wrong (see the entry's reason); do not offer it
        out.append(dict(it, kind="psd", order=100 + i))
    return out


# sectors whose first impression is their paper: a business card may lead their gallery set
STATIONERY_LED = {"finance", "realestate"}


def load_tiers():
    p = SCENES / PSD_ITEMS
    data = json.loads(p.read_text()) if p.exists() else {}
    return data.get("universal_set", []), data.get("sector_sets", {})


def is_ready(s) -> bool:
    return s["kind"] == "offline" or (PSDImage is not None and bool(cached_psds(s)))


def pick_scenes(scenes, sector_cat, count, quick):
    """The sector's own objects first, then the universal set; returns (picks, note).

    Two tiers, from psd-items.json: `sector_sets` (3-5 objects a business of that sector really uses) and
    `universal_set` (pieces every brand has: card, stationery, tote, t-shirt, wall logo, phone, laptop, sign,
    notebook). The quick gallery set takes three sector objects, ready (cached or offline) and small ones first,
    because the person has not chosen a concept yet.
    """
    avail = {s["id"]: s for s in scenes}
    universal, sector_sets = load_tiers()
    sector = [avail[i] for i in sector_sets.get(sector_cat, []) if i in avail]
    uni = [avail[i] for i in universal if i in avail]
    uni += [s for s in scenes if s["kind"] == "offline" and s not in uni]
    note = ""
    if quick:
        # curated order first; every 100 MB still to download costs one place, a cached scene costs nothing
        pool = sorted(enumerate(sector),
                      key=lambda e: e[0] + (0 if is_ready(e[1]) else (e[1].get("size_mb") or 100) / 100))
        picks = [s for _, s in pool][:count]
        if len(picks) < count:
            fill = [s for s in sorted(uni, key=lambda s: (not is_ready(s), s.get("size_mb") or 0))
                    if s not in picks and (s["group"] != "stationery" or sector_cat in STATIONERY_LED)]
            note = (f"the {sector_cat} sector has {len(sector)} sector-tier scene(s) available; "
                    "filled from the universal set")
            picks += fill[:count - len(picks)]
        return picks, note
    # a single picture is of an object, unless paper is what the sector is known by
    paper_limit = 0 if count == 1 and sector_cat not in STATIONERY_LED else 2
    picks, paper = [], 0
    for s in sector:
        # at most two paper scenes even for paper-led sectors: the photo set is about objects
        if s["group"] == "stationery":
            if paper >= paper_limit:
                continue
            paper += 1
        picks.append(s)
    if len(sector) < 3:
        note = f"the {sector_cat} sector has {len(sector)} sector-tier scene(s); filled from the universal set"
    for s in uni:
        if len(picks) >= count:
            break
        if s in picks:
            continue
        # at most two paper scenes: cards and letterheads are the delivered kit, not the photo set's subject
        if s["group"] == "stationery":
            if paper >= paper_limit:
                continue
            paper += 1
        picks.append(s)
    return picks[:count], note


def render_offline(sid, brand, logos, ident, out_dir, long_edge, ss, quality, seed):
    sc = load_scene(sid)
    im = Image.open(SCENES / sc["image"]).convert("RGB")
    scale = 1.0
    if long_edge and max(im.size) > long_edge:
        scale = long_edge / max(im.size)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    rng = np.random.default_rng(seed)
    for surf in sc["surfaces"]:
        s = dict(surf)
        s["quad"] = [[x * scale, y * scale] for x, y in surf["quad"]]
        if "sag" in s:
            s["sag"] = s["sag"] * scale
        w, h = quad_size(s["quad"])
        px_w = int(min(2400, max(200, w * ss * 1.2)))
        content = build_content(s, brand, logos, ident, px_w)
        arr = place(arr, s, content, ss, rng)
    out = out_dir / f"{sid}.jpg"
    Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).save(out, quality=quality, optimize=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brand", help="brand.json (schema 1)")
    ap.add_argument("--lockup", help="lockup SVG or PNG (overrides brand.json)")
    ap.add_argument("--icon", help="icon SVG or PNG (default: the lockup)")
    ap.add_argument("--lockup-reversed", help="lockup for dark surfaces (default: the lockup in the paper colour)")
    ap.add_argument("--mono", help="the lockup in one ink with real holes, for surfaces that take one colour")
    ap.add_argument("--icon-mono", help="the icon in one ink with real holes, for surfaces that take one colour")
    ap.add_argument("--palette", help="ink=#..,paper=#..,accent=#.. (overrides brand.json)")
    ap.add_argument("--name", help="brand name for placeholder pieces")
    ap.add_argument("--sector", help="free-text sector, e.g. 'coffee roaster' (overrides brand.json)")
    ap.add_argument("--tagline", help="the line a screen or a shop window shows (overrides brand.json)")
    ap.add_argument("--lang", help="language of the words on a screen when there is no --brand, e.g. tr")
    ap.add_argument("--scenes", help="comma-separated scene ids (overrides --sector and --count)")
    ap.add_argument("--count", type=int, default=10, help="how many scenes to pick for the sector (default 10)")
    ap.add_argument("--quick", action="store_true", help="three gallery mockups per concept, cached scenes first")
    ap.add_argument("--allow-download", action="store_true",
                    help="download the PSDs the chosen scenes need (each zip is 20-300 MB; cached afterwards)")
    ap.add_argument("--psd", help="render a PSD you already have (its design smart objects get the brand)")
    ap.add_argument("--identity-dir", help="folder with business-card-front.png, business-card-back.png, "
                                           "letterhead.png, envelope.png (default: out/identity next to logos/)")
    ap.add_argument("--out", help="output folder for the JPEGs")
    ap.add_argument("--long-edge", type=int, help="output long edge in px (default 1600, quick 1100)")
    ap.add_argument("--quality", type=int, default=88)
    ap.add_argument("--list", action="store_true", help="list the scenes, their sectors and cache state, then exit")
    ap.add_argument("--scenes-dir", help="another scene folder (maintainers testing new scenes before commit)")
    ap.add_argument("--concepts", help="concepts.json: render each concept's set into <out>/<id>/ and record the "
                                       "images in the file's 'mockups' lists, for the gallery")
    a = ap.parse_args()
    global SCENES
    if a.scenes_dir:
        SCENES = Path(a.scenes_dir).resolve()

    cat = load_catalogue()
    if a.list:
        universal, sector_sets = load_tiers()
        for s in all_scenes(cat):
            tiers = (["universal"] if s["id"] in universal or s["kind"] == "offline" else []) + \
                [k for k, ids in sector_sets.items() if s["id"] in ids]
            if not tiers:
                continue  # catalogued but in no set: only reachable with --scenes
            state = "offline" if s["kind"] == "offline" else ("cached" if cached_psds(s) else
                                                             f"download {s.get('size_mb', '?')} MB")
            print(f"{s['id']:24} {s.get('source', 'offline'):15} {state:17} {s['title'][:34]:35} {','.join(tiers)}")
        print(f"cache: {cache_root()}")
        return
    if not a.out:
        die("--out is required")
    if a.concepts:
        run_concepts(a, cat)
        return
    run_one(a, cat, Brand.from_args(a), Path(a.out))


def run_concepts(a, cat):
    """One set per concept, so the person compares the concepts in the same scenes."""
    cpath = Path(a.concepts).resolve()
    data = json.loads(cpath.read_text())
    out_root = Path(a.out).resolve()
    brand_file = (cpath.parent / data["brand"]).resolve() if data.get("brand") else None
    for c in data.get("concepts", []):
        files = c.get("files") or {}
        pal = c.get("palette") or {}
        ca = argparse.Namespace(**vars(a))
        ca.brand = str(brand_file) if brand_file and brand_file.exists() else None
        ca.lockup = str((cpath.parent / files["lockup"]).resolve()) if files.get("lockup") else None
        ca.icon = str((cpath.parent / files["icon"]).resolve()) if files.get("icon") else None
        ca.lockup_reversed = (str((cpath.parent / files["lockup_reversed"]).resolve())
                              if files.get("lockup_reversed") else None)
        mono = files.get("mono") or files.get("mono_dark")
        ca.mono = str((cpath.parent / mono).resolve()) if mono else None
        ca.icon_mono = str((cpath.parent / files["icon_mono"]).resolve()) if files.get("icon_mono") else None
        ca.palette = ",".join(f"{k}={v}" for k, v in pal.items() if v) or a.palette
        if not ca.lockup and not ca.brand:
            print(f"  concept {c.get('id')}: no lockup file, skipped")
            continue
        out_dir = out_root / str(c["id"])
        print(f"concept {c['id']}")
        results = run_one(ca, cat, Brand.from_args(ca), out_dir)
        c["mockups"] = [os.path.relpath(r["file"], cpath.parent) for r in results]
    cpath.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"recorded the mockups in {cpath}")


def run_one(a, cat, brand, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ident_dir = Path(a.identity_dir).resolve() if a.identity_dir else None
    if ident_dir is None and a.brand:
        guess = Path(a.brand).resolve().parent.parent / "out" / "identity"
        ident_dir = guess if guess.exists() else None
    sector_cat = sector_category(brand.sector)
    scenes = all_scenes(cat)
    by_id = {s["id"]: s for s in scenes}
    if PSDImage is None:
        print(f"note: the photo mockups (PSD files) need psd-tools: bash {Path(__file__).resolve().parent}/setup.sh "
              "(or: python3 -m pip install 'psd-tools[composite]'); using the offline scenes only")
        scenes = [s for s in scenes if s["kind"] == "offline"]
    if a.psd:
        p = Path(a.psd).resolve()
        if not p.exists():
            die(f"PSD not found: {p}")
        picks = [{"id": "psd-" + re.sub(r"[^a-z0-9]+", "-", p.stem.lower()).strip("-"), "kind": "local",
                  "group": "", "path": p}]
    elif a.scenes:
        picks = []
        for sid in (x.strip() for x in a.scenes.split(",") if x.strip()):
            if sid not in by_id:
                die(f"unknown scene '{sid}' (see --list)")
            picks.append(by_id[sid])
    else:
        picks, note = pick_scenes(scenes, sector_cat, 3 if a.quick else a.count, a.quick)
        if note:
            print(f"note: {note}")
    # the licence forbids passing PSDs on, and each zip is large: nothing downloads unless the call says so
    need = [s for s in picks if s["kind"] == "psd" and not cached_psds(s)] if PSDImage is not None else []
    if need:
        mb = sum(s.get("size_mb") or 0 for s in need)
        sources = ", ".join(sorted({s.get("source", "mockups-design") for s in need}))
        print(f"{len(need)} chosen scene(s) need a download: {mb} MB in all, from {sources}; cached in "
              f"{cache_root()}: " + ", ".join(s["id"] for s in need))
    if need and not a.allow_download:
        print("  rerun with --allow-download to fetch them; rendering what is cached plus the offline scenes now")
        wanted = len(picks)
        picks = [s for s in picks if s not in need]
        for s in scenes:
            if len(picks) >= wanted:
                break
            if s["kind"] == "offline" and s not in picks:
                picks.append(s)
    if PSDImage is None:
        picks = [s for s in picks if s["kind"] not in ("psd", "local")] or scenes[:3]
    long_edge = a.long_edge or (1100 if a.quick else 1600)
    ss = 1 if a.quick else 2
    results, failed = [], []
    with tempfile.TemporaryDirectory() as td:
        rast = Rasteriser(Path(td))
        logos = LogoSet(brand, rast)
        ident = Identity(brand, logos, ident_dir)
        t_all = time.time()
        for i, s in enumerate(picks):
            t0 = time.time()
            try:
                if s["kind"] == "offline":
                    out = render_offline(s["id"], brand, logos, ident, out_dir, long_edge, ss, a.quality, i + 1)
                    note = ""
                else:
                    if s["kind"] == "local":
                        path = s["path"]
                    else:
                        if not cached_psds(s):
                            if not a.allow_download:  # the cache changed since the check: still no consent
                                raise RuntimeError("not cached any more; rerun with --allow-download")
                            print(f"  downloading {s['id']} ({s.get('size_mb', '?')} MB)...", flush=True)
                            fetch_item(s)
                        files = cached_psds(s)
                        path = files[min(max(1, int(s.get("psd", 1))), len(files)) - 1]
                    out = out_dir / f"{s['id']}.jpg"
                    note = ", ".join(render_psd(path, s, brand, logos, ident, out, long_edge, a.quality))
            except Exception as e:  # one broken PSD or network error costs one scene, not the set
                failed.append(s["id"])
                print(f"  {s['id']:28} FAILED: {e}")
                continue
            dt_ = time.time() - t0
            results.append({"scene": s["id"], "file": str(out), "seconds": round(dt_, 2)})
            print(f"  {out.name:28} {dt_:5.2f} s  {note}")
    total = time.time() - t_all
    print(f"{len(results)} mockups in {total:.1f} s (sector: {brand.sector or '-'} -> {sector_cat})")
    for n in brand.notes:
        print(f"note: {n}")
    if ident.placeholders:
        print("note: drew placeholder " + ", ".join(sorted(ident.placeholders)) +
              (f" (not found in {ident_dir})" if ident_dir else " (no --identity-dir)"))
    (out_dir / "mockups.json").write_text(json.dumps({"sector": sector_cat, "mockups": results, "failed": failed},
                                                     indent=1) + "\n")
    return results


if __name__ == "__main__":
    main()
