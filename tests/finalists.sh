#!/usr/bin/env bash
# Finalists: joining one sketch's emblem with another's lettering, the colour rule per ground, and what is refused.
# Needs resvg (or rsvg-convert), Pillow and a Chromium-family browser. Writes only into a temporary folder.
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cd "$T"
fail() { echo "FAIL $1" >&2; exit 1; }
refuses() { if python3 "$S/finalists.py" "$1" --brand brand.json >out.log 2>&1; then fail "$3"; fi; grep -qF -- "$2" out.log || fail "$3 says why (got: $(cat out.log))"; }

mkdir -p out/sketches s
python3 - <<'PY'
from pathlib import Path
import json
H = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800">'
G = '<rect id="ground" width="1200" height="800" fill="#EEE"/>'
def sketch(n, icon, word):
    for kind, ground in (("sheet", G), ("lockup", "")):
        Path(f"s/final-{n}-{kind}.svg").write_text(H + ground + icon + word + "</svg>")
# 1: a red emblem inside a moved group, its own name on one line. 2: a name on several lines, no emblem.
sketch(1, '<g transform="translate(100 50) scale(.5)"><g id="icon"><rect width="600" height="600" fill="#D93A1E"/></g></g>',
       '<g id="wordmark"><rect x="500" y="600" width="600" height="80" fill="#1D1A16"/></g>')
sketch(2, "", '<g id="wordmark"><rect x="200" y="100" width="500" height="250" fill="#0A1030"/><rect x="200" y="350" width="500" height="50" fill="#00A056"/></g>')
# 3: a yellow emblem with a dark name: under 3:1 on white, as a brand's yellow often is.
sketch(3, '<g id="icon"><rect x="100" y="100" width="400" height="400" fill="#F5B324"/></g>',
       '<g id="wordmark"><rect x="500" y="600" width="600" height="80" fill="#17171C"/></g>')
# 4: a yellow card and a yellow name, both outlined in near-black, with cream details: the near-black outline
# vanishes on a dark ground, and on the emblem it would fall onto the same light ink as the cream.
sketch(4, '<g id="icon"><rect x="100" y="100" width="420" height="420" fill="#17171C"/><rect x="130" y="130" width="360" height="360" fill="#F5B324"/>'
          '<rect x="200" y="200" width="60" height="60" fill="#FFF1D4"/></g>',
       '<g id="wordmark"><rect x="500" y="620" width="600" height="120" fill="#FFF1D4"/>'
       '<rect x="500" y="520" width="300" height="90" fill="#17171C"/><rect x="510" y="530" width="280" height="70" fill="#F5B324"/></g>')
# 5: a dark emblem on a yellow plate. 6: a white logo on a purple plate. There the ground carries the colour.
for n, plate, ink in ((5, "#FFC61A", "#17171C"), (6, "#3500EA", "#FFFFFF")):
    G = f'<rect id="ground" width="1200" height="800" fill="{plate}"/>'
    sketch(n, f'<g id="icon"><rect x="100" y="100" width="400" height="400" fill="{ink}"/></g>',
           f'<g id="wordmark"><rect x="500" y="600" width="600" height="80" fill="{ink}"/></g>')
# 7: one ink for the emblem's first part and two for the rest, the second of them the name's ink.
G = '<rect id="ground" width="1200" height="800" fill="#FFFFFF"/>'
sketch(7, '<g id="icon"><rect x="100" y="100" width="400" height="400" fill="#D93A1E"/><rect x="200" y="200" width="100" height="100" fill="#1D1A16"/></g>',
       '<g id="wordmark"><rect x="500" y="600" width="600" height="80" fill="#1D1A16"/></g>')
def rects(ident, *parts):
    """Squares of falling size side by side, so the first colour covers most."""
    out, x = "", 0
    for colour, size in parts:
        out += f'<rect x="{x}" y="{0 if ident == "icon" else 500}" width="{size}" height="{size}" fill="{colour}"/>'
        x += size
    return f'<g id="{ident}">{out}</g>'
def plated(n, plate, icon, word):
    global G
    G = f'<rect id="ground" width="1200" height="800" fill="{plate}"/>'
    sketch(n, rects("icon", *icon), rects("wordmark", *word))
# 11: emblem colours at several contrasts against near-black.
plated(11, "#EEEEEE", [("#F5B324", 400), ("#3500EA", 300), ("#17171C", 200), ("#D93A1E", 100)], [("#1D1A16", 200)])
# 12: a blue plate, its colour again inside the emblem and the name, and a colour one step off it.
plated(12, "#2A52C4", [("#F5B324", 400), ("#2A52C4", 200), ("#2B52C4", 100)], [("#1D1A16", 250), ("#2A52C4", 100)])
# 13: a white plate, white and blue inside the name.
plated(13, "#FFFFFF", [("#D93A1E", 400)], [("#1D1A16", 250), ("#FFFFFF", 150), ("#2A52C4", 100)])
# 14: the name's main ink is the plate's colour.
plated(14, "#FFFFFF", [("#D93A1E", 400)], [("#FFFFFF", 250), ("#1D1A16", 100)])
# 15: two emblem colours that both give way on its blue plate, and a hole.
plated(15, "#2A52C4", [("#D93A1E", 400), ("#1F7A4D", 300), ("#2A52C4", 100)], [("#1D1A16", 200)])
Path("out/sketches/key.json").write_text(json.dumps({str(n): f"../../s/final-{n}" for n in (1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 15)}))
Path("brand.json").write_text('{"schema": 1, "name": "Two <b>"}')
PY

python3 "$S/finalists.py" 1 2 1+2 "1+2:name=night,text=#0A1030,mark=#0A1030,dark-mark=#1FE08A" --brand brand.json --lang tr > run.log
for f in places.png grounds.png 1+2.svg 1+2-ink.svg 1+2-night.svg; do [ -s "out/finalists/$f" ] || fail "$f is written"; done
grep -q '^  2: no emblem' run.log || fail "a name without an emblem is pointed out"
grep -q '1+2-night: the emblem keeps a colour of its own on 11 of 12' run.log || fail "navy on light and green on dark hold on 11 grounds (got: $(cat run.log))"

python3 - "$S" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import finalists as f, identity
root = identity.parse_svg(f.Path("out/finalists/1+2.svg"))
box = {g: identity.measure(identity.only_group(root, g)) for g in ("icon", "wordmark")}
(ix, iy, iw, ih), (wx, wy, ww, wh) = box["icon"], box["wordmark"]
assert ix + iw < wx, f"FAIL the emblem stands left of the name: {box}"
assert abs(iy - wy) < 4 and abs(ih - wh) < 4, f"FAIL a name on several lines is as tall as the emblem: {box}"
assert abs(iw - ih) < 4, f"FAIL the emblem keeps its proportions: {box}"
one = f.Finalist("1", {1: "../../s/final-1"}, f.Path("out/sketches"))
yellow = f.Finalist("3", {3: "../../s/final-3"}, f.Path("out/sketches"))
for fin in (one, yellow):
    own = set(fin.light.values()) | set(fin.dark.values())
    for g in f.GROUNDS:
        pal = fin.palette(g)
        # the sheet shows the brand's colours or its inks, never a shade the guide does not have
        assert set(pal.values()) <= own, f"FAIL a colour from outside the drawing on {g}: {pal} (own: {own})"
        if not f.neutral(g):
            assert all(f.ratio(c, g) >= f.FLOOR for c in pal.values()), f"FAIL a colour under 3:1 on {g}: {pal}"
assert one.palette("#FFFFFF")["mark"] == "#D93A1E", "FAIL red stays red on white"
assert one.palette("#D93A1E")["mark"] != "#D93A1E", "FAIL red gives way on red"
assert yellow.palette("#FFFFFF")["mark"] == "#F5B324", "FAIL a yellow stays the brand's yellow on white, not a darker shade"
outlined = f.Finalist("4", {4: "../../s/final-4"}, f.Path("out/sketches")).on(f.NIGHT)
inks = {g: {c.upper() for c in identity.svg_colours(identity.find_id(outlined.root, g))} for g in ("icon", "wordmark")}
assert "#F5B324" in inks["icon"], f"FAIL the emblem keeps its yellow on near-black, not one ink: {inks}"
assert "#17171C" not in inks["icon"], f"FAIL an emblem part lost on near-black takes the light ink: {inks}"
assert {"#17171C", "#F5B324"} <= inks["wordmark"], f"FAIL the name keeps its drawn colours on near-black, outline included: {inks}"
# a second colour of the emblem takes its own colour for dark grounds, as the first does
second = f.Finalist("4:dark-mark2=#8562FF", {4: "../../s/final-4"}, f.Path("out/sketches"))
assert second.palette(f.NIGHT)["mark2"] == "#8562FF", f"FAIL dark-mark2 sets the second emblem colour on dark: {second.palette(f.NIGHT)}"
shared = f.Finalist("7:mark2=#00A056", {7: "../../s/final-7"}, f.Path("out/sketches")).palette("#FFFFFF")
assert shared.get("mark2") == "#00A056", f"FAIL mark2 reaches a part drawn in the name's ink: {shared}"

def fin(spec):
    return f.Finalist(spec, {n: f"../../s/final-{n}" for n in (11, 12, 13, 14, 15)}, f.Path("out/sketches"))
def inked(mark, ident):
    return {c.upper() for c in identity.svg_colours(identity.find_id(mark.root, ident))}

# near-black: a brand colour that still shows keeps itself, one that reads as the ground takes the light ink
night = fin("11").palette(f.NIGHT)
assert night["mark2"] == "#3500EA", f"FAIL a colour at 2.1:1 on near-black is kept: {night}"
assert night["mark3"] == night["text"], f"FAIL an outline at 1.1:1 on near-black turns light: {night}"
assert "#3500EA" in inked(fin("11").on(f.NIGHT), "icon"), "FAIL the drawing on near-black keeps the colour"
for g in ("#FFC21A", "#5B2A86"):
    pal = fin("11").palette(g)
    assert 1.5 < f.ratio("#D93A1E", g) < 3 and pal["mark4"] == pal["text"], f"FAIL 3:1 still rules on {g}: {pal}"
own_dark = fin("11:dark-mark2=#1A1030").palette(f.NIGHT)
assert own_dark["mark2"] == own_dark["text"], f"FAIL a part with a dark colour of its own keeps the 3:1 rule: {own_dark}"
floor, f.NIGHT_FLOOR = f.NIGHT_FLOOR, f.ratio("#3500EA", f.NIGHT)
assert fin("11").palette(f.NIGHT)["mark2"] == "#3500EA", "FAIL a colour exactly on the floor is kept"
f.NIGHT_FLOOR = floor
assert f.NIGHT_FLOOR == 1.5, f"FAIL the floor on near-black: {f.NIGHT_FLOOR}"

# a part in the sketch's own ground colour is a hole: it takes the colour of the ground it stands on
for g in ("#FFFFFF", f.NIGHT, "#FFC21A"):
    pal = fin("12").palette(g)
    assert (pal["mark2"], pal["accent"]) == (g, g), f"FAIL a hole takes the ground {g}: {pal}"
    assert pal["mark3"] != g, f"FAIL a colour one step off the ground is not a hole on {g}: {pal}"
    for ident in ("icon", "wordmark"):
        got = inked(fin("12").on(g), ident)
        assert g in got and "#2A52C4" not in got, f"FAIL the {ident} drawing on {g} shows the ground in the hole: {got}"
both = fin("12+13")
pal = both.palette("#FFC21A")
assert (pal["mark2"], pal["accent"]) == ("#FFC21A", "#FFC21A"), f"FAIL each part's hole is its own sketch's ground: {pal}"
assert pal["accent2"] != "#FFC21A", f"FAIL the emblem sketch's ground makes no hole in the lettering: {pal}"
assert fin("14").palette("#FFFFFF")["text"] != "#FFFFFF", "FAIL the name's main ink is never a hole"
assert fin("12:mark2=#007A3D").palette("#FFFFFF")["mark2"] == "#007A3D", "FAIL a named colour fills a hole"
lit = fin("12:dark-mark2=#8562FF")
assert (lit.palette(f.NIGHT)["mark2"], lit.palette("#FFFFFF")["mark2"]) == ("#8562FF", "#FFFFFF"), "FAIL a dark- colour fills a hole on dark only"
for spec, ground, one_ink in (("12", "#FFFFFF", False), ("15", "#808080", True), ("15", "#2A52C4", True)):
    one = fin(spec)
    one.in_ink = lambda colour: "one ink"
    assert (one.on(ground) == "one ink") is one_ink, f"FAIL sketch {spec} on {ground}: a hole is not counted among the emblem's colours"

# a logo whose colour is its sketch's ground is shown on that ground too, and then so is every other finalist
key = {n: f"../../s/final-{n}" for n in range(1, 8)}
def sheet(lang, *specs):
    got = {}
    f.shoot = lambda body, out, name, w, h: got.update(body=body, width=w)
    f.places([f.Finalist(s, key, f.Path("out/sketches")) for s in specs], {"name": "x"}, f.strings(lang), f.Path("."))
    return got
for lang, title in (("en", "On its own ground"), ("tr", "Kendi zemininde")):
    assert title in sheet(lang, "5")["body"], f"FAIL the {lang} sheet names the column: {title}"
    assert title not in sheet(lang, "1", "3")["body"], f"FAIL no {lang} column when every ground is neutral"
plain, own = sheet("en", "1", "3"), sheet("en", "1", "5", "6", "6+1", "5+1", "5:text=#5B2A86,mark=#5B2A86")
assert own["width"] > plain["width"] + 300, f"FAIL the sheet widens for the column: {plain['width']} -> {own['width']}"
tiles = own["body"].split('<div class="c own" style="background:')[1:]
assert [t[:7] for t in tiles] == ["#EEEEEE", "#FFC61A", "#3500EA", "#3500EA", "#FFC61A", "#FFC61A"], f"FAIL each on its ground: {[t[:7] for t in tiles]}"
tile = [t.split('<div class="k">')[0].upper() for t in tiles]
assert "#D93A1E" in tile[0], "FAIL a neutral-ground finalist shows on its own ground too"
assert "#FFFFFF\"" in tile[2].split(">", 1)[1], "FAIL a single sketch is shown as drawn, its white name white on purple"
assert "#1D1A16" not in tile[3] and f.PAPER in tile[3], "FAIL a joined logo was never drawn on the plate: its dark name turns light there"
assert "#5B2A86" in tile[5] and "#17171C" not in tile[5], "FAIL a named palette shows in the column"
PY

python3 "$S/finalists.py" 5 6 1 --brand brand.json --out own --lang tr > own.log
python3 -c 'from PIL import Image; w = Image.open("own/places.png").width; assert w > 2700, f"FAIL places.png has the fifth column: {w}px"'

refuses 9 "no sketch 9" "a number that is not on the sheet"
refuses 2+1 "has no emblem" "an emblem that does not exist"
refuses 1:colour=#000 "unknown colour" "a misspelt palette key"
for k in mark1 accent0 dark-name dark-marks; do refuses "1:$k=#000" "unknown $k" "the misspelt key $k"; done
echo "ok   the finalists"
