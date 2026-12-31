#!/usr/bin/env python3
"""Render a corporate identity set from brand.json.

    identity.py --brand logos/brand.json --out out/identity
    identity.py --brand logos/brand.json --out out/identity --only card,social --layout b

Pieces (names for --only): card, letterhead, envelope, signature, pattern,
social, guidelines, series. Optional, only when named: spot-uv.

  business-card-front.{pdf,png}, business-card-back.{pdf,png}
      PDF: trim + bleed (3 mm iso, 0.125 in us) + crop marks, one side per file.
      PNG: the trimmed piece, flat, about 1200 px wide, at the piece's own ratio.
  letterhead.{pdf,png}, letterhead-continuation.png, letterhead-print.pdf
      letterhead.pdf is a blank two-page template at trim size (page 1, then the
      continuation page) for office printing; letterhead-print.pdf adds bleed and
      crop marks for a print shop. The PNG carries a sample letter, because it is
      what mockups print onto paper.
  envelope.{pdf,png}            DL (iso) or #10 (us), at trim size.
  email-signature.html          table layout, inline styles, hosted images.
  email-signature-logo.png, email-signature-icon.png, email-signature.png (preview)
  social/avatar.png, x-header.png, linkedin-cover.png, og-image.png,
         instagram-post.png, slide-title.png, github-preview.png
  social/UPLOAD.txt             where each social image is uploaded
  pattern/pattern-{paper,ink,accent}.{svg,png}   one seamless tile each
  brand-guidelines.{html,pdf}
  social/series-1..5.png        five 4:5 frames to post as one carousel; the last
      one is a photo from ../mockups (or --series-photo), else the business card
  spot-uv/                      (optional) a card back with a large mark in clear gloss
      business-card-back-spot-uv.{pdf,png}           the inks
      business-card-back-spot-uv-varnish.{pdf,png}   the varnish separation: black is varnish,
          the same page, bleed and marks, converted to 100 % K by Ghostscript
      business-card-back-spot-uv-gloss.png, -scene.jpg   the card in light
      PRINTER.txt                   what to tell the print shop

Layouts: `a` is restrained (paper grounds, the lockup carries the piece);
`b` is bolder (full-bleed brand colour, a large cropped mark).

It renders through scripts/browser.py, so it needs a Chromium-family browser.
Clear space and minimum size come from the logo's visible bounds, measured by
rasterising the SVG (resvg, rsvg-convert or Inkscape); without one of those it
falls back to the viewBox and says so. CMYK values come from gamut.py when
transicc is installed, otherwise they are labelled approximate.

What it does not do: it does not draw or change the logo, outline type, make a
PDF/X with TrimBox/BleedBox (Chromium cannot), or host the signature images.
"""
from __future__ import annotations

import argparse
import colorsys
import copy
import datetime as _dt
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import browser  # noqa: E402
import contrast as _contrast  # noqa: E402
import kit_text  # noqa: E402
import variants as _variants  # noqa: E402

ASSETS = HERE.parent / "assets" / "identity"
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
KEEP_NS = {SVG_NS, XLINK_NS, "http://www.w3.org/XML/1998/namespace"}
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

PIECES = ("card", "letterhead", "envelope", "signature", "pattern", "social", "guidelines", "series")
OPTIONAL = ("spot-uv",)  # rendered only when --only names them
MM_PER_IN = 25.4
PX_PER_MM = 96 / MM_PER_IN

# Trim sizes in mm. us values are the inch standards converted, not rounded.
PAPER = {
    "iso": {"card": (85, 55), "letter": (210, 297), "envelope": (220, 110), "bleed": 3.0,
            "card_name": "85 x 55 mm", "letter_name": "A4", "envelope_name": "DL",
            "guide": (297, 210)},
    "us": {"card": (88.9, 50.8), "letter": (215.9, 279.4), "envelope": (241.3, 104.775),
           "bleed": 3.175, "card_name": "3.5 x 2 in", "letter_name": "US Letter",
           "envelope_name": "#10", "guide": (279.4, 215.9)},
}
SOCIAL = {  # px; sources are cited in references/identity.md
    "avatar": (800, 800), "x-header": (1500, 500), "linkedin-cover": (1584, 396),
    "og-image": (1200, 630), "instagram-post": (1080, 1080), "slide-title": (1920, 1080),
    "github-preview": (1280, 640),
}
SERIES = (1080, 1350)
TILT, VERTICAL = -15, -90  # the two angles the guidelines allow besides upright, in SVG degrees
SYSTEM_SANS = ('"Helvetica Neue", Helvetica, "Segoe UI", Roboto, "Noto Sans", '
               '"Liberation Sans", Arial, sans-serif')

notes: list[str] = []


def note(msg: str) -> None:
    if msg not in notes:
        notes.append(msg)
        print(f"  NOTE  {msg}")


# ---------------------------------------------------------------- colour

def rgb(hexstr: str) -> tuple[int, int, int]:
    c = _contrast.parse_colour(hexstr)
    if c is None:
        raise SystemExit(f"brand.json: {hexstr!r} is not a colour; use #RRGGBB")
    return c


def hexof(c) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a: str, b: str, t: float) -> str:
    """t=0 gives a, t=1 gives b."""
    ca, cb = rgb(a), rgb(b)
    return hexof([x + (y - x) * t for x, y in zip(ca, cb)])


def ratio(a: str, b: str) -> float:
    return _contrast.contrast(rgb(a), rgb(b))


def mix_to_contrast(a: str, b: str, bg: str, target: float) -> str:
    """The colour on the a-to-b line closest to b that still clears `target`
    against bg: a muted text colour that stays readable."""
    best = a
    for i in range(0, 101):
        c = mix(a, b, i / 100)
        if ratio(c, bg) >= target:
            best = c
        else:
            break
    return best


def rotate_hue(h: str, deg: float) -> str:
    r, g, b = (v / 255 for v in rgb(h))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    hh = (hh + deg / 360) % 1
    ss = max(ss, 0.45)
    ll = min(max(ll, 0.35), 0.6)
    return hexof([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)])


# ---------------------------------------------------------------- brand

def load_brand(path: Path) -> dict:
    try:
        b = json.loads(path.read_text())
    except FileNotFoundError:
        raise SystemExit(f"no brand file at {path}; write logos/brand.json first (see BUILD schema 1)")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path} is not valid JSON: {e}")
    base = path.parent
    if not isinstance(b.get("name"), str) or not b["name"].strip():
        raise SystemExit("brand.json name is missing; the brand's name is required (it labels every piece)")
    pal = b.get("palette") or {}
    for k in ("ink", "paper", "accent"):
        if k not in pal:
            raise SystemExit(f"brand.json palette.{k} is missing; ink, paper and accent are required")
    b["palette"] = pal = clean_palette(pal)
    if not pal.get("accent2"):
        note("palette.accent2 missing: the guidelines show three colours, and secondary "
             "accents fall back to tints of the accent")
    logo = {}
    for k, v in (b.get("logo") or {}).items():
        if v:
            p = (base / v).resolve()
            if p.exists():
                logo[k] = p
            else:
                note(f"logo.{k} points at {p}, which does not exist; ignored")
    if "lockup" not in logo:
        raise SystemExit("brand.json logo.lockup is missing or does not exist; it is the one logo "
                         "file this script cannot derive")
    b["_logo"] = logo
    b["_base"] = base
    b["paper_standard"] = b.get("paper_standard", "iso") if b.get("paper_standard") in ("iso", "us") else "iso"
    b.setdefault("contact", {})
    b.setdefault("tagline", "")
    check_secondary_taglines(b)
    b.setdefault("sector", "")
    b["_story"] = check_story(b.get("story"))
    b["_minimum"] = check_minimum(b.get("minimum"))
    b["_texts"], said = kit_text.load(b)
    for msg in said:
        note(msg)
    return b


def clean_palette(pal: dict) -> dict:
    """Every colour as #RRGGBB: the values go into the CSS of pages a browser opens with file access."""
    return {k: hexof(rgb(str(v))) for k, v in pal.items() if v}


FAMILY_UNSAFE = set("\"'<>{};\\")


TAGLINES_MAX = 3  # secondary lines the guidelines' tagline page holds beside the primary


def check_secondary_taglines(b: dict) -> None:
    """`tagline` is the primary line every piece prints; `secondary_taglines` are the other kept lines."""
    more = b.get("secondary_taglines")
    if more is None:
        return
    if not isinstance(more, list) or not all(isinstance(x, dict) and isinstance(x.get("text"), str) and x["text"].strip()
                                             for x in more):
        raise SystemExit('brand.json secondary_taglines is a list of {"text": "...", "use": "..."}')
    if not str(b.get("tagline") or "").strip():
        raise SystemExit("brand.json has secondary_taglines but no tagline; name the primary one in tagline")
    if len(more) > TAGLINES_MAX:
        raise SystemExit(f"brand.json has {len(more)} secondary_taglines; the guidelines page holds three")


# What one landscape page holds at the template's type sizes; the page would cut the rest off.
STORY_MAX = {"idea": 120, "parts": 6, "part": 40, "says": 120}
STORY_PART = '{"part": "...", "says": "...", "show": ["icon", [x, y, width, height]]}'


def is_place(p) -> bool:
    """A group id, or a rectangle in the lockup's viewBox units."""
    if isinstance(p, str):
        return bool(p)
    return isinstance(p, list) and len(p) == 4 and all(
        isinstance(n, (int, float)) and not isinstance(n, bool) for n in p) and p[2] > 0 and p[3] > 0


def check_story(story) -> dict | None:
    """brand.json's optional story, or None when there is nothing to print."""
    if not story:
        return None
    if not isinstance(story, dict) or not isinstance(story.get("idea"), str) or not story["idea"].strip():
        raise SystemExit("brand.json story needs an idea: one sentence, as text")
    parts = story.get("parts") or []
    if not isinstance(parts, list) or not all(
            isinstance(p, dict) and all(isinstance(p.get(k), str) and p[k].strip() for k in ("part", "says"))
            and isinstance(p.get("show"), list) and p["show"] and all(is_place(s) for s in p["show"])
            for p in parts):
        raise SystemExit(f"brand.json story.parts must be a list of {STORY_PART}")
    long = [f"story.idea has {len(story['idea'])} characters"] if len(story["idea"]) > STORY_MAX["idea"] else []
    long += [f"story.parts {p['part'][:20]!r}: {k} has {len(p[k])} characters"
             for p in parts for k in ("part", "says") if len(p[k]) > STORY_MAX[k]]
    if len(parts) > STORY_MAX["parts"]:
        long.append(f"story.parts has {len(parts)} entries")
    if long:
        raise SystemExit("brand.json story does not fit its page: " + "; ".join(long) + ". The limits are "
                         + ", ".join(f"{k} {v}" for k, v in STORY_MAX.items()))
    return {"idea": story["idea"], "parts": parts}


MINIMUM_KEYS = ("logo_px", "logo_mm", "mark_px", "mark_mm")


def check_minimum(minimum) -> dict | None:
    """brand.json's optional own minimum sizes, for a thin part the derived rule cannot see."""
    if not minimum:
        return None
    if not isinstance(minimum, dict) or not all(
            isinstance(minimum.get(k), (int, float)) and not isinstance(minimum.get(k), bool) and minimum[k] > 0
            for k in MINIMUM_KEYS) or not isinstance(minimum.get("why"), str) or not minimum["why"].strip():
        raise SystemExit("brand.json minimum needs logo_px, logo_mm, mark_px and mark_mm as positive numbers, "
                         "and why: the part of the drawing that sets them")
    return minimum


# ---------------------------------------------------------------- fonts

def font_setup(b: dict, html_dir: Path, embed_abs: bool = False) -> tuple[str, dict]:
    """@font-face rules plus the family stacks.

    A missing file is not an error: the family name is still tried as an
    installed font, then a system stack, and the substitution is reported,
    because type silently changing between proof and print is the failure
    worth hearing about."""
    rules, fam = [], {}
    types = b.get("type") or {}
    for role in ("display", "text"):
        t = types.get(role) or types.get("text" if role == "display" else "display") or {}
        family = t.get("family") or ""
        if FAMILY_UNSAFE & set(str(family)):
            # the family name is written into the CSS of every page; these characters would end it
            raise SystemExit(f"brand.json type.{role}.family {family!r} has a character a font name does not need")
        weight = int(t.get("weight") or (700 if role == "display" else 400))
        f = t.get("file")
        alias = f"Brand{role.title()}"
        stack = []
        if f and (b["_base"] / f).exists():
            p = (b["_base"] / f).resolve()
            url = p.as_uri() if embed_abs else os.path.relpath(p, html_dir)
            fmt = {"ttf": "truetype", "otf": "opentype", "woff2": "woff2", "woff": "woff"}.get(
                p.suffix.lower().lstrip("."), "truetype")
            rules.append(f'@font-face{{font-family:"{alias}";src:url("{url}") format("{fmt}");'
                         f'font-weight:{weight};font-style:normal;font-display:block}}')
            stack.append(f'"{alias}"')
        else:
            if f:
                note(f"type.{role}.file {f} not found; using the installed family or a system font")
            installed = font_installed(family) if family else False
            if family and installed is None:
                note(f'type.{role} "{family}" has no file and fontconfig is missing, so whether it is '
                     "installed is unknown; if it is not, the system sans stands in")
            elif family and not installed:
                note(f'type.{role} "{family}" has no file and is not installed here; the pieces '
                     f"fall back to the system sans ({SYSTEM_SANS.split(',')[0]} or the next found)")
            elif family and not f:
                note(f'type.{role} "{family}" has no file; using the copy installed on this machine')
        if family:
            stack.append(f'"{family}"')
        fam[role] = (", ".join(stack + [SYSTEM_SANS]), weight, family or "system sans")
    return "\n".join(rules), fam


def font_installed(family: str) -> bool | None:
    """None when fontconfig is missing and the answer is unknown."""
    if not shutil.which("fc-list"):
        return None
    out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    return any(family.lower() == n.strip().lower() for line in out.splitlines() for n in line.split(","))


# ---------------------------------------------------------------- svg

def parse_svg(path: Path) -> ET.Element:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        raise SystemExit(f"{path} is not valid SVG/XML: {e}")
    clean(root)
    # Shapes without a fill render black; make that explicit so recolouring reaches them.
    return _variants.with_implicit_fill(root)


# Only drawing elements reach a page; anything else (script, foreignObject, a,
# animation, image, iframe, in any letter case) is dropped with its children.
SAFE_TAGS = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
             "defs", "lineargradient", "radialgradient", "stop", "clippath", "mask", "use",
             "symbol", "style", "text", "tspan"}


CSS_FUNCTIONS = {"rgb", "rgba", "hsl", "hsla", "var", "calc", "url",
                 # transform="matrix(...)" places a group: dropping it moves the icon onto the name
                 "matrix", "translate", "translatex", "translatey", "scale", "scalex", "scaley", "rotate", "skewx",
                 "skewy"}
# Every page the browser renders from these templates carries this policy.
CSP_META = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
            'style-src \'unsafe-inline\'; img-src file: data:; font-src file: data:">')


def _fetches(css: str) -> bool:
    """True unless CSS is plain presentation: colours, transforms, var(), calc() and url(#local-id) only.

    An allowlist, because the fetching forms keep growing (image-set, cross-fade,
    src(), escapes, quoted strings); a logo's CSS never needs them.
    """
    flat = re.sub(r"\s", "", css.lower())
    if any(c in flat for c in ("\\", "'", '"', "@")):
        return True
    if any(f not in CSS_FUNCTIONS for f in re.findall(r"([a-z0-9_-]+)\(", flat)):
        return True
    return any(not m.startswith("#") for m in re.findall(r"url\(([^)]*)\)", flat))


def clean(el: ET.Element) -> None:
    """Drop editor namespaces and metadata, and everything that could run or fetch.

    The logo may be the person's own file and is inlined into pages that a
    headless browser renders with file access, so a script or an external
    reference in it must never reach the page. Names are compared in lower
    case, because the HTML parser reads <SCRIPT> as <script>.
    """
    for child in list(el):
        ns = child.tag[1:].split("}")[0] if child.tag.startswith("{") else SVG_NS
        local = child.tag.split("}")[-1].lower()
        if ns not in KEEP_NS or local not in SAFE_TAGS or (
                local == "style" and (len(child) or _fetches("".join(child.itertext())))):
            el.remove(child)
            continue
        clean(child)
    for k in list(el.attrib):
        local = k.split("}")[-1].lower()
        value = el.attrib[k]
        if k.startswith("{") and k[1:].split("}")[0] not in KEEP_NS:
            del el.attrib[k]
        elif local.startswith("on"):
            del el.attrib[k]
        elif local == "href" and not value.strip().startswith("#"):
            # only same-document references (gradients, <use> of a local id) survive
            del el.attrib[k]
        elif _fetches(value):
            del el.attrib[k]


def viewbox(root: ET.Element) -> tuple[float, float, float, float]:
    vb = _variants.viewbox(root)
    if vb:
        return tuple(vb)
    w = float(re.sub(r"[^\d.]", "", root.get("width", "100")) or 100)
    h = float(re.sub(r"[^\d.]", "", root.get("height", "100")) or 100)
    return (0.0, 0.0, w, h)


def tostring(root: ET.Element) -> str:
    return ET.tostring(root, encoding="unicode")


def find_id(root: ET.Element, ident: str):
    for el in root.iter():
        if el.get("id") == ident:
            return el
    return None


def only_group(root: ET.Element, ident: str):
    """A copy with everything but the element `ident` hidden."""
    out = copy.deepcopy(root)
    target = find_id(out, ident)
    if target is None:
        return None
    parents = {c: p for p in out.iter() for c in p}
    path, n = [], target
    while n is not None:
        path.append(n)
        n = parents.get(n)
    for node in path[1:]:
        for child in node:
            local = child.tag.split("}")[-1]
            if child not in path and local not in ("defs", "style", "linearGradient",
                                                   "radialGradient", "clipPath", "mask"):
                child.set("display", "none")
    return out


# A colour no logo uses, so the browser fallback can tell drawing from ground.
KEY = (255, 0, 255)


def _rasterise(svg_text: str, width: int, aspect: float | None = None) -> bytes | None:
    """PNG bytes of the SVG. With `aspect`, falls back to the browser on a
    keyed ground when no SVG rasteriser is installed: measuring must not
    depend on an optional tool when a required one can do it."""
    with tempfile.TemporaryDirectory(prefix="slm-id-") as d:
        src, out = Path(d, "m.svg"), Path(d, "m.png")
        src.write_text(svg_text)
        if shutil.which("resvg"):
            cmd = ["resvg", str(src), str(out), "--width", str(width)]
        elif shutil.which("rsvg-convert"):
            cmd = ["rsvg-convert", "-w", str(width), str(src), "-o", str(out)]
        elif shutil.which("inkscape"):
            cmd = ["inkscape", "--export-type=png", f"--export-filename={out}", "-w", str(width), str(src)]
        elif aspect:
            h = max(1, round(width / aspect))
            page_ = Path(d, "m.html")
            page_.write_text(f'<!doctype html><body style="margin:0;background:#{KEY[0]:02x}{KEY[1]:02x}{KEY[2]:02x}">'
                             f'<img src="{src.as_uri()}" style="display:block;width:{width}px;height:{h}px"></body>')
            try:
                browser.screenshot(page_, out, width, h)
            except RuntimeError:
                return None
            return out.read_bytes() if out.exists() else None
        else:
            return None
        subprocess.run(cmd, capture_output=True, timeout=60)
        return out.read_bytes() if out.exists() else None


def _png_alpha_bbox(data: bytes):
    """Bounding box of drawn pixels in an 8-bit PNG: non-transparent where
    there is alpha, not the KEY colour where there is not (browser fallback).

    Written against the stdlib so measuring needs no Pillow."""
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n, = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    if not w or depth != 8 or ctype not in (2, 4, 6) or interlace:
        return None
    bpp = {6: 4, 4: 2, 2: 3}[ctype]
    raw = zlib.decompress(idat)
    stride = w * bpp
    prev = bytearray(stride)
    x0, y0, x1, y1 = w, h, -1, -1
    i = 0
    for y in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if f == 1:
            for k in range(bpp, stride):
                line[k] = (line[k] + line[k - bpp]) & 255
        elif f == 2:
            for k in range(stride):
                line[k] = (line[k] + prev[k]) & 255
        elif f == 3:
            for k in range(stride):
                left = line[k - bpp] if k >= bpp else 0
                line[k] = (line[k] + ((left + prev[k]) >> 1)) & 255
        elif f == 4:
            for k in range(stride):
                a = line[k - bpp] if k >= bpp else 0
                b_, c = prev[k], prev[k - bpp] if k >= bpp else 0
                p = a + b_ - c
                pa, pb, pc = abs(p - a), abs(p - b_), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b_ if pb <= pc else c)
                line[k] = (line[k] + pr) & 255
        if ctype == 2:
            drawn = [abs(line[k] - KEY[0]) + abs(line[k + 1] - KEY[1]) + abs(line[k + 2] - KEY[2]) > 60
                     for k in range(0, stride, 3)]
        else:
            drawn = [v > 8 for v in line[bpp - 1::bpp]]
        if any(drawn):
            xs = [k for k, v in enumerate(drawn) if v]
            x0, x1 = min(x0, xs[0]), max(x1, xs[-1])
            y0 = min(y0, y)
            y1 = y
        prev = line
    if x1 < 0:
        return None
    return x0, y0, x1 + 1, y1 + 1, w, h


def measure(root: ET.Element):
    """Visible bounds in viewBox units, or None when nothing can rasterise."""
    vb = viewbox(root)
    width = 900
    box = _png_alpha_bbox(_rasterise(tostring(root), width, aspect=vb[2] / vb[3]) or b"")
    if not box:
        return None
    x0, y0, x1, y1, pw, ph = box
    sx, sy = vb[2] / pw, vb[3] / ph
    return (vb[0] + x0 * sx, vb[1] + y0 * sy, (x1 - x0) * sx, (y1 - y0) * sy)


def recolour(root: ET.Element, mapping: dict[str, str]) -> ET.Element:
    """Swap exact colours, leave the rest: ink becomes paper, accent stays."""
    out = copy.deepcopy(root)
    low = {k.lower(): v for k, v in mapping.items()}

    def swap(v):
        return low.get(v.strip().lower(), v) if v else v
    for el in out.iter():
        for a in ("fill", "stroke", "stop-color"):
            if el.get(a):
                el.set(a, swap(el.get(a)))
        st = el.get("style")
        if st:
            el.set("style", re.sub(r"(fill|stroke|stop-color)\s*:\s*([^;]+)",
                                   lambda m: f"{m.group(1)}:{swap(m.group(2))}", st))
    return out


def svg_colours(root: ET.Element) -> set[str]:
    found = set()
    for el in root.iter():
        for a in ("fill", "stroke", "stop-color"):
            c = _contrast.parse_colour(el.get(a))
            if c:
                found.add(hexof(c))
        for m in re.finditer(r"(?:fill|stroke|stop-color)\s*:\s*([^;]+)", el.get("style") or ""):
            c = _contrast.parse_colour(m.group(1))
            if c:
                found.add(hexof(c))
    return found


GRADIENTS = {"lineargradient", "radialgradient"}
URL = re.compile(r"url\(\s*#([^)\s]+)\s*\)")


def gradient_stops(root: ET.Element) -> dict[str, list[str]]:
    """Each gradient's stop colours, following href to the gradient that holds the stops (as Inkscape writes them)."""
    grads = {el.get("id"): el for el in root.iter() if el.tag.split("}")[-1].lower() in GRADIENTS and el.get("id")}

    def stops(g, seen=()):
        own = []
        for st in g:
            if st.tag.split("}")[-1].lower() == "stop":
                m = re.search(r"stop-color\s*:\s*([^;]+)", st.get("style") or "")
                c = _contrast.parse_colour(m.group(1) if m else st.get("stop-color") or "#000000")
                if c:
                    own.append(hexof(c))
        ref = (g.get(f"{{{XLINK_NS}}}href") or g.get("href") or "").lstrip("#")
        if not own and ref in grads and ref not in seen:
            return stops(grads[ref], (*seen, ref))
        return own
    return {k: stops(g) for k, g in grads.items()}


def has_gradient(root: ET.Element) -> bool:
    used = gradient_stops(root)
    return any(m in used for el in root.iter() for v in (el.get("fill"), el.get("stroke"), el.get("style"))
               if v for m in URL.findall(v))


def flat(root: ET.Element, ground: str = "#FFFFFF") -> ET.Element:
    """The drawing without gradients, for print: each gradient part takes the one stop of its own gradient that reads
    best on `ground`, so the flat master shows only colours the person chose."""
    out = copy.deepcopy(root)
    stops = gradient_stops(out)

    def pick(v: str) -> str:
        def one(m):
            cols = stops.get(m.group(1))
            return max(cols, key=lambda c: ratio(c, ground)) if cols else m.group(0)
        return URL.sub(one, v)
    for el in out.iter():
        for a in ("fill", "stroke", "style"):
            if el.get(a) and "url(" in el.get(a):
                el.set(a, pick(el.get(a)))
    used = {m for el in out.iter() for v in el.attrib.values() for m in URL.findall(v)}
    for parent in list(out.iter()):
        for child in list(parent):
            if child.tag.split("}")[-1].lower() in GRADIENTS and child.get("id") not in used:
                parent.remove(child)  # a gradient nothing paints with any more would still be shipped
    return out


class Mark:
    """One logo drawing plus its measured visible bounds."""

    def __init__(self, root: ET.Element, label: str, bbox=None):
        self.root, self.label = root, label
        self.vb = viewbox(root)
        found = bbox or measure(root)
        self.measured = found is not None
        self.box = found or self.vb
        self.aspect = self.box[2] / self.box[3] if self.box[3] else 1.0

    def variant(self, root: ET.Element, label: str) -> "Mark":
        return Mark(root, label, bbox=self.box)

    def svg(self, w: float | None = None, h: float | None = None, unit: str = "mm",
            cls: str = "", style: str = "", pad: float = 0.0, stretch: float = 1.0) -> str:
        """Inline SVG cropped to the visible bounds. Ids are prefixed per call
        because two inline copies of one logo in a page would share ids, and a
        recoloured gradient would then paint the other copy."""
        global _uid
        _uid += 1
        r = copy.deepcopy(self.root)
        pre = f"m{_uid}-"
        ids = {el.get("id") for el in r.iter() if el.get("id")}
        for el in r.iter():
            if el.get("id"):
                el.set("id", pre + el.get("id"))
            for k, v in list(el.attrib.items()):
                if "url(#" in v:
                    el.set(k, re.sub(r"url\(#([^)]+)\)",
                                     lambda m: f"url(#{pre}{m.group(1)})" if m.group(1) in ids else m.group(0), v))
                if k in (f"{{{XLINK_NS}}}href", "href") and v.startswith("#") and v[1:] in ids:
                    el.set(k, "#" + pre + v[1:])
        x, y, bw, bh = self.box
        px, py = bw * pad, bh * pad
        r.set("viewBox", f"{x - px:.3f} {y - py:.3f} {bw + 2 * px:.3f} {bh + 2 * py:.3f}")
        for k in ("width", "height", "x", "y", "id"):
            r.attrib.pop(k, None)
        ar = (bw + 2 * px) / (bh + 2 * py)
        if w is None and h is None:
            h = 10
        if w is None:
            w = h * ar * stretch
        if h is None:
            h = w / ar / stretch
        r.set("preserveAspectRatio", "none" if stretch != 1.0 else "xMidYMid meet")
        r.set("style", f"width:{w:.3f}{unit};height:{h:.3f}{unit};display:block;{style}")
        if cls:
            r.set("class", cls)
        r.set("aria-label", self.label)
        r.set("role", "img")
        return tostring(r)

    def fit(self, max_w: float, max_h: float, area: float | None = None) -> tuple[float, float]:
        """Size inside a box, optionally capped by area so a long lockup and a
        compact one carry the same visual weight on the same piece."""
        w = max_w
        h = w / self.aspect
        if h > max_h:
            h, w = max_h, max_h * self.aspect
        if area and w * h > area:
            k = math.sqrt(area / (w * h))
            w, h = w * k, h * k
        return w, h


_uid = 0


def build_marks(b: dict) -> dict:
    pal = b["palette"]
    ink, paper, accent = pal["ink"], pal["paper"], pal["accent"]
    L = b["_logo"]
    lock_root = parse_svg(L["lockup"])
    lockup = Mark(lock_root, b["name"])
    if not lockup.measured:
        note("nothing could rasterise the logo, so clear space and minimum size use the "
             "viewBox, which may include padding")

    # where the icon sits inside the lockup, for clear space and min size
    icon_in_lock, word_in_lock = None, None
    g = only_group(lock_root, "icon")
    if g is not None:
        icon_in_lock = measure(g)
    g = only_group(lock_root, "wordmark")
    if g is not None:
        word_in_lock = measure(g)
    # a small line under the name (tagline, descriptor) is the first thing to vanish
    g = only_group(lock_root, "descriptor")
    desc_in_lock = measure(g) if g is not None else None
    if icon_in_lock is None:
        note('the lockup has no measurable <g id="icon">; clear space is derived from the '
             "lockup height instead of the mark")

    if "icon" in L:
        icon = Mark(parse_svg(L["icon"]), b["name"])
    elif icon_in_lock:
        icon = Mark(only_group(lock_root, "icon"), b["name"], bbox=icon_in_lock)
        note("logo.icon missing: the icon is cut from the lockup's icon group")
    else:
        icon = lockup
        note("logo.icon missing and no icon group: square pieces use the lockup")

    def given(key: str, like: Mark) -> Mark:
        """A supplied file keeps its own measurement unless it shares the original's viewBox."""
        mark = Mark(parse_svg(L[key]), b["name"])
        if mark.vb == like.vb:
            mark.box, mark.aspect = like.box, like.aspect
        return mark

    def one_ink(mark: Mark, key: str, what: str) -> Mark:
        """The mark's shape for every one-colour version: its own one-ink drawing, or the coloured one when no part
        of it is set apart by colour alone."""
        if key in L:
            return given(key, mark)
        try:
            from regions import ONE_INK_HELP, one_ink_losses
        except ImportError:
            note(f"logo.{key} missing and numpy is not installed: the one-colour {what} was not checked for parts "
                 f"that only colour sets apart")
            return mark
        if one_ink_losses(tostring(mark.root)):
            raise SystemExit(f"brand.json logo.{key} is missing, and the {what} has parts told apart by colour alone, "
                             f"which one ink would melt together; {ONE_INK_HELP}")
        return mark

    def painted(shape: Mark, colour: str) -> Mark:
        return shape.variant(_variants.monochrome(shape.root, colour), b["name"])

    lock_one, icon_one = one_ink(lockup, "mono_dark", "lockup"), one_ink(icon, "icon_mono", "icon")

    def reversed_of(mark: Mark, shape: Mark, key: str, what: str) -> Mark:
        if key in L:
            return Mark(parse_svg(L[key]), b["name"])
        cols = svg_colours(mark.root)
        if hexof(rgb(ink)) in cols:
            note(f"logo.{key} missing: derived by turning the ink ({ink}) into paper ({paper}) in the {what}")
            return mark.variant(recolour(mark.root, {ink: paper, hexof(rgb(ink)): paper}), b["name"])
        note(f"logo.{key} missing and the {what} does not use the palette ink: derived as one-colour paper")
        return painted(shape, paper)

    lockup_rev = reversed_of(lockup, lock_one, "lockup_reversed", "lockup")
    icon_rev = reversed_of(icon, icon_one, "icon_reversed", "icon")
    # A reversed file may carry its own padding. Keep the original's measured crop only when both
    # files share one viewBox; a supplied file with another viewBox keeps its own measurement.
    for rev, orig in ((lockup_rev, lockup), (icon_rev, icon)):
        if rev.vb == orig.vb:
            rev.box, rev.aspect = orig.box, orig.aspect

    # White stands for paper in the comparison: on a mid-tone accent a tinted paper loses to ink by a hair, while light
    # type is what reads there (mockup.py's text_on decides the same way).
    on_accent = paper if ratio("#FFFFFF", accent) >= ratio(ink, accent) else ink
    if on_accent == paper and ratio(paper, accent) < 4.5 <= ratio("#FFFFFF", accent):
        on_accent = "#FFFFFF"
    def flat_of(mark: Mark, key: str | None, what: str, ground: str) -> Mark:
        """The mark for paper: a given flat file, or each gradient part in its stop that reads best on the ground."""
        if key and key in L:
            return given(key, mark)
        if not has_gradient(mark.root):
            return mark
        if key:
            note(f"logo.{key} missing: the {what} on paper takes, for each gradient part, its stop that reads best on paper")
        return mark.variant(flat(mark.root, ground), b["name"])

    m = {
        "lockup_flat": flat_of(lockup, "lockup_flat", "lockup", paper),
        "icon_flat": flat_of(icon, "icon_flat", "icon", paper),
        "lockup_rev_flat": flat_of(lockup_rev, None, "reversed lockup", ink),
        "icon_rev_flat": flat_of(icon_rev, None, "reversed icon", ink),
        "lockup": lockup, "lockup_rev": lockup_rev, "icon": icon, "icon_rev": icon_rev,
        "mono_dark": lock_one if "mono_dark" in L else painted(lock_one, ink),
        "mono_light": given("mono_light", lockup) if "mono_light" in L else painted(lock_one, paper),
        "lockup_on_accent": painted(lock_one, on_accent),
        "icon_on_accent": painted(icon_one, on_accent),
        "icon_mono_dark": painted(icon_one, ink),
        "icon_in_lock": icon_in_lock, "word_in_lock": word_in_lock, "desc_in_lock": desc_in_lock,
    }
    return m


def turned_size(w: float, h: float, angle: float) -> tuple[float, float]:
    """The upright box that holds a w x h box turned by angle."""
    cos, sin = abs(math.cos(math.radians(angle))), abs(math.sin(math.radians(angle)))
    return w * cos + h * sin, w * sin + h * cos


def turned_svg(mark: Mark, angle: float, max_w: float, max_h: float) -> str:
    """The mark turned by angle and sized to stay inside max_w x max_h millimetres."""
    w, h = mark.fit(62, 22)
    tw, th = turned_size(w, h, angle)
    k = min(1, max_w / tw, max_h / th)
    return mark.svg(w * k, h * k, style=f"flex:none;max-width:none;transform:rotate({angle}deg)")


def tone(mark: Mark, colour: str) -> Mark:
    return mark.variant(_variants.monochrome(mark.root, colour), mark.label)


# ---------------------------------------------------------------- context

def context(b: dict, marks: dict, layout: str) -> dict:
    pal = b["palette"]
    ink, paper, accent = pal["ink"], pal["paper"], pal["accent"]
    accent2 = pal.get("accent2") or mix(accent, ink, 0.35)
    # White stands for paper in the comparison: on a mid-tone accent a tinted paper loses to ink by a hair, while light
    # type is what reads there (mockup.py's text_on decides the same way).
    on_accent = paper if ratio("#FFFFFF", accent) >= ratio(ink, accent) else ink
    if on_accent == paper and ratio(paper, accent) < 4.5 <= ratio("#FFFFFF", accent):
        on_accent = "#FFFFFF"
    # Small type in the accent only where it reads as text (WCAG 4.5:1);
    # otherwise the accent is kept for rules and marks.
    accent_text = accent if ratio(accent, paper) >= 4.5 else ink
    accent_on_ink = accent if ratio(accent, ink) >= 4.5 else paper
    c = b["contact"]
    addr = c.get("address", "")
    parts = [p.strip() for p in addr.split(",") if p.strip()]
    if len(parts) > 2:
        addr_lines = [parts[0], ", ".join(parts[1:])]
    else:
        addr_lines = parts
    e = html.escape
    v = {
        "ink": ink, "paper": paper, "accent": accent, "accent2": accent2,
        "on_accent": on_accent, "accent_text": accent_text, "accent_on_ink": accent_on_ink,
        "muted": mix_to_contrast(ink, paper, paper, 5.0),
        "muted_on_ink": mix_to_contrast(paper, ink, ink, 5.0),
        "muted_on_accent": mix_to_contrast(on_accent, accent, accent, 4.5),
        "rule": mix(paper, ink, 0.16),
        "rule_on_ink": mix(ink, paper, 0.22),
        "tone_accent": mix(accent, on_accent, 0.13),
        "tone_ink": mix(ink, paper, 0.07),
        "tone_paper": mix(paper, accent, 0.10),
        "name": e(b.get("name", "")), "tagline": e(b.get("tagline") or b.get("name", "")),
        "person": e(c.get("person", "")), "role": e(c.get("role", "")),
        "email": e(c.get("email", "")), "phone": e(c.get("phone", "")),
        "web": e(c.get("web", "")), "address": e(addr),
        "address_br": "<br>".join(e(p) for p in addr_lines),
        "layout": layout, "year": str(_dt.date.today().year), "lang": b["_texts"]["lang"],
    }
    v.update({f"t_{k}": e(t.format(brand=b["name"]) if k == "guide_title" else t)
              for k, t in b["_texts"].items() if isinstance(t, str)})
    return v


def css_vars(v: dict, fam: dict) -> str:
    keys = ("ink", "paper", "accent", "accent2", "on_accent", "accent_text", "accent_on_ink",
            "muted", "muted_on_ink", "muted_on_accent", "rule", "rule_on_ink",
            "tone_accent", "tone_ink", "tone_paper")
    lines = [f"--{k.replace('_', '-')}:{v[k]};" for k in keys]
    lines.append(f"--font-display:{fam['display'][0]};--w-display:{fam['display'][1]};")
    lines.append(f"--font-text:{fam['text'][0]};--w-text:{fam['text'][1]};")
    return ":root{" + "".join(lines) + "}"


def tpl(name: str) -> Template:
    p = ASSETS / name
    if not p.exists():
        raise SystemExit(f"template {p} is missing; reinstall the skill")
    return Template(p.read_text())


def page(title: str, css_files: list[str], body: str, ctx: dict, extra_css: str = "",
         body_class: str = "") -> str:
    css = "\n".join((ASSETS / f).read_text() for f in css_files)
    return tpl("shell.html").substitute(
        title=html.escape(title), lang=ctx["lang"], fontface=ctx["_fontface"], vars=ctx["_vars"], css=css,
        extra=extra_css, body=body, body_class=f"layout-{ctx['layout']} {body_class}".strip())


# ---------------------------------------------------------------- print sheets

def sheet(trim: tuple[float, float], bleed: float, marks: bool, content: str, ground: str,
          mode: str) -> tuple[str, str]:
    """Wrap trim-space content for print (bleed, slug, crop marks) or flat PNG.

    Crop marks start one bleed outside the trim, so they never print into the
    bleed, and are 0.3 pt: above the 0.25 pt floor a press holds."""
    tw, th = trim
    if mode == "flat":
        bleed, slug = 0.0, 0.0
    else:
        slug = (bleed + 6.0) if marks else 0.0
        slug = max(slug, bleed)
    off = slug - bleed  # bleed box origin inside the page
    pw, ph = tw + 2 * slug, th + 2 * slug
    marks_svg = ""
    if mode != "flat" and marks:
        segs = []
        L, gap = 5.0, bleed
        for x in (slug, slug + tw):
            segs.append((x, slug - gap - L, x, slug - gap))
            segs.append((x, slug + th + gap, x, slug + th + gap + L))
        for y in (slug, slug + th):
            segs.append((slug - gap - L, y, slug - gap, y))
            segs.append((slug + tw + gap, y, slug + tw + gap + L, y))
        lines = "".join(f'<line x1="{a:.3f}" y1="{b_:.3f}" x2="{c:.3f}" y2="{d:.3f}"/>'
                        for a, b_, c, d in segs)
        marks_svg = (f'<svg class="marks" viewBox="0 0 {pw:.3f} {ph:.3f}" '
                     f'style="position:absolute;left:0;top:0;width:{pw:.3f}mm;height:{ph:.3f}mm">'
                     f'<g stroke="#000" stroke-width="{0.3 * MM_PER_IN / 72:.4f}" fill="none">{lines}</g></svg>')
    body = (f'<div class="sheet" style="width:{pw:.3f}mm;height:{ph:.3f}mm">'
            f'<div class="bleedbox" style="left:{off:.3f}mm;top:{off:.3f}mm;'
            f'width:{tw + 2 * bleed:.3f}mm;height:{th + 2 * bleed:.3f}mm;background:{ground}">'
            f'<div class="trim" style="left:{bleed:.3f}mm;top:{bleed:.3f}mm;width:{tw:.3f}mm;height:{th:.3f}mm">'
            f'{content}</div></div>{marks_svg}</div>')
    css = f"@page{{size:{pw:.3f}mm {ph:.3f}mm;margin:0}}"
    return body, css


class Renderer:
    def __init__(self, out: Path, src: Path):
        self.out, self.src = out, src
        self.times: list[tuple[str, float]] = []

    def _write(self, name: str, text: str) -> Path:
        p = self.src / name
        p.write_text(text)
        return p

    def pdf(self, name: str, html_text: str, target: str) -> None:
        t0 = time.time()
        browser.pdf(self._write(name, html_text), self.out / target)
        self.times.append((target, time.time() - t0))

    def png(self, name: str, html_text: str, target: str, w: int, h: int, scale: float = 1.0) -> None:
        t0 = time.time()
        browser.screenshot(self._write(name, html_text), self.out / target, w, h, scale)
        self.times.append((target, time.time() - t0))


def flat_zoom_css(trim_w: float, target_px: int) -> tuple[str, int]:
    """Zoom so the trim is `target_px` wide: the PNG is the piece at its own
    ratio, at roughly 350 dpi for a card, without depending on fractional
    device scale factors."""
    k = target_px / trim_w / PX_PER_MM
    return f"html{{zoom:{k:.6f}}}", target_px


# ---------------------------------------------------------------- pieces

def piece_print(r: Renderer, ctx: dict, kind: str, trim, bleed, content_fn, ground: str,
                stem: str, flat_px: int, css: list[str], marks: bool = True,
                pdf_name: str | None = None, extra_png: dict | None = None) -> None:
    for mode in ("print", "flat"):
        content = content_fn(mode)
        body, pcss = sheet(trim, bleed, marks, content, ground, mode)
        if mode == "flat":
            zc, w = flat_zoom_css(trim[0], flat_px)
            h = round(flat_px * trim[1] / trim[0])
            doc = page(stem, css, body, ctx, extra_css=pcss + zc, body_class=f"flat {kind}")
            r.png(f"{stem}-flat.html", doc, f"{stem}.png", w, h)
        else:
            doc = page(stem, css, body, ctx, extra_css=pcss, body_class=f"print {kind}")
            r.pdf(f"{stem}.html", doc, pdf_name or f"{stem}.pdf")


def do_card(r: Renderer, b: dict, m: dict, ctx: dict, marks: bool) -> None:
    std = PAPER[b["paper_standard"]]
    tw, th = std["card"]
    layout = ctx["layout"]
    v = ctx

    def front(mode):
        if layout == "a":
            lw, lh = m["lockup"].fit(36, 8.5, area=150)
            logo = m["lockup"].svg(lw, lh, cls="card-logo")
            return tpl("card-front.html").substitute(v, logo=logo, icon="")
        iw, ih = m["icon"].fit(9, 9)
        return tpl("card-front.html").substitute(v, logo="", icon=m["icon"].svg(iw, ih, cls="card-icon"))

    def back(mode):
        if layout == "a":
            lw, lh = m["lockup_rev"].fit(44, 16, area=230)
            return tpl("card-back.html").substitute(v, logo=m["lockup_rev"].svg(lw, lh, cls="back-logo"),
                                                    big="")
        lw, lh = m["lockup_on_accent"].fit(30, 7, area=110)
        big_h = th * 1.15
        big = tone(m["icon"], v["tone_accent"]).svg(h=big_h, cls="back-big")
        return tpl("card-back.html").substitute(v, logo=m["lockup_on_accent"].svg(lw, lh, cls="back-logo"),
                                                big=big)
    back_ground = v["ink"] if layout == "a" else v["accent"]
    piece_print(r, ctx, "card front", (tw, th), std["bleed"], front, v["paper"],
                "business-card-front", 1200, ["base.css", "card.css"], marks)
    piece_print(r, ctx, "card back", (tw, th), std["bleed"], back, back_ground,
                "business-card-back", 1200, ["base.css", "card.css"], marks)


UV_MARK_HEIGHT = 1.33  # the varnished mark's height in card heights, so it runs off the top and the bottom
UV_START = 0.28  # its left edge, in card widths, unless the printed logo pushes it further right
UV_GAP_MM = 2.0  # bare card between the varnish and the printed logo
UV_RAISED_CAP = 0.30  # shops that offer raised spot UV cap it at this share of a side (references/identity.md)


def ghostscript() -> str | None:
    return shutil.which("gs") or shutil.which("gswin64c") or shutil.which("gswin32c")


def uv_left(shape: Mark, w: float, h: float, top: float, tw: float, keep: tuple) -> float:
    """Left edge in trim mm for the varnished mark: UV_START, or further right until none of its drawing falls on
    `keep`, the printed logo's box with its gap."""
    start = tw * UV_START
    try:
        import io
        import numpy as np
        from PIL import Image
    except ImportError:
        np = None
    data = _rasterise(standalone_svg(shape, 600), 600) if np is not None else None
    if not data:
        note("spot-uv: nothing could rasterise the mark, so the varnish starts right of the printed logo's box")
        return max(start, keep[2])
    drawn = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))[..., 3] > 8
    ph, pw = drawn.shape
    x0, y0, x1, y1 = keep
    rows = slice(max(0, int((y0 - top) / h * ph)), max(0, min(ph, math.ceil((y1 - top) / h * ph))))
    left = start
    while left < tw:
        cols = slice(max(0, int((x0 - left) / w * pw)), max(0, min(pw, math.ceil((x1 - left) / w * pw))))
        if not drawn[rows, cols].any():
            return left
        left += 0.5
    return left


def do_spot_uv(r: Renderer, b: dict, m: dict, ctx: dict, marks: bool, inset: float) -> None:
    """A card back whose large mark is clear gloss varnish and no ink, and the small logo printed in a corner."""
    std = PAPER[b["paper_standard"]]
    tw, th = std["card"]
    bleed = std["bleed"]
    v = ctx
    ground, logo = (v["ink"], m["lockup_rev"]) if v["layout"] == "a" else (v["accent"], m["lockup_on_accent"])
    lw, lh = logo.fit(30, 7, area=110)
    printed = f'<div style="position:absolute;left:6mm;bottom:6mm">{logo.svg(lw, lh)}</div>'

    # the one-ink drawing: a hole that colour stood for stays a hole in the varnish
    shape = tone(m["icon_mono_dark"], "#000000")
    h = th * UV_MARK_HEIGHT
    w = h * shape.aspect
    top = (th - h) / 2
    keep = (0.0, th - 6 - lh - UV_GAP_MM, 6 + lw + UV_GAP_MM, th)
    left = uv_left(shape, w, h, top, tw, keep)
    big = shape.svg(w, h, style=f"position:absolute;left:{left:.3f}mm;top:{top:.3f}mm")
    if inset > 0:
        big = (f'<div style="position:absolute;left:{inset:.3f}mm;top:{inset:.3f}mm;width:{tw - 2 * inset:.3f}mm;'
               f'height:{th - 2 * inset:.3f}mm;overflow:hidden"><div style="position:absolute;left:{-inset:.3f}mm;'
               f'top:{-inset:.3f}mm">{big}</div></div>')

    (r.out / "spot-uv").mkdir(exist_ok=True)
    (r.src / "spot-uv").mkdir(exist_ok=True)
    art, mask = "spot-uv/business-card-back-spot-uv", "spot-uv/business-card-back-spot-uv-varnish"
    piece_print(r, ctx, "card back", (tw, th), bleed, lambda mode: printed, ground, art, 1700,
                ["base.css", "card.css"], marks)
    piece_print(r, ctx, "card back", (tw, th), bleed, lambda mode: big, "#FFFFFF", mask, 1700, ["base.css"], marks)

    # Chromium writes RGB black, which a printer's RIP splits over all four plates; the screen is made from K alone.
    gs = ghostscript()
    pdf = r.out / f"{mask}.pdf"
    if gs:
        rgb = pdf.with_name(pdf.stem + "-rgb.pdf")
        pdf.rename(rgb)
        subprocess.run([gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite",
                        "-sColorConversionStrategy=Gray", "-dProcessColorModel=/DeviceGray",
                        f"-sOutputFile={pdf}", str(rgb)], check=True, capture_output=True, timeout=120)
        rgb.unlink()
    else:
        note("spot-uv: Ghostscript is not installed, so the varnish PDF is RGB black; ask the printer to read it "
             "as 100 % K")

    share, clear = None, None
    try:
        import spot_uv
    except ImportError:
        note("spot-uv: Pillow and numpy are missing, so there is no picture of the gloss (scripts/setup.sh)")
    else:
        t0 = time.time()
        spot_uv.gloss(r.out / f"{art}.png", r.out / f"{mask}.png", r.out / f"{art}-gloss.png")
        spot_uv.scene(r.out / f"{art}-gloss.png", r.out / f"{art}-scene.jpg")
        share, clear = spot_uv.measure(r.out / f"{mask}.png", tw)
        r.times.append(("spot-uv pictures", time.time() - t0))
    (r.out / "spot-uv" / "PRINTER.txt").write_text(
        printer_note(b, std, marks, bool(gs), share, clear, inset))


def printer_note(b: dict, std: dict, marks: bool, k_only: bool, share, clear, inset: float) -> str:
    lines = [
        f"Spot UV business card back: {b['name']}",
        "",
        f"Trim {std['card_name']}, bleed {std['bleed']:g} mm on every side" + (", with crop marks." if marks else "."),
        "",
        "business-card-back-spot-uv.pdf           the inks, in RGB: separate them as usual.",
        "business-card-back-spot-uv-varnish.pdf   the spot UV mask: black is varnish, white is none. Same page,",
        "                                         bleed and crop marks as the inks, so the two overlay exactly.",
        ("                                         The black is 100 % K (DeviceGray)." if k_only else
         "                                         The black is RGB: read it as 100 % K."),
        "",
        "The large mark is clear varnish with no ink under it. It shows as gloss against the matte card around it,",
        "so print the inks on a matte or soft-touch finish.",
    ]
    if share is not None:
        lines += ["", f"The varnish covers {share * 100:.0f} % of this side."]
        if share > UV_RAISED_CAP:
            lines.append(f"Raised (3D) spot UV: shops that offer it cap it at {UV_RAISED_CAP * 100:.0f} % of a side, "
                         "so this side is for flat spot UV.")
        if inset > 0:
            lines.append(f"The varnish keeps {inset:g} mm clear of the trim on every side.")
        elif clear is not None and clear < 0.5:
            lines.append("The varnish reaches the trim and runs into the bleed. Some shops want a bare margin, because "
                         "varnish at the edge can peel: one asks for 5 mm. Re-run identity.py with --only spot-uv "
                         "--uv-inset 5 if yours does.")
        elif clear is not None:
            lines.append(f"The varnish keeps {clear:.1f} mm clear of the trim.")
    return "\n".join(lines) + "\n"


def do_letterhead(r: Renderer, b: dict, m: dict, ctx: dict, marks: bool) -> None:
    std = PAPER[b["paper_standard"]]
    tw, th = std["letter"]
    v = dict(ctx)
    iso = b["paper_standard"] == "iso"
    # Fold and punch marks: DIN 5008 positions on A4, thirds on Letter.
    folds = (105.0, 210.0) if iso else (th / 3, 2 * th / 3)
    fold_html = "".join(f'<i class="fold" style="top:{y:.2f}mm"></i>' for y in folds)
    fold_html += f'<i class="fold punch" style="top:{th / 2:.2f}mm"></i>'
    lw, lh = m["lockup"].fit(52, 13, area=400)
    big = tone(m["icon"], v["tone_paper"]).svg(h=150, cls="lh-big")
    t = b["_texts"]
    today = html.escape(kit_text.day(t, _dt.date.today(), iso))

    def first(mode, sample=False):
        letter = ""
        if sample:
            letter = tpl("letter-sample.html").substitute(
                v, date=today, body="\n".join(f"<p>{html.escape(p)}</p>" for p in t["letter_body"]),
                recipient="<br>".join(html.escape(p) for p in t["letter_recipient"]))
        return tpl("letterhead.html").substitute(
            v, logo=m["lockup"].svg(lw, lh, cls="lh-logo"), big=big if v["layout"] == "b" else "",
            folds=fold_html, letter=letter)

    def cont(mode):
        iw, ih = m["icon"].fit(9, 9)
        return tpl("letterhead-continuation.html").substitute(
            v, icon=m["icon"].svg(iw, ih, cls="lh-icon"), folds=fold_html,
            big="")

    css = ["base.css", "letterhead.css"]
    t0 = time.time()
    pages_trim = [sheet((tw, th), 0, False, first("print"), v["paper"], "flat")[0],
                  sheet((tw, th), 0, False, cont("print"), v["paper"], "flat")[0]]
    doc = page("letterhead", css, "".join(pages_trim), ctx,
               extra_css=f"@page{{size:{tw}mm {th}mm;margin:0}}", body_class="print letterhead")
    r.pdf("letterhead.html", doc, "letterhead.pdf")
    bleed_pages = [sheet((tw, th), std["bleed"], marks, first("print"), v["paper"], "print"),
                   sheet((tw, th), std["bleed"], marks, cont("print"), v["paper"], "print")]
    doc = page("letterhead-print", css, "".join(p[0] for p in bleed_pages), ctx,
               extra_css=bleed_pages[0][1], body_class="print letterhead")
    r.pdf("letterhead-print.html", doc, "letterhead-print.pdf")
    zc, w = flat_zoom_css(tw, 1700)
    h = round(1700 * th / tw)
    for stem, content in (("letterhead", first("flat", sample=True)), ("letterhead-continuation", cont("flat"))):
        body, pcss = sheet((tw, th), 0, False, content, v["paper"], "flat")
        r.png(f"{stem}-flat.html", page(stem, css, body, ctx, extra_css=pcss + zc,
                                        body_class="flat letterhead"), f"{stem}.png", w, h)


def do_envelope(r: Renderer, b: dict, m: dict, ctx: dict, marks: bool) -> None:
    std = PAPER[b["paper_standard"]]
    tw, th = std["envelope"]
    v = ctx
    if v["layout"] == "a":
        lw, lh = m["lockup"].fit(48, 12, area=330)
        logo = m["lockup"].svg(lw, lh, cls="env-logo")
    else:
        iw, ih = m["icon"].fit(16, 16)
        logo = m["icon"].svg(iw, ih, cls="env-logo")
    content = tpl("envelope.html").substitute(v, logo=logo)
    css = ["base.css", "envelope.css"]
    body, pcss = sheet((tw, th), 0, False, content, v["paper"], "flat")
    r.pdf("envelope.html", page("envelope", css, body, ctx, extra_css=pcss, body_class="print envelope"),
          "envelope.pdf")
    zc, w = flat_zoom_css(tw, 1600)
    h = round(1600 * th / tw)
    r.png("envelope-flat.html", page("envelope", css, body, ctx, extra_css=pcss + zc,
                                     body_class="flat envelope"), "envelope.png", w, h)


def standalone_svg(mark: Mark, width_px: int) -> str:
    """The mark as an SVG file of its own, width_px wide, cropped to its visible bounds."""
    svg = mark.svg(w=width_px, unit="px")
    svg = svg.replace("<svg ", f'<svg xmlns="{SVG_NS}" ', 1) if "xmlns=" not in svg.split(">")[0] else svg
    m = re.search(r"width:([\d.]+)px;height:([\d.]+)px", svg)
    return re.sub(r'style="[^"]*"', f'width="{m.group(1)}" height="{m.group(2)}"', svg, count=1)


def raster_logo(mark: Mark, png: Path, width_px: int, ground: str | None = None) -> None:
    """A PNG for e-mail. Transparent when a rasteriser can, because mail
    clients paint their own background, dark mode included."""
    svg = standalone_svg(mark, width_px)
    data = _rasterise(svg, width_px)
    if data:
        png.write_bytes(data)
        return
    h = round(float(re.search(r'height="([\d.]+)"', svg).group(1)))
    tmp = png.with_suffix(".html")
    tmp.write_text(f'<!doctype html><head>{CSP_META}</head><body style="margin:0;background:{ground or "#fff"}">{svg}</body>')
    browser.screenshot(tmp, png, width_px, h)
    tmp.unlink()
    note("no SVG rasteriser: the e-mail logo PNGs have an opaque background")


def do_signature(r: Renderer, b: dict, m: dict, ctx: dict) -> None:
    v = ctx
    t0 = time.time()
    lw, lh = m["lockup"].fit(200, 44, area=200 * 40)
    raster_logo(m["lockup"], r.out / "email-signature-logo.png", round(lw * 2))
    raster_logo(m["icon"], r.out / "email-signature-icon.png", 128)
    icon_h = round(64 / m["icon"].aspect)
    fonts_text = SYSTEM_SANS.replace('"', "'")
    ink, link = v["ink"], v["accent_text"]

    def fill(logo_src, icon_src):
        return tpl("signature.html" if v["layout"] == "a" else "signature-b.html").substitute(
            v, logo_src=logo_src, icon_src=icon_src, logo_w=round(lw), logo_h=round(lh),
            icon_w=64, icon_h=icon_h, font=fonts_text, link=link, tel=re.sub(r"[^\d+]", "", v["phone"]),
            web_href="https://" + re.sub(r"^https?://", "", html.unescape(v["web"])))
    host = "https://YOUR-SITE.example/brand"
    snippet = fill(f"{host}/email-signature-logo.png", f"{host}/email-signature-icon.png")
    (r.out / "email-signature.html").write_text(snippet)
    preview = fill("email-signature-logo.png", "email-signature-icon.png")
    pv = (f'<!doctype html><html><head><meta charset="utf-8">{CSP_META}</head><body style="margin:0;padding:40px;'
          f'background:#fff">{preview}</body></html>')
    p = r.out / "email-signature-preview.html"
    p.write_text(pv)
    browser.screenshot(p, r.out / "email-signature.png", 620, 230 if v["layout"] == "b" else 190, 2)
    r.times.append(("email-signature.*", time.time() - t0))


def do_social(r: Renderer, b: dict, m: dict, ctx: dict) -> None:
    v = ctx
    (r.out / "social").mkdir(parents=True, exist_ok=True)
    lay = v["layout"]
    ink_ground = v["ink"]
    for key, (w, h) in SOCIAL.items():
        parts = dict(v, W=w, H=h)
        if key == "avatar":
            # The mark's diagonal stays inside 68% of the circle the platforms
            # crop to, so a square mark keeps its corners and a round one
            # does not look lost: optical padding from the mark's own bounds.
            ar = m["icon"].aspect
            diag = 0.68 * w
            ih = diag / math.sqrt(1 + ar * ar)
            mk = m["icon"] if lay == "a" else m["icon_on_accent"]
            parts["mark"] = mk.svg(h=ih, unit="px", cls="center")
        elif key in ("x-header", "linkedin-cover"):
            lw, lh = (m["lockup_rev"] if lay == "b" else m["lockup"]).fit(w * 0.30, h * 0.20, area=w * h * 0.03)
            parts["logo"] = (m["lockup_rev"] if lay == "b" else m["lockup"]).svg(lw, lh, unit="px", cls="logo")
            big = tone(m["icon"], v["accent"] if lay == "b" else v["tone_paper"])
            parts["big"] = big.svg(h=h * 1.7, unit="px", cls="big")
        elif key in ("og-image", "github-preview"):
            if lay == "a":
                lw, lh = m["lockup"].fit(w * 0.56, h * 0.26, area=w * h * 0.07)
                parts["logo"] = m["lockup"].svg(lw, lh, unit="px", cls="logo")
                parts["big"] = ""
            else:
                lw, lh = m["lockup_rev"].fit(w * 0.42, h * 0.16, area=w * h * 0.035)
                parts["logo"] = m["lockup_rev"].svg(lw, lh, unit="px", cls="logo")
                parts["big"] = tone(m["icon"], v["tone_accent"]).svg(h=h * 1.25, unit="px", cls="big")
        elif key == "instagram-post":
            mk = m["lockup"] if lay == "a" else m["lockup_on_accent"]
            lw, lh = mk.fit(w * 0.36, h * 0.07, area=w * h * 0.012)
            parts["logo"] = mk.svg(lw, lh, unit="px", cls="logo")
            parts["big"] = (tone(m["icon"], v["tone_accent"]).svg(h=h * 0.95, unit="px", cls="big")
                            if lay == "b" else "")
        elif key == "slide-title":
            mk = m["lockup"] if lay == "a" else m["lockup_rev"]
            lw, lh = mk.fit(w * 0.2, h * 0.07, area=w * h * 0.008)
            parts["logo"] = mk.svg(lw, lh, unit="px", cls="logo")
            parts["big"] = (tone(m["icon"], v["accent"]).svg(h=h * 1.2, unit="px", cls="big")
                            if lay == "b" else
                            tone(m["icon"], v["tone_paper"]).svg(h=h * 0.9, unit="px", cls="big"))
        # GitHub's 2:1 card is the link preview at another size, so it shares its template
        body = tpl(f"social-{'og-image' if key == 'github-preview' else key}.html").substitute(parts)
        doc = page(key, ["base.css", "social.css"], body, ctx,
                   extra_css=f"html,body{{width:{w}px;height:{h}px;overflow:hidden}}",
                   body_class=f"social {key}")
        r.png(f"social-{key}.html", doc, f"social/{key}.png", w, h)
    _ = ink_ground
    gh = r.out / "social" / "github-preview.png"
    if gh.stat().st_size >= GITHUB_PREVIEW_MAX:
        note(f"social/github-preview.png is {gh.stat().st_size // 1024} KB; GitHub takes images under 1 MB")
    (r.out / "social" / "UPLOAD.txt").write_text(UPLOAD_NOTES)


GITHUB_PREVIEW_MAX = 1_000_000  # bytes; GitHub's limit for a repository's social preview
UPLOAD_NOTES = """Where each image goes. Sizes and sources: references/identity.md in the svg-logo-maker skill.

avatar.png           profile photo: X, LinkedIn page logo, GitHub organisation, Slack
x-header.png         X profile header
linkedin-cover.png   LinkedIn profile or page cover
og-image.png         the website's link preview: <meta property="og:image"> with an absolute URL
instagram-post.png   a first Instagram post
slide-title.png      the title slide of a deck
github-preview.png   GitHub repository > Settings > General > Social preview > Edit > Upload an image.
                     Needs the Maintain or Admin role on the repository. A private repository takes an
                     image only if it had one before, and the image shows only from a public repository.
series-1..5.png      one Instagram or LinkedIn carousel, posted in order
"""


# ---------------------------------------------------------------- pattern

PATTERN_MARK, PATTERN_AIR = 100, 75  # the mark's mean size and the gap around it, in tile units
PATTERN_STRENGTH = 0.18  # opacity: a texture behind the logo, not a second logo


def pattern_step(mark: Mark) -> tuple[float, int, int]:
    """(scale, column, row) in tile units. Whole-number steps, so a raster of the tile repeats without a seam."""
    s = PATTERN_MARK / math.sqrt(mark.box[2] * mark.box[3])
    w, h = mark.box[2] * s, mark.box[3] * s
    tw, th = turned_size(w, h, TILT)
    # a long wordmark grows tall when it is turned; the tile must still hold it whole
    return s, round(max(w, tw - PATTERN_AIR / 2) + PATTERN_AIR), round(max(h, th - PATTERN_AIR / 2) + PATTERN_AIR)


def pattern_mark(mark: Mark, s: float, mx: float, my: float) -> ET.Element:
    """The mark as a plain group, turned and faint, centred on (mx, my): some editors drop a nested <svg>."""
    drawn = ET.fromstring(mark.svg(1, 1))
    keep = {k: v for k, v in drawn.attrib.items()
            if k not in ("viewBox", "style", "class", "role", "aria-label", "preserveAspectRatio", "version")}
    x, y, w, h = mark.box
    g = ET.Element(f"{{{SVG_NS}}}g", keep | {
        "opacity": str(PATTERN_STRENGTH),
        "transform": f"rotate({TILT} {mx:.3f} {my:.3f}) translate({mx - (x + w / 2) * s:.3f} {my - (y + h / 2) * s:.3f}) scale({s:.6f})"})
    g.extend(list(drawn))
    return g


def pattern_svg(mark: Mark, ground: str, w: float, h: float, at: list, **attrs) -> str:
    root = ET.Element(f"{{{SVG_NS}}}svg", {"viewBox": f"0 0 {w:g} {h:g}", **attrs})
    ET.SubElement(root, f"{{{SVG_NS}}}rect", {"width": f"{w:g}", "height": f"{h:g}", "fill": ground})
    s = pattern_step(mark)[0]
    root.extend(pattern_mark(mark, s, mx, my) for mx, my in at)
    return tostring(root)


def pattern_tile(mark: Mark, ground: str) -> tuple[str, int, int]:
    """(svg, width, height) of one seamless tile: every second column half a row lower."""
    _, cx, cy = pattern_step(mark)
    at = [(cx / 2, cy / 2), (1.5 * cx, 0), (1.5 * cx, cy)]
    return pattern_svg(mark, ground, 2 * cx, cy, at, width=str(2 * cx), height=str(cy)), 2 * cx, cy


def pattern_sheet(mark: Mark, ground: str, ratio_: float, across: float) -> str:
    """The same pattern as one drawing of the given width/height ratio, with a mark in its centre. A CSS background
    of the tile would reach the PDF as a blurred raster."""
    _, cx, cy = pattern_step(mark)
    w = across * math.sqrt(cx * cy)
    h = w / ratio_
    nx, ny = math.ceil(w / 2 / cx) + 1, math.ceil(h / 2 / cy) + 1
    at = [(w / 2 + i * cx, h / 2 + (j + (i % 2) / 2) * cy) for i in range(-nx, nx + 1) for j in range(-ny, ny + 1)]
    at = [(x, y) for x, y in at if -cx / 2 < x < w + cx / 2 and -cy / 2 < y < h + cy / 2]
    return pattern_svg(mark, ground, w, h, at, style="display:block;width:100%;height:100%;overflow:hidden")


def pattern_grounds(m: dict, ctx: dict) -> dict:
    return {"paper": (m["icon"], ctx["paper"]), "ink": (m["icon_rev"], ctx["ink"]),
            "accent": (m["icon_on_accent"], ctx["accent"])}


def do_pattern(r: Renderer, m: dict, ctx: dict) -> None:
    t0 = time.time()
    folder = r.out / "pattern"
    folder.mkdir(exist_ok=True)
    for name, (mark, ground) in pattern_grounds(m, ctx).items():
        svg, w, h = pattern_tile(mark, ground)
        (folder / f"pattern-{name}.svg").write_text(svg)
        png = _rasterise(svg, w * 4, aspect=w / h)
        if png:
            (folder / f"pattern-{name}.png").write_bytes(png)
        else:
            note("nothing could rasterise the pattern: only its SVG tiles are written")
    r.times.append(("pattern/*", time.time() - t0))


# ---------------------------------------------------------------- series

def mockup_photos(out: Path) -> list[Path]:
    folder = out.parent / "mockups"
    return sorted(p for p in folder.glob("**/*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")) \
        if folder.exists() else []


def do_series(r: Renderer, b: dict, m: dict, ctx: dict, photo: Path | None) -> None:
    """Five frames for one carousel post: the logo, the logo and its colours across two frames, the pattern, a photo."""
    (r.out / "social").mkdir(parents=True, exist_ok=True)
    w, h = SERIES
    esc, t = html.escape, b["_texts"]
    logo = m["lockup_rev"]
    first = tpl("series-logo.html").substitute(ctx, logo=logo.svg(*logo.fit(w * 0.66, h * 0.36), unit="px"))
    logo = m["lockup"]
    spread = [tpl("series-spread.html").substitute(
        ctx, shift=-w * side, width=2 * w, logo=logo.svg(*logo.fit(w * 1.22, h * 0.48), unit="px"),
        ink_name=esc(t["colour_ink"]), accent_name=esc(t["colour_accent"])) for side in (0, 1)]
    pattern = f'<div class="sr">{pattern_sheet(*pattern_grounds(m, ctx)["accent"], w / h, 3.4)}</div>'
    if photo is None:
        listed = r.out.parent / "mockups" / "mockups.json"
        found = mockup_photos(r.out)
        if listed.exists():  # mockup.py lists the sector's own objects first
            names = [Path(x.get("file", "")).name for x in json.loads(listed.read_text()).get("mockups", [])]
            found.sort(key=lambda p: names.index(p.name) if p.name in names else len(names))
        photo = found[0] if found else None
    card = r.out / "business-card-front.png"
    if photo is None and card.exists():
        note("no mockup for the series' last frame: it shows the business card; run the mockups, then --only series")
    last = (f'<div class="sr"><img class="sr-photo" src="{esc(photo.as_uri())}" alt=""></div>' if photo else
            f'<div class="sr sr-card"><img src="{esc(card.as_uri())}" alt=""></div>' if card.exists() else first)
    for i, body in enumerate((first, *spread, pattern, last), 1):
        doc = page(f"series {i}", ["base.css", "social.css"], body, ctx,
                   extra_css=f"html,body{{width:{w}px;height:{h}px;overflow:hidden}}", body_class="social series")
        r.png(f"social-series-{i}.html", doc, f"social/series-{i}.png", w, h)


# ---------------------------------------------------------------- guidelines

def cmyk_table(hexes: list[str], texts: dict) -> tuple[list, str]:
    """CMYK by gamut.py's ICC round trip when it can; a labelled naive
    conversion otherwise. Never a bare number that looks measured."""
    try:
        import gamut
    except Exception:  # noqa: BLE001
        gamut = None
    if gamut and shutil.which("transicc"):
        cmyk = gamut.first_existing(gamut.CMYK_CANDIDATES)
        srgb = gamut.first_existing(gamut.SRGB_CANDIDATES)
        lab = gamut.first_existing(gamut.LAB_CANDIDATES)
        if cmyk and srgb and lab:
            t, s, a = gamut.roundtrip(hexes, srgb, cmyk, lab)
            if len(t) == len(s) == len(a) == len(hexes):
                rows = [(sep, gamut.de2000(tt, aa)) for sep, tt, aa in zip(s, t, a)]
                return rows, texts["colour_cmyk_icc"].format(profile=os.path.basename(cmyk))
    rows = []
    for h in hexes:
        r_, g_, b_ = (c / 255 for c in rgb(h))
        k = 1 - max(r_, g_, b_)
        if k >= 1:
            rows.append(([0, 0, 0, 100], None))
            continue
        rows.append(([(1 - x - k) / (1 - k) * 100 for x in (r_, g_, b_)] + [k * 100], None))
    note("CMYK values are approximate: transicc (liblcms2-utils) or an ICC profile is missing, "
         "so they are a naive formula with no press profile")
    return rows, texts["colour_cmyk_naive"]


def clipped(root: ET.Element, rect: list) -> ET.Element:
    """A copy that shows only what lies inside rect."""
    out = copy.deepcopy(root)
    g = ET.Element(f"{{{SVG_NS}}}g", {"clip-path": "url(#story-area)"})
    for child in list(out):
        out.remove(child)
        g.append(child)
    clip = ET.SubElement(ET.SubElement(out, f"{{{SVG_NS}}}defs"), f"{{{SVG_NS}}}clipPath", {"id": "story-area"})
    ET.SubElement(clip, f"{{{SVG_NS}}}rect", dict(zip(("x", "y", "width", "height"), map(str, rect))))
    out.append(g)
    return out


def part_figure(lock: Mark, part: dict, pal: dict, w: float, h: float) -> str:
    """The logo faded, with the part the story speaks of in colour. An `empty` part is a hole: its ground is painted."""
    faded = lock.svg(w, h, style="opacity:.14")
    layers = []
    for place in part["show"]:
        if isinstance(place, str):
            seen = only_group(lock.root, place)
            if seen is None:
                raise SystemExit(f"brand.json story part {part['part']!r}: the lockup has no group {place!r}")
        else:
            seen = clipped(lock.root, place)
        if part.get("empty"):
            if isinstance(place, str):
                raise SystemExit(f"brand.json story part {part['part']!r}: an empty part is shown with rectangles")
            x, y, rw, rh = place
            plate = ET.Element(f"{{{SVG_NS}}}svg", {"viewBox": lock.root.get("viewBox", "0 0 1 1")})
            ET.SubElement(plate, f"{{{SVG_NS}}}rect", {"x": str(x), "y": str(y), "width": str(rw), "height": str(rh),
                                                       "fill": pal["accent"]})
            layers.append(lock.variant(plate, part["part"]).svg(w, h))
        else:
            if measure(seen) is None:
                raise SystemExit(f"brand.json story part {part['part']!r}: nothing is drawn at {place}")
            layers.append(lock.variant(seen, part["part"]).svg(w, h))
    body = "".join(layers)
    if part.get("empty"):
        body += tone(lock, pal["paper"]).svg(w, h) + faded
    else:
        body = faded + body
    return f'<div class="story-fig" style="width:{w:.3f}mm;height:{h:.3f}mm">{body}</div>'


def do_guidelines(r: Renderer, b: dict, m: dict, ctx: dict, fam: dict, out: Path) -> None:
    std = PAPER[b["paper_standard"]]
    gw, gh = std["guide"]
    v = dict(ctx)
    t = b["_texts"]
    esc = html.escape
    pal = b["palette"]
    lock = m["lockup"]
    bx, by, bw, bh = lock.box

    # Clear space and minimum size, from the measured drawing
    if m["icon_in_lock"]:
        unit_src = m["icon_in_lock"][3]
        x_rule = t["space_rule_mark"]
    else:
        unit_src = bh
        x_rule = t["space_rule_logo"]
    xu = unit_src / 2
    icon_h_frac = (m["icon_in_lock"][3] / bh) if m["icon_in_lock"] else 1.0
    word_h_frac = (m["word_in_lock"][3] / bh) if m["word_in_lock"] else None
    # The mark must be 16 px / 5 mm tall; the wordmark 8 px / 2 mm (about the
    # cap height of 8 pt type). The lockup's minimum is whichever binds.
    min_h_px = 16 / icon_h_frac
    min_h_mm = 5 / icon_h_frac
    if word_h_frac:
        min_h_px = max(min_h_px, 8 / word_h_frac)
        min_h_mm = max(min_h_mm, 2 / word_h_frac)
    # The descriptor's caps at least 6 px / 1.5 mm (6 pt type); smaller, it prints as dots.
    desc_h_frac = (m["desc_in_lock"][3] / bh) if m.get("desc_in_lock") else None
    if desc_h_frac:
        min_h_px = max(min_h_px, 6 / desc_h_frac)
        min_h_mm = max(min_h_mm, 1.5 / desc_h_frac)
    min_w_px = math.ceil(min_h_px * lock.aspect / 4) * 4
    min_w_mm = math.ceil(min_h_mm * lock.aspect)
    min_icon_px, min_icon_mm = 16, 5
    own = b["_minimum"]
    if own:
        min_w_px, min_w_mm, min_icon_px, min_icon_mm = (own[k] for k in MINIMUM_KEYS)

    # clear-space diagram: the lockup at a fixed height in mm
    dh = 34.0
    dw = dh * lock.aspect
    if dw > 150:
        dw, dh = 150, 150 / lock.aspect
    xmm = xu / bh * dh
    clear = tpl("g-clear.html").substitute(
        v, logo=lock.svg(dw, dh), dw=f"{dw:.2f}", dh=f"{dh:.2f}", x=f"{xmm:.2f}",
        ow=f"{dw + 2 * xmm:.2f}", oh=f"{dh + 2 * xmm:.2f}",
        space_clear=esc(t["space_clear"]).format(x="<b>x</b>", rule=esc(x_rule), units=f"{xu:.0f}", total=f"{bh:.0f}"),
        min_logo=lock.svg(min_w_mm, min_w_mm / lock.aspect),
        min_icon=m["icon"].svg(*m["icon"].fit(min_icon_mm, min_icon_mm)),
        space_min_print=esc(t["space_min_print"]).format(size=f"<b>{min_w_mm} mm</b>"),
        space_min_screen=esc(t["space_min_screen"]).format(size=f"<b>{min_w_px} px</b>"),
        min_icon_mm=min_icon_mm, min_icon_px=min_icon_px,
        space_min=" ".join(esc(x) for x in ((t["space_min_set"], own["why"], t["space_min_below"]) if own else (
            t["space_min_mark"].format(pct=f"{icon_h_frac * 100:.0f}"),
            t["space_min_word" if word_h_frac else "space_min_whole"],
            t["space_min_line"] if desc_h_frac else "", t["space_min_below"])) if x))

    # colours
    names = [(t["colour_ink"], pal["ink"]), (t["colour_paper"], pal["paper"]), (t["colour_accent"], pal["accent"])]
    if pal.get("accent2"):
        names.append((t["colour_accent2"], pal["accent2"]))
    rows, cmyk_note = cmyk_table([h for _, h in names], t)
    sw = []
    for (label, hx), (sep, de) in zip(names, rows):
        r_, g_, b_ = rgb(hx)
        fg = pal["paper"] if ratio(pal["paper"], hx) >= ratio(pal["ink"], hx) else pal["ink"]
        de_txt = "" if de is None else (f'<span class="de">dE {de:.1f}'
                                         + (f" · {esc(t['colour_shifts'])}" if de >= 2 else "") + "</span>")
        border = "outline:0.4pt solid var(--rule);outline-offset:-0.4pt;" if ratio(hx, pal["paper"]) < 1.3 else ""
        sw.append(f'<div class="swatch"><div class="chip" style="{border}background:{hx};color:{fg}">'
                  f'<span>{html.escape(label)}</span></div><dl>'
                  f'<dt>HEX</dt><dd>{hx.upper()}</dd><dt>RGB</dt><dd>{r_} {g_} {b_}</dd>'
                  f'<dt>CMYK{"*" if de is None else ""}</dt><dd>{" ".join(f"{x:.0f}" for x in sep)}{de_txt}</dd>'
                  f'</dl></div>')
    pairs = [("ink", "paper"), ("accent", "paper"), ("paper", "accent"), ("ink", "accent"), ("accent", "ink")]
    prow = []
    for kf, kb in pairs:
        fg, bg = pal[kf], pal[kb]
        fg_name, bg_name = t[f"colour_{kf}"], t[f"colour_{kb}"]
        if t["lang"].startswith("en"):
            bg_name = bg_name.lower()
        label = esc(t["colour_pairing"].format(fg=fg_name, bg=bg_name))
        cr = ratio(fg, bg)
        use = esc(t["colour_use_text" if cr >= 4.5 else ("colour_use_large" if cr >= 3 else "colour_use_none")])
        prow.append(f'<tr><td><span class="pair" style="background:{bg};color:{fg}">Aa</span></td>'
                    f'<td>{label}</td><td class="num">{cr:.1f}:1</td><td>{use}</td></tr>')

    # do / don't, generated from the actual logo
    tw_, th_ = lock.fit(62, 22)
    wrong = rotate_hue(pal["accent"], 150)
    dont = [
        (t["dont_stretch"], f'<div class="ground" style="background:{pal["paper"]}">'
         f'{lock.svg(tw_ * 0.92, th_ * 0.5, stretch=2.0)}</div>'),
        (t["dont_recolour"], f'<div class="ground" style="background:{pal["paper"]}">'
         f'{tone(lock, wrong).svg(tw_, th_)}</div>'),
        (t["dont_busy"], f'<div class="ground busy">{lock.svg(tw_, th_)}</div>'),
        (t["dont_rotate"], f'<div class="ground" style="background:{pal["paper"]}">'
         f'{turned_svg(lock, 160, 33, 26)}</div>'),
        (t["dont_dark"], f'<div class="ground" style="background:{pal["ink"]}">'
         f'{lock.svg(tw_, th_)}</div>'),
        (t["dont_effects"], f'<div class="ground" style="background:{pal["paper"]}">'
         f'{lock.svg(tw_, th_, style="filter:drop-shadow(1.2mm 1.2mm 0.8mm rgba(0,0,0,.45))")}</div>'),
    ]
    dw_, dh_ = lock.fit(39, 22)
    dos = [
        (t["do_colour"], f'<div class="ground" style="background:{pal["paper"]}">{lock.svg(dw_, dh_)}</div>'),
        (t["do_reversed"], f'<div class="ground" style="background:{pal["ink"]}">{m["lockup_rev"].svg(dw_, dh_)}</div>'),
        (t["do_accent"], f'<div class="ground" style="background:{pal["accent"]}">'
         f'{m["lockup_on_accent"].svg(dw_, dh_)}</div>'),
        (t["do_tilt"], f'<div class="ground" style="background:{pal["paper"]}">{turned_svg(lock, TILT, 39, 28)}</div>'),
        (t["do_vertical"], f'<div class="ground" style="background:{pal["paper"]}">'
         f'{turned_svg(lock, VERTICAL, 39, 30)}</div>'),
    ]
    dont_html = "".join(f'<figure class="dd dont">{g}<figcaption><b>&#x2715;</b> {esc(c)}</figcaption></figure>'
                        for c, g in dont)
    do_html = "".join(f'<figure class="dd do">{g}<figcaption><b>&#x2713;</b> {esc(c)}</figcaption></figure>'
                      for c, g in dos)

    # variants page
    vw, vh = lock.fit(66, 24)
    iw, ih = m["icon"].fit(30, 30)
    variants = [
        (*t["variant_primary"], pal["paper"], lock.svg(vw, vh)),
        (*t["variant_reversed"], pal["ink"], m["lockup_rev"].svg(vw, vh)),
        (*t["variant_mono"], "#FFFFFF", m["mono_dark"].svg(vw, vh)),
        (*t["variant_accent"], pal["accent"],
         m["lockup_on_accent"].svg(vw, vh)),
        (*t["variant_mark"], pal["paper"],
         m["icon"].svg(iw, ih)),
        (*t["variant_mark_reversed"], pal["ink"], m["icon_rev"].svg(iw, ih)),
    ]
    var_html = "".join(f'<figure class="variant"><div class="ground" style="background:{g}">{s}</div>'
                       f'<figcaption><b>{esc(title)}</b><span>{esc(d)}</span></figcaption></figure>'
                       for title, d, g, s in variants)

    # typography
    dfam, tfam = fam["display"][2], fam["text"][2]
    type_note = ""
    if any("fall back to the system sans" in n for n in notes):
        type_note = f'<p class="small warn">{esc(t["type_missing"])}</p>'

    # applications
    apps = []
    for fn, label in (("business-card-front.png", t["apps_card_front"]),
                      ("business-card-back.png", t["apps_card_back"]),
                      ("letterhead.png", t["apps_letterhead"]), ("envelope.png", t["apps_envelope"]),
                      ("social/og-image.png", t["apps_link"]), ("social/avatar.png", t["apps_avatar"])):
        p = out / fn
        if p.exists():
            apps.append((os.path.relpath(p, out), label, fn))
    mocks = mockup_photos(out)
    app_html = ""
    if apps:
        app_html = "".join(f'<figure class="app app-{Path(fn).stem}"><img src="{html.escape(src)}" alt="">'
                           f'<figcaption>{esc(label)}</figcaption></figure>' for src, label, fn in apps)
    mock_html = ""
    if mocks:
        mock_html = "".join(f'<figure class="mock"><img src="{html.escape(os.path.relpath(p, out))}" alt="">'
                            f'</figure>' for p in mocks[:6])

    story = ""
    if b["_story"]:
        told = b["_story"]["parts"]
        size = lock.fit(*((66, 30) if len(told) > 3 else (70, 54) if len(told) == 3 else (100, 68)))
        figs = [(part_figure(lock, p, pal, *size), f"<b>{esc(p['part'])}</b>{esc(p['says'])}") for p in told] \
            or [(lock.svg(*lock.fit(100, 68)), "")]
        story = tpl("g-story.html").substitute(v, idea=esc(b["_story"]["idea"]), count=len(figs), parts="".join(
            f'<figure><div class="ground">{g}</div><figcaption>{c}</figcaption></figure>' for g, c in figs))

    taglines = ""
    if b.get("secondary_taglines"):
        rev = m["lockup_rev"]
        side = "".join(
            f'<figure><div class="tl-card paper"><p class="display">{esc(x["text"])}</p>'
            f'<div class="tl-logo">{lock.svg(*lock.fit(30, 6))}</div></div>'
            + (f'<figcaption><b class="display">{esc(x["use"])}</b></figcaption>' if x.get("use") else "") + "</figure>"
            for x in b["secondary_taglines"])
        taglines = tpl("g-taglines.html").substitute(v, primary=esc(b["tagline"]), logo_rev=rev.svg(*rev.fit(48, 10)),
                                                     secondary=side)

    each = (gw - 2 * 18 - 2 * 6) / 3  # three columns between the page margins
    pattern = {f"pattern_{k}": pattern_sheet(mark, ground, each / 100, 3.4)
               for k, (mark, ground) in pattern_grounds(m, v).items()}

    cw, ch = lock.fit(150, 40)
    body = tpl("guidelines.html").substitute(
        v, **pattern, story=story, taglines=taglines, cover_logo=lock.svg(cw, ch), cover_logo_rev=m["lockup_rev"].svg(cw * 0.5, ch * 0.5),
        cover_icon=tone(m["icon"], v["tone_ink"]).svg(h=gh * 1.3, cls="cover-big"),
        variants=var_html, clear=clear, swatches="".join(sw), pairs="".join(prow), cmyk_note=html.escape(cmyk_note),
        display_family=html.escape(dfam), text_family=html.escape(tfam),
        display_weight=fam["display"][1], text_weight=fam["text"][1], type_note=type_note,
        dont=dont_html, do=do_html, apps=app_html or f'<p class="small">{esc(t["apps_empty"])}</p>', mocks=mock_html,
        mocks_class="" if mocks else "empty", date=esc(kit_text.month(t, _dt.date.today())),
        standard=esc(t["guide_standard"].format(card=std["card_name"], letter=std["letter_name"],
                                                envelope=std["envelope_name"])),
        gw=gw, gh=gh, sector=html.escape(b.get("sector", "")))
    fontface_rel, _ = font_setup(b, out)
    vars_css = ctx["_vars"]
    doc_ctx = dict(ctx, _fontface=fontface_rel, _vars=vars_css)
    doc = page(t["guide_doc_title"].format(brand=b["name"]), ["base.css", "guidelines.css"], body, doc_ctx,
               extra_css=f"@page{{size:{gw}mm {gh}mm;margin:0}}.gpage{{width:{gw}mm;height:{gh}mm}}",
               body_class="guidelines")
    t0 = time.time()
    hp = out / "brand-guidelines.html"
    hp.write_text(doc)
    browser.pdf(hp, out / "brand-guidelines.pdf")
    r.times.append(("brand-guidelines.pdf", time.time() - t0))


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog="Pieces: " + ", ".join(PIECES) + ". Only when named: " + ", ".join(OPTIONAL))
    ap.add_argument("--brand", required=True, type=Path, help="path to brand.json")
    ap.add_argument("--out", required=True, type=Path, help="output folder, e.g. out/identity")
    ap.add_argument("--only", default="", help="comma list of pieces to render (default: all)")
    ap.add_argument("--layout", choices=("a", "b"), default="a",
                    help="a: restrained, paper grounds; b: bolder, brand colour and a cropped mark")
    ap.add_argument("--series-photo", type=Path,
                    help="the photo on the series' last frame (default: the first mockup in ../mockups)")
    ap.add_argument("--no-marks", action="store_true",
                    help="print PDFs with bleed but without crop marks (most online printers want this)")
    ap.add_argument("--uv-inset", type=float, default=0.0, metavar="MM",
                    help="spot-uv: keep the varnish this far inside the trim, for a printer that wants a bare edge")
    a = ap.parse_args()

    only = [p.strip() for p in a.only.split(",") if p.strip()] or list(PIECES)
    bad = [p for p in only if p not in PIECES + OPTIONAL]
    if bad:
        ap.error(f"unknown piece(s) {', '.join(bad)}; choose from {', '.join(PIECES + OPTIONAL)}")
    if not 0 <= a.uv_inset < 20:
        ap.error("--uv-inset is in millimetres, from 0 to under 20")
    if "spot-uv" in only:
        from pyenv import ensure
        ensure("numpy", "PIL")
    if a.series_photo and not a.series_photo.is_file():
        ap.error(f"--series-photo {a.series_photo} does not exist")
    if not browser.find_browser():
        sys.stderr.write("identity.py needs a Chromium-family browser (Chrome, Chromium, Edge) to lay out "
                         "and print the pieces.\n  Install one, or set CHROME=/path/to/chrome.\n")
        return 2

    t_all = time.time()
    b = load_brand(a.brand.resolve())
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    src = out / "source"
    src.mkdir(exist_ok=True)
    marks_ = build_marks(b)
    ctx = context(b, marks_, a.layout)
    fontface, fam = font_setup(b, src)
    ctx["_fontface"], ctx["_vars"] = fontface, css_vars(ctx, fam)
    r = Renderer(out, src)
    print(f"  {b['name']}: {b['paper_standard']} paper, layout {a.layout} -> {out}")
    marks = not a.no_marks
    # print cannot carry a gradient: the paper pieces take the flat master, the screen pieces keep the drawing
    paper_marks = {**marks_, "lockup": marks_["lockup_flat"], "icon": marks_["icon_flat"],
                   "lockup_rev": marks_["lockup_rev_flat"], "icon_rev": marks_["icon_rev_flat"]}
    try:
        if "card" in only:
            do_card(r, b, paper_marks, ctx, marks)
        if "letterhead" in only:
            do_letterhead(r, b, paper_marks, ctx, marks)
        if "envelope" in only:
            do_envelope(r, b, paper_marks, ctx, marks)
        if "signature" in only:
            do_signature(r, b, marks_, ctx)
        if "pattern" in only:
            do_pattern(r, marks_, ctx)
        if "social" in only:
            do_social(r, b, marks_, ctx)
        if "guidelines" in only:
            do_guidelines(r, b, marks_, ctx, fam, out)
        if "spot-uv" in only:
            do_spot_uv(r, b, paper_marks, ctx, marks, a.uv_inset)
        if "series" in only:
            do_series(r, b, marks_, ctx, a.series_photo.resolve() if a.series_photo else None)
    except RuntimeError as e:
        sys.stderr.write(f"render failed: {e}\n  Run `python3 {HERE / 'browser.py'} --which` to check the browser.\n")
        return 1
    for name, secs in r.times:
        print(f"  {name:34s} {secs:5.1f}s")
    print(f"  total {time.time() - t_all:.1f}s")
    if notes:
        (out / "NOTES.txt").write_text("\n".join(notes) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
