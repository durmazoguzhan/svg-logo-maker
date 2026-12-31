#!/usr/bin/env bash
# The sketch round on a made-up brand: what `sketches.py` must accept, refuse and report.
# Needs resvg (or rsvg-convert), Pillow and numpy. Writes only into a temporary folder.
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cd "$T"
fail() { echo "FAIL $1" >&2; exit 1; }
has()  { grep -qF -- "$2" <<<"$1" || fail "$3 (got: $1)"; }
hasnt() { if grep -qF -- "$2" <<<"$1"; then fail "$3 (got: $1)"; fi; }

python3 - <<'PY'
from pathlib import Path
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">'
def write(p, w, h, body): Path(p).write_text(HEAD.format(w=w, h=h) + body + "</svg>")
for m, shape in (("calm", '<circle cx="400" cy="400" r="250"/>'), ("bold", '<rect x="180" y="180" width="440" height="440"/>')):
    d = Path("logos/sketches/r1-" + m); (d / "tries").mkdir(parents=True)
    for i in range(24):
        write(d / f"tries/try-{i:02d}.svg", 200, 200, f'<circle cx="100" cy="100" r="{20 + i * 3}"/>')
    (d / "notes.md").write_text("four finals\n")
    word = '<g id="wordmark"><rect x="300" y="600" width="600" height="90" fill="#222"/></g>'
    for n in range(1, 5):
        icon = "" if n == 4 else f'<g id="icon" fill="#222" transform="translate(200 -100)">{shape}</g>'
        write(d / f"final-{n}-sheet.svg", 1200, 800, f'<rect id="ground" width="1200" height="800" fill="#EEE"/>{icon}{word}')
        write(d / f"final-{n}-lockup.svg", 1200, 800, icon + word)
        if n < 4:
            write(d / f"final-{n}-emblem.svg", 800, 800,
                  f'<rect id="ground" width="800" height="800" fill="#EEE"/><g id="icon" fill="#222">{shape}</g>')
Path("logos/brand.json").write_text('{"schema":1,"name":"Facts of Play","what":"wikis","customer":"players","sector":"tech"}')
PY
A=logos/sketches/r1-calm

out=$(python3 "$S/sketches.py" check "$A");  has "$out" "ok (24 tries, 3 emblems, 0 to look at)" "a finished folder passes"
python3 "$S/sketches.py" tries "$A" >/dev/null; [ -s "$A/tries/sheet-1.png" ] || fail "tries writes a contact sheet"

# A logo that lives first as an app icon needs an emblem on every final; check finds logos/brand.json itself.
cp logos/brand.json brand-keep.json
python3 -c 'import json; b = json.load(open("logos/brand.json")); b["app_icon_first"] = True; json.dump(b, open("logos/brand.json", "w"))'
if out=$(python3 "$S/sketches.py" check "$A"); then fail "an app icon's final without an emblem must fail the check"; fi
has "$out" "final-4-emblem.svg is missing: brand.json says the logo is used first as an app icon" "the missing emblem is named"
cp brand-keep.json logos/brand.json

# A shape that nearly sits on the centre of the shape around it is pointed out; one placed far off, or a frame's
# own fill, is not: both are drawn that way on purpose.
cp "$A/final-2-emblem.svg" keep2.svg
inner() {  # $1: the inner square's x offset from the box's centre, in px of 800; $2: the box's colour
  printf '%s' "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 800 800\"><rect id=\"ground\" width=\"800\" height=\"800\" fill=\"#EEE\"/>
<g id=\"icon\"><rect x=\"150\" y=\"150\" width=\"500\" height=\"500\" fill=\"$2\"/><rect x=\"$((300 + $1))\" y=\"300\" width=\"200\" height=\"200\" fill=\"#222\"/></g></svg>" > "$A/final-2-emblem.svg"
}
inner 0 "#E9B44C";   out=$(python3 "$S/sketches.py" check "$A"); hasnt "$out" "inside another" "a centred shape is left alone"
inner 30 "#E9B44C";  out=$(python3 "$S/sketches.py" check "$A"); has "$out" "a shape inside another sits 6% right of its centre; keep it if that is meant" "a near miss is pointed out, as a choice"
inner 100 "#E9B44C"; out=$(python3 "$S/sketches.py" check "$A"); hasnt "$out" "inside another" "a shape placed far off is taken as meant"
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800"><rect id="ground" width="800" height="800" fill="#EEE"/>
<g id="icon"><rect x="150" y="150" width="500" height="500" fill="#222"/><rect x="190" y="230" width="420" height="380" fill="#E9B44C"/></g></svg>' > "$A/final-2-emblem.svg"
out=$(python3 "$S/sketches.py" check "$A"); hasnt "$out" "inside another" "a frame's fill is not a shape set off its centre"
cp keep2.svg "$A/final-2-emblem.svg"

# Each fault on its own has to be caught.
cp "$A/final-2-lockup.svg" keep.svg; rm "$A/final-2-lockup.svg"
if out=$(python3 "$S/sketches.py" check "$A"); then fail "a missing final must fail the check"; fi
has "$out" "final-2-lockup.svg is missing" "the missing file is named"
sed 's#</svg>#<text x="9" y="9">Kiln</text></svg>#' keep.svg > "$A/final-2-lockup.svg"
if out=$(python3 "$S/sketches.py" check "$A"); then fail "live text must fail the check"; fi
has "$out" "live text" "live text is named"
cp keep.svg "$A/final-2-lockup.svg"
cp "$A/final-1-emblem.svg" keep.svg
cat > "$A/final-1-emblem.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800"><rect id="ground" width="800" height="800" fill="#EEE"/>
<g id="icon" fill="#222"><rect x="100" y="250" width="280" height="300"/><rect x="380" y="394" width="40" height="12"/><rect x="420" y="250" width="280" height="300"/></g></svg>
SVG
out=$(python3 "$S/sketches.py" check "$A");  has "$out" "hang together by" "a thin joint is measured"
python3 - "$A/final-1-emblem.svg" <<'PY'
import sys
dots = "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#EEE"/>' for x in range(180, 640, 40) for y in range(180, 640, 40))
open(sys.argv[1], "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800"><rect id="ground" width="800" height="800" '
                             f'fill="#EEE"/><g id="icon" fill="#222"><circle cx="400" cy="400" r="260"/>{dots}</g></svg>')
PY
out=$(python3 "$S/sketches.py" check "$A");  has "$out" "changes at 32 px" "detail that small sizes lose is measured"
cp keep.svg "$A/final-1-emblem.svg"

# Numbers are shuffled once and then stay, also when a round is added.
python3 "$S/sketches.py" read "$A" --out out/sketches >/dev/null; cp out/sketches/key.json first.json
python3 "$S/sketches.py" read logos/sketches/r1-* --out out/sketches >/dev/null
python3 - <<'PY' || fail "a number changed when a round was added"
import json
a, b = json.load(open("first.json")), json.load(open("out/sketches/key.json"))
raise SystemExit(not (len(a) == 4 and len(b) == 8 and all(b[k] == v for k, v in a.items())))
PY
[ "$(ls out/sketches/read/*-emblem.png | wc -l)" -eq 6 ] || fail "only logos with an emblem get an emblem picture"
[ "$(ls out/sketches/read/*-name.png | wc -l)" -eq 8 ] || fail "every logo gets a name picture"

[ "$(wc -l < out/sketches/read/list.txt)" -eq 22 ] || fail "the reader gets a list of every picture"
echo '{"1": {"reading": "Facts of Play"}}' > out/sketches/checks-1.json
if out=$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches 2>&1); then fail "an unread sketch must not pass"; fi
has "$out" "no entry for 2, 3, 4, 5, 6, 7, 8" "the unread numbers are named"
python3 "$S/sketches.py" read "$A" --out out/sketches >/dev/null   # only the first folder: numbers 1 to 4
cat > out/sketches/checks-1.json <<'JSON'
{"1": {"sees": ["disc"], "logo": 4, "reading": "Facts of Polay", "letter_risk": []},
 "2": {"sees": ["disc"], "logo": 4, "reading": "FACTS\nOF PIAY", "letter_risk": [], "gaps": ["a heart"]},
 "3": {"sees": ["walking sack"], "logo": 2, "reading": "FACTS OF", "letter_risk": [], "shop": "car dashboard app"},
 "4": {"reading": "Facts of Play", "letter_risk": ["a bird stands where the t is"]}}
JSON
out=$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches)
has "$out" 'the name was read as "Facts of Polay"' "an extra letter sends the sketch back"
has "$out" "walking sack" "a drawing that reads as a cartoon goes back with the reader's words"
has "$out" "LOOK  a bird stands where the t is" "a picture in a letter's place is passed on"
has "$out" "LOOK  the empty space shows a heart" "a shape in the gaps is passed on"
has "$out" "2 of 4 sketches" "case, line breaks and a plain stroke for l are not spelling faults"
hasnt "$out" 'read as "FACTS OF"' "the largest line of a name on two lines is read right"
has "$out" "LOOK  a stranger placed it in: car dashboard app (this brand: tech)" "the reader's guess of the trade is set beside the brand's"
python3 - "$S" <<'PY' || fail "a line of the name passes, a shape read as a letter or a broken word does not"
import sys; sys.path.insert(0, sys.argv[1])
from sketches import misread, right_names
names = right_names({"name": "Facts of Play"})
ok = ["Facts of", "of Play", "PLAY", "factsofplay"]
bad = ["[%]Facts of Play", "Fact", "Facts Play", "FACT5 OF"]
raise SystemExit(bool(misread([{"reading": r} for r in ok], names)) or len(misread([{"reading": r} for r in bad], names)) != len(bad))
PY

# A reader that writes two entries for one number says the same thing.
python3 -c 'import json; c = json.load(open("out/sketches/checks-1.json")); one = c.pop("3"); c["03-emblem"] = {k: one[k] for k in ("sees", "logo")}; c["03-name"] = {"reading": one["reading"]}; json.dump(c, open("out/sketches/checks-1.json", "w"))'
has "$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches)" "2 of 4 sketches" "split entries are joined"

# A second reader adds what it saw; one of them is enough to send a sketch back.
python3 -c 'import json; c = json.load(open("out/sketches/checks-1.json")); json.dump({n: {"reading": "Facts of Play", "broken": ["a cut-off piece"] if n == "4" else []} for n in c}, open("out/sketches/checks-2.json", "w"))'
out=$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches)
has "$out" "3 of 4 sketches" "either reader can send a sketch back"
for k in 1 2; do python3 - "$k" <<'PY'
import json, sys
f = f"out/sketches/checks-{sys.argv[1]}.json"; c = json.load(open(f))
c["2"]["awkward"] = [{"what": "a bare bottom, upside down", "of_ten": 4}]
if sys.argv[1] == "1": c["1"]["awkward"] = [{"what": "a cannon", "of_ten": 4}]
json.dump(c, open(f, "w"))
PY
done
out=$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches)
has "$out" "about 4 of 10 people will think of a bare bottom, upside down" "a rude reading that comes easily goes back"
hasnt "$out" "a cannon" "one reader's far-fetched idea is not passed on"
rm out/sketches/checks-*.json

# The sheet also labels what every reader named, however low the scores, and says in words what it was.
awkward() {  # $1: reader; $2: JSON of number -> [what, of_ten]
  python3 - "$1" "$2" <<'PY'
import json, sys
seen = json.loads(sys.argv[2])
c = {str(n): {"reading": "Facts of Play", "awkward": [{"what": seen[str(n)][0], "of_ten": seen[str(n)][1]}] if str(n) in seen else []}
     for n in range(1, 5)}
json.dump(c, open(f"out/sketches/checks-{sys.argv[1]}.json", "w"))
PY
}
sheet() { python3 "$S/sketches.py" sheet logos/sketches/r1-* --brand logos/brand.json --out out/sketches --no-product; }
label_red() { python3 -c 'from PIL import Image; print(sum(p == (179, 38, 30) for p in Image.open("out/sketches/sheet.png").convert("RGB").getdata()))'; }
awkward 1 '{"3": ["a cannon", 4]}'; awkward 2 '{}'
out=$(sheet); hasnt "$out" "rude label" "one reader's low score alone puts nothing on the sheet"
[ "$(label_red)" -eq 0 ] || fail "nothing is written in red beside a number"
awkward 1 '{"2": ["a bare bottom", 1]}'; awkward 2 '{"2": ["a peach", 2]}'
out=$(sheet); has "$out" "2 carries the rude label: a bare bottom; a peach" "what every reader named is labelled, whatever the scores"
[ "$(label_red)" -gt 0 ] || fail "the label is on the sheet itself"
hasnt "$(python3 "$S/sketches.py" faults --brand logos/brand.json --out out/sketches)" "a peach" "low scores still send nothing back"
awkward 1 '{"3": ["a cannon", 10]}'; awkward 2 '{}'
out=$(sheet); has "$out" "3 carries the rude label: a cannon" "a high enough average is still labelled"
rm out/sketches/checks-*.json

# What the readers saw in one number, for whoever writes its story; a later round does not lose it.
notes() {  # $1: reader; $2: first number; $3: what is seen
  python3 - "$@" <<'PY'
import json, sys
k, first, what = sys.argv[1], int(sys.argv[2]), sys.argv[3]
c = {str(n): {"reading": "Facts of Play", "sees": [f"{what} {n}"], "gaps": [f"gap of {what} {n}"]} for n in range(first, first + 4)}
json.dump(c, open(f"out/sketches/checks-{k}.json", "w"))
PY
}
seen() { python3 "$S/sketches.py" seen "$@" --out out/sketches; }
notes 1 1 eye; notes 2 1 hook
out=$(seen 2)
has "$out" "checks-1.json sees: eye 2" "the first reader's things are printed"
has "$out" "checks-2.json gaps: gap of hook 2" "and the second reader's gaps"
hasnt "$out" "eye 3" "only the number asked for"
python3 "$S/sketches.py" read logos/sketches/r1-bold --out out/sketches >/dev/null
notes 1 5 moon; notes 2 5 sun
out=$(seen 2 5)
has "$out" "checks-1.json sees: eye 2" "an earlier round's notes outlive the next readers"
has "$out" "checks-2.json sees: sun 5" "several numbers, as for an emblem joined to other lettering"
python3 "$S/sketches.py" read "$A" --out out/sketches >/dev/null
notes 1 1 key; notes 2 1 lock
out=$(seen 2)
has "$out" "sees: key 2" "a number read again shows the newest notes"
hasnt "$out" "eye 2" "not those of the drawing before"
python3 "$S/sketches.py" read logos/sketches/r1-bold --out out/sketches >/dev/null
notes 1 5 star; notes 2 5 kite
has "$(seen 2)" "sees: key 2" "of two earlier rounds, the later one is shown"
if out=$(seen 99 2>&1); then fail "a number nobody read must not pass"; fi
has "$out" "no reader's notes for 99" "it is named"
rm -r out/sketches/checks-*.json

out=$(python3 "$S/sketches.py" sheet logos/sketches/r1-* --brand logos/brand.json --out out/sketches --no-product)
has "$out" "8 sketches: 1, 2, 3, 4, 5, 6, 7, 8" "every sketch is on the sheet, flagged or not"
[ -s out/sketches/sheet.png ] || fail "the sheet is written"

# A ground outside <g id="icon"> must not hide the mark from the geometry measurements.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect id="ground" width="512" height="512" fill="#EEE"/>
  <g id="icon"><path d="M64 224 L448 256 L64 288 Z" fill="#222"/></g></svg>' > ground.svg
out=$(python3 "$S/geometry.py" ground.svg || true); has "$out" "sharp-corner" "a needle on a ground is still seen"
echo "ok   the sketch round"
