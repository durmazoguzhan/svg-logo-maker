#!/usr/bin/env bash
# The optional spot-UV card back and the GitHub social preview.
# Needs a Chromium-family browser, an SVG rasteriser, Pillow, numpy, poppler-utils and Ghostscript.
# Writes only into a temporary folder.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
S="$R/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL $1" >&2; exit 1; }

# A square icon fills its whole box: a big varnished copy of it would cover the small logo unless it is moved aside.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 200">
  <g id="icon"><rect width="200" height="200" fill="#1B1B1B"/></g>
  <g id="wordmark"><rect x="240" y="60" width="360" height="80" fill="#C8442A"/></g></svg>' > "$T/logo.svg"
python3 - "$T" <<'PY'
import json, sys
t = sys.argv[1]
json.dump({"schema": 1, "name": "Square", "lang": "en", "tagline": "Bread",
           "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A"}, "logo": {"lockup": "logo.svg"},
           "contact": {"person": "A Person", "web": "square.example"}}, open(f"{t}/brand.json", "w"))
PY

# The spot-UV back is optional; ci.yml's full identity run checks that the default leaves it out.
python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/all" --only social > "$T/all.log"

python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/uv" --only spot-uv > "$T/uv.log"
U="$T/uv/spot-uv"
for f in business-card-back-spot-uv.pdf business-card-back-spot-uv-varnish.pdf business-card-back-spot-uv.png \
         business-card-back-spot-uv-varnish.png business-card-back-spot-uv-gloss.png business-card-back-spot-uv-scene.jpg \
         PRINTER.txt; do
  [ -s "$U/$f" ] || fail "the spot-UV back has no $f"
done
size() { pdfinfo "$1" | sed -n 's/^Page size: *//p'; }
[ "$(size "$U/business-card-back-spot-uv.pdf")" = "$(size "$U/business-card-back-spot-uv-varnish.pdf")" ] \
  || fail "the varnish separation and the print file have different pages"
size "$U/business-card-back-spot-uv-varnish.pdf" | grep -q '^292.* x 206.*' || fail "the varnish page is not 85 x 55 mm with bleed and marks"
# A printer makes the varnish screen from the black plate alone: RGB black separates into all four plates.
read -r c m y k _ < <(gs -q -o - -sDEVICE=inkcov "$U/business-card-back-spot-uv-varnish.pdf")
python3 -c "import sys; c,m,y,k=map(float,sys.argv[1:]); sys.exit(0 if c==m==y==0 and k>0 else 1)" "$c" "$m" "$y" "$k" \
  || fail "the varnish separation is not 100 % K alone (inkcov C=$c M=$m Y=$y K=$k)"
grep -q 'black is varnish' "$U/PRINTER.txt" || fail "the printer's note does not say what black means"

cat > "$T/look.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[2])
from pyenv import ensure
ensure("PIL", "numpy")
import numpy as np
from PIL import Image
u, inset = sys.argv[1], float(sys.argv[3])
mask = np.asarray(Image.open(f"{u}/business-card-back-spot-uv-varnish.png").convert("L")) < 128
art = np.asarray(Image.open(f"{u}/business-card-back-spot-uv.png").convert("RGB")).astype(int)
ground = art[2, 2]
logo = np.abs(art - ground).sum(axis=2) > 60
if not mask.any(): sys.exit("FAIL the varnish separation is empty")
if not logo.any(): sys.exit("FAIL the print side has no logo")
if (mask & logo).any(): sys.exit("FAIL the varnish covers the printed logo")
px_mm = mask.shape[1] / 85
edge = round(inset * px_mm) - 1
if inset and (mask[:edge].any() or mask[-edge:].any() or mask[:, :edge].any() or mask[:, -edge:].any()):
    sys.exit(f"FAIL the varnish comes closer than {inset} mm to the trim")
if not inset and not (mask[0].any() or mask[-1].any() or mask[:, -1].any()):
    sys.exit("FAIL the large mark does not run off the card")
PY
python3 "$T/look.py" "$U" "$S" 0
grep -q 'reaches the trim' "$U/PRINTER.txt" || fail "a varnish that runs off the card is not named in the printer's note"

python3 "$S/identity.py" --brand "$T/brand.json" --out "$T/inset" --only spot-uv --uv-inset 5 > "$T/inset.log"
python3 "$T/look.py" "$T/inset/spot-uv" "$S" 5
grep -q 'keeps 5' "$T/inset/spot-uv/PRINTER.txt" || fail "the printer's note does not give the clear margin"

# GitHub's social preview: 1280 x 640, under 1 MB, and the delivered notes say where it is uploaded.
G="$T/all/social/github-preview.png"
[ -s "$G" ] || fail "there is no GitHub social preview"
python3 - "$G" "$S" <<'PY'
import struct, sys
d = open(sys.argv[1], "rb").read()
w, h = struct.unpack(">II", d[16:24])
if (w, h) != (1280, 640): sys.exit(f"FAIL the GitHub social preview is {w}x{h}, not 1280x640")
if len(d) >= 1_000_000: sys.exit("FAIL the GitHub social preview is not under 1 MB")
PY
grep -q 'Social preview' "$T/all/social/UPLOAD.txt" || fail "the notes do not say where the GitHub image is uploaded"
echo "ok   the spot-UV back and the GitHub social preview"
