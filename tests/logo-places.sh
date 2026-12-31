#!/usr/bin/env bash
# logo-places.py finds where a product shows its logo, and changes nothing in that repository.
# Needs git. Writes only into a temporary folder.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
L="$R/skills/svg-logo-maker/scripts/logo-places.py"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL $1" >&2; exit 1; }

# A product as it looks before its logo: a site with a data-URI favicon and an allowlist, an admin with the name as text
# and no icon, an API docs page, a manifest. node_modules is ignored by git and must stay out.
P="$T/product"; mkdir -p "$P/site" "$P/admin/src" "$P/api" "$P/node_modules/pkg"
cd "$P"
git init -q .
printf 'node_modules\n' > .gitignore
printf '%s\n' '<!doctype html><html><head><title>Acme</title>' \
  '<link rel="icon" href="data:image/svg+xml,%3Csvg%3E%3C/svg%3E">' \
  '<meta property="og:image" content="https://acme.example/og.png">' \
  '<link rel="manifest" href="/site.webmanifest"></head><body><a class="brand"><span>Acme</span></a></body></html>' > site/index.html
printf '%s\n' '{"name": "Acme", "icons": [{"src": "/icon-192.png", "sizes": "192x192"}]}' > site/site.webmanifest
printf '%s\n' '*' '!index.html' > site/.dockerignore
printf '%s\n' '<!doctype html><html><head><title>Acme Admin</title></head><body></body></html>' > admin/index.html
printf '%s\n' 'export default () => <div className="text-xl font-bold">Acme</div>;' > admin/src/Layout.tsx
printf '%s\n' 'from fastapi.openapi.docs import get_swagger_ui_html' > api/main.py
printf '%s\n' '<img src="logo.svg" alt="Acme">' '# Acme' > README.md
printf 'x' > node_modules/pkg/favicon.ico
printf 'x' > admin/favicon.ico
git add -A && git -c user.email=t@t -c user.name=t commit -qm init

before=$(cd "$P" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum; git status --porcelain)
python3 "$L" "$P" --name Acme > "$T/out.txt"
after=$(cd "$P" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum; git status --porcelain)
[ "$before" = "$after" ] || fail "the lister changed the product's repository"

has() { grep -qF -- "$1" "$T/out.txt" || fail "$2"; }
has 'site/index.html:2  [<link rel=icon>]' "a data-URI favicon link is not listed"
has 'site/index.html:3  [og:image]' "the og:image line is not listed"
has 'site/site.webmanifest  [web manifest]' "the web manifest is not listed"
has 'admin/favicon.ico  [favicon]' "a favicon file is not listed"
has 'admin/index.html  has a <head> and no <link rel="icon">' "a page without an icon is not named"
has 'admin/src/Layout.tsx:1' "the name written as text in a layout is not listed"
has 'api/main.py:1  [API docs page' "an API docs page is not listed"
has 'README.md:1' "the README logo is not listed"
has 'site/.dockerignore  [.dockerignore allowlist]' "an allowlist that decides what ships is not named"
has 'Social preview' "the places outside the repository are not listed"
if grep -q node_modules "$T/out.txt"; then fail "an ignored folder is read"; fi

# A link to a file outside the repository is not followed, and the repository's own git config runs nothing.
printf '%s\n' '<meta property="og:image" content="https://outside.example/secret.png">' > "$T/outside.html"
ln -s "$T/outside.html" "$P/site/linked.html"
mkdir -p "$T/linkdir" && cp "$T/outside.html" "$T/linkdir/page.html" && ln -s "$T/linkdir" "$P/site/linkdir"
printf '#!/bin/sh\ntouch "%s/ran"\n' "$T" > "$T/hook.sh" && chmod +x "$T/hook.sh"
git -C "$P" config core.fsmonitor "$T/hook.sh"
python3 "$L" "$P" > "$T/out2.txt"
if grep -q outside.example "$T/out2.txt"; then fail "a symlink out of the repository is read"; fi
[ ! -e "$T/ran" ] || fail "the repository's git config ran a command"
git -C "$P" config --unset core.fsmonitor
# Neither listing walks into a linked folder today; read_text refuses a path through one on its own too.
python3 - "$L" "$P" <<'PY'
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("logo_places", sys.argv[1]); lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)
root = Path(sys.argv[2]).resolve()
if lp.read_text(root, root / "site/linkdir/page.html") is not None: sys.exit("FAIL a file through a linked folder is read")
if lp.read_text(root, root / "site/index.html") is None: sys.exit("FAIL a plain file is refused")
PY
rm "$P/site/linked.html" "$P/site/linkdir"

# Without git it walks the folder and still leaves build folders out.
cp -r "$P" "$T/plain" && rm -rf "$T/plain/.git"
python3 "$L" "$T/plain" --json > "$T/plain.json"
mkfifo "$T/plain/site/pipe.html"
python3 -c "print('<meta property=\"og:image\" content=\"big\">' + ' ' * 2100000)" > "$T/plain/site/big.html"
timeout 30 python3 "$L" "$T/plain" --json > "$T/plain.json" || fail "a named pipe in the folder stops the lister"
grep -q '"text": "<meta property=\\"og:image\\" content=\\"big' "$T/plain.json" && fail "a file over the size cap is read"
python3 - "$T/plain.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
paths = {f["path"] for f in d["files"]}
if "admin/favicon.ico" not in paths: sys.exit("FAIL a folder without git is not scanned")
if any("node_modules" in p for p in paths): sys.exit("FAIL node_modules is read in a folder without git")
PY
echo "ok   the logo lister"
