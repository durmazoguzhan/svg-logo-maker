#!/usr/bin/env python3
"""The colour round: one lockup in several colourways, under numbers that never change.

After the form is settled the person often asks for colour moves between emblem and name: the emblem in colour and
the name plain, one detail of a letter in the emblem's colour, a gradient over the whole logo, the same idea in other
palettes, on other grounds. Each colourway is a list of `part=paint`; the drawing never changes, so the person
compares colour alone.

    python3 colourways.py start --lockup logos/iterations/iteration-4.svg
    python3 colourways.py add --note "as drawn"
    python3 colourways.py add "icon=#3124ED>#1CA1CF@135" --note "emblem gradient, name plain"
    python3 colourways.py add "icon=#3124ED>#1CA1CF@135" "i/1=#1CA1CF" --note "the dot of the i"
    python3 colourways.py add "all=#3500EA>#12C4B8" --note "one gradient over the whole logo"
    python3 colourways.py add --of 3 "icon=#0B7A55>#3BD18A@135" "#glyph-7-y-leg=#3BD18A" --dark "icon=#3BD18A"
    python3 colourways.py sheet --lang tr
    python3 colourways.py grounds 22 26 --lang tr
    python3 colourways.py drop 1 2
    python3 colourways.py pick 26a

A part is `icon`, `wordmark`, `all` (both, one gradient across them), `#id` (any element, such as a letter
`#glyph-7-y` from fontpath.py, or a shape drawn for the purpose, such as `#space` behind the emblem's parts to colour
its negative space), or a letter of the name by itself (`y`, the first letter with that id ending). `/N` takes the
N-th piece of a letter or path counted from the top, so `i/1` is the dot of the i (a letter's counters stay with it),
or the N-th shape of a group, so `icon/2` is the emblem's second shape from the top.
A paint is a colour (`#2874EC`), `ink` (the name's main colour as drawn), or a gradient `#A>#B[>#C][@deg]` with the
angle as in CSS (90, the default, runs left to right; 180 top to bottom), laid over the whole part at once.

`--dark` gives the colours the same parts take on near-black. Without it, on near-black and on any coloured ground a
colour stays only while it keeps 3:1 against the ground and otherwise takes the name's colour, which turns light on a
dark ground. In a gradient only the stops under 3:1 change, each to the nearest colour of the colourway (or the ink)
that keeps 3:1; with no stop left, the part takes the name's colour. No shade is made up. `--of 26` makes a variant
of 26 (26a, 26b); `--lockup` sets a variant on another drawing (a letter with a cut, for instance). `sheet` writes out/colourways/sheet.png with every colourway still in on
white, on near-black and small, and <number>.svg and <number>-dark.svg. `grounds` sets one to four colourways on twelve
grounds and on their own colours. Needs resvg (or rsvg-convert) and a Chromium-family browser.
"""
from __future__ import annotations

import argparse
import copy
import html
import math
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import browser  # noqa: E402
import finalists  # noqa: E402
import geometry  # noqa: E402
import identity  # noqa: E402
from gallery import ASSETS, strings  # noqa: E402
from rounds import SHEET_CSS, Round, caption  # noqa: E402

TOOL = "colourways.py"
NS = identity.SVG_NS
LEAVES = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line"}
HEX = r"#[0-9A-Fa-f]{6}"
PAINT = re.compile(rf"^(?:ink|{HEX}|{HEX}(?:>{HEX})+(?:@-?\d+(?:\.\d+)?)?)$")
MAX_GROUNDS = 4


def die(msg: str) -> None:
    raise SystemExit(f"{TOOL}: {msg}")


def local(el: ET.Element) -> str:
    return el.tag.split("}")[-1]


# ---------------------------------------------------------------- reading a colourway

def parse_assignments(items: list[str]) -> list[tuple[str, str]]:
    out = []
    for item in items:
        part, eq, paint = item.partition("=")
        part, paint = part.strip(), paint.strip()
        if not eq or not part:
            die(f"{item!r}: write part=paint, as in icon=#2874EC or y/2=#1CA1CF>#3124ED")
        if not PAINT.match(paint):
            die(f"{item!r}: a paint is #RRGGBB, ink, or a gradient #RRGGBB>#RRGGBB[@angle]")
        out.append((part, paint))
    return out


def stops(paint: str, ink: str) -> list[str]:
    body = paint.split("@")[0]
    return [ink if c == "ink" else c.upper() for c in body.split(">")]


def angle(paint: str) -> float:
    return float(paint.split("@")[1]) if "@" in paint else 90.0


# ---------------------------------------------------------------- the drawing

def leaves(el: ET.Element) -> list[ET.Element]:
    return [e for e in el.iter() if local(e) in LEAVES and e.get("display") != "none"]


def ctm(el: ET.Element, parents: dict) -> tuple:
    """The matrix from the element's own user space to the root's."""
    chain = []
    n = el
    while n is not None and parents.get(n) is not None:
        chain.insert(0, n)
        n = parents[n]
    m = geometry.IDENTITY
    for node in chain:
        m = geometry.mat_mul(m, geometry.parse_transform(node.get("transform")))
    return m


def invert(m: tuple) -> tuple:
    a, b, c, d, e, f = m
    det = a * d - b * c
    if abs(det) < 1e-12:
        die("a part is drawn with a flat transform; it cannot take a gradient")
    return (d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det)


def points(d: str) -> list[tuple[float, float]]:
    out = []
    for segs, _ in geometry.parse_path(d):
        for s in segs:
            out += [p for p in s[1:] if isinstance(p, tuple)]
    return out


def box_of(els: list[ET.Element], parents: dict) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of the parts in the root's units, from their outlines and control points."""
    pts = []
    for el in els:
        m = ctm(el, parents)
        pts += [geometry.apply(m, p) for p in points(geometry.shape_to_d(el))]
    if not pts:
        die("a part draws nothing")
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def split_pieces(path: ET.Element, parents: dict) -> list[ET.Element]:
    """Replace a path by one path per piece (a contour with the contours inside it), top first."""
    d = path.get("d") or ""
    starts = [m.start() for m in re.finditer(r"[Mm]", d)]
    if any(d[i] == "m" for i in starts[1:]):
        die(f"{path.get('id') or 'a path'} starts a piece with a relative m; give the piece its own id and select it")
    contours = [d[i:j].strip() for i, j in zip(starts, starts[1:] + [len(d)])]
    boxes = []
    for c in contours:
        p = points(c)
        boxes.append((min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)))
    inside = lambda a, b: a != b and boxes[b][0] <= boxes[a][0] and boxes[b][1] <= boxes[a][1] and \
        boxes[a][2] <= boxes[b][2] and boxes[a][3] <= boxes[b][3]
    owner = {}
    for i in range(len(contours)):
        outer = [j for j in range(len(contours)) if inside(i, j)]
        owner[i] = min(outer, key=lambda j: (boxes[j][2] - boxes[j][0]) * (boxes[j][3] - boxes[j][1])) if outer else i
    pieces = sorted({o for o in owner.values() if owner[o] == o}, key=lambda i: (boxes[i][1], boxes[i][0]))
    parent = parents[path]
    at = list(parent).index(path)
    parent.remove(path)
    made = []
    base = path.get("id") or "piece"
    for k, top in enumerate(pieces, 1):
        el = ET.Element(path.tag, {**path.attrib, "id": f"{base}-{k}",
                                   "d": " ".join(contours[i] for i in range(len(contours)) if owner[i] == top)})
        parent.insert(at + k - 1, el)
        parents[el] = parent
        made.append(el)
    return made


def letter(word: ET.Element, ch: str) -> ET.Element | None:
    cid = "".join(c if re.match(r"[A-Za-z0-9]", c) else f"u{ord(c):04X}" for c in ch)  # fontpath.py's char_id
    for el in word.iter():
        if el is not word and re.search(rf"-{re.escape(cid)}$", el.get("id") or ""):
            return el
    return None


def select(root: ET.Element, part: str, parents: dict) -> list[ET.Element]:
    if part == "all":
        return select(root, "icon", parents) + select(root, "wordmark", parents)
    name, _, piece = part.partition("/")
    if name in ("icon", "wordmark") or name.startswith("#"):
        el = identity.find_id(root, name.lstrip("#"))
        if el is None:
            hint = " (draw that shape behind the emblem's parts first)" if name == "#space" else ""
            die(f"the lockup has no element {name}{hint}")
    else:
        word = identity.find_id(root, "wordmark")
        el = letter(word, name) if word is not None and len(name) == 1 else None
        if el is None:
            die(f"{part!r}: no letter {name!r} with an id in the name; select it by #id")
    if not piece:
        return leaves(el)
    if not piece.isdigit() or local(el) not in ("path", "g"):
        die(f"{part!r}: /N takes the N-th shape of a group or the N-th piece of a path, counted from the top")
    if local(el) == "g":
        tops = {e: box_of([e], parents) for e in leaves(el)}
        pieces = sorted(tops, key=lambda e: (tops[e][1], tops[e][0]))
    else:
        pieces = split_pieces(el, parents)
    n = int(piece)
    if not 1 <= n <= len(pieces):
        die(f"{part!r}: {name} has {len(pieces)} " + ("shape(s)" if local(el) == "g" else "piece(s)"))
    return [pieces[n - 1]]


class Colourway:
    def __init__(self, lockup: Path, light: list[tuple[str, str]], dark: list[tuple[str, str]], label: str):
        self.label = label
        self.source = identity.parse_svg(lockup)
        for ident in ("icon", "wordmark"):
            if identity.find_id(self.source, ident) is None:
                die(f"{lockup} has no <g id=\"{ident}\">")
        self.source = finalists.without_ground(self.source)
        word = finalists.colours_in(self.source, "wordmark")
        self.ink = word[0] if word else finalists.INK
        self.light, self.dark = light, dark
        self._uid = 0

    def colours(self, dark: bool = False) -> list[str]:
        """The colours the colourway names, in order, without the ink; with `dark`, its near-black colours too."""
        out = []
        for _, paint in self.light + (self.dark if dark else []):
            for c in stops(paint, self.ink):
                if c != self.ink and c not in out:
                    out.append(c)
        return out

    def painted(self, assignments: list[tuple[str, str]], base: ET.Element | None = None) -> ET.Element:
        root = copy.deepcopy(base if base is not None else self.source)
        parents = {c: p for p in root.iter() for c in p}
        defs = ET.Element(f"{{{NS}}}defs")
        for part, paint in assignments:
            els = select(root, part, parents)
            cols = stops(paint, self.ink)
            if len(cols) == 1:
                for el in els:
                    paint_leaf(el, cols[0])
                continue
            x0, y0, x1, y1 = box_of(els, parents)
            a = math.radians(angle(paint))
            dx, dy = math.sin(a), -math.cos(a)
            half = (abs((x1 - x0) * dx) + abs((y1 - y0) * dy)) / 2
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for el in els:
                self._uid += 1
                gid = f"cw{self._uid}"
                m = invert(ctm(el, parents))
                g = ET.SubElement(defs, f"{{{NS}}}linearGradient", {
                    "id": gid, "gradientUnits": "userSpaceOnUse",
                    "x1": f"{cx - dx * half:.3f}", "y1": f"{cy - dy * half:.3f}",
                    "x2": f"{cx + dx * half:.3f}", "y2": f"{cy + dy * half:.3f}",
                    "gradientTransform": "matrix(" + " ".join(f"{v:.6g}" for v in m) + ")"})
                for i, c in enumerate(cols):
                    ET.SubElement(g, f"{{{NS}}}stop", {"offset": f"{i / (len(cols) - 1):g}", "stop-color": c})
                paint_leaf(el, f"url(#{gid})")
        if len(defs):
            root.insert(0, defs)
        return root

    def on(self, ground: str) -> tuple[ET.Element, list[str]]:
        """The colourway on a ground, and what to look at there."""
        root = self.painted(self.light)
        if finalists.neutral(ground) and identity.ratio(self.ink, ground) >= identity.ratio(finalists.PAPER, ground):
            return root, []  # white or pale grey: as drawn
        on_light = identity.ratio(self.ink, ground) >= identity.ratio(finalists.PAPER, ground)
        text = self.ink if on_light else finalists.PAPER
        if not on_light and self.dark:
            root = self.painted(self.dark, root)
        before = {}
        stops = {g.get("id"): [s for s in g.iter() if local(s) == "stop"]
                 for g in root.iter() if local(g) == "linearGradient"}
        keeps = lambda c: c.startswith("#") and identity.ratio(c, ground) >= finalists.FLOOR
        # what a failing gradient stop may become: the colourway's own colours and the ink, never a shade made here
        pool = [c for c in self.colours(dark=not on_light) + [text] if keeps(c)]
        parents = {c: p for p in root.iter() for c in p}
        for el in root.iter():
            if local(el) not in LEAVES or el.get("display") == "none":
                continue
            fill = own_fill(el, parents)
            ref = re.match(r"url\(#([^)]+)\)", fill)
            cols = [s.get("stop-color").upper() for s in stops.get(ref.group(1), [])] if ref else [fill]
            before[el] = tuple(cols)  # two parts painted by one gradient count as one colour
            is_ink = all(c.upper() == self.ink.upper() for c in cols)  # the name's ink follows the ground, whatever it measures
            if not is_ink and all(keeps(c) for c in cols):
                continue
            if ref and not is_ink and any(keeps(c) for c in cols):
                # only the stops under 3:1 change, so the part keeps the brand's colour where the ground allows it
                for st, c in zip(stops[ref.group(1)], cols):
                    if not keeps(c):
                        st.set("stop-color", min(pool, key=lambda p: distance(p, c)))
                left = {st.get("stop-color").upper() for st in stops[ref.group(1)]}
                if len(left) == 1:
                    el.set("fill", left.pop())
                continue
            el.set("fill", text)
        look = []
        icon = identity.find_id(root, "icon")
        if icon is not None:
            parts = [e for e in leaves(icon)]
            if len({before.get(e) for e in parts}) > 1 and len({e.get("fill") for e in parts}) == 1:
                look.append(f"{self.label}: on {ground} the emblem's parts take one colour; give it --dark colours "
                            "or draw a one-ink version with real gaps")
        return root, look


def distance(a: str, b: str) -> int:
    return sum((x - y) ** 2 for x, y in zip(identity.rgb(a), identity.rgb(b)))


def own_fill(el: ET.Element, parents: dict) -> str:
    """The fill a shape is drawn with: its own, or the nearest group's above it."""
    n = el
    while n is not None:
        m = re.search(r"(?:^|;)\s*fill\s*:\s*([^;]+)", n.get("style") or "")
        v = m.group(1).strip() if m else n.get("fill")
        if v:
            return v.upper() if v.startswith("#") else v
        n = parents.get(n)
    return "#000000"


def paint_leaf(el: ET.Element, paint: str) -> None:
    for leaf in leaves(el) or [el]:
        leaf.set("fill", paint)
        if leaf.get("style"):
            leaf.set("style", re.sub(r"fill\s*:\s*[^;]+;?", "", leaf.get("style")))


# ---------------------------------------------------------------- commands

def lockup_of(r: Round, spec: dict) -> Path:
    return r.folder / spec.get("lockup", "lockup.svg")


def way(r: Round, label: str, spec: dict) -> Colourway:
    return Colourway(lockup_of(r, spec), [tuple(x) for x in spec["light"]], [tuple(x) for x in spec["dark"]], label)


def cmd_start(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    if r.data["order"]:
        die(f"{r.file} already has colourways; start a new round in another folder (--round)")
    Colourway(Path(a.lockup), [], [], "start")  # refuses a lockup without its groups
    r.folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.lockup, r.folder / "lockup.svg")
    r.base["lockup"] = str(a.lockup)
    r.save()
    print(f"started {r.file} on {a.lockup}")
    return 0


def cmd_add(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    if not r.base.get("lockup"):
        die(f"no round in {r.folder}; run start first")
    of = r.known([a.of])[0] if a.of else None
    spec = {"light": parse_assignments(a.paints), "dark": parse_assignments(a.dark or []), "note": a.note or ""}
    label = r.next_label(of)
    if a.lockup:
        shutil.copyfile(a.lockup, r.folder / f"{label}-lockup.svg")
        spec["lockup"] = f"{label}-lockup.svg"
    elif of:
        spec["lockup"] = r.data["options"][of].get("lockup", "lockup.svg")
    cw = Colourway(lockup_of(r, spec), spec["light"], spec["dark"], label)
    cw.painted(cw.light)  # a part that does not exist is refused now, not at the sheet
    if cw.dark:
        cw.painted(cw.dark)
    r.add(spec, of)
    r.save()
    print(f"{label}  {spec['note']}")
    return 0


def cmd_drop(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    print("dropped " + " ".join(r.drop(a.labels)))
    r.save()
    print(r.describe())
    return 0


def mark(root: ET.Element, label: str) -> identity.Mark:
    return identity.Mark(root, label)


def cmd_sheet(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    items = r.live(a.only)
    if not items:
        die("no colourway is still in; add one, or name some with --only")
    if not browser.find_browser():
        die("this needs a Chromium-family browser; set CHROME=/path/to/chrome")
    a.out.mkdir(parents=True, exist_ok=True)
    t = strings(a.lang)
    rows, looks = "", []
    for label, spec in items:
        cw = way(r, label, spec)
        light, _ = cw.on("#FFFFFF")
        dark, look = cw.on(finalists.NIGHT)
        looks += look
        (a.out / f"{label}.svg").write_text(identity.tostring(light) + "\n", encoding="utf-8")
        (a.out / f"{label}-dark.svg").write_text(identity.tostring(dark) + "\n", encoding="utf-8")
        flat = a.out / f"{label}-flat.svg"
        if identity.has_gradient(light):  # print cannot carry a gradient: the flat master stands beside it
            flat.write_text(identity.tostring(identity.flat(light)) + "\n", encoding="utf-8")
        elif flat.exists():
            flat.unlink()
        lm, dm = mark(light, label), mark(dark, label)
        icon = mark(identity.only_group(light, "icon"), label)
        small = (f'{finalists.fitted(lm, 150, 26)}<span>{finalists.fitted(icon, 32, 32)}</span>'
                 f'<span>{finalists.fitted(icon, 16, 16)}</span>')
        rows += (f'<div class="opt">{caption(label, spec.get("note", ""))}<div class="row" '
                 f'style="grid-template-columns:1fr 1fr 300px;height:150px">'
                 f'<div class="c">{finalists.fitted(lm, 330, 92)}</div>'
                 f'<div class="c" style="background:{finalists.NIGHT}">{finalists.fitted(dm, 330, 92)}</div>'
                 f'<div class="c small">{small}</div></div></div>')
    cols = 2 if len(items) > 4 else 1
    body = f'<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:0 28px">{rows}</div>'
    shoot(a.out, "sheet", t["round_colourways"], body, 1120 * cols + 64, 100 + 200 * ((len(items) + cols - 1) // cols))
    for line in looks:
        print("  LOOK " + line)
    return 0


def cmd_grounds(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    items = r.live(a.labels)
    if len(items) > MAX_GROUNDS:
        die(f"{len(items)} colourways; more than {MAX_GROUNDS} on twelve grounds is too small to judge")
    a.out.mkdir(parents=True, exist_ok=True)
    t = strings(a.lang)
    ways = [way(r, label, spec) for label, spec in items]
    cols = f"130px repeat({len(ways)},1fr)"
    body = (f'<div class="row" style="grid-template-columns:{cols};margin-bottom:8px"><b></b>'
            + "".join(f'<div class="k" style="justify-content:center"><b>{html.escape(w.label)}</b></div>' for w in ways)
            + "</div>")
    looks = []
    for name, g in list(zip(t["final_grounds"], finalists.GROUNDS)) + [(t["round_own_colours"], None)]:
        cells = ""
        for w in ways:
            if g is None:
                own = w.colours() or [w.ink]
                bg = f"linear-gradient(120deg,{own[0]},{own[-1]})" if len(own) > 1 else own[0]
                ground = own[0]
                pale = identity.ratio("#FFFFFF", ground) >= identity.ratio(finalists.INK, ground)
                root = identity._variants.monochrome(w.source, "#FFFFFF" if pale else finalists.INK)
                cells += f'<div class="c" style="background:{bg}">{finalists.fitted(mark(root, w.label), 270, 100)}</div>'
                continue
            root, look = w.on(g)
            looks += look
            cells += f'<div class="c" style="background:{g}">{finalists.fitted(mark(root, w.label), 270, 100)}</div>'
        body += (f'<div class="row" style="grid-template-columns:{cols};height:150px;margin-bottom:10px">'
                 f'<div class="k" style="align-self:center"><span>{html.escape(name)}</span></div>{cells}</div>')
    shoot(a.out, "grounds", t["round_colourways"], body, 64 + 130 + 330 * max(2, len(ways)), 160 + 160 * 13)
    for line in dict.fromkeys(looks):
        print("  LOOK " + line)
    return 0


def shoot(out: Path, name: str, title: str, body: str, w: int, h: int) -> None:
    page = (f'<!DOCTYPE html><html><head><meta charset="utf-8">{identity.CSP_META}<style>{SHEET_CSS}'
            f'.c span{{display:block}}</style></head><body><p class="h">{html.escape(title)}</p>{body}</body></html>')
    src = out / f"{name}.html"
    src.write_text(page, encoding="utf-8")
    browser.screenshot(src, out / f"{name}.png", w, h, 1.6)
    src.unlink()
    print(f"wrote {out / name}.png")


def cmd_pick(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    label = r.pick(a.label)
    r.save()
    flat = a.out / f"{label}-flat.svg"
    print(f"picked {label}; the others are dropped. The next iteration starts from {a.out / (label + '.svg')} "
          f"and {label}-dark.svg" + (f"; {flat.name} is its flat master for print (logo.lockup_flat)" if flat.exists() else ""))
    return 0


def cmd_list(a) -> int:
    print(Round(a.round, "numbers", TOOL).describe())
    return 0


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--round", type=Path, default=Path("logos/colourways"), help="the round's folder (default logos/colourways)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="the lockup every colourway paints")
    s.add_argument("--lockup", required=True, help="an SVG with <g id=\"icon\"> and <g id=\"wordmark\">")
    s = sub.add_parser("add", help="one more colourway, under the next free number")
    s.add_argument("paints", nargs="*", help="part=paint, e.g. icon=#3124ED>#1CA1CF@135 or i/1=#1CA1CF")
    s.add_argument("--dark", nargs="+", help="part=paint on near-black")
    s.add_argument("--of", help="the colourway this one varies, e.g. 26 (gives 26a)")
    s.add_argument("--lockup", help="paint this drawing instead of the round's lockup")
    s.add_argument("--note", help="the line beside the number on the sheet, in the person's language")
    s = sub.add_parser("drop", help="the numbers the person eliminated")
    s.add_argument("labels", nargs="+")
    s = sub.add_parser("sheet", help="every colourway still in, on white, on near-black and small")
    s.add_argument("--only", nargs="+", help="these numbers only, dropped or not")
    s = sub.add_parser("grounds", help="one to four colourways on twelve grounds and on their own colours")
    s.add_argument("labels", nargs="+")
    s = sub.add_parser("pick", help="the person's choice; the rest are dropped")
    s.add_argument("label")
    sub.add_parser("list", help="every colourway and whether it is still in")
    for name in ("sheet", "grounds", "pick"):
        sp = sub.choices[name]
        sp.add_argument("--out", type=Path, default=Path("out/colourways"))
        if name != "pick":
            sp.add_argument("--lang", default="en", choices=langs)
    a = ap.parse_args()
    return {"start": cmd_start, "add": cmd_add, "drop": cmd_drop, "sheet": cmd_sheet, "grounds": cmd_grounds,
            "pick": cmd_pick, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
