#!/usr/bin/env bash
# The three elimination rounds: lettering beside one emblem, colourways of one lockup, taglines into brand.json.
# Labels that never change, the lockup they share, the colour rule per ground, and what is refused.
# Needs resvg (or rsvg-convert), Pillow, numpy and a Chromium-family browser. Writes only into a temporary folder.
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cd "$T"
fail() { echo "FAIL $1" >&2; exit 1; }
refuses() { # refuses <expected text> <what> <command...>
  local want="$1" what="$2"; shift 2
  if "$@" >out.log 2>&1; then fail "$what is refused"; fi
  grep -qF -- "$want" out.log || fail "$what says why (got: $(cat out.log))"
}

mkdir -p out/sketches s logos
python3 - <<'PY'
from pathlib import Path
import json
H = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800">'
# An emblem of two shapes: a violet one on top, an ink one below, drawn inside a moved group.
EMBLEM = ('<g transform="translate(60 40)"><g id="icon"><rect x="0" y="0" width="400" height="190" fill="#3500EA"/>'
          '<rect x="0" y="210" width="400" height="190" fill="#0C1523"/></g></g>')
Path("emblem.svg").write_text(H + EMBLEM + "</svg>")
Path("no-emblem.svg").write_text(H + '<g id="wordmark"><rect width="9" height="9"/></g></svg>')
# Letters as blocks: a body 100 high on the baseline y=300 and, in the second, one descender 60 lower and 10 wide.
body = "".join(f'<rect x="{x}" y="200" width="40" height="100"/>' for x in range(0, 400, 50))
Path("word-plain.svg").write_text(H + f'<g id="wordmark" fill="#0C1523">{body}</g></svg>')
Path("word-tail.svg").write_text(H + f'<g id="wordmark" fill="#0C1523">{body}<rect x="390" y="300" width="10" height="60"/></g></svg>')
# A sketch with its own letters, for --sketch.
Path("s/final-1-sheet.svg").write_text(H + '<rect id="ground" width="1200" height="800" fill="#EEE"/>' + EMBLEM
                                     + f'<g id="wordmark" transform="translate(500 0)" fill="#0C1523">{body}</g></svg>')
Path("s/final-1-lockup.svg").write_text(Path("s/final-1-sheet.svg").read_text().replace('fill="#3500EA"', 'fill="#000"'))
Path("out/sketches/key.json").write_text(json.dumps({"1": "../../s/final-1"}))
# A lockup with letters as fontpath.py writes them: the i has a dot above its stem, and the name's ink is on the group.
Path("lockup.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 300"><g id="icon" transform="translate(10 50) scale(.5)">'
    '<rect x="0" y="0" width="400" height="190" fill="#3500EA"/><rect x="0" y="210" width="400" height="190" fill="#0C1523"/></g>'
    '<g id="wordmark" fill="#0C1523"><path id="glyph-0-C" d="M300 100H400V250H300Z"/>'
    '<path id="glyph-1-i" d="M450 100H490V250H450Z M450 50H490V80H450Z"/><path id="glyph-2-y" d="M540 100H990V250H540Z"/></g></svg>')
Path("brand.json").write_text(json.dumps({"schema": 1, "name": "Blok", "lang": "tr", "logo": {"lockup": "lockup.svg"},
                                          "palette": {"ink": "#0C1523", "paper": "#FFFFFF", "accent": "#3500EA"}}))
PY

# ---------------------------------------------------------------- lettering
L="python3 $S/lettering.py --round logos/lettering"
refuses "has no emblem" "an emblem file without <g id=\"icon\">" $L start --emblem no-emblem.svg --name Blok
$L start --emblem emblem.svg --name Blok > /dev/null
$L add --file word-plain.svg --note plain > add.log
$L add --file word-tail.svg > add.log
$L add --sketch 1 > add.log
grep -q '^C ' add.log || fail "the third lettering is C (got: $(cat add.log))"
$L drop b > /dev/null
$L add --file word-plain.svg --of A --note "A again" > add.log
grep -q '^D ' add.log || fail "a new lettering takes the next free letter, never a dropped one (got: $(cat add.log))"
refuses "there is no Q" "a letter that is not in the round" $L drop Q
$L sheet --out out/lettering --lang tr > sheet.log
for f in sheet.png A.svg A-ink.svg C.svg D.svg; do [ -s "out/lettering/$f" ] || fail "$f is written"; done
[ ! -e out/lettering/B.svg ] || fail "a dropped lettering is not on the sheet"
$L sheet --only B --out out/lettering-b > /dev/null
python3 - "$S" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import identity, lettering as le
# The letters' body is 100 high; the tail adds 60 below it, so the drawn height is 100 or 160 units of the file.
for name, drawn in (("out/lettering/A.svg", 100), ("out/lettering-b/B.svg", 160)):
    root = identity.parse_svg(le.Path(name))
    (ix, iy, iw, ih), (wx, wy, ww, wh) = (identity.measure(identity.only_group(root, g)) for g in ("icon", "wordmark"))
    body = wh * 100 / drawn
    assert ix + iw < wx, f"FAIL {name}: the emblem stands left of the letters"
    assert abs(iy + ih / 2 - (wy + body / 2)) < 3, f"FAIL {name}: the emblem is centred on the letters' body, not on a descender"
    assert abs(ih - body * le.EMBLEM_TO_BAND) < 3, f"FAIL {name}: the emblem's height is set against the body: {ih} vs {body}"
    assert abs(iw - ih) < 4, f"FAIL {name}: the emblem keeps its proportions"
PY
# A part drawn in its sketch's ground colour is a hole: beside new letters too, it takes the colour of any ground.
python3 - <<'PY'
from pathlib import Path
f = Path("s/final-1-sheet.svg")
f.write_text(f.read_text().replace('</g></g>', '<rect id="hole" x="150" y="60" width="100" height="70" fill="#EEEEEE"/></g></g>', 1))
PY
H="python3 $S/lettering.py --round logos/lettering-hole"
$H start --emblem 1 --name Blok > /dev/null && $H add --file word-plain.svg > /dev/null
python3 - "$S" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import finalists, identity, lettering as le
r = le.Round(Path("logos/lettering-hole"), "letters", "test")
root, ink = le.lockups(r, "A", r.data["options"]["A"])
dark = finalists.Finalist.from_drawing(root, ink, "A", r.base.get("plate")).on(finalists.NIGHT)
hole = [e for e in identity.find_id(dark.root, "icon").iter() if e.get("x") == "150"]
assert hole and hole[0].get("fill").upper() == finalists.NIGHT, f"FAIL the hole takes the near-black ground: {[e.attrib for e in hole]}"
PY
$L pick d > pick.log
python3 -c "
import json; r = json.load(open('logos/lettering/round.json'))
assert r['picked'] == 'D' and set(r['dropped']) == {'A', 'B', 'C'}, r" || fail "pick keeps one and drops the rest"

# ---------------------------------------------------------------- colourways
C="python3 $S/colourways.py --round logos/colourways"
$C start --lockup lockup.svg > /dev/null
$C add --note "as drawn" > /dev/null                                   # 1
$C add "i/1=#FF0000" --note dot > /dev/null                            # 2
$C add "icon/1=#00A056" > /dev/null                                    # 3
$C add "all=#0000FF>#00FF00" > /dev/null                               # 4
$C add --of 3 "icon/1=#00A056" --dark "icon/1=#7CFFB2" > add.log       # 3a
grep -q '^3a ' add.log || fail "a variant of 3 is 3a (got: $(cat add.log))"
$C add "y=#FFC21A" > add.log
grep -q '^5 ' add.log || fail "after 4 and 3a the next number is 5 (got: $(cat add.log))"
$C add "y=#3500EA>#12C4B8" > /dev/null                                # 6: the teal end fails 3:1 on yellow
$C add "y=#3500EA>#12C4B8>#0B7A55" > /dev/null                        # 7: two of three stops keep 3:1 on yellow
$C add "y=#12C4B8>#FFD84D" > /dev/null                                # 8: no stop keeps 3:1 on yellow
refuses "no element #nope" "a part that is not in the lockup" $C add "#nope=#000000"
refuses "draw that shape" "a negative space with no shape drawn for it" $C add "#space=#000000"
refuses "a paint is" "a misspelt paint" $C add "icon=blue"
refuses "has 2 piece" "a piece the letter does not have" $C add "i/3=#000000"
$C sheet --out out/colourways --lang tr > sheet.log
$C grounds 1 2 3a --out out/colourways > grounds.log
for f in sheet.png grounds.png 1.svg 2.svg 2-dark.svg 4.svg; do [ -s "out/colourways/$f" ] || fail "$f is written"; done
refuses "more than 4" "five colourways on the grounds" $C grounds 1 2 3 4 5
python3 - "$S" <<'PY'
import io, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from PIL import Image
import colourways as cw, finalists, identity
fill = lambda root, ident: cw.own_fill(identity.find_id(root, ident), {c: p for p in root.iter() for c in p})
two = identity.parse_svg(Path("out/colourways/2.svg"))
red = [e for e in two.iter() if e.get("id", "").startswith("glyph-1-i-") and cw.own_fill(e, {c: p for p in two.iter() for c in p}) == "#FF0000"]
assert len(red) == 1 and red[0].get("d").startswith("M450 50"), "FAIL i/1 paints the dot, the piece on top"
assert fill(two, "glyph-1-i-2") == "#0C1523", "FAIL the stem of the i keeps the ink"
three = identity.parse_svg(Path("out/colourways/3.svg"))
icon = [e for e in identity.find_id(three, "icon").iter() if cw.local(e) == "rect"]
assert [e.get("fill") for e in icon] == ["#00A056", "#0C1523"], f"FAIL icon/1 is the emblem's top shape: {[e.get('fill') for e in icon]}"
# One gradient across emblem and name, although the emblem sits in a scaled group: blue at the far left, green at the far right.
png = identity._rasterise(Path("out/colourways/4.svg").read_text(), 1000)
im = Image.open(io.BytesIO(png)).convert("RGBA")
row = [im.getpixel((x, 175)) for x in range(im.width)]
inked = [p for p in row if p[3] > 250]
left, right = inked[2], inked[-3]
assert left[2] > 200 and left[1] < 60, f"FAIL the gradient starts blue at the emblem's left edge: {left}"
assert right[1] > 200 and right[2] < 60, f"FAIL the gradient ends green at the name's right edge: {right}"
# The emblem's right edge (x 210 of 10..990) is a fifth of the way along: about 51 of green, also inside the scaled group.
edge = next(p for x, p in reversed(list(enumerate(row))) if x < 215 and p[3] > 250)
assert abs(edge[1] - 0.2 * 255) < 25, f"FAIL the gradient runs on in the scaled emblem as in the name: {edge}"
r = cw.Round(Path("logos/colourways"), "numbers", "test")
way = lambda n: cw.way(r, n, r.data["options"][n])
dark, look = way("1").on(finalists.NIGHT)
assert fill(dark, "glyph-2-y") == finalists.PAPER, "FAIL on near-black the name's ink turns light"
assert look and "one colour" in look[0], f"FAIL an emblem whose parts melt on near-black is pointed out: {look}"
# The name's ink sits on its group, not on the letters; it follows the ground there too, even where dark ink keeps 3:1.
red, _ = way("1").on("#D93A1E")
assert fill(red, "glyph-0-C") == finalists.PAPER, "FAIL the name's ink, set on its group, follows a red ground"
dark3a, _ = way("3a").on(finalists.NIGHT)
tops = [e.get("fill") for e in identity.find_id(dark3a, "icon").iter() if cw.local(e) == "rect"]
assert tops[0] == "#7CFFB2", f"FAIL --dark gives the colour on near-black: {tops}"
yellow, _ = way("5").on("#FFFFFF")
assert fill(yellow, "glyph-2-y") == "#FFC21A", "FAIL on white a colour stays as drawn, even under 3:1"
# A gradient on a coloured ground: only a stop under 3:1 changes, to the nearest colour of the colourway (or the ink)
# that keeps 3:1, so the part keeps the brand's colour where it can. Every stop failing gives the name's ink.
def paint(root, ident):
    el = identity.find_id(root, ident)
    f = cw.own_fill(el, {c: p for p in root.iter() for c in p})
    ref = cw.re.match(r"url\(#([^)]+)\)", f)
    if not ref:
        return [f.upper()]
    return [s.get("stop-color").upper() for s in identity.find_id(root, ref.group(1)).iter() if cw.local(s) == "stop"]
two, _ = way("6").on("#FFC21A")
assert set(paint(two, "glyph-2-y")) == {"#3500EA"}, f"FAIL the failing stop takes the passing brand colour: {paint(two, 'glyph-2-y')}"
three, _ = way("7").on("#FFC21A")
assert paint(three, "glyph-2-y") == ["#3500EA", "#0B7A55", "#0B7A55"], \
    f"FAIL the passing stops stay and the failing one takes the nearest passing colour: {paint(three, 'glyph-2-y')}"
none, _ = way("8").on("#FFC21A")
assert paint(none, "glyph-2-y") == ["#0C1523"], f"FAIL a gradient with no stop keeping 3:1 takes the name's ink: {paint(none, 'glyph-2-y')}"
drawn, _ = way("7").on("#FFFFFF")
assert paint(drawn, "glyph-2-y") == ["#3500EA", "#12C4B8", "#0B7A55"], f"FAIL white keeps the stops as drawn: {paint(drawn, 'glyph-2-y')}"
# A gradient colourway gets a flat master beside it, for print: each gradient part takes the one stop of its own
# gradient that reads best on white. A colourway without a gradient needs none.
flat = identity.parse_svg(Path("out/colourways/4-flat.svg"))
assert "url(#" not in identity.tostring(flat), "FAIL the flat master carries no gradient"
assert {paint(flat, i)[0] for i in ("glyph-0-C", "glyph-2-y")} == {"#0000FF"}, \
    f"FAIL each part takes its stop that reads best on white (blue, not green): {paint(flat, 'glyph-2-y')}"
assert not Path("out/colourways/1-flat.svg").exists(), "FAIL a colourway with no gradient gets no flat master"
pale, _ = way("5").on("#A9D4F5")
assert fill(pale, "glyph-2-y") == "#0C1523", "FAIL on a coloured ground a colour under 3:1 takes the name's ink"
PY

# The paper pieces come from the flat master; the screen pieces keep the gradient.
python3 -c "
import json; b = json.load(open('brand.json')); b['logo'] = {'lockup': 'out/colourways/4.svg'}
json.dump(b, open('gradient.json', 'w'))"
python3 "$S/identity.py" --brand gradient.json --out out/gradient --only card,social > gradient.log 2>&1 || fail "identity with a gradient logo ($(tail -3 gradient.log))"
grep -q "lockup_flat missing" gradient.log || fail "the derived flat master is said (got: $(cat gradient.log))"
if grep -q "linearGradient" out/gradient/source/business-card-front.html; then fail "the business card is printed from the flat master"; fi
grep -q "linearGradient" out/gradient/source/social-og-image.html || fail "a screen piece keeps the gradient"
python3 - "$S" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import identity
b = identity.load_brand(Path("gradient.json"))
b["_logo"]["lockup_flat"] = Path("out/colourways/1.svg").resolve()
given = identity.svg_colours(identity.build_marks(b)["lockup_flat"].root)
assert "#3500EA" in given and "#0000FF" not in given, f"FAIL a given lockup_flat is used, not derived: {given}"
PY

# ---------------------------------------------------------------- taglines
G="python3 $S/taglines.py --round logos/taglines"
$G add "Bloklar konuşur." "Taş üstüne taş." "Önce temel." > /dev/null
$G add "Taş üstüne taş." > add.log
grep -q '^   2  already' add.log || fail "a line already in the round keeps its number (got: $(cat add.log))"
$G add "Yarının yapısı." --note "yeni tur" > add.log
grep -q '^   4 ' add.log || fail "a new line takes the next number"
$G drop 1 > /dev/null
$G sheet --brand brand.json --out out/taglines --lang tr > sheet.log
[ -s out/taglines/sheet.png ] || fail "the tagline sheet is written"
# brand.json text reaches the <style> of a page the browser opens with file access: a value that would end it is refused,
# on the tagline sheet and on every identity page, which read the palette and the type the same way.
python3 - <<'PY'
import json
b = json.load(open("brand.json"))
json.dump({**b, "palette": {**b["palette"], "ink": "#0C1523}</style><script>fetch(1)</script>"}}, open("evil-colour.json", "w"))
json.dump({**b, "type": {"display": {"family": 'Outfit"}</style><script>fetch(1)</script>'}}}, open("evil-font.json", "w"))
PY
refuses "is not a colour" "a palette value that would end the style" $G sheet --brand evil-colour.json --out out/evil
refuses "has a character" "a font family that would end the style" $G sheet --brand evil-font.json --out out/evil
refuses "is not a colour" "the identity's palette check" python3 "$S/identity.py" --brand evil-colour.json --out out/evil --only card
refuses "has a character" "the identity's font family check" python3 "$S/identity.py" --brand evil-font.json --out out/evil --only card
refuses "not kept" "a use for a line that is not kept" $G keep 2 4 --primary 4 --use 3=web --brand brand.json
$G keep 4 2 --primary 4 --use 2="kampanyalar" --brand brand.json > keep.log
python3 - "$S" <<'PY'
import json, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import identity
b = json.load(open("brand.json"))
assert b["tagline"] == "Yarının yapısı.", f"FAIL the primary line is the tagline: {b['tagline']}"
assert b["secondary_taglines"] == [{"text": "Taş üstüne taş.", "use": "kampanyalar"}], b["secondary_taglines"]
assert identity.load_brand(Path("brand.json"))["tagline"] == "Yarının yapısı.", "FAIL the identity prints the primary"
r = json.load(open("logos/taglines/round.json"))
assert set(r["dropped"]) == {"1", "3"}, f"FAIL keep drops the lines not kept: {r['dropped']}"
b["tagline"] = ""
json.dump(b, open("headless.json", "w"))
try:
    identity.load_brand(Path("headless.json"))
except SystemExit as e:
    assert "no tagline" in str(e), e
else:
    raise SystemExit("FAIL secondary taglines without a primary are refused")
PY
python3 - "$S" <<'PY' || fail "the mockups print the primary line"
import sys, types
sys.path.insert(0, sys.argv[1])
import mockup
a = types.SimpleNamespace(brand="brand.json", lockup=None, icon=None, lockup_reversed=None, mono=None, icon_mono=None,
                          palette=None, name=None, sector=None, tagline=None, lang=None)
assert mockup.Brand.from_args(a).tagline == "Yarının yapısı."
PY
echo "ok   the rounds"
