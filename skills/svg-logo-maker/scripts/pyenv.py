"""Run a script under the skill's private Python when the system one lacks a library.

Debian and Ubuntu refuse `pip install --user` into the system Python, so the
optional libraries (Pillow, numpy, fontTools, uharfbuzz, psd-tools) live in a
private virtual environment that `setup.sh` creates. A script calls
`ensure("numpy", "PIL")` before importing them: if any is missing here and the
private environment has them, the script re-executes itself there, so every
command in SKILL.md stays a plain `python3 …`.

It does not install anything; `setup.sh` does, after the person agrees.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path


def venv_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "svg-logo-maker" / "venv"


def venv_python() -> Path:
    v = venv_dir()
    return v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure(*modules: str) -> None:
    missing = [m for m in modules if importlib.util.find_spec(m) is None]
    if not missing:
        return
    py = venv_python()
    # The guard variable stops a loop if the private environment lacks them too.
    if py.exists() and os.environ.get("SLM_IN_VENV") != "1":
        os.environ["SLM_IN_VENV"] = "1"
        os.execv(str(py), [str(py), *sys.argv])
