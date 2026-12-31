#!/usr/bin/env python3
"""The sketch round: from rough tries to the one numbered sheet a person chooses from.

A sketch folder belongs to one manner and holds tries/ (rough drawings) and four
finals: final-N-sheet.svg (the whole logo on its ground), final-N-lockup.svg (the
same without the ground, one dark ink) and, for a logo with an emblem,
final-N-emblem.svg (the emblem alone on its ground).

  tries FOLDER        contact sheets of tries/*.svg, so the sketcher looks at them together.
  check FOLDER        what a script can decide about the finals: files present, no live
                      text, nothing external, group ids, an emblem that keeps its thin
                      places at 20 mm and its detail at 32 px, an emblem on every final
                      when brand.json says app_icon_first. Exit 1 on a FAIL; a WARN is
                      for the sketcher to look at, such as a shape set off the centre of
                      the shape around it, which may well be meant.
  read FOLDERS...     numbers the finals in a shuffled order that stays the same in later
                      calls, and writes what the blind readers look at: NN-emblem.png,
                      NN-name.png (the logo as it looks 160 px wide) and NN-turned.png.
  faults              compares what the readers wrote (every checks*.json) with the brand's
                      name and sector and prints which sketches go back to their sketcher
                      once, and why.
  sheet FOLDERS...    sheet.png: every sketch alone, with its name, on a product of the
                      sector and small, under its number. Nothing is ranked or left out.
  seen NUMBERS...     what the readers saw in those numbers (sees and gaps), for whoever
                      writes the story of the chosen logo.

    python3 sketches.py tries logos/sketches/r1-quiet
    python3 sketches.py check logos/sketches/r1-quiet
    python3 sketches.py read  logos/sketches/r1-*  --out out/sketches
    python3 sketches.py faults --brand logos/brand.json --out out/sketches
    python3 sketches.py sheet logos/sketches/r1-*  --brand logos/brand.json --out out/sketches --allow-download
    python3 sketches.py seen  17 --out out/sketches

Needs resvg (or rsvg-convert, Inkscape), Pillow and numpy.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pyenv import ensure  # noqa: E402

ensure("PIL", "numpy")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from gallery import ASSETS, load_json, strings, svg_size  # noqa: E402
from regions import colour_keys, filled, nested  # noqa: E402

MIN_TRIES = 24
FINALS = 4
NECK_MM = 0.75     # a thinner joint between two large parts, on an emblem printed 20 mm wide, gets a WARN
DETAIL_LOSS = 0.2  # share of the ink that changes when the emblem is drawn at 32 px; above it, a WARN
RUDE_FIX, RUDE_NOTE = 3, 5  # of ten passers-by, the readers' average: goes back, and is said on the sheet
LOGO_FLOOR = 3     # the blind reader's 1-5 "looks like a logo"; below it the sketch is redrawn once
# A shape inside another, off that one's centre by a share of its size within this band, gets a WARN:
# less reads as centred, more as placed on purpose (two cards side by side, a band along the top).
OFF_CENTRE = (0.03, 0.12)


def die(msg: str):
    sys.exit(f"sketches: {msg}")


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


def render(svg: Path, w: int, h: int) -> Image.Image:
    tool = find_rasteriser() or die("no SVG rasteriser found; install resvg (see scripts/lib.sh)")
    with tempfile.TemporaryDirectory(prefix="slm-sk-") as tmp:
        return Image.open(rasterise(tool, svg, Path(tmp) / "r.png", w, h)).convert("RGBA")


def flat(im: Image.Image, bg="white") -> Image.Image:
    base = Image.new("RGBA", im.size, bg)
    base.alpha_composite(im)
    return base.convert("RGB")


# ---------------------------------------------------------------- tries

def cmd_tries(a) -> int:
    folder = Path(a.folder)
    files = sorted((folder / "tries").glob("*.svg"), key=lambda p: [int(x) if x.isdigit() else x
                                                                    for x in re.split(r"(\d+)", p.stem)])
    if not files:
        die(f"no SVG in {folder / 'tries'}")
    for old in (folder / "tries").glob("sheet-*.png"):
        old.unlink()
    cell, pad, cols, rows, font = 220, 16, 6, 5, label_font(15)
    with futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        tiles = list(pool.map(lambda f: flat(render(f, cell, cell)), files))
    step = cols * rows
    for p in range(0, len(files), step):
        part = list(zip(files, tiles))[p:p + step]
        sheet = Image.new("RGB", (cols * (cell + pad) + pad, -(-len(part) // cols) * (cell + pad + 22) + pad), "white")
        d = ImageDraw.Draw(sheet)
        for k, (f, im) in enumerate(part):
            x, y = pad + k % cols * (cell + pad), pad + k // cols * (cell + pad + 22)
            d.text((x, y), f.stem, fill="#777777", font=font)
            sheet.paste(im, (x + (cell - im.width) // 2, y + 20 + (cell - im.height) // 2))
        out = folder / "tries" / f"sheet-{p // step + 1}.png"
        sheet.save(out)
        print(f"wrote {out}  ({len(part)} tries)")
    return 0


# ---------------------------------------------------------------- what can be measured on an emblem

def ink_of(svg: Path, px: int = 400) -> np.ndarray:
    """Everything that is not the ground; the ground is the colour of the corner."""
    im = np.asarray(flat(render(svg, px, px))).astype(int)
    return np.abs(im - im[1, 1]).sum(2) > 90


def extent(ink: np.ndarray) -> int:
    ys, xs = np.where(ink)
    return int(max(np.ptp(ys), np.ptp(xs))) + 1 if len(ys) else 0


def big_parts(mask: np.ndarray, least: float) -> int:
    """How many connected parts are larger than `least` pixels (run-based labelling)."""
    parent: list[int] = []
    area: list[int] = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    above: list[tuple[int, int, int]] = []
    for row in mask:
        edge = np.flatnonzero(np.diff(np.concatenate(([0], row.view(np.int8), [0]))))
        runs = []
        for s, e in zip(edge[::2], edge[1::2]):
            i = len(parent)
            parent.append(i)
            area.append(int(e - s))
            for s2, e2, j in above:
                if s2 < e and s < e2:
                    a, b = find(i), find(j)
                    if a != b:
                        parent[a] = b
                        area[b] += area[a]
            runs.append((s, e, i))
        above = runs
    return sum(area[i] > least for i in range(len(parent)) if parent[i] == i)


def erode(mask: np.ndarray, r: int) -> np.ndarray:
    p, out, (h, w) = np.pad(mask, r), np.ones_like(mask), mask.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy * dy + dx * dx <= r * r:
                out &= p[r + dy:r + dy + h, r + dx:r + dx + w]
    return out


def neck_mm(ink: np.ndarray, mm: float = 20.0, limit: float = 1.0) -> float | None:
    """Width of the thinnest place that holds two large parts together, or None above `limit`."""
    size = extent(ink)
    if not size:
        return None
    least, start = 0.04 * ink.sum(), None
    for r in range(1, int(limit * size / mm / 2) + 2):
        start = big_parts(ink, least) if start is None else start
        if big_parts(erode(ink, r), least) > start:
            return 2 * r * mm / size
    return None


def detail_loss(svg: Path) -> float:
    """Share of the ink that is wrong after a round trip through a 32 px icon."""
    im = flat(render(svg, 400, 400))
    small = im.resize((32, 32), Image.LANCZOS).resize(im.size, Image.BICUBIC)
    a, b = np.asarray(im).astype(int), np.asarray(small).astype(int)
    ink = np.abs(a - a[1, 1]).sum(2) > 90
    return float((np.abs(a - b).sum(2) > 150).sum() / max(1, ink.sum()))


# ---------------------------------------------------------------- check

def local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def off_centre(svg: Path, px: int = 160) -> list[tuple[float, str]]:
    """A shape inside another one that nearly, but not quite, sits on that one's centre: how far, and which way."""
    lab, pairs = nested(colour_keys(np.asarray(flat(render(svg, px, px)))))
    area = np.bincount(lab.ravel())
    found = []
    for i, j, shape in pairs:
        box = filled(lab == j)
        if area[j] < 0.5 * box.sum():
            continue  # the outer is a frame: this is its fill, not a shape placed on a field
        (sy, sx), (by, bx) = (np.argwhere(shape).mean(0), np.argwhere(box).mean(0))
        size = extent(box)
        dy, dx = (sy - by) / size, (sx - bx) / size
        if OFF_CENTRE[0] < max(abs(dy), abs(dx)) < OFF_CENTRE[1]:
            way = ("low" if dy > 0 else "high") if abs(dy) >= abs(dx) else ("right" if dx > 0 else "left")
            found.append((max(abs(dy), abs(dx)), way))
    return found


def brand_near(folder: Path) -> dict:
    """logos/brand.json for a folder in logos/sketches/, or nothing."""
    f = folder.resolve().parent.parent / "brand.json"
    return load_json(f) if f.exists() else {}


def cmd_check(a) -> int:
    folder = Path(a.folder)
    fails, warns = [], []
    app_icon_first = bool((load_json(Path(a.brand)) if a.brand else brand_near(folder)).get("app_icon_first"))
    tries = {p.read_bytes() for p in (folder / "tries").glob("*.svg")}
    if len(tries) < a.min_tries:
        fails.append(f"tries/: {len(tries)} different drawings, at least {a.min_tries} wanted (one SVG per try)")
    if not (folder / "notes.md").exists():
        fails.append("notes.md is missing")
    emblems = 0
    for n in range(1, a.finals + 1):
        for kind in ("sheet", "lockup", "emblem"):
            f = folder / f"final-{n}-{kind}.svg"
            if not f.exists():
                if kind != "emblem":
                    fails.append(f"{f.name} is missing")
                elif app_icon_first:
                    fails.append(f"{f.name} is missing: brand.json says the logo is used first as an app icon, "
                                 f"so every final has an emblem")
                continue
            try:
                root = ET.parse(f).getroot()
            except ET.ParseError as e:
                fails.append(f"{f.name}: not valid XML ({e})")
                continue
            els = list(root.iter())
            ids = {el.get("id") for el in els}
            if not root.get("viewBox"):
                fails.append(f"{f.name}: no viewBox")
            if any(local(el.tag) in ("text", "tspan", "image", "script", "foreignObject") for el in els):
                fails.append(f"{f.name}: live text, an image or a script; letters and shapes are paths")
            if any(local(k) == "href" and not str(v).startswith("#") for el in els for k, v in el.attrib.items()) \
                    or "@import" in f.read_text(encoding="utf-8"):
                fails.append(f"{f.name}: refers to another file")
            want = {"emblem": ["ground", "icon"], "sheet": ["ground", "wordmark"], "lockup": ["wordmark"]}[kind]
            if kind != "emblem" and (folder / f"final-{n}-emblem.svg").exists():
                want.append("icon")
            for i in want:
                if i not in ids:
                    fails.append(f'{f.name}: no element with id="{i}"')
            if kind == "lockup" and "ground" in ids:
                fails.append(f"{f.name}: the lockup has no ground")
            if kind != "emblem":
                continue
            emblems += 1
            ink = ink_of(f)
            if not ink.any():
                fails.append(f"{f.name}: renders empty")
                continue
            neck, loss = neck_mm(ink, limit=NECK_MM), detail_loss(f)
            if neck is not None and neck < NECK_MM:
                warns.append(f"{f.name}: two large parts hang together by {neck:.2f} mm on a 20 mm print; "
                             f"widen the joint or part them clearly")
            if loss > DETAIL_LOSS:
                warns.append(f"{f.name}: {loss:.0%} of the mark changes at 32 px; look at it small and take detail away")
            for off, way in off_centre(f):
                warns.append(f"{f.name}: a shape inside another sits {off:.0%} {way} of its centre; "
                             f"keep it if that is meant or looks better, centre it if not")
    for w in warns:
        print(f"  WARN {w}")
    for f in fails:
        print(f"  FAIL {f}")
    print(f"{folder}: {'ok' if not fails else 'not finished'} ({len(tries)} tries, {emblems} emblems, "
          f"{len(warns)} to look at)")
    return 1 if fails else 0


# ---------------------------------------------------------------- numbering and the reader's pictures

def numbered(folders: list[str], out: Path, seed: int) -> dict[int, Path]:
    """number -> path without its suffix (…/final-2). Numbers given earlier never change."""
    key_file = out / "key.json"
    key = {int(k): v for k, v in json.loads(key_file.read_text()).items()} if key_file.exists() else {}
    known, fresh, wanted = set(key.values()), [], set()
    for f in folders:
        finals = sorted(Path(f).resolve().glob("final-*-sheet.svg"))
        if not finals:
            die(f"no final-N-sheet.svg in {f}")
        for s in finals:
            stem = os.path.relpath(str(s)[:-len("-sheet.svg")], out.resolve())
            wanted.add(stem)
            if stem not in known:
                fresh.append(stem)
    random.Random(seed + len(key)).shuffle(fresh)
    start = max(key, default=0) + 1
    key.update({start + i: s for i, s in enumerate(fresh)})
    out.mkdir(parents=True, exist_ok=True)
    key_file.write_text(json.dumps(key, indent=1) + "\n")
    return {n: (out / s).resolve() for n, s in sorted(key.items()) if s in wanted}


def part(stem: Path, kind: str) -> Path:
    return stem.with_name(f"{stem.name}-{kind}.svg")


def rounds(out: Path) -> list[Path]:
    """The copies of earlier readers' notes, oldest first."""
    return sorted((out / "earlier").glob("*"), key=lambda p: int(p.name))


def keep_notes(out: Path) -> None:
    """The next readers write over checks*.json, and may be shown other numbers: keep what these ones wrote."""
    if notes := list(out.glob("checks*.json")):
        kept = rounds(out)
        new = out / "earlier" / str(int(kept[-1].name) + 1 if kept else 1)
        new.mkdir(parents=True)
        for f in notes:
            shutil.copy2(f, new / f.name)


def cmd_read(a) -> int:
    out = Path(a.out)
    keep_notes(out)
    items = numbered(a.folders, out, a.seed)
    pics = out / "read"
    pics.mkdir(parents=True, exist_ok=True)
    for old in pics.glob("*.png"):
        old.unlink()
    for n, stem in items.items():
        small = flat(render(part(stem, "sheet"), 160, 160))
        small.resize((small.width * 4, small.height * 4), Image.BICUBIC).save(pics / f"{n:02d}-name.png")
        ink = flat(render(part(stem, "lockup"), 560, 420))  # one dark ink, as on a stamp or a pen
        turned = [ink] + [ink.transpose(t) for t in (Image.ROTATE_90, Image.ROTATE_270, Image.ROTATE_180)]
        row = Image.new("RGB", (sum(t.width + 20 for t in turned) - 20, max(t.height for t in turned)), "white")
        x = 0
        for t in turned:
            row.paste(t, (x, 0))
            x += t.width + 20
        row.save(pics / f"{n:02d}-turned.png")
        if part(stem, "emblem").exists():
            flat(render(part(stem, "emblem"), 800, 800)).save(pics / f"{n:02d}-emblem.png")
    files = [f for kind in ("emblem", "name", "turned") for f in sorted(pics.glob(f"*-{kind}.png"))]
    (pics / "list.txt").write_text("".join(f"{f.name}\n" for f in files))
    print(f"wrote {pics}: sketches {', '.join(map(str, items))}")
    return 0


# ---------------------------------------------------------------- faults

def plain(text) -> str:
    """Letters and digits only, case ignored: spacing and line breaks are layout, not spelling.
    A plain stroke can be i, I, l or 1 in many typefaces, so those count as one letter."""
    text = unicodedata.normalize("NFC", str(text or "")).replace("\u0130", "i").casefold()
    return "".join(ch for ch in text if ch.isalnum()).translate(str.maketrans("i\u01311", "lll"))


def as_list(v) -> list[str]:
    return [str(x) for x in (v if isinstance(v, list) else [v] if v else []) if str(x).strip()]


def one_reader(f: Path) -> dict[int, dict]:
    """number -> what the reader of one checks*.json wrote about it."""
    checks: dict[int, dict] = {}
    for n, c in load_json(f).items():  # a reader may write "17-emblem" and "17-name" as two entries
        checks.setdefault(int(str(n).split("-")[0]), {}).update({q: v for q, v in c.items() if v not in (None, "", [])})
    return checks


def readings(out: Path) -> dict[int, list[dict]]:
    """number -> what each reader wrote about it, from every checks*.json."""
    asked = [int(x.split("-")[0]) for x in (out / "read" / "list.txt").read_text().split()]
    found: dict[int, list[dict]] = {}
    for f in sorted(out.glob("checks*.json")):
        checks = one_reader(f)
        unread = sorted(set(asked) - set(checks))
        if unread:
            die(f"{f.name} has no entry for {', '.join(map(str, unread))}; have the reader finish them")
        for n in set(asked):
            found.setdefault(n, []).append(checks[n])
    return found


def right_names(brand: dict) -> set[str]:
    spelled = [str(brand.get("name") or "")] + [str(x) for x in brand.get("also_reads") or []]
    return name_parts({plain(x) for x in spelled}, spelled)


def name_parts(names: set[str], spelled: list[str]) -> set[str]:
    """Each name, and every run of its whole words: a reader writes only the largest line of lettering."""
    runs = set(names)
    for name in spelled:
        words = [plain(w) for w in re.split(r"[^\w]+", str(name)) if plain(w)]
        runs |= {"".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}
    return runs


def misread(entries: list[dict], names: set[str]) -> list[str]:
    """Readings that are not the name or a line of it; a shape the reader put in brackets is a misreading."""
    return [str(c.get("reading")) for c in entries
            if plain(c.get("reading")) not in names or "[" in str(c.get("reading"))]


def rude(entries: list[dict]) -> tuple[float, list[str]]:
    """The readers' average of how many of ten people think of something embarrassing, and what it is."""
    seen = [[x for x in c.get("awkward") or [] if isinstance(x, dict)] for c in entries]
    worst = [max((float(x.get("of_ten") or 0) for x in s), default=0.0) for s in seen]
    return sum(worst) / max(1, len(worst)), [str(x.get("what")) for s in seen for x in s]


def all_named_rude(entries: list[dict]) -> bool:
    """Every reader saw something embarrassing by themselves, however few others they think would."""
    return bool(entries) and all(any(isinstance(x, dict) for x in c.get("awkward") or []) for c in entries)


def cmd_faults(a) -> int:
    out = Path(a.out)
    brand = load_json(Path(a.brand))
    names, sector = right_names(brand), str(brand.get("sector") or "").strip()
    found = readings(out) or die(f"no checks*.json in {out}; start the readers first")
    key = {int(k): v for k, v in load_json(out / "key.json").items()}
    again, by_folder = 0, {}
    for n, entries in sorted(found.items()):
        def said(field):
            return [x for c in entries for x in as_list(c.get(field))]

        fix = [f'the name was read as "{r}"' for r in misread(entries, names)] + [f"drawing: {x}" for x in said("broken")]
        of_ten, what = rude(entries)
        if of_ten >= RUDE_FIX:
            fix += [f"about {of_ten:.0f} of 10 people will think of {x}" for x in what]
        fix += [f'a stranger took it for {" or ".join(as_list(c.get("sees"))) or "nothing clear"}, not for a logo ({c["logo"]}/5)'
                for c in entries if isinstance(c.get("logo"), (int, float)) and c["logo"] < LOGO_FLOOR]
        look = said("letter_risk") + [f"like an existing logo: {x}" for x in said("resembles")]
        look += [f"the empty space shows {x}" for x in said("gaps")]
        shops = list(dict.fromkeys(said("shop")))
        if shops and sector:
            look += [f"a stranger placed it in: {'; '.join(shops)} (this brand: {sector}); "
                     f"if that is another trade, the form tells the wrong story"]
        again += bool(fix)
        if fix or look:
            folder, name = os.path.split(os.path.normpath(out / key[n]))
            by_folder.setdefault(folder, []).extend(
                [f"  {n} ({name})"] + [f"    FIX   {x}" for x in fix] + [f"    LOOK  {x}" for x in look])
    for folder, rows in sorted(by_folder.items()):
        print("\n".join([folder] + rows))
    print(f"{again} of {len(found)} sketches go back to their sketcher once")
    return 0


# ---------------------------------------------------------------- what was seen, for the story

def cmd_seen(a) -> int:
    out = Path(a.out)
    newest_first = [[(f.name, one_reader(f)) for f in sorted(d.glob("checks*.json"))]
                    for d in [out] + rounds(out)[::-1]]
    for n in a.numbers:
        notes = next((r for r in newest_first if any(n in checks for _, checks in r)), None)
        if notes is None:
            die(f"no reader's notes for {n} in {out}")
        print(n)
        for name, checks in notes:
            for field in ("sees", "gaps"):
                if said := as_list(checks.get(n, {}).get(field)):
                    print(f"  {name} {field}: {', '.join(said)}")
    return 0


# ---------------------------------------------------------------- the sheet

def on_products(items: dict[int, Path], brand: dict, out: Path, a) -> dict[int, Image.Image]:
    """Each lockup printed on one object of the sector, cropped to the printed area."""
    def one(n: int) -> Path | None:
        lock, d = part(items[n], "lockup"), out / "products" / f"{n:02d}"
        done = sorted(d.glob("*.jpg"), key=lambda p: p.stat().st_mtime)
        if done and done[-1].stat().st_mtime > lock.stat().st_mtime and (not a.scene or done[-1].stem == a.scene):
            return done[-1]
        for old in done:
            old.unlink()
        cmd = [sys.executable, str(HERE / "mockup.py"), "--lockup", str(lock), "--name", str(brand.get("name") or "Logo"),
               "--sector", str(brand.get("sector") or ""), "--out", str(d), "--long-edge", "1100",
               "--lang", str(brand.get("lang") or a.lang)]
        cmd += ["--tagline", str(brand["tagline"])] if brand.get("tagline") else []
        cmd += ["--scenes", a.scene] if a.scene else ["--count", "1"]
        cmd += ["--allow-download"] if a.allow_download else []
        r = subprocess.run(cmd, capture_output=True, text=True)
        got = sorted(d.glob("*.jpg"))
        if not got:
            print(f"  WARN no product picture for {n}: {(r.stderr or r.stdout).strip()[-200:]}", file=sys.stderr)
        else:
            print(f"  {n} on {got[0].stem}", flush=True)
        return got[0] if got else None

    nums = list(items)
    files = {nums[0]: one(nums[0])}  # alone first: it may download the template the others then share
    with futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        files.update(zip(nums[1:], pool.map(one, nums[1:])))
    pics = {n: Image.open(f).convert("RGB") for n, f in files.items() if f}
    boxes = {}
    for size in {p.size for p in pics.values()}:
        same = [np.asarray(p).astype(np.int16) for p in pics.values() if p.size == size]
        w, h = size
        box = (0, 0, w, h)
        if len(same) > 2:  # where the pictures differ is where the logo is printed
            stack = np.stack(same)
            ys, xs = np.where((stack.max(0) - stack.min(0)).max(2) > 60)
            if len(ys):
                box = (int(np.percentile(xs, .5)), int(np.percentile(ys, .5)),
                       int(np.percentile(xs, 99.5)), int(np.percentile(ys, 99.5)))
        boxes[size] = box
    out_pics = {}
    for n, p in pics.items():
        x0, y0, x1, y1 = boxes[p.size]
        ratio = PROD_W / ROW_H
        hh = min(p.height, p.width / ratio, max(y1 - y0, (x1 - x0) / ratio) * 1.5)
        ww = hh * ratio
        cx = min(max((x0 + x1) / 2, ww / 2), p.width - ww / 2)
        cy = min(max((y0 + y1) / 2, hh / 2), p.height - hh / 2)
        out_pics[n] = p.crop((int(cx - ww / 2), int(cy - hh / 2), int(cx + ww / 2), int(cy + hh / 2)))
    return out_pics


ROW_H, EMB_W, LOGO_W, PROD_W, SMALL_W = 330, 330, 495, 300, 112


def contain(svg: Path, w: int, h: int) -> Image.Image:
    """The drawing on its own ground, the ground carried out to the cell's edges."""
    im = flat(render(svg, w, h))
    cell = Image.new("RGB", (w, h), im.getpixel((1, 1)))
    cell.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return cell


def cmd_sheet(a) -> int:
    out = Path(a.out)
    brand = load_json(Path(a.brand))
    t = strings(a.lang)
    items = numbered(a.folders, out, a.seed)
    found = readings(out) if list(out.glob("checks*.json")) else {}
    names = right_names(brand)
    products = {} if a.no_product else on_products(items, brand, out, a)
    prod_w = PROD_W if products else 0
    cw, gap, head, cols = EMB_W + LOGO_W + prod_w + SMALL_W, 28, 46, 2
    f_num, f_head, f_text = label_font(28, bold=True), label_font(30, bold=True), label_font(24)
    lines = [x for x in (brand.get("customer"), t["sketch_legend"] if products else t["sketch_legend_no_product"]) if x]
    top = 78 + 34 * len(lines)
    rows = -(-len(items) // cols)
    sheet = Image.new("RGB", (cols * (cw + gap) + gap, top + rows * (ROW_H + head + gap)), "white")
    d = ImageDraw.Draw(sheet)
    title = " · ".join(x for x in (brand.get("name"), brand.get("what") or brand.get("tagline")) if x)
    d.text((gap, 22), title, fill="black", font=f_head)
    for i, line in enumerate(lines):
        d.text((gap, 66 + 34 * i), line, fill="#555555", font=f_text)
    for k, (n, stem) in enumerate(items.items()):
        x, y = gap + k % cols * (cw + gap), top + k // cols * (ROW_H + head + gap)
        d.text((x, y + 4), str(n), fill="black", font=f_num)
        wrong = misread(found.get(n, []), names)
        notes = [t["sketch_reads"].format(reading=wrong[0])] if wrong else []
        of_ten, what = rude(found.get(n, []))
        if of_ten >= RUDE_NOTE or all_named_rude(found.get(n, [])):
            notes.append(t["sketch_awkward"])
            print(f"  {n} carries the rude label: {'; '.join(dict.fromkeys(what))}")
        if notes:
            d.text((x + 64, y + 9), " · ".join(notes), fill="#B3261E", font=f_text)
        y += head
        whole = part(stem, "sheet")
        flat(render(whole, 1200, 1200)).save(out / f"{n:02d}-logo.png")
        xs = x + EMB_W + LOGO_W + prod_w
        if part(stem, "emblem").exists():
            emblem = flat(render(part(stem, "emblem"), 800, 800))
            emblem.save(out / f"{n:02d}-emblem.png")
            sheet.paste(emblem.resize((EMB_W, ROW_H), Image.LANCZOS), (x, y))
            sheet.paste(contain(whole, LOGO_W, ROW_H), (x + EMB_W, y))
            d.line((x + EMB_W, y, x + EMB_W, y + ROW_H - 1), fill="white", width=3)
            for z, dy in ((72, 60), (32, 190)):
                sheet.paste(emblem.resize((z, z), Image.LANCZOS), (xs + (SMALL_W - z) // 2, y + dy))
        else:
            sheet.paste(contain(whole, EMB_W + LOGO_W, ROW_H), (x, y))
            tiny = flat(render(whole, SMALL_W - 12, ROW_H))
            sheet.paste(tiny, (xs + 6, y + (ROW_H - tiny.height) // 2))
        if n in products:
            sheet.paste(products[n].resize((prod_w, ROW_H), Image.LANCZOS), (x + EMB_W + LOGO_W, y))
        d.rectangle((x, y, x + cw - 1, y + ROW_H - 1), outline="#BBBBBB")
    png = out / "sheet.png"
    sheet.save(png, optimize=True)
    print(f"wrote {png}  ({len(items)} sketches: {', '.join(map(str, items))})")
    return 0


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("tries", help="contact sheets of a folder's rough tries")
    s.add_argument("folder")
    s = sub.add_parser("check", help="what a script can decide about a folder's finals")
    s.add_argument("folder")
    s.add_argument("--min-tries", type=int, default=MIN_TRIES)
    s.add_argument("--finals", type=int, default=FINALS)
    s.add_argument("--brand", help="brand.json (default: the one in logos/ above the folder, if any)")
    for name, text in (("read", "number the finals and write the blind reader's pictures"),
                       ("sheet", "the numbered sheet the person chooses from")):
        s = sub.add_parser(name, help=text)
        s.add_argument("folders", nargs="+")
        s.add_argument("--out", default="out/sketches")
        s.add_argument("--seed", type=int, default=1, help="shuffles the numbers (default 1)")
    s.add_argument("--brand", default="logos/brand.json")
    s.add_argument("--lang", default="en", choices=langs)
    s.add_argument("--scene", help="mockup scene id for the product picture (default: the sector's first object)")
    s.add_argument("--allow-download", action="store_true", help="let mockup.py fetch the scene when it is not cached")
    s.add_argument("--no-product", action="store_true", help="leave the product picture out")
    s.add_argument("--jobs", type=int, default=3, help="product pictures rendered at once (default 3)")
    s = sub.add_parser("faults", help="which sketches go back once, from the readers' checks*.json")
    s.add_argument("--brand", default="logos/brand.json")
    s.add_argument("--out", default="out/sketches")
    s = sub.add_parser("seen", help="what the readers saw in a number, for its story")
    s.add_argument("numbers", nargs="+", type=int)
    s.add_argument("--out", default="out/sketches")
    a = ap.parse_args()
    return {"tries": cmd_tries, "check": cmd_check, "read": cmd_read, "faults": cmd_faults, "sheet": cmd_sheet,
            "seen": cmd_seen}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
