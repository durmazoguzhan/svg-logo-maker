#!/usr/bin/env python3
"""Build the presentation board where the user chooses a logo by looking.

Input is logos/concepts.json (schema 1). Output, in --out:

  index.html   one page per concept: the lockup large on paper, the icon on the
               brand's dark and on its accent, the one-colour version, the icon
               at true 64, 32 and 16 CSS pixels, contrast figures, the concept's
               mockups; then a comparison strip with every icon at 32 px and
               every lockup at one height, because people choose by comparing.
  svg/         the files the page shows: copies of the originals plus the
               derived versions (inks that fail 3:1 on a surface swapped for a
               light one, one-colour). The page links them relatively, so the
               folder can be moved or zipped and still opens by double-click.

  --png        also gallery.png (the whole board) and concept-<id>.png, through
               scripts/browser.py, so the skill can look at them and attach them.
  --sheet      instead of the board: sheet.png, a fast contact sheet for the
               designer's own review. Every icon and lockup in black only, at
               256 px and at true 32 and 16 px, labelled by id. resvg (or
               rsvg-convert, Inkscape) plus Pillow; no browser.
  --iterations DIR
               instead of the concepts: the refine rounds. DIR holds
               iteration-<N>.svg (one change) and iteration-<N>a.svg to
               iteration-<N>e.svg (a round of variations), an optional
               iteration-<...>-icon.svg beside a file for its icon (else its
               <g id="icon"> is lifted out with icon-extract.py), and an
               optional notes.json (file name -> the one-sentence change). One
               row per round, newest first; each tile shows the file on paper,
               its icon on the dark colour and at true 64/32/16 px, labelled
               "2b" so the person can answer by label. Colours come from
               concepts.json's brand and --concept, or else DIR/../brand.json.
               --png writes iterations.png.

What it does not do: it does not draw, fix or rank concepts, and it does not
make mockups (it shows the images listed under "mockups", each linked to its
full-size file). Colours set through CSS classes inside an SVG are not seen by
the contrast figures or the recolouring; only fill/stroke/stop-color attributes
and inline styles are.

    python3 gallery.py logos/concepts.json --out out/gallery [--lang en|tr] [--png]
    python3 gallery.py logos/concepts.json --out out/gallery --sheet
    python3 gallery.py logos/concepts.json --concept b --iterations logos/iterations --out out/gallery/iterations --png
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import copy
import datetime as dt
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ASSETS = HERE.parent / "assets" / "gallery"

from contrast import collect_inks, contrast, hexof, luminance, parse_colour  # noqa: E402
from variants import monochrome, with_implicit_fill  # noqa: E402

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

FLOOR = 3.0
MID_GREY = "#808080"
PAGE_WIDTH = 1440
PAINT_ATTRS = ("fill", "stroke", "stop-color", "flood-color", "lighting-color")
# No accent here: an invented colour would be shown as if it were the brand's.
DEFAULT_PALETTE = {"ink": "#1B1B1B", "paper": "#FAF8F5"}


# ---------------------------------------------------------------- input

def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"gallery: {path} not found. Write concepts.json first (see the skill's step 5).")
    except json.JSONDecodeError as e:
        sys.exit(f"gallery: {path} is not valid JSON ({e}). Fix the file and run again.")


def strings(lang: str) -> dict:
    return json.loads((ASSETS / "strings" / f"{lang}.json").read_text(encoding="utf-8"))


_TR = str.maketrans({"ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G",
                     "ç": "c", "Ç": "C", "ö": "o", "Ö": "O", "ü": "u", "Ü": "U"})


def safe_id(raw: str) -> str:
    """A file-name-safe id. Letters are transliterated first, so "çay" and "şay" stay apart."""
    text = str(raw).translate(_TR)
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-") or "x"


def text_field(raw: dict, key: str) -> str:
    """An optional text field; JSON null and a missing key both read as empty."""
    return str(raw.get(key) or "")


class Concept:
    def __init__(self, raw: dict, index: int, base: Path, brand_palette: dict, errors: list):
        self.raw = raw
        self.n = index + 1
        self.id = safe_id(raw.get("id", self.n))
        self.name = text_field(raw, "name") or self.id
        self.mark_type = text_field(raw, "mark_type")
        self.idea = text_field(raw, "idea")
        self.risk = text_field(raw, "risk")
        self.recommended = bool(raw.get("recommended"))
        self.palette = {**DEFAULT_PALETTE, **brand_palette, **(raw.get("palette") or {})}
        files = raw.get("files") or {}

        def resolve(key):
            p = files.get(key)
            if not p:
                return None
            path = (base / p).resolve()
            if not path.exists():
                errors.append(f"concept {self.id}: {key} file {path} does not exist")
                return None
            return path

        self.lockup = resolve("lockup")
        self.icon = resolve("icon")
        # A concept may be one drawing used as both; show what exists rather than a hole.
        self.lockup = self.lockup or self.icon
        self.icon = self.icon or self.lockup
        self.icon_reversed = resolve("icon_reversed")
        self.lockup_mono = resolve("mono") or resolve("mono_dark")
        if self.lockup is None:
            errors.append(f"concept {self.id}: neither files.lockup nor files.icon resolves to a file")
        for path in dict.fromkeys(p for p in (self.lockup, self.icon) if p is not None):
            if css_paint(path):
                errors.append(f"concept {self.id}: {path.name} sets colours in a <style> element, so its one-colour "
                              f"version could not be verified; put fill and stroke on the elements")
        # No accent in the brand or the concept: take one from the mark's own inks, or show none.
        self.derived_accent = None
        if not (self.palette.get("accent") or self.palette.get("accent2")) and self.icon is not None:
            self.derived_accent = accent_from_inks(self.icon, self.palette)
        self.mockups = []
        for m in raw.get("mockups") or []:
            path = (base / m).resolve()
            if path.exists():
                self.mockups.append(path)
            else:
                errors.append(f"concept {self.id}: mockup {path} does not exist (left out)")

    @property
    def dark(self) -> str:
        return self.palette.get("dark") or self.palette["ink"]

    @property
    def accent(self) -> str | None:
        return self.palette.get("accent") or self.palette.get("accent2") or self.derived_accent


# ---------------------------------------------------------------- SVG helpers

def svg_size(path: Path) -> tuple[float, float]:
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return 1.0, 1.0
    vb = root.get("viewBox")
    if vb:
        parts = re.split(r"[,\s]+", vb.strip())
        if len(parts) == 4:
            w, h = float(parts[2]), float(parts[3])
            if w > 0 and h > 0:
                return w, h
    try:
        return (float(re.sub(r"[a-z%]+$", "", root.get("width", "1"))),
                float(re.sub(r"[a-z%]+$", "", root.get("height", "1"))))
    except ValueError:
        return 1.0, 1.0


def fit(size: tuple[float, float], max_w: float, max_h: float) -> tuple[int, int]:
    w, h = size
    k = min(max_w / w, max_h / h)
    return max(1, round(w * k)), max(1, round(h * k))


def recolour(root, mapping: dict) -> ET.Element:
    """Swap literal paints by colour; everything else (none, url(), currentColor) stays."""
    out = copy.deepcopy(root)

    def swap(value):
        rgb = parse_colour(value)
        return mapping.get(rgb) if rgb is not None else None

    for el in out.iter():
        for attr in PAINT_ATTRS:
            new = swap(el.get(attr))
            if new:
                el.set(attr, new)
        style = el.get("style")
        if style:
            el.set("style", re.sub(
                r"\b(fill|stroke|stop-color|flood-color|lighting-color)\s*:\s*([^;]+)",
                lambda m: f"{m.group(1)}:{swap(m.group(2)) or m.group(2)}", style))
    return out


def write_svg(root, path: Path) -> Path:
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path


def load_root(path: Path) -> ET.Element:
    """Parse an SVG and make the default black fill explicit (see variants.with_implicit_fill)."""
    return with_implicit_fill(ET.parse(path).getroot())


def copy_normalised(src: Path, dst: Path) -> Path:
    """Copy an SVG with its default fill made explicit; a file that does not parse is copied as it is."""
    try:
        return write_svg(load_root(src), dst)
    except (ET.ParseError, OSError):
        return Path(shutil.copyfile(src, dst))


def css_paint(path: Path) -> bool:
    """True when a <style> element sets fill, stroke or stop-color; those paints are not recoloured."""
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return False
    for el in root.iter():
        if el.tag.split("}")[-1] == "style" and re.search(r"\b(fill|stroke|stop-color)\s*:", el.text or ""):
            return True
    return False


def inks_of(path: Path):
    """The inks of a file as the browser paints them, shapes without a fill counted as black."""
    try:
        root = load_root(path)
    except (ET.ParseError, OSError):
        got = collect_inks(str(path))
        return got if got else ([], None)
    with tempfile.TemporaryDirectory(prefix="slm-inks-") as tmp:
        got = collect_inks(str(write_svg(root, Path(tmp) / "x.svg")))
    return got if got else ([], None)


def accent_from_inks(path: Path, palette: dict) -> str | None:
    """The most saturated ink that is not the ink or paper colour; None for a one-ink mark."""
    inks, _ = inks_of(path)
    if len(inks) < 2:
        return None
    skip = {parse_colour(palette.get(k)) for k in ("ink", "paper", "dark")}
    cands = [i for i in inks if i not in skip]
    if not cands:
        return None

    def saturation(rgb):
        hi, lo = max(rgb), min(rgb)
        return 0.0 if hi == 0 else (hi - lo) / hi

    best = max(cands, key=saturation)
    return hexof(best) if saturation(best) > 0 else None


def worst_on(path: Path, bg_hex: str) -> tuple[float, str] | None:
    """The weakest ink's ratio against the surface, and that ink, as contrast.py measures it."""
    inks, plate = inks_of(path)
    bg = plate or parse_colour(bg_hex)
    marks = [i for i in inks if i != plate]
    if not marks or bg is None:
        return None
    weak = min(marks, key=lambda i: contrast(i, bg))
    return contrast(weak, bg), hexof(weak)


def best_light(candidates: list[str], bg_hex: str) -> str:
    bg = parse_colour(bg_hex)
    scored = [(contrast(parse_colour(c), bg), c) for c in candidates if parse_colour(c)]
    good = [c for r, c in scored if r >= 4.5]
    return good[0] if good else max(scored)[1]


class Derived:
    """The versions of one concept's files that the board shows, and why each differs."""

    def __init__(self, c: Concept, svg_dir: Path):
        self.files: dict[str, Path] = {}
        self.notes: dict[str, str] = {}
        if c.lockup is None:
            return
        for role, src in (("lockup", c.lockup), ("icon", c.icon)):
            self.files[role] = copy_normalised(src, svg_dir / f"{c.id}-{role}.svg")
        icon_root = load_root(self.files["icon"])
        inks, plate = inks_of(self.files["icon"])
        paper = c.palette["paper"]

        if c.icon_reversed:
            self.files["icon_dark"] = copy_normalised(c.icon_reversed, svg_dir / f"{c.id}-icon-dark.svg")
            self.notes["icon_dark"] = "given_reversed"
        elif plate is not None:
            self.files["icon_dark"] = self.files["icon"]
            self.notes["icon_dark"] = "own_plate"
        else:
            light = best_light([paper, "#FFFFFF"], c.dark)
            weak = {i: light for i in inks if contrast(i, parse_colour(c.dark)) < FLOOR}
            if weak:
                self.files["icon_dark"] = write_svg(recolour(icon_root, weak), svg_dir / f"{c.id}-icon-dark.svg")
                self.notes["icon_dark"] = "swapped_dark"
            else:
                self.files["icon_dark"] = self.files["icon"]

        if c.accent:
            if plate is not None:
                self.files["icon_accent"] = self.files["icon"]
                self.notes["icon_accent"] = "own_plate"
            elif any(contrast(i, parse_colour(c.accent)) < FLOOR for i in inks):
                # One ink failing on the accent usually means the accent is in the
                # mark; the standard answer is the whole mark reversed in one colour.
                one = best_light([paper, c.palette["ink"], "#FFFFFF", "#000000"], c.accent)
                self.files["icon_accent"] = write_svg(monochrome(icon_root, one),
                                                      svg_dir / f"{c.id}-icon-accent.svg")
                self.notes["icon_accent"] = "swapped_accent"
            else:
                self.files["icon_accent"] = self.files["icon"]

        for role, src in (("lockup_mono", c.lockup_mono or c.lockup), ("icon_mono", c.icon)):
            if role == "lockup_mono" and c.lockup_mono:
                self.files[role] = copy_normalised(src, svg_dir / f"{c.id}-lockup-mono.svg")
                continue
            self.files[role] = write_svg(mono_black(src, c.palette["ink"]), svg_dir / f"{c.id}-{role.replace('_', '-')}.svg")


def mono_black(src: Path, ink: str = "#000000") -> ET.Element:
    """One colour; a plate the file carries becomes white rather than a solid block of ink."""
    root = load_root(src)
    inks, plate = inks_of(src)
    if plate is None:
        return monochrome(root, ink)
    return recolour(root, {i: ("#FFFFFF" if i == plate else ink) for i in inks})


# ---------------------------------------------------------------- image sizes (stdlib only)

def image_size(path: Path) -> tuple[int, int]:
    """Width and height of a PNG, JPEG, GIF or WebP, read from its header."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                return struct.unpack(">II", head[16:24])
            if head[:6] in (b"GIF87a", b"GIF89a"):
                return struct.unpack("<HH", head[6:10])
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                kind = head[12:16]
                if kind == b"VP8X":
                    return _webp_vp8x(path)
                if kind == b"VP8 ":
                    fh.seek(26)
                    w, h = struct.unpack("<HH", fh.read(4))
                    return w & 0x3FFF, h & 0x3FFF
                if kind == b"VP8L":
                    fh.seek(21)
                    b = fh.read(4)
                    return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    marker = fh.read(2)
                    if len(marker) < 2 or marker[0] != 0xFF:
                        break
                    if marker[1] in (0xD8, 0x01) or 0xD0 <= marker[1] <= 0xD7:
                        continue
                    length = struct.unpack(">H", fh.read(2))[0]
                    if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        fh.read(1)
                        h, w = struct.unpack(">HH", fh.read(4))
                        return w, h
                    fh.seek(length - 2, 1)
    except (OSError, struct.error):
        pass
    return 3, 2


def _webp_vp8x(path: Path) -> tuple[int, int]:
    with open(path, "rb") as fh:
        fh.seek(24)
        b = fh.read(6)
    return int.from_bytes(b[0:3], "little") + 1, int.from_bytes(b[3:6], "little") + 1


# ---------------------------------------------------------------- HTML

def esc(s) -> str:
    return html.escape(str(s), quote=True)


class Board:
    def __init__(self, concepts: list[Concept], derived: dict, brand: dict, t: dict, out: Path):
        self.c, self.d, self.brand, self.t, self.out = concepts, derived, brand, t, out

    def img(self, path: Path | None, max_w: float, max_h: float, alt: str = "") -> str:
        if path is None:
            return ""
        w, h = fit(svg_size(path), max_w, max_h)
        rel = os.path.relpath(path, self.out).replace(os.sep, "/")
        return f'<img src="{esc(rel)}" width="{w}" height="{h}" alt="{esc(alt)}">'

    def mark_type(self, c: Concept) -> str:
        key = re.sub(r"[\s-]+", "_", c.mark_type.strip().lower())
        return self.t["mark_types"].get(key, c.mark_type.replace("_", " ").capitalize())

    def contrast_rows(self, c: Concept, d: Derived) -> str:
        t = self.t
        rows = [("surface_lockup_paper", d.files.get("lockup"), c.palette["paper"]),
                ("surface_icon_dark", d.files.get("icon_dark"), c.dark)]
        if c.accent:
            rows.append(("surface_icon_accent", d.files.get("icon_accent"), c.accent))
        rows.append(("surface_lockup_grey", d.files.get("lockup"), MID_GREY))
        out = []
        for key, path, bg in rows:
            got = worst_on(path, bg) if path else None
            if got is None:
                out.append(f'<tr><td>{esc(t[key])}</td><td class="r">–</td><td class="s">{esc(t["contrast_none"])}</td></tr>')
                continue
            r, ink = got
            ok = r >= FLOOR
            # The swatch names the weakest ink, so a low figure points at the shape it belongs to.
            out.append(f'<tr><td>{esc(t[key])}</td><td class="r"><i class="sw" style="background:{ink}" title="{ink}"></i>{r:.1f}:1</td>'
                       f'<td class="s{"" if ok else " fail"}">{esc(t["contrast_pass" if ok else "contrast_fail"])}</td></tr>')
        return "".join(out)

    def tile(self, plate_bg: str, inner: str, cap: str, note: str = "", klass: str = "") -> str:
        note_html = f'<p class="note">{esc(note)}</p>' if note else ""
        return (f'<div class="tile"><div class="plate {klass}" style="background:{esc(plate_bg)}">{inner}</div>'
                f'<p class="cap">{esc(cap)}</p>{note_html}</div>')

    def concept(self, c: Concept) -> str:
        t, d = self.t, self.d[c.id]
        badge = f'<span class="badge">{esc(t["recommended"])}</span>' if c.recommended else "<span></span>"
        head = (f'<header class="c-head"><div class="num">{c.n:02d}</div>'
                f'<div><p class="kicker">{esc(self.mark_type(c))}</p><h2>{esc(c.name)}</h2></div>{badge}</header>')
        if not d.files:
            missing = esc(t["missing_file"].format(path=(c.raw.get("files") or {}).get("lockup", "?")))
            return f'<section class="concept" id="c-{esc(c.id)}">{head}<div class="missing">{missing}</div></section>'

        hero = f'<div class="hero" style="background:{esc(c.palette["paper"])}">{self.img(d.files["lockup"], 820, 300, c.name)}</div>'
        idea = f'<p class="idea">{esc(c.idea)}</p>' if c.idea else ""
        risk = f'<p class="risk"><b>{esc(t["risk_label"])}</b>{esc(c.risk)}</p>' if c.risk else ""
        table = (f'<div class="contrast"><h3>{esc(t["contrast_title"])}</h3><table>{self.contrast_rows(c, d)}</table>'
                 f'<p>{esc(t["contrast_note"])}</p></div>')
        body = f'<div class="c-body"><div class="text">{idea}{risk}</div>{table}</div>'

        tiles = [self.tile(c.dark, self.img(d.files["icon_dark"], 132, 132), t["tile_dark"],
                           t.get(d.notes.get("icon_dark", ""), ""))]
        if c.accent:
            tiles.append(self.tile(c.accent, self.img(d.files["icon_accent"], 132, 132), t["tile_accent"],
                                   t.get(d.notes.get("icon_accent", ""), "")))
        lw, lh = svg_size(d.files["lockup_mono"])
        mono_inner = self.img(d.files["icon_mono"], 92, 92)
        if c.icon != c.lockup and lw / lh < 2:
            # A stacked lockup already contains the icon at a readable size; showing both shrinks it to a stamp.
            mono_inner = self.img(d.files["lockup_mono"], 200, 190)
        elif c.icon != c.lockup:
            mono_inner = (f'<div style="display:flex;flex-direction:column;align-items:center;gap:30px">'
                          f'{mono_inner}{self.img(d.files["lockup_mono"], 220, 52)}</div>')
        tiles.append(self.tile("#FFFFFF", mono_inner, t["tile_mono"]))
        tiles.append(self.sizes_tile(c, d))
        tiles_html = (f'<div class="tiles" style="grid-template-columns:repeat({len(tiles)},1fr)">'
                      + "".join(tiles) + "</div>")
        return f'<section class="concept" id="c-{esc(c.id)}">{head}{hero}{body}{tiles_html}{self.mockups(c)}</section>'

    def sizes_tile(self, c: Concept, d: Derived) -> str:
        """The icon at true 64, 32 and 16 CSS px, on paper and on the dark colour."""
        def size_row(path, bg, fg):
            cells = "".join(f'<figure><div class="px">{self.img(path, s, s)}</div><figcaption>{s}</figcaption></figure>'
                            for s in (64, 32, 16))
            return f'<div class="row" style="background:{esc(bg)};color:{esc(fg)}">{cells}</div>'

        sizes = (size_row(d.files["icon"], c.palette["paper"], c.palette["ink"])
                 + size_row(d.files["icon_dark"], c.dark, c.palette["paper"]))
        return self.tile(c.palette["paper"], sizes, self.t["tile_sizes"], klass="sizes")

    def mockups(self, c: Concept, per_row: int = 3) -> str:
        """Every mockup, in rows; each one links to its full-size file (the lightbox only enhances the link)."""
        if not c.mockups:
            return ""
        sized = [(m, *image_size(m)) for m in c.mockups]
        mean_ratio = sum(w / h for _, w, h in sized) / len(sized)
        rows = []
        for i in range(0, len(sized), per_row):
            chunk = sized[i:i + per_row]
            items = []
            for m, w, h in chunk:
                rel = esc(os.path.relpath(m, self.out).replace(os.sep, "/"))
                items.append(f'<a class="m full" href="{rel}" target="_blank" title="{esc(self.t["open_full"])}" '
                             f'style="flex:{w / h:.4f} 1 0;min-width:0">'
                             f'<img src="{rel}" width="{w}" height="{h}" alt="{esc(m.stem)}"></a>')
            # A short last row keeps the others' scale instead of stretching to the full width.
            items += [f'<div class="m" style="flex:{mean_ratio:.4f} 1 0"></div>'] * (per_row - len(chunk)) if i else []
            rows.append(f'<div class="row">{"".join(items)}</div>')
        return (f'<div class="mockups"><h3 class="block-title">{esc(self.t["mockups_title"])}</h3>'
                f'{"".join(rows)}</div>')

    def cover(self) -> str:
        t, b = self.t, self.brand
        today = dt.date.today()
        date = t["date"].format(day=today.day, month=t["months"][today.month - 1], year=today.year)
        n = len(self.c)
        count = t["cover_count_one"].format(date=date) if n == 1 else t["cover_count_many"].format(n=n, date=date)
        items = "".join(
            f'<li><span class="n">{c.n:02d}</span><span>{esc(c.name)}'
            + (f' <span class="rec">· {esc(t["recommended"])}</span>' if c.recommended else "")
            + f'</span><span class="t">{esc(self.mark_type(c))}</span></li>' for c in self.c)
        title = esc(b.get("name") or t["cover_kicker"])
        tagline = f'<p class="tagline">{esc(b["tagline"])}</p>' if b.get("tagline") else ""
        return (f'<header class="cover"><p class="kicker">{esc(t["cover_kicker"])}</p><h1>{title}</h1>{tagline}'
                f'<div class="meta"><div><p class="count">{esc(count)}</p><p class="lede">{esc(t["cover_lede"])}</p></div>'
                f'<div><h3 class="block-title">{esc(t["index_title"])}</h3><ol class="index">{items}</ol></div></div></header>')

    def compare(self) -> str:
        t = self.t
        first = self.c[0].palette if self.c else DEFAULT_PALETTE
        pal = {**first, **(self.brand.get("palette") or {})}
        paper, ink = pal["paper"], pal.get("dark") or pal["ink"]
        live = [c for c in self.c if self.d[c.id].files]
        cols = min(len(live), 8) or 1

        def strip(role, bg, fg, label):
            cells = "".join(f'<div class="cell"><div class="ic">{self.img(self.d[c.id].files[role], 32, 32)}</div>'
                            f'<span>{c.n:02d}<br>{esc(c.name)}</span></div>' for c in live)
            return (f'<h3 class="block-title">{esc(label)}</h3><div class="strip" style="background:{esc(bg)};color:{esc(fg)}">'
                    f'<div class="cells" style="grid-template-columns:repeat({cols},1fr)">{cells}</div></div>')

        rows = "".join(f'<div class="lr"><span class="n">{c.n:02d}</span>'
                       f'<div class="lk">{self.img(self.d[c.id].files["lockup"], 760, 88)}</div>'
                       f'<span class="nm">{esc(c.name)}</span></div>' for c in live)
        return (f'<section class="compare"><p class="kicker">{esc(t["cover_kicker"])}</p><h2>{esc(t["compare_title"])}</h2>'
                f'<p class="lede">{esc(t["compare_lede"])}</p>'
                + strip("icon", paper, ink, t["compare_icons_paper"])
                + strip("icon_dark", ink, paper, t["compare_icons_dark"])
                + f'<h3 class="block-title">{esc(t["compare_lockups"])}</h3>'
                f'<div class="lockups" style="background:{esc(paper)}">{rows}</div></section>')

    def page(self, body: str, body_class: str = "", title_key: str = "doc_title") -> str:
        t, b = self.t, self.brand
        title = t[title_key].format(brand=b["name"]) if b.get("name") else t[f"{title_key}_nobrand"]
        css = (ASSETS / "gallery.css").read_text(encoding="utf-8")
        # The height probe lets --png size the screenshot to the page; it does nothing for a reader.
        probe = ("<script>(function(){var s=function(){document.documentElement.setAttribute('data-h',"
                 "Math.ceil(document.documentElement.getBoundingClientRect().height))};s();"
                 "addEventListener('load',s);})();</script>")
        # A link marked "full" opens its image in this dialog; without JS or <dialog> the link opens the file.
        lightbox = (f'<dialog id="lightbox"><form method="dialog"><button aria-label="{esc(t["close"])}">×</button>'
                    f'</form><img alt=""></dialog>'
                    "<script>(function(){var d=document.getElementById('lightbox');if(!d.showModal)return;"
                    "document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.full');"
                    "if(!a)return;e.preventDefault();d.querySelector('img').src=a.href;d.showModal();});"
                    "d.addEventListener('click',function(){d.close();});})();</script>")
        return (f'<!DOCTYPE html>\n<html lang="{esc(t["lang"])}"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width={PAGE_WIDTH}"><title>{esc(title)}</title>'
                f'<style>{css}</style></head><body class="{body_class}">{body}{lightbox}{probe}</body></html>\n')

    def index(self) -> str:
        footer = f'<footer><p>{esc(self.t["footer"])}</p></footer>'
        return self.page(self.cover() + "".join(self.concept(c) for c in self.c) + self.compare() + footer)

    def single(self, c: Concept) -> str:
        return self.page(self.concept(c), "single")


# ---------------------------------------------------------------- iterations

ITERATION_FILE = re.compile(r"^iteration-(\d{1,4})([a-e]?)\.svg$")


def find_iterations(folder: Path, errors: list) -> list[tuple[int, list[Path]]]:
    """Rounds as (number, files), newest round first; a round is iteration-N.svg or iteration-Na..e.svg."""
    rounds: dict[int, list[tuple[str, Path]]] = {}
    for path in sorted(folder.glob("*.svg")):
        m = ITERATION_FILE.match(path.name)
        if m:
            rounds.setdefault(int(m.group(1)), []).append((m.group(2), path))
        elif not path.name.endswith("-icon.svg"):
            errors.append(f"{path.name} is not named iteration-<N>.svg or iteration-<N><a-e>.svg (left out)")
    return [(n, [p for _, p in sorted(files)]) for n, files in sorted(rounds.items(), reverse=True)]


def load_notes(folder: Path, errors: list) -> dict:
    """notes.json: file name to the one-sentence change; a missing file means no notes."""
    path = folder / "notes.json"
    if not path.exists():
        return {}
    try:
        notes = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"{path} is not valid JSON ({e}); notes left out")
        return {}
    if not isinstance(notes, dict):
        errors.append(f"{path} is not an object of file name to sentence; notes left out")
        return {}
    return {str(k): str(v) for k, v in notes.items()}


def iteration_icons(files: list[Path], svg_dir: Path, errors: list) -> dict[Path, str]:
    """The icon each iteration is shown with: a -icon.svg beside it, else its <g id="icon"> lifted out
    by icon-extract.py when the file is a lockup and Inkscape exists; a file missing from the result
    is shown whole."""
    icons, to_extract = {}, []
    for path in files:
        beside = path.with_name(f"{path.stem}-icon.svg")
        if beside.exists():
            icons[path] = str(beside)
            continue
        try:
            ids = {el.get("id") for el in ET.parse(path).getroot().iter() if el.tag.split("}")[-1] == "g"}
        except (ET.ParseError, OSError):
            continue
        if {"icon", "wordmark"} <= ids:
            to_extract.append(path)
    if to_extract and not shutil.which("inkscape"):
        errors.append("Inkscape not found, so the icon of a lockup is not lifted out; the whole file is shown "
                      "at 64/32/16 px. Put an iteration-<N>-icon.svg beside the file, or install Inkscape")
        return icons

    def extract(path):
        dst = svg_dir / f"_{path.stem}-icon-source.svg"
        run = subprocess.run([sys.executable, str(HERE / "icon-extract.py"), str(path), str(dst)],
                             capture_output=True, text=True, timeout=120)
        return path, dst, run

    with futures.ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
        for path, dst, run in pool.map(extract, to_extract):
            if run.returncode == 0 and dst.exists():
                icons[path] = str(dst)
            else:
                errors.append(f"{path.name}: icon-extract.py failed ({(run.stderr or run.stdout).strip()[:200]}); "
                              f"the whole file is shown")
    return icons


class IterationsBoard(Board):
    """One row per refine round, newest first; each tile is labelled so the person can answer "2b"."""

    def __init__(self, rounds: list[tuple[int, list[Concept]]], derived: dict, notes: dict,
                 brand: dict, t: dict, out: Path):
        super().__init__([c for _, cs in rounds for c in cs], derived, brand, t, out)
        self.rounds, self.notes = rounds, notes

    def iteration(self, c: Concept) -> str:
        t, d = self.t, self.d[c.id]
        label = c.id.removeprefix("iteration-")
        file_name = c.lockup.name if c.lockup else c.raw["files"]["lockup"]
        note = self.notes.get(file_name) or self.notes.get(label, "")
        head = (f'<header class="it-head"><span class="it-label">{esc(label)}</span>'
                f'<span class="it-file">{esc(file_name)}</span></header>'
                + (f'<p class="it-note">{esc(note)}</p>' if note else ""))
        if not d.files:
            return f'<div class="iteration">{head}<div class="missing">{esc(t["missing_file"].format(path=file_name))}</div></div>'
        paper = self.tile(c.palette["paper"], self.img(d.files["lockup"], 520, 220, label), t["iter_tile_paper"],
                          klass="it-paper")
        dark_cap = t["tile_dark"] if c.icon != c.lockup else t["iter_tile_dark"]
        dark = self.tile(c.dark, self.img(d.files["icon_dark"], 120, 120), dark_cap,
                         t.get(d.notes.get("icon_dark", ""), ""), klass="it-dark")
        return f'<div class="iteration" id="i-{esc(label)}">{head}{paper}{dark}{self.sizes_tile(c, d)}</div>'

    def round(self, n: int, cs: list[Concept]) -> str:
        t = self.t
        count = t["iter_count_one"] if len(cs) == 1 else t["iter_count_many"].format(n=len(cs))
        cols = max(3, len(cs))
        return (f'<section class="round"><header class="r-head"><h2>{esc(t["iter_round"].format(n=n))}</h2>'
                f'<p class="kicker">{esc(count)}</p></header>'
                f'<div class="its" style="grid-template-columns:repeat({cols},1fr)">'
                + "".join(self.iteration(c) for c in cs) + "</div></section>")

    def index(self) -> str:
        t = self.t
        title = esc(self.brand.get("name") or t["iter_kicker"])
        cover = (f'<header class="cover it-cover"><p class="kicker">{esc(t["iter_kicker"])}</p><h1>{title}</h1>'
                 f'<p class="lede">{esc(t["iter_lede"])}</p></header>')
        rounds = "".join(self.round(n, cs) for n, cs in self.rounds)
        return self.page(cover + rounds + f'<footer><p>{esc(t["iter_footer"])}</p></footer>', "iterations",
                         title_key="iter_doc_title")


# ---------------------------------------------------------------- PNG through the browser

def page_height(html_path: Path) -> int:
    import browser
    exe = browser.find_browser()
    flags = browser._base_flags(exe)
    with tempfile.TemporaryDirectory(prefix="slm-chrome-") as profile:
        proc = subprocess.run([exe, f"--user-data-dir={profile}", *flags, f"--window-size={PAGE_WIDTH},1000",
                               "--dump-dom", html_path.resolve().as_uri()],
                              capture_output=True, text=True, timeout=120)
    m = re.search(r'data-h="(\d+)"', proc.stdout)
    return int(m.group(1)) if m else 6000


def render_png(html_path: Path, png: Path, scale: float) -> tuple[list[tuple[Path, int, int]], float]:
    """Screenshot a page; a page taller than one surface is written as several PNGs.

    Returns ([(png, first css px, last css px), ...], seconds). The slices are
    <stem>.png, <stem>-2.png, ... and each covers the next stretch of the page.
    """
    import browser
    t0 = time.time()
    h = page_height(html_path)
    # Chromium refuses to paint a surface taller than 16384 device pixels.
    cap = int(16000 / scale)
    if h <= cap:
        browser.screenshot(html_path, png, PAGE_WIDTH, h, scale)
        return [(png, 0, h)], time.time() - t0
    written = []
    for n, y0 in enumerate(range(0, h, cap), start=1):
        y1 = min(h, y0 + cap)
        out = png if n == 1 else png.with_name(f"{png.stem}-{n}{png.suffix}")
        # A temporary copy beside the page (so relative paths still work) shifted up by the slice offset.
        tmp = html_path.with_name(f"_slice-{html_path.stem}-{n}.html")
        shift = f"<style>body{{position:relative;top:-{y0}px}}</style></head>"
        tmp.write_text(html_path.read_text(encoding="utf-8").replace("</head>", shift, 1), encoding="utf-8")
        try:
            browser.screenshot(tmp, out, PAGE_WIDTH, y1 - y0, scale)
        finally:
            tmp.unlink(missing_ok=True)
        written.append((out, y0, y1))
    return written, time.time() - t0


# ---------------------------------------------------------------- contact sheet

def find_rasteriser() -> str | None:
    for name in ("resvg", "rsvg-convert", "inkscape"):
        if shutil.which(name):
            return name
    return None


def rasterise(tool: str, svg: Path, png: Path, w: int, h: int) -> Path:
    if tool == "resvg":
        # resvg takes one dimension and keeps the aspect; pick the one that binds.
        sw, sh = svg_size(svg)
        cmd = ["resvg", str(svg), str(png)] + (["-w", str(w)] if sw / sh >= w / h else ["-h", str(h)])
    elif tool == "rsvg-convert":
        cmd = ["rsvg-convert", "-a", "-w", str(w), "-h", str(h), "-o", str(png), str(svg)]
    else:
        cmd = ["inkscape", str(svg), "--export-type=png", f"--export-filename={png}", f"--export-width={w}"]
    subprocess.run(cmd, capture_output=True, check=False, timeout=60)
    if not png.exists():
        raise RuntimeError(f"{tool} could not render {svg}")
    return png


def label_font(size: int, bold: bool = False):
    from PIL import ImageFont
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold else []) + \
            ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf", "Helvetica.ttc", "/System/Library/Fonts/Helvetica.ttc"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def contact_sheet(concepts: list[Concept], out: Path, t: dict) -> Path:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        sys.exit("gallery --sheet: needs Pillow for the contact sheet. Install it with `pip install pillow`; "
                 "the full board (without --sheet) does not need it.")
    tool = find_rasteriser()
    if not tool:
        sys.exit("gallery --sheet: no SVG rasteriser found. Install resvg (one binary, see scripts/lib.sh) "
                 "or rsvg-convert or Inkscape.")
    live = [c for c in concepts if c.lockup]
    if not live:
        sys.exit("gallery --sheet: no concept has a file to draw.")
    LOCK_MAX_W, CELL = 900, 256
    jobs = []
    with tempfile.TemporaryDirectory(prefix="slm-sheet-") as tmp:
        tmp = Path(tmp)
        for c in live:
            icon_svg = write_svg(mono_black(c.icon), tmp / f"{c.id}-icon.svg")
            lock_svg = write_svg(mono_black(c.lockup), tmp / f"{c.id}-lockup.svg")
            lw, lh = fit(svg_size(lock_svg), LOCK_MAX_W, CELL)
            for key, svg, w, h in (("icon", icon_svg, CELL, CELL), ("lockup", lock_svg, lw, lh),
                                   ("s32", icon_svg, 32, 32), ("s16", icon_svg, 16, 16)):
                jobs.append((c.id, key, svg, tmp / f"{c.id}-{key}.png", w, h))
        with futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
            done = list(pool.map(lambda j: (j[0], j[1], rasterise(tool, j[2], j[3], j[4], j[5])), jobs))
        tiles = {(cid, key): Image.open(p).convert("RGBA") for cid, key, p in done}

        pad, label_w, gap = 32, 200, 48
        lock_w = max(tiles[(c.id, "lockup")].width for c in live)
        cols = [label_w, CELL, lock_w, 32, 16]
        width = pad * 2 + sum(cols) + gap * (len(cols) - 1)
        head_h, row_h = 44, CELL + 40
        sheet = Image.new("RGB", (width, pad + head_h + row_h * len(live) + pad - 16), "white")
        draw = ImageDraw.Draw(sheet)
        f_head, f_id, f_name = label_font(13), label_font(22, bold=True), label_font(13)
        xs, x = [], pad
        for w in cols:
            xs.append(x)
            x += w + gap
        for x0, text in zip(xs[1:], (t["sheet_icon"], t["sheet_lockup"], t["sheet_32"], t["sheet_16"])):
            draw.text((x0, pad), text, fill="#777777", font=f_head)
        for r, c in enumerate(live):
            y = pad + head_h + r * row_h
            draw.line([(pad, y - 12), (width - pad, y - 12)], fill="#E2E2E2")
            draw.text((xs[0], y + 6), c.id, fill="#000000", font=f_id)
            words, line, lines = c.name.split(), "", []
            for wd in words:
                trial = f"{line} {wd}".strip()
                if draw.textlength(trial, font=f_name) > label_w - 12 and line:
                    lines.append(line)
                    line = wd
                else:
                    line = trial
            lines.append(line)
            for i, ln in enumerate(lines[:4]):
                draw.text((xs[0], y + 42 + i * 18), ln, fill="#555555", font=f_name)
            for col, key in ((1, "icon"), (2, "lockup"), (3, "s32"), (4, "s16")):
                im = tiles[(c.id, key)]
                oy = y + (CELL - im.height) // 2
                sheet.paste(im, (xs[col], oy), im)
        png = out / "sheet.png"
        sheet.save(png, optimize=False)
    return png


# ---------------------------------------------------------------- main

def load_brand(cpath: Path, data: dict) -> dict:
    if not data.get("brand"):
        return {}
    bpath = (cpath.parent / data["brand"]).resolve()
    if bpath.exists():
        return load_json(bpath)
    print(f"gallery: WARN brand file {bpath} not found; using concept palettes only.", file=sys.stderr)
    return {}


def write_pngs(pages: list[tuple[Path, Path]], out: Path, scale: float) -> int:
    """Screenshot each (html, png) pair; 69 when no browser exists, 1 when a render fails."""
    import browser
    if not browser.find_browser():
        print("gallery: --png skipped: no Chromium-family browser found. Install Chrome or Chromium, or set "
              "CHROME=/path/to/chrome. index.html is written and opens in any browser.", file=sys.stderr)
        return 69
    t1 = time.time()
    targets = {png.name for _, png in pages}
    for _, png in pages:   # slices of an earlier, taller run (not another page's own PNG)
        for old in out.glob(f"{png.stem}-[0-9]*.png"):
            if old.name not in targets and old.stem[len(png.stem) + 1:].isdigit():
                old.unlink()
    status = 0
    try:
        with futures.ThreadPoolExecutor(max_workers=4) as pool:
            for parts, secs in pool.map(lambda pp: render_png(pp[0], pp[1], scale), pages):
                for png, y0, y1 in parts:
                    print(f"  {png.name:24s} {PAGE_WIDTH}x{y1 - y0} css px (y {y0}-{y1})  {secs:.1f}s")
                if len(parts) > 1:
                    print(f"  {parts[0][0].stem}: {len(parts)} files, the page is taller than one screenshot allows")
    except RuntimeError as e:
        print(f"gallery: PNG render failed: {e}", file=sys.stderr)
        status = 1
    print(f"  PNGs done in {time.time() - t1:.1f}s")
    return status


def fresh_svg_dir(out: Path) -> Path:
    svg_dir = out / "svg"
    if svg_dir.exists():
        shutil.rmtree(svg_dir)
    svg_dir.mkdir()
    return svg_dir


def run_iterations(a, t: dict, out: Path, t0: float) -> int:
    folder = Path(a.iterations).resolve()
    if not folder.is_dir():
        sys.exit(f"gallery: {folder} is not a folder. Pass the folder that holds iteration-<N>.svg files.")
    brand, palette = {}, {}
    if a.concepts:
        cpath = Path(a.concepts).resolve()
        data = load_json(cpath)
        brand = load_brand(cpath, data)
        if a.concept:
            raw = {safe_id(r.get("id", i + 1)): r for i, r in enumerate(data.get("concepts") or [])}
            chosen = raw.get(safe_id(a.concept))
            if chosen is None:
                sys.exit(f"gallery: no concept {a.concept!r} in {cpath} (ids: {', '.join(raw) or 'none'}).")
            palette = chosen.get("palette") or {}
    elif (folder.parent / "brand.json").exists():
        brand = load_json(folder.parent / "brand.json")
    errors: list[str] = []
    found = find_iterations(folder, errors)
    if not found:
        sys.exit(f"gallery: no iteration-<N>.svg or iteration-<N><a-e>.svg in {folder}.")
    notes = load_notes(folder, errors)
    svg_dir = fresh_svg_dir(out)
    icons = iteration_icons([p for _, files in found for p in files], svg_dir, errors)
    rounds = []
    index = 0
    for n, files in found:
        cs = []
        for path in files:
            raw = {"id": path.stem, "palette": palette, "files": {"lockup": path.name, "icon": icons.get(path)}}
            cs.append(Concept(raw, index, folder, brand.get("palette") or {}, errors))
            index += 1
        rounds.append((n, cs))
    derived = {c.id: Derived(c, svg_dir) for _, cs in rounds for c in cs}
    board = IterationsBoard(rounds, derived, notes, brand, t, out)
    page = out / "index.html"
    page.write_text(board.index(), encoding="utf-8")
    print(f"wrote {page}  ({len(rounds)} rounds, {len(derived)} iterations, {a.lang}, {time.time() - t0:.2f}s)")
    status = write_pngs([(page, out / "iterations.png")], out, a.scale) if a.png else 0
    for e in errors:
        print(f"  WARN {e}", file=sys.stderr)
    return status


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("concepts", nargs="?", help="path to concepts.json (optional with --iterations)")
    ap.add_argument("--out", default="out/gallery", help="output folder (default out/gallery)")
    ap.add_argument("--lang", default="en", choices=langs, help="language of the page's labels")
    ap.add_argument("--png", action="store_true",
                    help="also write gallery.png and concept-<id>.png (iterations.png with --iterations)")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="device scale for --png; 1 keeps 16 px icons at 16 real pixels (default 1)")
    ap.add_argument("--sheet", action="store_true",
                    help="write only sheet.png, a black-only contact sheet for the designer's review")
    ap.add_argument("--iterations", metavar="DIR",
                    help="instead of the concepts: the refine rounds in DIR (iteration-<N>[a-e].svg), newest first")
    ap.add_argument("--concept", metavar="ID",
                    help="with --iterations and concepts.json: take the colours of this concept")
    a = ap.parse_args()
    if a.iterations and a.sheet:
        ap.error("--sheet and --iterations do not combine")
    if a.concept and not (a.iterations and a.concepts):
        ap.error("--concept needs --iterations and the concepts.json path")
    if not a.iterations and not a.concepts:
        ap.error("give concepts.json, or --iterations DIR")

    t0 = time.time()
    t = strings(a.lang)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if a.iterations:
        return run_iterations(a, t, out, t0)

    cpath = Path(a.concepts).resolve()
    data = load_json(cpath)
    if data.get("schema") != 1:
        print(f"gallery: WARN {cpath} has schema {data.get('schema')!r}; this script reads schema 1.", file=sys.stderr)
    brand = load_brand(cpath, data)
    raw = data.get("concepts") or []
    if not raw:
        sys.exit(f"gallery: {cpath} lists no concepts.")
    errors: list[str] = []
    concepts = [Concept(r, i, cpath.parent, brand.get("palette") or {}, errors) for i, r in enumerate(raw)]
    ids = [c.id for c in concepts]
    if len(set(ids)) != len(ids):
        sys.exit(f"gallery: concept ids repeat ({', '.join(ids)}); give each concept its own id.")

    if a.sheet:
        from pyenv import ensure
        ensure("PIL")
        png = contact_sheet(concepts, out, t)
        for e in errors:
            print(f"  WARN {e}", file=sys.stderr)
        print(f"wrote {png}  ({len([c for c in concepts if c.lockup])} concepts, {time.time() - t0:.2f}s)")
        return 1 if any("neither" in e for e in errors) else 0

    svg_dir = fresh_svg_dir(out)
    derived = {c.id: Derived(c, svg_dir) for c in concepts}
    board = Board(concepts, derived, brand, t, out)
    index = out / "index.html"
    index.write_text(board.index(), encoding="utf-8")
    print(f"wrote {index}  ({len(concepts)} concepts, {a.lang}, {time.time() - t0:.2f}s)")

    status = 0
    if a.png:
        pages = [(index, out / "gallery.png")]
        singles = []
        for c in concepts:
            p = out / f"_concept-{c.id}.html"
            p.write_text(board.single(c), encoding="utf-8")
            singles.append(p)
            pages.append((p, out / f"concept-{c.id}.png"))
        try:
            status = write_pngs(pages, out, a.scale)
        finally:
            for p in singles:
                p.unlink(missing_ok=True)

    for e in errors:
        print(f"  WARN {e}", file=sys.stderr)
    if any("neither" in e for e in errors):
        status = status or 1
    return status


if __name__ == "__main__":
    sys.exit(main())
