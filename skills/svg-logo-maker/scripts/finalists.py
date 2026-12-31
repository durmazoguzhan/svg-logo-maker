#!/usr/bin/env python3
"""The shortlist side by side: in the places a logo stands, and on twelve grounds.

A person who likes several sketches cannot choose between separate pages. Here only the logo differs: every finalist
stands in the same layout, on white, on near-black, as a small icon and in one ink, then on twelve grounds. A finalist
is a number from the sketch sheet, or the emblem of one number beside the lettering of another:

    python3 finalists.py 19 30 30+25 --sketches out/sketches --brand logos/brand.json --out out/finalists --lang tr

Colours come from the sketch. To compare palettes, name them: text, mark, accent, mark2, mark3... and accent2,
accent3... for further colours of the emblem and the name; dark-... for dark grounds (dark-text, dark-mark2):

    python3 finalists.py "30+25:name=navy,text=#0A1030,mark=#0A1030,accent=#00A056,dark-mark=#1FE08A" "30+25" ...

Writes places.png, grounds.png and, for each finalist, <name>.svg and <name>-ink.svg with the groups `icon` and
`wordmark`: the files to clean once it is chosen. On white and pale grey every colour stays as drawn. On near-black
the name keeps its drawn colours except its main ink, which turns light. In the emblem on near-black, a colour with no
dark- colour of its own stays while it keeps 1.5:1. Elsewhere a colour stays while it keeps 3:1. A part that does not
stay takes the colour of the name. A part drawn in the colour of its own sketch's ground is a hole: it takes the colour
of whatever ground it stands on, unless you name a colour for it. The emblem turns into one ink only when parts would
melt together and none keeps its own colour; holes do not count. No shade is made up: the sheet shows only the brand's own colours.

When a sketch stands on a coloured ground, places.png adds a column that shows every finalist on its own ground: one
sketch as drawn; a joined or recoloured one by the rule above. Needs resvg (or rsvg-convert), a Chromium-family browser
and Pillow.
"""
from __future__ import annotations

import argparse
import colorsys
import copy
import html
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pyenv import ensure  # noqa: E402

ensure("PIL")
from PIL import Image  # noqa: E402

import browser  # noqa: E402
import identity  # noqa: E402
from gallery import ASSETS, load_json, strings  # noqa: E402

NS = identity.SVG_NS
FLOOR = 3.0  # WCAG floor for a graphic
NIGHT_FLOOR = 1.5  # on near-black, a part under this reads as the ground itself
NIGHT, PAPER, INK = "#0D1117", "#F4F2EE", "#15181B"
GROUNDS = ["#FFFFFF", "#F3EDE1", "#D5D9DF", "#FFC21A", "#F4C2C2", "#A9D4F5", "#808080", "#D93A1E", "#1F7A4D", "#2F5BEA",
           "#5B2A86", NIGHT]
PALETTE_KEY = re.compile(r"name|(dark-)?(text|(mark|accent)([2-9]|[1-9]\d+)?)")  # the first mark and accent carry no number
MAX_PLACES, MAX_GROUNDS = 6, 4


def die(msg: str) -> None:
    raise SystemExit(f"finalists.py: {msg}")


ratio = identity.ratio


def neutral(ground: str) -> bool:
    """White, a pale grey or near-black: a ground every brand meets, whether or not it chose it."""
    _, light, sat = colorsys.rgb_to_hls(*(c / 255 for c in identity.rgb(ground)))
    return light > 0.97 or light < 0.12 or (sat < 0.2 and light > 0.8)


# ---------------------------------------------------------------- the drawing

def chain(root: ET.Element, ident: str) -> list[ET.Element] | None:
    """Root, ancestors and the group itself."""
    parents = {c: p for p in root.iter() for c in p}
    node = identity.find_id(root, ident)
    out = []
    while node is not None:
        out.insert(0, node)
        node = parents.get(node)
    return out or None


def piece(root: ET.Element, ident: str):
    """(group with its ancestors' transforms, measured box) or None."""
    path = chain(root, ident)
    if not path:
        return None
    inner = copy.deepcopy(path[-1])
    inner.attrib.pop("id", None)
    for anc in reversed(path[1:-1]):
        holder = ET.Element(f"{{{NS}}}g", {k: v for k, v in anc.attrib.items() if k != "id"})
        holder.append(inner)
        inner = holder
    box = identity.measure(identity.only_group(without_ground(root), ident))
    if not box:
        die("nothing could rasterise the sketches; install resvg")
    return inner, box


def without_ground(root: ET.Element) -> ET.Element:
    out = copy.deepcopy(root)
    for parent in list(out.iter()):
        for child in list(parent):
            if child.get("id") == "ground":
                parent.remove(child)
    return out


def put(svg: ET.Element, ident: str, found, x: float, y: float, height: float) -> float:
    """Place a piece with its visible box at x, y and `height`; returns its width."""
    inner, (bx, by, bw, bh) = found
    k = height / bh
    g = ET.SubElement(svg, f"{{{NS}}}g", {"id": ident, "transform": f"translate({x - bx * k:.3f} {y - by * k:.3f}) scale({k:.5f})"})
    g.append(inner)
    return bw * k


def joined(emblem: ET.Element, name: ET.Element) -> ET.Element:
    """One sketch's emblem beside another's lettering. A name on several lines is as tall as the emblem; a name on one
    line is smaller and centred on it. A starting point: craft.md says how the lockup is tuned."""
    icon, word = piece(emblem, "icon"), piece(name, "wordmark")
    size, gap = 512.0, 84.0
    tall = word[1][2] / word[1][3] < 3
    h = size if tall else size * 0.42
    svg = ET.Element(f"{{{NS}}}svg")
    x = put(svg, "icon", icon, 0, 0, size) + gap
    w = put(svg, "wordmark", word, x, (size - h) / 2, h)
    svg.set("viewBox", f"0 0 {x + w:.1f} {size:g}")
    return svg


def colours_in(root: ET.Element, ident: str) -> list[str]:
    """The colours of a group, the one that covers most first."""
    only = identity.only_group(without_ground(root), ident)
    if only is None:
        return []
    group = identity.find_id(only, ident)
    named = identity.svg_colours(group)
    png = identity._rasterise(identity.tostring(only), 300)
    pixels = Counter(identity.hexof(p[:3]) for p in Image.open(io.BytesIO(png)).convert("RGBA").getdata() if p[3] > 250)
    return sorted(named, key=lambda c: -pixels[c])


class Finalist:
    def __init__(self, spec: str, key: dict[int, str], folder: Path):
        numbers, _, rest = spec.partition(":")
        if not re.fullmatch(r"\d+(\+\d+)?", numbers.replace(" ", "")):
            die(f"{spec!r}: write a number, or the emblem's number + the lettering's number, as in 30+25")
        nums = [int(n) for n in numbers.replace(" ", "").split("+")]
        for n in nums:
            if n not in key:
                die(f"there is no sketch {n}; {folder / 'key.json'} has {min(key)} to {max(key)}")
        own = dict(p.split("=", 1) for p in rest.split(",") if "=" in p)
        bad = sorted(k for k in own if not PALETTE_KEY.fullmatch(k))
        if bad:
            die(f"{spec!r}: unknown {', '.join(bad)}; use name, text, mark, mark2..., accent, accent2..., "
                "or dark- before a colour")
        self.title = " + ".join(map(str, nums))
        self.look = own.pop("name", "")
        self.file = "+".join(map(str, nums)) + (f"-{re.sub(r'[^A-Za-z0-9]+', '-', self.look)}" if self.look else "")
        own = {k: identity.hexof(identity.rgb(v)) for k, v in own.items()}
        self.as_drawn = len(nums) == 1 and not own

        def load(kind: str) -> ET.Element:
            roots = []
            for n in nums:
                f = (folder / f"{key[n]}-{kind}.svg").resolve()
                if not f.exists():
                    die(f"sketch {n}: {f} is missing")
                roots.append(identity.parse_svg(f))
            if kind == "sheet":
                plates = [identity.find_id(r, "ground") for r in roots]
                colours = [next(iter(identity.svg_colours(p)), None) if p is not None else None for p in plates]
                # a coloured ground wins over the other sketch's white: it is where a colour would be lost
                found = [c for c in colours if c]
                self.ground = next((c for c in found if not neutral(c)), found[0] if found else None)
                self.plates = {"icon": colours[0], "wordmark": colours[-1]}  # each part's own sketch
            for i, ident in enumerate(("icon", "wordmark")[:len(nums)] if len(nums) == 2 else ("wordmark",)):
                if identity.find_id(roots[min(i, len(roots) - 1)], ident) is None:
                    what = "emblem" if ident == "icon" else "lettering"
                    die(f"sketch {nums[min(i, len(nums) - 1)]} has no {what} (<g id=\"{ident}\">)")
            return joined(*roots) if len(roots) == 2 else without_ground(roots[0])
        self.root, self.ink = load("sheet"), load("lockup")
        self._roles(own)

    @classmethod
    def from_drawing(cls, root: ET.Element, ink: ET.Element, title: str, plate: str | None = None) -> "Finalist":
        """A drawing made elsewhere (the lettering round), coloured by the same rule as a sketch. `plate` is the
        ground colour of the emblem's sketch, so a part drawn in it stays a hole."""
        self = cls.__new__(cls)
        self.title, self.look, self.file = title, "", re.sub(r"[^A-Za-z0-9+]+", "-", title)
        self.as_drawn, self.ground, self.plates = False, plate, {"icon": plate, "wordmark": None}
        self.root, self.ink = without_ground(root), without_ground(ink)
        self._roles({})
        return self

    def _roles(self, own: dict[str, str]) -> None:
        icon, word = colours_in(self.root, "icon"), colours_in(self.root, "wordmark")
        self.has_icon = bool(icon)
        # role -> colour on light; the sketch's ground may have been dark, so a pale name becomes ink
        text = own.get("text") or (word[0] if ratio(word[0], "#FFFFFF") >= FLOOR else INK)
        self.roles = {("wordmark", word[0]): "text"}
        self.light, self.dark = {"text": text}, {"text": own.get("dark-text") or PAPER}
        for ident, cols, first in (("icon", icon, "mark"), ("wordmark", word[1:], "accent")):
            for i, c in enumerate(cols):
                role = first if i == 0 else f"{first}{i + 1}"
                if ident == "icon" and c == word[0] and first not in own and role not in own:
                    role = "text"  # emblem and name share one ink and change together
                self.roles[(ident, c)] = role
                if role != "text":
                    self.light[role] = own.get(role, c)
                    if own.get(f"dark-{role}"):
                        self.dark[role] = own[f"dark-{role}"]
        # role -> ident of the parts drawn in their own sketch's ground colour
        self.holes = {role: ident for (ident, c), role in self.roles.items() if role != "text" and c == self.plates[ident]}
        self.named = set(own)
        self.drawing = identity.Mark(self.root, self.title)
        self.one_ink = identity.Mark(self.ink, self.title)

    def palette(self, ground: str) -> dict[str, str]:
        on_light = ratio(self.light["text"], ground) >= ratio(self.dark["text"], ground)
        text = (self.light if on_light else self.dark)["text"]
        out = {"text": text}
        for role, c in self.light.items():
            if role == "text":
                continue
            tries = [c] if on_light else [self.dark.get(role), c]
            if c == self.light["text"] and not on_light:
                tries = [self.dark.get(role)]  # it was the ink on light; on dark it follows the name
            if on_light and neutral(ground):
                out[role] = c  # white or pale grey: the brand's own colour as drawn, also under 3:1
                continue
            # a shade of the colour made here would be a colour the guide does not have: the ink takes its place
            floor = NIGHT_FLOOR if not on_light and neutral(ground) and not self.dark.get(role) else FLOOR
            out[role] = next((t for t in tries if t and ratio(t, ground) >= floor), text)
        for role in self.holes:
            if role not in self.named and (on_light or f"dark-{role}" not in self.named):
                out[role] = ground
        return out

    def on(self, ground: str) -> identity.Mark:
        pal = self.palette(ground)
        icon = [(c, pal[r]) for (g, c), r in self.roles.items() if g == "icon" and r not in self.holes]
        melts = len({new for _, new in icon}) < len(icon)  # parts told apart by colour would melt together
        if melts and all(c != new for c, new in icon):  # one ink only when no part keeps its own colour
            return self.in_ink(pal["text"])
        dark_neutral = neutral(ground) and pal["text"] == self.dark["text"]
        root = copy.deepcopy(self.root)
        for ident in ("icon", "wordmark"):
            group = identity.find_id(root, ident)
            if group is None:
                continue
            swap = {c: pal[r] for (g, c), r in self.roles.items() if g == ident}
            if ident == "wordmark" and dark_neutral:
                # near-black: the name keeps its drawn colours; an outline as dark as the ground merges into it,
                # while one turned light would ring a yellow letter in white and make it hard to read
                swap = {c: (new if self.roles[("wordmark", c)] in {"text", *self.holes} else c) for c, new in swap.items()}
            new = identity.recolour(group, swap)
            group.attrib.update(new.attrib)
            group[:] = list(new)
        return self.drawing.variant(root, self.title)

    def in_ink(self, colour: str) -> identity.Mark:
        return self.one_ink.variant(identity._variants.monochrome(self.ink, colour), self.title)

    def at_home(self) -> identity.Mark:
        """On the sketch's own ground. A joined or recoloured logo was never drawn there, so it follows the rule."""
        return self.drawing if self.as_drawn else self.on(self.ground or "#FFFFFF")

    def emblem(self, ground: str) -> identity.Mark:
        """The emblem alone, or the whole name when there is none."""
        mark = self.on(ground)
        if not self.has_icon:
            return mark
        only = identity.only_group(mark.root, "icon")
        return identity.Mark(only, self.title)

    def keeps(self) -> int:
        """On how many grounds the emblem shows a colour of its own."""
        # the emblem's first colour that is not a hole: a hole shows the ground, not a colour of its own
        mark = next((r for (g, _), r in self.roles.items() if g == "icon" and r not in self.holes), "text")
        own = {self.light.get(mark, self.light["text"]), self.dark.get(mark)} - {None}
        n = 0
        for g in GROUNDS:
            pal = self.palette(g)
            c = pal.get(mark, pal["text"])
            n += c in own or (c != pal["text"])
        return n


# ---------------------------------------------------------------- the two pictures

CSS = """*{box-sizing:border-box}body{margin:0;padding:24px;background:#E4E3DF;color:#15181B;font:15px "Helvetica Neue","Segoe UI",
"Noto Sans","Liberation Sans",Arial,sans-serif}.g{display:grid;gap:10px}.h{font-weight:700;font-size:17px;padding:0 4px 2px}
.k{font-weight:800;font-size:26px;line-height:1.15;align-self:center}.k small{display:block;font-size:15px;font-weight:600}
.c{background:#FFF;height:190px;display:flex;align-items:center;justify-content:center;border-radius:6px}
.l{flex-direction:column;align-items:flex-start;gap:12px;padding-left:16px}.r{display:flex;align-items:center;gap:10px}
.r span{font-weight:700;font-size:14px}.t{display:inline-flex;align-items:center;justify-content:center;flex:none;background:#FFF;
border:1px solid #D5D9DE}.b{display:grid;align-items:center;height:172px;border-radius:6px;margin-bottom:8px}.b b{padding-left:16px}
.b div{display:flex;justify-content:center}.b .k{display:block;text-align:center}"""


def fitted(mark: identity.Mark, w: float, h: float) -> str:
    return mark.svg(*mark.fit(w, h), unit="px")


def page(body: str) -> str:
    return f'<!DOCTYPE html><html><head><meta charset="utf-8">{identity.CSP_META}<style>{CSS}</style></head><body>{body}</body></html>'


def shoot(body: str, out: Path, name: str, w: int, h: int) -> None:
    src = out / f"{name}.html"
    src.write_text(page(body), encoding="utf-8")
    browser.screenshot(src, out / f"{name}.png", w, h, 1.6)
    src.unlink()
    print(f"wrote {out / name}.png")


def label(f: Finalist) -> str:
    return html.escape(f.title) + (f"<small>{html.escape(f.look)}</small>" if f.look else "")


def places(items: list[Finalist], brand: dict, t: dict, out: Path) -> None:
    name = html.escape(str(brand.get("name") or ""))
    own = any(f.ground and not neutral(f.ground) for f in items)
    heads = ("final_light", "final_dark", "final_small", "final_ink") + (("final_own",) if own else ())
    rows = "<div></div>" + "".join(f'<div class="h">{html.escape(t[k])}</div>' for k in heads)
    for f in items:
        tiles = "".join(f'<div class="r"><i class="t" style="width:{n}px;height:{n}px;border-radius:{n * .2:g}px">'
                        f'{fitted(f.emblem("#FFFFFF"), n * .74, n * .74)}</i><span>{name}</span></div>' for n in (56, 32, 18))
        rows += (f'<div class="k">{label(f)}</div><div class="c">{fitted(f.on("#FFFFFF"), 300, 135)}</div>'
                 f'<div class="c" style="background:{NIGHT}">{fitted(f.on(NIGHT), 300, 135)}</div><div class="c l">{tiles}</div>'
                 f'<div class="c">{fitted(f.in_ink("#000000"), 300, 135)}</div>')
        if own:
            rows += f'<div class="c own" style="background:{f.ground or "#FFFFFF"}">{fitted(f.at_home(), 300, 135)}</div>'
    shoot(f'<div class="g" style="grid-template-columns:110px 1fr 1fr 240px 1fr{" 1fr" if own else ""}">{rows}</div>',
          out, "places", 1864 if own else 1500, 84 + 200 * len(items))


def grounds(items: list[Finalist], t: dict, out: Path) -> None:
    cols = f"120px repeat({len(items)},1fr)"
    width = 48 + 120 + 320 * max(2, len(items))
    body = f'<div class="b" style="height:54px;grid-template-columns:{cols}"><b></b>' + "".join(
        f'<div class="k">{label(f)}</div>' for f in items) + "</div>"
    for name, g in zip(t["final_grounds"], GROUNDS):
        ink = "#111111" if ratio("#111111", g) > ratio("#FFFFFF", g) else "#FFFFFF"
        body += (f'<div class="b" style="background:{g};color:{ink};grid-template-columns:{cols}"><b>{html.escape(name)}</b>'
                 + "".join(f"<div>{fitted(f.on(g), 270, 122)}</div>" for f in items) + "</div>")
    shoot(body, out, "grounds", width, 48 + 62 + 180 * len(GROUNDS))


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("finalists", nargs="+", metavar="NUMBER", help="30, 30+25, or either with :name=..,text=#..,mark=#..")
    ap.add_argument("--sketches", type=Path, default=Path("out/sketches"), help="folder with key.json (default out/sketches)")
    ap.add_argument("--brand", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("out/finalists"))
    ap.add_argument("--lang", default="en", choices=langs)
    a = ap.parse_args()
    if len(a.finalists) > MAX_PLACES:
        die(f"{len(a.finalists)} finalists; more than {MAX_PLACES} side by side is a sheet again. Ask which to leave out")
    if not browser.find_browser():
        die("this needs a Chromium-family browser; set CHROME=/path/to/chrome")
    key_file = a.sketches / "key.json"
    if not key_file.exists():
        die(f"{key_file} not found; run sketches.py read first")
    key = {int(k): v for k, v in load_json(key_file).items()}
    items = [Finalist(s, key, a.sketches) for s in a.finalists]
    if len({f.file for f in items}) < len(items):
        die("two finalists have the same name; give one of them :name=...")
    a.out.mkdir(parents=True, exist_ok=True)
    t = strings(a.lang)
    for f in items:
        for mark, suffix in ((f.on("#FFFFFF"), ""), (f.in_ink("#000000"), "-ink")):
            (a.out / f"{f.file}{suffix}.svg").write_text(identity.tostring(mark.root) + "\n", encoding="utf-8")
        if f.has_icon:
            print(f"  {f.file}: the emblem keeps a colour of its own on {f.keeps()} of {len(GROUNDS)} grounds")
        else:
            print(f"  {f.file}: no emblem, so the small places show the whole name; LOOK whether it can still be read")
    places(items, load_json(a.brand), t, a.out)
    if len(items) <= MAX_GROUNDS:
        grounds(items, t, a.out)
    else:
        print(f"no grounds.png for more than {MAX_GROUNDS}; run it again with the last two or three")
    return 0


if __name__ == "__main__":
    sys.exit(main())
