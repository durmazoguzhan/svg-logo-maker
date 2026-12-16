#!/usr/bin/env bash
# Create the skill's private Python environment with its optional libraries.
#
# Run it once, after the person agrees, because it downloads packages from PyPI
# (scipy among them, which psd-tools needs) into
# ~/.local/share/svg-logo-maker/venv (or under $XDG_DATA_HOME). Nothing else on
# the machine changes, and the scripts find the environment on their own (see
# pyenv.py). Safe to run again: it only adds what is missing.
set -euo pipefail

PY=${PYTHON:-python3}
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/svg-logo-maker"
VENV="$DATA/venv"
PKGS=(pillow numpy fonttools uharfbuzz "psd-tools[composite]")

if command -v uv >/dev/null 2>&1; then
  [ -x "$VENV/bin/python" ] || uv venv --quiet "$VENV"
  uv pip install --quiet --python "$VENV/bin/python" "${PKGS[@]}"
else
  # A failed `python3 -m venv` (no python3-venv on Debian) leaves bin/python but no pip,
  # so a rerun must recreate the environment rather than skip it.
  make_venv() {
    "$PY" -m venv "$@" "$VENV" || {
      echo "svg-logo-maker: could not create a virtual environment." >&2
      echo "  Debian/Ubuntu: sudo apt-get install -y python3-venv, then run this again." >&2
      exit 1
    }
  }
  if [ ! -x "$VENV/bin/python" ]; then
    make_venv
  elif ! "$VENV/bin/python" -m pip --version >/dev/null 2>&1; then
    make_venv --clear
  fi
  "$VENV/bin/python" -m pip install --quiet --upgrade pip
  "$VENV/bin/python" -m pip install --quiet "${PKGS[@]}"
fi

"$VENV/bin/python" - <<'PY'
import importlib
for m in ("PIL", "numpy", "fontTools", "uharfbuzz", "psd_tools"):
    try:
        importlib.import_module(m)
        print(f"  ok    {m}")
    except Exception as e:  # report every library, not just the first failure
        print(f"  --    {m}: {e}")
PY
echo "private environment: $VENV"
