#!/usr/bin/env bash
# Report which optional tools this machine has and what each missing one costs.
#
# Run once at the start of a run so the person hears about a missing feature
# before the gallery, not after it. Never fails: every tool here is optional,
# and the exit code says only whether the core (a rasteriser) is present.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$HERE/lib.sh"
detect_tools

PY=${PYTHON:-python3}
ok()   { printf '  ok    %-22s %s\n' "$1" "$2"; }
miss() { printf '  --    %-22s %s\n' "$1" "$2"; }
# The private venv that setup.sh creates (path logic lives in pyenv.py).
VENV_PY=$(PYTHONPATH="$HERE" "$PY" -c 'from pyenv import venv_python; print(venv_python())' 2>/dev/null) || VENV_PY=""
[ -n "$VENV_PY" ] && [ -x "$VENV_PY" ] || VENV_PY=""
# pymod M: the module imports in the system python or in the private venv.
# pysrc M: " (private venv)" when only the venv has it, else nothing.
pymod() {
  "$PY" -c "import $1" >/dev/null 2>&1 && return 0
  [ -n "$VENV_PY" ] && "$VENV_PY" -c "import $1" >/dev/null 2>&1
}
pysrc() { "$PY" -c "import $1" >/dev/null 2>&1 || echo " (private venv)"; }

# Debian and Ubuntu refuse `pip install --user` into the system Python
# (PEP 668), so the Python libraries are named by their apt packages there.
case "$(uname -s)" in
  Darwin) PKG="brew install"
          PY_IMG="$PY -m pip install --user pillow numpy"
          PY_FONT="$PY -m pip install --user fonttools uharfbuzz" ;;
  *)      PKG="sudo apt-get install -y"
          PY_IMG="$PKG python3-pil python3-numpy"
          PY_FONT="$PKG python3-fonttools (uharfbuzz: pip, in a venv)" ;;
esac

echo "svg-logo-maker: what this machine can do"
if [ -n "$RASTERISER" ]; then ok "rasteriser" "$RASTERISER"
else miss "rasteriser" "nothing renders; install resvg (smallest) or: $PKG inkscape"; fi

browser=$("$PY" "$HERE/browser.py" --which 2>/dev/null) || browser=""
if [ -n "$browser" ] && [ -x "$browser" ]; then ok "browser" "$browser"
else miss "browser" "no gallery PNG, no identity PDFs; install Chrome/Chromium or set CHROME="; fi

if pymod PIL && pymod numpy; then ok "Pillow + numpy" "photoreal mockups$(pysrc PIL)"
else miss "Pillow + numpy" "no mockups; $PY_IMG"; fi

if pymod psd_tools; then ok "psd-tools" "photographic PSD mockups (downloaded on first use)$(pysrc psd_tools)"
else miss "psd-tools" "only the two bundled mockup scenes; pip install 'psd-tools[composite]' (in a venv on Debian/Ubuntu)"; fi

if pymod fontTools; then
  if pymod uharfbuzz; then ok "fontTools + harfbuzz" "wordmarks from real fonts, full shaping$(pysrc fontTools)"
  else ok "fontTools" "wordmarks from real fonts (pair kerning; pip install uharfbuzz for ligatures)$(pysrc fontTools)"; fi
else miss "fontTools" "letters must be drawn by hand; $PY_FONT"; fi

if [ "$HAS_OUTLINE" = 1 ]; then ok "inkscape" "text-to-path, PDF, EPS, icon extraction"
else miss "inkscape" "no PDF/EPS print files; $PKG inkscape"; fi

if [ "$HAS_ICO" = 1 ]; then ok "imagemagick" ".ico and legibility numbers"
else miss "imagemagick" "no .ico, no legibility numbers; $PKG imagemagick"; fi

if command -v transicc >/dev/null 2>&1; then ok "transicc" "CMYK gamut check"
else miss "transicc" "gamut check skipped; $PKG liblcms2-utils (brew: little-cms2)"; fi

if [ "$HAS_FC" = 1 ]; then ok "fontconfig" "font substitution audit"
else miss "fontconfig" "outlining proceeds unaudited"; fi

if ! { pymod PIL && pymod numpy && pymod fontTools && pymod psd_tools; }; then
  echo
  echo "  The Python libraries install in one step into a private environment"
  echo "  (about 240 MB on disk, from PyPI; nothing else on the machine changes):"
  echo "    bash $HERE/setup.sh"
fi

[ -n "$RASTERISER" ]
