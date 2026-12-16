"""The words on the identity pieces and the mockup screens, in the brand's language.

`assets/identity/strings/<lang>.json` holds one file per language. brand.json picks one with `lang` and replaces single
entries with `texts`, so a brand can name its own menu, button and sample letter, and a language without a file can be
written there in full. Every value is plain text: the callers escape it before it reaches a page.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "assets" / "identity" / "strings"


def load(brand: dict) -> tuple[dict, list[str]]:
    """(strings, notes) for a parsed brand.json."""
    notes = []
    texts = json.loads((FOLDER / "en.json").read_text(encoding="utf-8"))
    lang = str(brand.get("lang") or "en")
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", lang):
        raise SystemExit(f"brand.json lang {lang!r} is not a language code; use one like en or tr")
    known = sorted(p.stem for p in FOLDER.glob("*.json"))
    base = lang.split("-")[0].lower()
    if base in known:
        texts.update(json.loads((FOLDER / f"{base}.json").read_text(encoding="utf-8")))
    own = brand.get("texts") or {}
    for key, value in own.items():
        if key not in texts or key == "lang":
            notes.append(f"brand.json texts.{key} is not a text the kit uses; ignored")
        elif type(value) is not type(texts[key]):
            raise SystemExit(f"brand.json texts.{key} must be a {type(texts[key]).__name__}, as in "
                             f"assets/identity/strings/en.json")
        elif isinstance(value, dict):
            texts[key] = {**texts[key], **value}
        else:
            texts[key] = value
    if base not in known:
        left = [k for k in texts if k != "lang" and k not in own]
        if left:
            notes.append(f"no texts for lang {lang!r} (there are {', '.join(known)}): {len(left)} texts stay English; "
                         "write them under brand.json texts")
    texts["lang"] = lang
    return texts, notes


def day(texts: dict, d: date, iso: bool = True) -> str:
    return texts["date_iso" if iso else "date_us"].format(day=d.day, month=texts["months"][d.month - 1], year=d.year)


def month(texts: dict, d: date) -> str:
    return texts["month_year"].format(month=texts["months"][d.month - 1], year=d.year)
