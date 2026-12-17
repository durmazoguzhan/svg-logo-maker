#!/usr/bin/env bash
# The concept board's one-colour logos: painted from the concept's own one-ink drawing, never from a coloured drawing
# whose parts only colour sets apart. Needs an SVG rasteriser and numpy. Writes only into a temporary folder.
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/svg-logo-maker/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cd "$T"
fail() { echo "FAIL $1" >&2; exit 1; }

# A square on a card inside a dark outline: painted one colour, all three melt into one block.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400">
  <g id="icon"><rect width="400" height="400" fill="#1B1B1B"/><rect x="40" y="40" width="320" height="320" fill="#C8442A"/>
  <rect x="150" y="150" width="100" height="100" fill="#FAF7F2"/></g>
  <g id="wordmark"><rect x="460" y="150" width="440" height="100" fill="#1B1B1B"/></g></svg>' > card.svg
# The same logo in one ink: the card is a frame, the square a shape inside its hole.
printf '%s' '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400">
  <g id="icon"><path id="one-ink-shape" fill-rule="evenodd" d="M0 0H400V400H0Z M40 40V360H360V40Z"/>
  <rect x="150" y="150" width="100" height="100"/></g>
  <g id="wordmark"><rect x="460" y="150" width="440" height="100"/></g></svg>' > card-mono.svg
concepts() {  # concepts <files json>
  python3 - "$1" <<'PY'
import json, sys
json.dump({"schema": 1, "concepts": [{"id": "7", "name": "7", "idea": "A card.", "files": json.loads(sys.argv[1]),
           "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A"}}]}, open("concepts.json", "w"))
PY
}

concepts '{"lockup": "card.svg", "icon": "card.svg"}'
if python3 "$S/gallery.py" concepts.json --out out > run.log 2>&1; then fail "a board with a logo one colour would melt is written"; fi
grep -q 'parts told apart by colour alone' run.log && grep -q 'files.icon_mono' run.log \
  || fail "the missing one-ink drawing is named (got: $(tail -3 run.log))"
[ ! -e out/index.html ] || fail "no board is written in place of a blob"

concepts '{"lockup": "card.svg", "icon": "card.svg", "mono": "card-mono.svg", "icon_mono": "card-mono.svg"}'
python3 "$S/gallery.py" concepts.json --out out > run.log 2>&1 || fail "a concept with its one-ink drawing is refused ($(tail -3 run.log))"
accent=$(find out -name '7-icon-accent.svg' | head -1)
[ -n "$accent" ] || fail "the icon on the accent is written"
grep -q 'one-ink-shape' "$accent" || fail "the icon on the accent is painted from the one-ink drawing"
grep -q 'one-ink-shape' "$(find out -name '7-icon-mono.svg' | head -1)" || fail "the one-ink icon tile uses the one-ink drawing"
echo "ok   the gallery's one-colour logos"
