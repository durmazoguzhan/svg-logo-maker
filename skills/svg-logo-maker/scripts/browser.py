#!/usr/bin/env python3
"""Render an HTML file to PNG or PDF with a headless Chromium.

Several outputs of this skill are laid out in HTML and CSS because a browser
is the only free tool here that does typography, CSS 3D and print pages well:
the presentation gallery, the stationery, the procedural mockups. This module
finds a browser and drives it, so the other scripts do not each carry their
own copy of the search and the flags.

Search order: $CHROME, then google-chrome / chromium / chromium-browser /
microsoft-edge on PATH, then the browsers Playwright downloads into
~/.cache/ms-playwright (headless shell first, it starts fastest), then the
usual macOS application paths.

    python3 browser.py --which
    python3 browser.py page.html out.png --size 1600x1000 [--scale 2]
    python3 browser.py page.html out.pdf

As a module: find_browser(), screenshot(html, png, width, height, scale),
pdf(html, pdf_path).

What it does not do: it does not wait for network resources. Every page this
skill renders is self-contained (fonts and images by file:// path or data
URI), and a page that fetches from the network renders whatever arrived in
the virtual-time budget.
"""
from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_PATH_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
               "microsoft-edge", "microsoft-edge-stable")
_MAC_APPS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")


def find_browser() -> str | None:
    env = os.environ.get("CHROME")
    if env and os.access(env, os.X_OK):
        return env
    for name in _PATH_NAMES:
        hit = shutil.which(name)
        if hit:
            return hit
    cache = Path.home() / ".cache" / "ms-playwright"
    patterns = ("chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
                "chromium_headless_shell-*/chrome-linux/headless_shell",
                "chromium-*/chrome-linux*/chrome",
                "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium")
    for pat in patterns:
        hits = sorted(glob.glob(str(cache / pat)), reverse=True)  # newest revision first
        for hit in hits:
            if os.access(hit, os.X_OK):
                return hit
    for app in _MAC_APPS:
        if os.access(app, os.X_OK):
            return app
    return None


def _base_flags(browser: str) -> list[str]:
    flags = ["--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--mute-audio", "--allow-file-access-from-files",
             "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000"]
    if "headless-shell" not in browser and "headless_shell" not in browser:
        flags.insert(0, "--headless=new")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        flags.append("--no-sandbox")
    return flags


def _run(cmd: list[str], out: Path) -> None:
    # A private profile per call: a shared one locks, and two renders in
    # parallel (the gallery and the mockups) would then fail at random.
    with tempfile.TemporaryDirectory(prefix="slm-chrome-") as profile:
        cmd = cmd[:1] + [f"--user-data-dir={profile}"] + cmd[1:]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not out.exists() or out.stat().st_size == 0:
        sys.stderr.write(proc.stderr[-2000:])
        raise RuntimeError(f"browser wrote nothing to {out}")


def screenshot(html: str | Path, png: str | Path, width: int, height: int, scale: float = 1.0) -> Path:
    browser = find_browser()
    if not browser:
        raise RuntimeError("no Chromium-family browser found; set CHROME=/path/to/chrome")
    html, png = Path(html).resolve(), Path(png).resolve()
    png.parent.mkdir(parents=True, exist_ok=True)
    if png.exists():
        png.unlink()
    cmd = [browser, *_base_flags(browser), f"--window-size={width},{height}",
           f"--force-device-scale-factor={scale}", f"--screenshot={png}", html.as_uri()]
    _run(cmd, png)
    return png


def pdf(html: str | Path, pdf_path: str | Path) -> Path:
    """Print to PDF. Page size, bleed and margins come from the page's own @page rule."""
    browser = find_browser()
    if not browser:
        raise RuntimeError("no Chromium-family browser found; set CHROME=/path/to/chrome")
    html, pdf_path = Path(html).resolve(), Path(pdf_path).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if pdf_path.exists():
        pdf_path.unlink()
    cmd = [browser, *_base_flags(browser), "--no-pdf-header-footer", "--print-to-pdf-no-header",
           f"--print-to-pdf={pdf_path}", html.as_uri()]
    _run(cmd, pdf_path)
    return pdf_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("html", nargs="?")
    ap.add_argument("out", nargs="?", help="output .png or .pdf")
    ap.add_argument("--size", default="1600x1000", help="viewport WIDTHxHEIGHT for PNG")
    ap.add_argument("--scale", type=float, default=1.0, help="device scale factor for PNG")
    ap.add_argument("--which", action="store_true", help="print the browser that would be used")
    a = ap.parse_args()
    if a.which:
        b = find_browser()
        print(b or "none found: set CHROME=/path/to/chrome, or install Chrome/Chromium")
        return 0 if b else 1
    if not a.html or not a.out:
        ap.error("html and out are required")
    t0 = time.time()
    if a.out.lower().endswith(".pdf"):
        pdf(a.html, a.out)
    else:
        w, h = (int(v) for v in a.size.lower().split("x"))
        screenshot(a.html, a.out, w, h, a.scale)
    print(f"  {Path(a.out).name:28s} {Path(a.out).stat().st_size:>9d} bytes  {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
