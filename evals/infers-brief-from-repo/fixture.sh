#!/usr/bin/env bash
# A small open-source CLI the logo is for: its name and purpose are in the README.
set -euo pipefail
cat > README.md <<'MD'
# tidewater

A command-line tool that syncs your dotfiles across machines by watching for
changes and pushing them in small, calm batches instead of on every save.

    tidewater init
    tidewater watch
MD
cat > package.json <<'JSON'
{"name": "tidewater", "version": "0.3.1", "description": "Calm, batched dotfile sync", "bin": {"tidewater": "bin/tidewater.js"}}
JSON
git init -q . && git add -A && git -c user.name=fixture -c user.email=fixture@example.com commit -qm init
