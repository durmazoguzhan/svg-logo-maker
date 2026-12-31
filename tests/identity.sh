#!/usr/bin/env bash
# The words and the logo on the identity pieces: the brand's language, its own texts, and a logo placed by transforms.
# Needs a Chromium-family browser and an SVG rasteriser. Writes only into a temporary folder.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
S="$R/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL $1" >&2; exit 1; }

python3 - "$R/skills/svg-logo-maker/assets/identity/strings" <<'PY'
import json, re, sys
from pathlib import Path
files = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in Path(sys.argv[1]).glob("*.json")}
en = files["en"]
holes = lambda v: sorted(re.findall(r"\{\w+\}", json.dumps(v)))
for lang, t in files.items():
    if set(t) != set(en): sys.exit(f"FAIL {lang}.json and en.json differ: {sorted(set(t) ^ set(en))}")
    for k in en:
        if type(t[k]) is not type(en[k]): sys.exit(f"FAIL {lang}.json {k} has another type")
        if not k.startswith("date_") and holes(t[k]) != holes(en[k]): sys.exit(f"FAIL {lang}.json {k} fills other blanks")
PY

# The icon is drawn at twice its size and placed by a matrix, as Inkscape writes it.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 200">
  <g id="icon" transform="matrix(0.5,0,0,0.5,0,0)"><rect width="400" height="400" fill="#1B1B1B"/></g>
  <g id="wordmark"><rect x="240" y="60" width="360" height="80" fill="#C8442A"/></g></svg>' > "$T/logo.svg"
brand() { # brand <lang> <texts json>
  python3 - "$T" "$1" "$2" <<'PY'
import json, sys
t, lang, texts = sys.argv[1:]
json.dump({"schema": 1, "name": "Fırın & Co", "lang": lang, "texts": json.loads(texts), "tagline": "Ekmek",
           "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A"}, "logo": {"lockup": "logo.svg"},
           "contact": {"person": "Ad Soyad", "web": "firin.example"}}, open(f"{t}/brand.json", "w"))
PY
}

brand tr '{"letter_subject": "Ekmek <siparişiniz>", "colour_ink": "Kömür"}'
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/tr" --only card,letterhead,guidelines > "$T/tr.log"
G="$T/tr/brand-guidelines.html"; L="$T/tr/source/letterhead-flat.html"
if grep -q 'could rasterise' "$T/tr.log"; then fail "a drawing that fills its file is reported as not measured"; fi
grep -q 'lang="tr"' "$G" || fail "the page does not say it is Turkish"
grep -q 'Marka kılavuzu' "$G" || fail "the Turkish guidelines have no Turkish title"
if sed '/<style>/,/<\/style>/d' "$G" | grep -qE 'Brand guidelines|Clear space|Do not|Typography'; then fail "English is left in the Turkish guidelines"; fi
grep -q 'Kömür' "$G" || fail "a colour name from texts is not used"
grep -q 'Ekmek &lt;siparişiniz&gt;' "$L" || fail "a text from brand.json is missing or not escaped"
if grep -qE 'Kind regards|Jordan' "$L"; then fail "English is left in the Turkish letter"; fi

if grep -q 'Logo ne anlatıyor' "$G"; then fail "a brand without a story has a story page"; fi

# The story page: printed after the cover, escaped, whole at the longest texts it accepts, refused beyond them.
story() { # story <file> <characters in each part's text> [places shown, json]
  python3 - "$T" "$1" "$2" "${3:-[\"icon\", [240, 60, 360, 80]]}" <<'PY'
import json, sys
t, name, n, show = sys.argv[1:]
b = json.load(open(f"{t}/brand.json"))
words = "Ustanın elindeki pergel dairesi " * 9
b["story"] = {"idea": ("<Fırının> " + words)[:120],
              "parts": [{"part": (f"Parça{i} " + words)[:40].strip(), "says": (words + words)[:int(n) - 4] + f"son{i}",
                         "show": json.loads(show)} for i in range(6)]}
json.dump(b, open(f"{t}/{name}.json", "w"))
PY
}
story told 120
python3 "$S/identity.py" --brand "$T/told.json" --out "$T/told" --only guidelines > "$T/told.log"
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/untold" --only guidelines > "$T/untold.log"
grep -q '&lt;Fırının&gt;' "$T/told/brand-guidelines.html" || fail "the story is missing or not escaped"
pages() { python3 -c 'import re,sys; print(len(re.findall(rb"/Type\s*/Page\b", open(sys.argv[1],"rb").read())))' "$1"; }
[ "$(pages "$T/told/brand-guidelines.pdf")" -eq "$(( $(pages "$T/untold/brand-guidelines.pdf") + 1 ))" ] || fail "the story does not add one page"
story toolong 121
if python3 "$S/identity.py" --brand "$T/toolong.json" --out "$T/x" --only guidelines > "$T/x.log" 2>&1; then fail "a story longer than its page is accepted"; fi
grep -q 'does not fit its page' "$T/x.log" || fail "a story that is too long is refused without the reason"
story nowhere 60 '[[210, 0, 20, 200]]'
if python3 "$S/identity.py" --brand "$T/nowhere.json" --out "$T/x" --only guidelines > "$T/x.log" 2>&1; then fail "a part shown where nothing is drawn is accepted"; fi
grep -q 'nothing is drawn at' "$T/x.log" || fail "a part shown where nothing is drawn is refused without the reason"
story nogroup 60 '["leaf"]'
if python3 "$S/identity.py" --brand "$T/nogroup.json" --out "$T/x" --only guidelines > "$T/x.log" 2>&1; then fail "a group the logo does not have is accepted"; fi

# A logo whose parts only colour sets apart (a square on a card inside a dark outline) has no one-colour version
# without its own one-ink drawing: painting it one colour would melt the parts into a block.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400">
  <g id="icon"><rect width="400" height="400" fill="#1B1B1B"/><rect x="40" y="40" width="320" height="320" fill="#C8442A"/>
  <rect x="150" y="150" width="100" height="100" fill="#FAF7F2"/></g>
  <g id="wordmark"><rect x="460" y="150" width="440" height="100" fill="#1B1B1B"/></g></svg>' > "$T/card.svg"
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400">
  <g id="icon"><path id="one-ink-shape" fill-rule="evenodd" d="M0 0H400V400H0Z M40 40V360H360V40Z"/>
  <rect x="150" y="150" width="100" height="100"/></g>
  <g id="wordmark"><rect x="460" y="150" width="440" height="100"/></g></svg>' > "$T/card-mono.svg"
python3 - "$T" <<'PY'
import json, sys
t = sys.argv[1]; b = json.load(open(f"{t}/brand.json"))
b["logo"] = {"lockup": "card.svg"}
json.dump(b, open(f"{t}/card.json", "w"))
b["logo"] = {"lockup": "card.svg", "mono_dark": "card-mono.svg", "icon_mono": "card-mono.svg"}
json.dump(b, open(f"{t}/card-mono.json", "w"))
PY
if python3 "$S/identity.py" --brand "$T/card.json" --out "$T/x" --only guidelines > "$T/x.log" 2>&1; then
  fail "a logo that one colour would melt is accepted without its one-ink drawing"; fi
grep -q 'logo.mono_dark is missing, and the lockup has parts told apart by colour alone' "$T/x.log" \
  || fail "the missing one-ink drawing is named (got: $(tail -2 "$T/x.log"))"
python3 "$S/identity.py" --brand "$T/card-mono.json" --out "$T/mono" --only guidelines > "$T/mono.log"
grep -q 'one-ink-shape' "$T/mono/brand-guidelines.html" || fail "the one-colour logos are painted from the one-ink drawing"

# A brand's own minimum replaces the derived one, with its reason.
python3 - "$T" <<'PY'
import json, sys
b = json.load(open(f"{sys.argv[1]}/brand.json"))
b["minimum"] = {"logo_px": 96, "logo_mm": 20, "mark_px": 24, "mark_mm": 8, "why": "The slit closes below 24 px."}
json.dump(b, open(f"{sys.argv[1]}/small.json", "w"))
PY
python3 "$S/identity.py" --brand "$T/small.json" --out "$T/small" --only guidelines > "$T/small.log"
grep -q '<b>96 px</b>' "$T/small/brand-guidelines.html" && grep -q 'The slit closes below 24 px' "$T/small/brand-guidelines.html" \
  || fail "a brand's own minimum size is not used"

# a file, not stdin: pyenv.ensure may start the script again in the private environment
cat > "$T/look.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[2])
from pyenv import ensure
ensure("PIL", "numpy")
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
w, h = im.size
top = im.crop((0, 0, w, h // 2))
px = top.load()
dark = [x for x in range(top.width) for y in range(0, top.height, 2) if sum(px[x, y]) < 150]
red = [x for x in range(top.width) for y in range(0, top.height, 2) if px[x, y][0] > 170 and px[x, y][2] < 80]
if not dark or not red: sys.exit("FAIL the card has no logo")
if max(dark) >= min(red): sys.exit("FAIL the icon's transform is lost: the icon lies over the name")
PY
python3 "$T/look.py" "$T/tr/business-card-front.png" "$S"

# The pattern tile repeats without a seam, and the carousel's frames 2 and 3 are one page cut in two.
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/tr" --only pattern,series > "$T/series.log"
cat > "$T/seams.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[2])
from pyenv import ensure
ensure("PIL", "numpy")
import numpy as np
from PIL import Image
t = sys.argv[1]
px = lambda f: np.asarray(Image.open(f"{t}/{f}").convert("RGB")).astype(int)
far = lambda a, b: (np.abs(a - b).sum(axis=1) > 30).mean()  # a faint mark differs from its ground by about 75
for ground in ("paper", "ink", "accent"):
    tile = px(f"pattern/pattern-{ground}.png")
    if len(np.unique(tile[0], axis=0)) < 2: sys.exit(f"FAIL the {ground} tile has no mark across its edge")
    if far(tile[0], tile[-1]) > .02 or far(tile[:, 0], tile[:, -1]) > .02: sys.exit(f"FAIL the {ground} tile shows a seam")
frames = [px(f"social/series-{i}.png") for i in range(1, 6)]
if {f.shape for f in frames} != {(1350, 1080, 3)}: sys.exit("FAIL the carousel's frames are not 1080 x 1350")
if len(np.unique(frames[1][:, -1], axis=0)) < 2: sys.exit("FAIL the logo does not cross from frame 2 to frame 3")
if far(frames[1][:, -1], frames[2][:, 0]) > .02: sys.exit("FAIL frames 2 and 3 do not meet")
PY
python3 "$T/seams.py" "$T/tr" "$S"
grep -q 'shows the business card' "$T/series.log" || fail "a carousel without a mockup does not say what its last frame is"

# The kept taglines: a guidelines page with the primary line large and each secondary line with where it is used.
# It adds one page, only when there are secondary lines, and the texts are escaped.
brand tr '{}'
python3 - "$T" <<'PY'
import json, sys
t = sys.argv[1]
b = json.load(open(f"{t}/brand.json"))
b["tagline"] = "Ekmek <her sabah>."
b["secondary_taglines"] = [{"text": "Fırından sofraya.", "use": "Vitrinde & menüde"}, {"text": "Sıcak kalsın.", "use": "Paket"}]
json.dump(b, open(f"{t}/tagged.json", "w"))
b["secondary_taglines"] = [{"text": f"Satır {i}"} for i in range(4)]
json.dump(b, open(f"{t}/crowded.json", "w"))
PY
python3 "$S/identity.py" --brand "$T/tagged.json" --out "$T/tagged" --only guidelines > "$T/tagged.log"
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/plain" --only guidelines > "$T/plain.log"
TG="$T/tagged/brand-guidelines.html"
grep -q 'class="gpage taglines"' "$TG" || fail "secondary taglines get a guidelines page"
grep -q 'Ekmek &lt;her sabah&gt;.' "$TG" || fail "the primary tagline is on the page, escaped"
grep -q 'Fırından sofraya.' "$TG" && grep -q 'Vitrinde &amp; menüde' "$TG" || fail "a secondary line is on the page with its use, escaped"
grep -q 'Sloganlar' "$TG" || fail "the tagline page speaks the brand's language"
if grep -q 'gpage taglines' "$T/plain/brand-guidelines.html"; then fail "a brand with one tagline gets no tagline page"; fi
[ "$(pages "$T/tagged/brand-guidelines.pdf")" -eq "$(( $(pages "$T/plain/brand-guidelines.pdf") + 1 ))" ] || fail "the tagline page adds one page"
if python3 "$S/identity.py" --brand "$T/crowded.json" --out "$T/x" --only guidelines > "$T/x.log" 2>&1; then fail "more secondary taglines than the page holds are accepted"; fi
grep -q 'holds three' "$T/x.log" || fail "too many secondary taglines says why (got: $(cat "$T/x.log"))"

brand de '{}'
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/de" --only letterhead > "$T/de.log"
grep -q 'texts stay English' "$T/de.log" || fail "a language without texts is not reported"
brand tr '{"letter_body": "one string"}'
if python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/x" --only card > "$T/x.log" 2>&1; then fail "a text of the wrong type is accepted"; fi
echo "ok   the identity texts and the logo's transforms"
