#!/usr/bin/env python3
"""The lettering round: one chosen emblem beside several letterings, under letters that never change.

A person who likes an emblem but not the name beside it chooses lettering the way they chose the emblem: by looking and
by eliminating. Every option stands in the same lockup: the emblem at the same size against the height of the letters,
the same gap, the same line; only the letters change.

    python3 lettering.py start --emblem 16 --sketches out/sketches --brand logos/brand.json
    python3 lettering.py add --sketch 16 --note "16's own letters"
    python3 lettering.py add --font "Outfit" --weight 700 --tracking -15
    python3 lettering.py add --font "Outfit" --weight 700 --tracking -15 --text churnify --note "Outfit, lower case"
    python3 lettering.py add --file logos/work/16-thinner-word.svg --of A --note "A, one step thinner"
    python3 lettering.py sheet --lang tr
    python3 lettering.py drop H J
    python3 lettering.py pick M

`start` takes the emblem from a sketch number or from any SVG with <g id="icon">. `add` sets the name in a font through
fontpath.py (open licence only), or takes the <g id="wordmark"> of a file: a sketch's own letters, or letters drawn by
hand (a thinner stroke, a changed letter). Each option takes the next free letter; `--of` records what it varies.
`sheet` writes out/lettering/sheet.png with every option still in, large on white, small on white and on near-black,
and <letter>.svg and <letter>-ink.svg with the groups `icon` and `wordmark` for each. `pick` keeps one and drops the
rest; its <letter>.svg is where step 6 starts. Needs resvg (or rsvg-convert), Pillow, numpy and a Chromium-family browser;
a font option needs fontTools.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pyenv import ensure  # noqa: E402

ensure("PIL", "numpy")
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import browser  # noqa: E402
import finalists  # noqa: E402
import identity  # noqa: E402
from gallery import ASSETS, load_json, strings  # noqa: E402
from rounds import SHEET_CSS, Round, caption  # noqa: E402
from variants import monochrome  # noqa: E402

TOOL = "lettering.py"
NS = identity.SVG_NS
BAND = 200.0          # the letters' height above the baseline, in lockup units
EMBLEM_TO_BAND = 1.4  # the emblem's height against that band (craft.md section 8: often 1.5 to 2 times the cap height)
GAP_TO_BAND = 0.36    # the gap between emblem and letters
BODY_SHARE = 0.3      # a row with less ink than this share of the fullest row is a descender, not the letters' body
INK = finalists.INK


def die(msg: str) -> None:
    raise SystemExit(f"{TOOL}: {msg}")


def sketch_file(sketches: Path, number: int, kind: str) -> Path:
    key_file = sketches / "key.json"
    if not key_file.exists():
        die(f"{key_file} not found; run sketches.py read first, or give an SVG file")
    key = {int(k): v for k, v in load_json(key_file).items()}
    if number not in key:
        die(f"there is no sketch {number}; {key_file} has {min(key)} to {max(key)}")
    f = (sketches / f"{key[number]}-{kind}.svg").resolve()
    if not f.exists():
        die(f"sketch {number}: {f} is missing")
    return f


def needs_group(path: Path, ident: str) -> ET.Element:
    root = identity.parse_svg(path)
    if identity.find_id(root, ident) is None:
        what = "emblem" if ident == "icon" else "lettering"
        die(f"{path} has no {what} (<g id=\"{ident}\">)")
    return root


# ---------------------------------------------------------------- the lockup

def letter_band(word_root: ET.Element) -> tuple[float, float]:
    """(top, baseline) of the letters in the file's units: the first row with ink, and the last row whose ink is
    a real share of the fullest row, so a descender (y, g, p) or a comma does not move the line."""
    only = identity.only_group(finalists.without_ground(word_root), "wordmark")
    vb = identity.viewbox(only)
    png = identity._rasterise(identity.tostring(only), 1600)
    if not png:
        die("nothing could rasterise the lettering; install resvg")
    alpha = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3] > 128
    rows = alpha.sum(axis=1)
    inked = np.nonzero(rows)[0]
    if not len(inked):
        die("the lettering draws nothing")
    body = np.nonzero(rows >= rows.max() * BODY_SHARE)[0]
    k = vb[3] / alpha.shape[0]
    return vb[1] + inked[0] * k, vb[1] + (body[-1] + 1) * k


def compose(emblem: ET.Element, word: ET.Element, band: tuple[float, float]) -> ET.Element:
    """The emblem left of the letters, centred on the band between the top of the letters and their baseline."""
    icon, letters = finalists.piece(emblem, "icon"), finalists.piece(word, "wordmark")
    top, base = band
    k = BAND / (base - top)
    (_, wy, ww, wh) = letters[1]
    eh = BAND * EMBLEM_TO_BAND
    svg = ET.Element(f"{{{NS}}}svg")
    ey = BAND / 2 - eh / 2
    x = finalists.put(svg, "icon", icon, 0, ey, eh) + BAND * GAP_TO_BAND
    word_y = (wy - top) * k
    w = finalists.put(svg, "wordmark", letters, x, word_y, wh * k)
    y0, y1 = min(ey, word_y), max(ey + eh, word_y + wh * k)
    svg.set("viewBox", f"0 {y0:.1f} {x + w:.1f} {y1 - y0:.1f}")
    return svg


def darkest(root: ET.Element, ident: str) -> str:
    cols = finalists.colours_in(root, ident)
    if not cols:
        return INK
    dark = min(cols, key=lambda c: identity.ratio(c, "#000000"))
    return dark if identity.ratio(dark, "#FFFFFF") >= 4.5 else INK


# ---------------------------------------------------------------- options

def set_in_font(r: Round, label: str, spec: dict) -> Path:
    out = r.folder / f"{label}-word.svg"
    cmd = [sys.executable, str(HERE / "fontpath.py"), spec["text"], "--weight", str(spec["weight"]),
           "--tracking", str(spec.get("tracking", 0)), "--fill", spec["fill"], "--out", str(out)]
    if spec.get("font_file"):
        cmd += ["--font-file", spec["font_file"]]
    else:
        cmd += ["--family", spec["family"]]
    for ax in spec.get("axis") or []:
        cmd += ["--axis", ax]
    if spec.get("features"):
        cmd += [f"--features={spec['features']}"]
    if spec.get("allow_licence"):
        cmd += ["--allow-licence"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode or not out.exists():
        die(f"fontpath.py could not set {spec['text']!r} in {spec.get('family') or spec.get('font_file')}:\n"
            f"{(p.stdout + p.stderr).strip()}")
    return out


def cmd_start(a) -> int:
    r = Round(a.round, "letters", TOOL)
    if r.data["order"]:
        die(f"{r.file} already has options; start a new round in another folder (--round)")
    r.folder.mkdir(parents=True, exist_ok=True)
    if a.emblem.isdigit():
        src = sketch_file(a.sketches, int(a.emblem), "sheet")
        ink = sketch_file(a.sketches, int(a.emblem), "lockup")
    else:
        src, ink = Path(a.emblem).resolve(), None
    root = needs_group(src, "icon")
    plate = identity.find_id(root, "ground")
    plate_colours = identity.svg_colours(plate) if plate is not None else set()
    (r.folder / "emblem.svg").write_text(identity.tostring(finalists.without_ground(root)) + "\n", encoding="utf-8")
    if ink is not None:
        shutil.copyfile(ink, r.folder / "emblem-ink.svg")
    brand = load_json(Path(a.brand)) if a.brand and Path(a.brand).exists() else {}
    name = a.name or brand.get("name")
    if not name:
        die("the name to set is unknown: give --brand with a name, or --name")
    r.base.update({"emblem": a.emblem, "name": name, "sketches": str(a.sketches),
                   "plate": next(iter(plate_colours), None)})  # a part in this colour is a hole in the emblem
    r.save()
    print(f"started {r.file}: the emblem of {a.emblem} beside the name {name!r}")
    return 0


def cmd_add(a) -> int:
    r = Round(a.round, "letters", TOOL)
    if not r.base.get("name"):
        die(f"no round in {r.folder}; run start first")
    if sum(bool(x) for x in (a.font, a.font_file, a.file, a.sketch is not None)) != 1:
        die("give one of --font, --font-file, --file or --sketch")
    of = r.known([a.of])[0] if a.of else None
    if a.font or a.font_file:
        emblem = identity.parse_svg(r.folder / "emblem.svg")
        spec = {"kind": "font", "family": a.font, "font_file": a.font_file, "weight": a.weight,
                "tracking": a.tracking, "axis": a.axis or [], "features": a.features, "text": a.text or r.base["name"],
                "allow_licence": a.allow_licence, "fill": darkest(emblem, "icon")}
        label = r.next_label()
        set_in_font(r, label, spec)
        spec["file"] = f"{label}-word.svg"
        what = a.font or Path(a.font_file).stem
        spec["note"] = a.note or f"{what} {a.weight}" + (f", {spec['text']}" if spec["text"] != r.base["name"] else "")
    else:
        src = sketch_file(Path(r.base["sketches"]), a.sketch, "sheet") if a.sketch is not None else Path(a.file)
        root = needs_group(src.resolve(), "wordmark")
        label = r.next_label()
        (r.folder / f"{label}-word.svg").write_text(identity.tostring(finalists.without_ground(root)) + "\n",
                                                   encoding="utf-8")
        spec = {"kind": "file", "file": f"{label}-word.svg",
                "note": a.note or (f"the letters of {a.sketch}" if a.sketch is not None else src.stem)}
    got = r.add(spec, of)
    assert got == label
    r.save()
    print(f"{label}  {spec['note']}")
    return 0


def cmd_drop(a) -> int:
    r = Round(a.round, "letters", TOOL)
    print("dropped " + " ".join(r.drop(a.labels)))
    r.save()
    print(r.describe())
    return 0


def lockups(r: Round, label: str, spec: dict) -> tuple[ET.Element, ET.Element]:
    """The option in colour and in one ink."""
    emblem = identity.parse_svg(r.folder / "emblem.svg")
    ink_file = r.folder / "emblem-ink.svg"
    emblem_ink = identity.parse_svg(ink_file) if ink_file.exists() else monochrome(emblem, "#000000")
    word = identity.parse_svg(r.folder / spec["file"])
    band = letter_band(word)
    return compose(emblem, word, band), compose(emblem_ink, monochrome(word, "#000000"), band)


def cmd_sheet(a) -> int:
    r = Round(a.round, "letters", TOOL)
    items = r.live(a.only)
    if not items:
        die("no option is still in; add one, or name some with --only")
    if not browser.find_browser():
        die("this needs a Chromium-family browser; set CHROME=/path/to/chrome")
    a.out.mkdir(parents=True, exist_ok=True)
    t = strings(a.lang)
    cells = ""
    for label, spec in items:
        root, ink = lockups(r, label, spec)
        (a.out / f"{label}.svg").write_text(identity.tostring(root) + "\n", encoding="utf-8")
        (a.out / f"{label}-ink.svg").write_text(identity.tostring(monochrome(ink, "#000000")) + "\n", encoding="utf-8")
        f = finalists.Finalist.from_drawing(root, ink, label, r.base.get("plate"))
        light, dark = f.on("#FFFFFF"), f.on(finalists.NIGHT)
        cells += (f'<div class="opt">{caption(label, spec.get("note", ""))}<div class="row" '
                  f'style="grid-template-columns:1fr 250px;grid-template-rows:94px 94px">'
                  f'<div class="c" style="grid-row:span 2">{finalists.fitted(light, 520, 120)}</div>'
                  f'<div class="c">{finalists.fitted(light, 200, 34)}</div>'
                  f'<div class="c" style="background:{finalists.NIGHT}">{finalists.fitted(dark, 200, 44)}</div></div></div>')
    cols = 2 if len(items) > 1 else 1
    body = f'<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:0 28px">{cells}</div>'
    page = (f'<!DOCTYPE html><html><head><meta charset="utf-8">{identity.CSP_META}<style>{SHEET_CSS}</style></head>'
            f'<body><p class="h">{html.escape(t["round_lettering"])}</p>{body}</body></html>')
    src = a.out / "sheet.html"
    src.write_text(page, encoding="utf-8")
    rows = (len(items) + cols - 1) // cols
    browser.screenshot(src, a.out / "sheet.png", 900 * cols + 64, 100 + 242 * rows, 1.6)
    src.unlink()
    print(f"wrote {a.out / 'sheet.png'} ({len(items)} options: {' '.join(x for x, _ in items)})")
    return 0


def cmd_pick(a) -> int:
    r = Round(a.round, "letters", TOOL)
    label = r.pick(a.label)
    r.save()
    print(f"picked {label}; the others are dropped. Step 6 starts from {a.out / (label + '.svg')} "
          f"(and {label}-ink.svg); run sheet once more if it is not there yet")
    return 0


def cmd_list(a) -> int:
    r = Round(a.round, "letters", TOOL)
    print(r.describe())
    return 0


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--round", type=Path, default=Path("logos/lettering"), help="the round's folder (default logos/lettering)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="the emblem every option stands beside")
    s.add_argument("--emblem", required=True, help="a sketch number, or an SVG with <g id=\"icon\">")
    s.add_argument("--sketches", type=Path, default=Path("out/sketches"), help="folder with key.json")
    s.add_argument("--brand", default="logos/brand.json", help="brand.json, for the name")
    s.add_argument("--name", help="the name to set (default: brand.json name)")
    s = sub.add_parser("add", help="one more lettering, under the next free letter")
    s.add_argument("--font", help='a Google Fonts family, e.g. "Outfit" (open licence only)')
    s.add_argument("--font-file", help="a local .ttf/.otf instead of a family")
    s.add_argument("--weight", type=int, default=700)
    s.add_argument("--tracking", type=float, default=0, help="letter spacing in 1/1000 em")
    s.add_argument("--axis", action="append", metavar="TAG=VALUE", help="a variable-font axis, e.g. wdth=112")
    s.add_argument("--features", help="OpenType features, e.g. -liga")
    s.add_argument("--text", help="the letters as set, e.g. lower case (default: the name)")
    s.add_argument("--allow-licence", action="store_true", help="passed to fontpath.py, only after reading the licence")
    s.add_argument("--file", help="an SVG whose <g id=\"wordmark\"> is the lettering")
    s.add_argument("--sketch", type=int, help="a sketch's own lettering, by its number")
    s.add_argument("--of", help="the option this one varies, e.g. A")
    s.add_argument("--note", help="the line under the letter on the sheet, in the person's language")
    s = sub.add_parser("drop", help="the letters the person eliminated")
    s.add_argument("labels", nargs="+")
    for name in ("sheet", "pick"):
        s = sub.add_parser(name, help="the sheet of the options still in" if name == "sheet" else
                           "the person's choice; the rest are dropped")
        if name == "pick":
            s.add_argument("label")
        else:
            s.add_argument("--only", nargs="+", help="these letters only, dropped or not")
            s.add_argument("--lang", default="en", choices=langs)
        s.add_argument("--out", type=Path, default=Path("out/lettering"))
    sub.add_parser("list", help="every option and whether it is still in")
    a = ap.parse_args()
    return {"start": cmd_start, "add": cmd_add, "drop": cmd_drop, "sheet": cmd_sheet, "pick": cmd_pick,
            "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
