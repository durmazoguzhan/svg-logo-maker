#!/usr/bin/env python3
"""List the places in a product's repository where its logo, icons and link previews live. Changes nothing.

    logo-places.py <repo> [--name Brand] [--json]

It prints, each with path:line:
  files       icon and logo files: favicon.*, apple-touch-icon*, web manifests and
              their icons, Android and iOS app icons, og/twitter images, logo.*
  references  lines that point at them: <link rel="icon">, apple-touch-icon,
              mask-icon, manifest, og:image, twitter:image, theme-color, a
              favicon setting of an API docs page (FastAPI, Scalar, Swagger)
  pages       pages with a <head> and no <link rel="icon">: the browser asks
              for /favicon.ico there, or shows a blank tab
  readme      a logo at the top of a README
  name        the brand's name written as text where a logo could stand
              (with --name): a <title>, a heading, a nav or header link
  ship        lists that decide which files reach the built image or site:
              a .dockerignore allowlist, a manifest's file list
and then the places outside the repository that still need the logo.

In a git repository it reads the tracked files only, so build output and
node_modules stay out. It only reads: it never writes, moves or deletes, and
`references/product-repo.md` says what goes where.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "dist", "build", ".next", ".nuxt", "out", ".venv", "venv", "vendor",
             "__pycache__", "bin", "obj", ".svelte-kit", "coverage", "target"}
TEXT_EXT = {".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".mjs", ".vue", ".svelte", ".astro", ".py", ".md",
            ".json", ".webmanifest", ".yml", ".yaml", ".conf", ".cs", ".cshtml", ".razor", ".php", ".erb",
            ".liquid", ".hbs", ".ejs", ".njk", ".xml", ".plist", ".toml", ".rb", ".go", ".java", ".kt"}
MAX_BYTES = 2_000_000  # a text file larger than this is generated or data, not a page

# File names, matched against the path's last part (and, for app icons, its folder).
FILE_KINDS = [
    ("favicon", re.compile(r"^favicon[\w.-]{0,40}\.(?:ico|svg|png)$", re.I)),
    ("apple-touch-icon", re.compile(r"^apple-touch-icon[\w.-]{0,40}\.png$", re.I)),
    ("web manifest", re.compile(r"^(?:site\.webmanifest|manifest\.webmanifest|manifest\.json)$", re.I)),
    ("PWA icon", re.compile(r"^(?:android-chrome|pwa|maskable)-[\w.-]{0,40}\.(?:png|svg)$", re.I)),
    ("icon file", re.compile(r"^icon[-_][\w.-]{0,40}\.(?:png|svg|ico)$", re.I)),
    ("Windows tile", re.compile(r"^(?:mstile-[\w.-]{0,40}\.png|browserconfig\.xml)$", re.I)),
    ("Safari pinned tab", re.compile(r"^safari-pinned-tab\.svg$", re.I)),
    ("link preview image", re.compile(r"^(?:og|opengraph|twitter|social)[-_]?(?:image|card|preview)?[\w.-]{0,40}"
                                      r"\.(?:png|jpe?g|webp)$", re.I)),
    ("logo file", re.compile(r"^(?:logo|brand|wordmark|logotype)[\w.-]{0,60}\.(?:svg|png|jpe?g|webp|pdf|eps)$", re.I)),
    ("icon file", re.compile(r"^(?:icon|apple-icon)\.(?:ico|svg|png|jpe?g|tsx|jsx|js|ts)$", re.I)),
]
APP_ICON_DIRS = [
    ("iOS app icon", re.compile(r"(?:^|/)AppIcon[\w-]{0,40}\.appiconset/", re.I)),
    ("Android launcher icon", re.compile(r"(?:^|/)mipmap-[\w-]{1,40}/ic_launcher", re.I)),
]

REFERENCES = [
    ("<link rel=icon>", re.compile(r"""rel\s*=\s*["']?(?:shortcut\s+)?icon\b""", re.I)),
    ("apple-touch-icon", re.compile(r"apple-touch-icon", re.I)),
    ("mask-icon", re.compile(r"""rel\s*=\s*["']?mask-icon""", re.I)),
    ("manifest link", re.compile(r"""rel\s*=\s*["']?manifest\b""", re.I)),
    ("og:image", re.compile(r"og:image", re.I)),
    ("twitter:image or card", re.compile(r"twitter:(?:image|card)", re.I)),
    ("theme-color", re.compile(r"theme[-_]color", re.I)),
    ("manifest icons", re.compile(r'"icons"\s*:')),
    ("API docs favicon", re.compile(r"(?:swagger|scalar|redoc)_favicon_url|favicon_url\s*=|UseFavicon|faviconUrl", re.I)),
    ("favicon (other)", re.compile(r"favicon", re.I)),
    ("API docs page, with its own favicon", re.compile(
        r"get_swagger_ui_html|get_redoc_html|get_scalar_api_reference|AddSwaggerGen|UseSwaggerUI|UseReDoc|"
        r"MapScalarApiReference|swagger-ui-express|springdoc")),
]
PAGE_HEAD = re.compile(r"<head\b", re.I)
PAGE_ICON = re.compile(r"""rel\s*=\s*["']?(?:shortcut\s+)?icon\b""", re.I)
PAGE_EXT = {".html", ".htm", ".cshtml", ".razor", ".php", ".erb", ".liquid", ".hbs", ".ejs", ".njk", ".astro",
            ".tsx", ".jsx", ".vue", ".svelte"}
README_LOGO = re.compile(r"<img\b|<picture\b|!\[[^\]\n]{0,200}\]\(", re.I)

OUTSIDE = [
    "the sign-in page of an outside identity provider (Logto, Auth0, Keycloak, Entra ID, Cognito): its own admin",
    "GitHub: the repository's Settings > General > Social preview (social/github-preview.png; public repositories)",
    "the organisation's avatar on GitHub, X, LinkedIn, Slack (social/avatar.png)",
    "app store listings and their screenshots (App Store Connect, Google Play Console)",
    "the host that serves og:image: its address must resolve, or link previews show no image",
    "e-mail signatures: the two PNGs must sit at a public address (email-signature.html says which)",
]


def tracked(root: Path) -> list[str]:
    """Paths relative to root: git's tracked files when root is in a git work tree, else a walk without build folders."""
    # A repository's own config can name commands git runs (core.fsmonitor, hooks), and a partial clone can fetch
    # missing objects from its remote: switch both off for this call.
    cmd = ["git", "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}", "-C", str(root),
           "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=60, check=True,
                             env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
                                      GIT_ALLOW_PROTOCOL="")).stdout
        return sorted(p for p in out.decode("utf-8", "replace").split("\0") if p)
    except (OSError, subprocess.SubprocessError):
        pass
    found = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        found += [os.path.relpath(os.path.join(d, f), root) for f in files]
    return sorted(p.replace(os.sep, "/") for p in found)


def read_text(root: Path, path: Path) -> list[str] | None:
    """The file's lines, or None for a link, a special file, a path that leads out of root, or a file over MAX_BYTES."""
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode) or not path.resolve().is_relative_to(root):
            return None
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)
    except OSError:
        return None
    if len(data) > MAX_BYTES:
        return None
    if b"\0" in data[:4096]:
        return None
    return data.decode("utf-8", "replace").splitlines()


def snippet(line: str) -> str:
    s = line.strip()
    return s if len(s) <= 140 else s[:137] + "..."


def name_patterns(name: str) -> list[re.Pattern]:
    n = re.escape(name)
    return [re.compile(rf"<title>[^<\n]{{0,200}}{n}", re.I),
            re.compile(rf"<h[1-3]\b[^>\n]{{0,200}}>\s{{0,20}}{n}\s{{0,20}}<", re.I),
            re.compile(rf">\s{{0,20}}{n}\s{{0,20}}</(?:a|span|div|strong|b|p|Link|NavLink)>", re.I)]


def scan(root: Path, name: str | None) -> dict:
    result = {"files": [], "references": [], "pages": [], "readme": [], "name": [], "ship": []}
    names = name_patterns(name) if name else []
    for rel in tracked(root):
        base = rel.rsplit("/", 1)[-1]
        for kind, rx in FILE_KINDS:
            if rx.match(base) and not (kind == "web manifest" and base.lower() == "manifest.json"
                                        and not _has_icons(root, root / rel)):
                if kind == "icon file" and re.search(r"(?:^|/)app/", rel):
                    kind = "Next.js app icon"
                result["files"].append({"path": rel, "kind": kind})
                break
        else:
            for kind, rx in APP_ICON_DIRS:
                if rx.search(rel):
                    result["files"].append({"path": rel, "kind": kind})
                    break
        if base == ".dockerignore":
            lines = read_text(root, root / rel) or []
            allow = [ln.strip() for ln in lines if ln.strip().startswith("!")]
            if allow:
                result["ship"].append({"path": rel, "line": 0, "kind": ".dockerignore allowlist",
                                       "text": f"{len(allow)} allowed paths; a new file the page points at must be "
                                               f"listed here with a leading !"})
        ext = os.path.splitext(base)[1].lower()
        if ext not in TEXT_EXT:
            continue
        lines = read_text(root, root / rel)
        if lines is None:
            continue
        if base.lower().startswith("readme") and ext == ".md":
            for i, ln in enumerate(lines[:30], 1):
                if README_LOGO.search(ln):
                    result["readme"].append({"path": rel, "line": i, "text": snippet(ln)})
                    break
            continue
        if ext in PAGE_EXT and any(PAGE_HEAD.search(ln) for ln in lines) and not any(PAGE_ICON.search(ln) for ln in lines):
            result["pages"].append({"path": rel, "line": 0, "text": "has a <head> and no <link rel=\"icon\">"})
        for i, ln in enumerate(lines, 1):
            for kind, rx in REFERENCES:
                if rx.search(ln):
                    result["references"].append({"path": rel, "line": i, "kind": kind, "text": snippet(ln)})
                    break
            if names and ext in {".html", ".htm", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".cshtml", ".razor",
                                 ".php", ".erb", ".liquid", ".hbs", ".ejs", ".njk"}:
                if any(rx.search(ln) for rx in names):
                    result["name"].append({"path": rel, "line": i, "text": snippet(ln)})
    return result


def _has_icons(root: Path, path: Path) -> bool:
    lines = read_text(root, path)
    return bool(lines) and any('"icons"' in ln for ln in lines)


def report(result: dict, name: str | None) -> str:
    out = []
    titles = [("files", "Icon and logo files"), ("references", "Lines that point at an icon or a preview image"),
              ("pages", "Pages with no icon of their own"), ("readme", "README logos"), ("name", f"The name {name!r} written as text where a logo could stand"),
              ("ship", "Lists that decide which files ship")]
    for key, title in titles:
        if key == "name" and not name:
            continue
        rows = result[key]
        out.append(f"== {title}: {len(rows)}")
        for r in rows:
            where = r["path"] + (f":{r['line']}" if r.get("line") else "")
            kind = f"[{r['kind']}] " if r.get("kind") else ""
            out.append(f"  {where}  {kind}{r.get('text', '')}".rstrip())
        if not rows:
            out.append("  none found")
    out.append("== Outside the repository, still to check")
    out += [f"  {o}" for o in OUTSIDE]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repo", type=Path, help="the product's repository (a folder; nothing in it is changed)")
    ap.add_argument("--name", help="the brand's name, to find it written as text where a logo could stand")
    ap.add_argument("--json", action="store_true", help="print JSON instead of the text report")
    a = ap.parse_args()
    root = a.repo.resolve()
    if not root.is_dir():
        ap.error(f"{a.repo} is not a folder")
    result = scan(root, a.name)
    if a.json:
        json.dump(dict(result, outside=OUTSIDE), sys.stdout, indent=2, ensure_ascii=False)
        print()
    else:
        sys.stdout.write(report(result, a.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
