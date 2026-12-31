#!/usr/bin/env python3
"""The tagline round: candidate lines under numbers that never change, each shown where a tagline lives.

A tagline is chosen like a logo: by looking at it in place and by eliminating. Each line stands large on the brand's
ink, beside the logo on paper, and as the headline of a page, in the brand's own type.

    python3 taglines.py add "The rhythm of retail." "Know before they do." --note "from the vision"
    python3 taglines.py sheet --brand logos/brand.json --lang tr
    python3 taglines.py drop 1 2 3 6
    python3 taglines.py keep 34 17 30 --primary 34 --use 17="product pages" --use 30="campaigns"

`keep` writes the choice into brand.json: `tagline` is the primary line, which every identity piece and mockup prints,
and `secondary_taglines` the other kept lines with where each is used. The rest are dropped. `sheet` writes
out/taglines/sheet.png with every line still in. Needs a Chromium-family browser.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import browser  # noqa: E402
import identity  # noqa: E402
import kit_text  # noqa: E402
from gallery import ASSETS, strings  # noqa: E402
from rounds import SHEET_CSS, Round, caption  # noqa: E402

TOOL = "taglines.py"


def die(msg: str) -> None:
    raise SystemExit(f"{TOOL}: {msg}")


def read_brand(path: Path) -> dict:
    if not path.exists():
        die(f"no brand file at {path}; write logos/brand.json first")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(f"{path} is not valid JSON: {e}")


def cmd_add(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    for line in a.lines:
        line = " ".join(line.split())
        if not line:
            die("an empty line")
        known = [x for x, spec in r.data["options"].items() if spec["text"] == line]
        if known:
            print(f"{known[0]:>4}  already in the round: {line}")
            continue
        label = r.add({"text": line, "note": a.note or ""})
        print(f"{label:>4}  {line}")
    r.save()
    return 0


def cmd_drop(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    print("dropped " + " ".join(r.drop(a.labels)))
    r.save()
    return 0


def cmd_list(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    for x in r.data["order"]:
        state = "dropped" if x in r.data["dropped"] else "in"
        print(f"  {x:>4}  {state:8} {r.data['options'][x]['text']}")
    return 0


def logo_html(brand: dict, base: Path, lockup: Path | None, w: float, h: float, light: bool) -> str:
    """The lockup fitted into w x h, turned to paper on the ink ground; the name in the display type without one."""
    if lockup and lockup.exists():
        root = identity.parse_svg(lockup)
        if light:
            root = identity._variants.monochrome(root, brand["palette"].get("paper", "#FFFFFF"))
        mark = identity.Mark(root, brand.get("name", ""))
        return mark.svg(*mark.fit(w, h), unit="px")
    colour = "var(--paper)" if light else "var(--ink)"
    return f'<b class="d" style="font-size:{h * 0.8:.0f}px;color:{colour}">{html.escape(brand.get("name", ""))}</b>'


def cmd_sheet(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    items = r.live(a.only)
    if not items:
        die("no line is still in; add some, or name some with --only")
    if not browser.find_browser():
        die("this needs a Chromium-family browser; set CHROME=/path/to/chrome")
    brand = read_brand(a.brand)
    base = a.brand.resolve().parent
    pal = identity.clean_palette({"ink": "#15181B", "paper": "#FFFFFF", "accent": "#2F5BEA", **(brand.get("palette") or {})})
    brand["palette"] = pal
    lockup = a.lockup or ((base / brand["logo"]["lockup"]) if (brand.get("logo") or {}).get("lockup") else None)
    fonts, fam = identity.font_setup({**brand, "_base": base}, a.out.resolve(), embed_abs=True)
    texts, _ = kit_text.load(brand)
    t = strings(a.lang)
    a.out.mkdir(parents=True, exist_ok=True)
    nav = "".join(f"<i>{html.escape(x)}</i>" for x in texts["web_nav"][:3])
    cards = ""
    for label, spec in items:
        line = html.escape(spec["text"])
        cards += (
            f'<div class="opt">{caption(label, spec.get("note", ""))}<div class="row" '
            f'style="grid-template-columns:1.1fr 1fr 1fr;height:210px">'
            f'<div class="c big"><p class="d">{line}</p><div class="lg">{logo_html(brand, base, lockup, 120, 26, True)}</div></div>'
            f'<div class="c side">{logo_html(brand, base, lockup, 150, 34, False)}<i class="rule"></i><span class="t">{line}</span></div>'
            f'<div class="c web"><div class="nav">{logo_html(brand, base, lockup, 90, 18, False)}<span>{nav}</span></div>'
            f'<p class="d">{line}</p><b class="btn t">{html.escape(texts["web_button"])}</b></div></div></div>')
    css = (f"{fonts}:root{{--ink:{pal['ink']};--paper:{pal['paper']};--accent:{pal['accent']}}}"
           f".d{{font-family:{fam['display'][0]};font-weight:{fam['display'][1]};margin:0;line-height:1.1}}"
           f".t{{font-family:{fam['text'][0]};font-weight:{fam['text'][1]}}}"
           ".big{background:var(--ink);color:var(--paper);flex-direction:column;align-items:flex-start;justify-content:space-between;"
           "padding:28px 30px}.big .d{font-size:34px}.side{gap:16px;padding:0 22px;justify-content:flex-start}"
           ".side .rule{width:1px;height:36px;background:#C9CDD2;flex:none}.side .t{font-size:15px;color:var(--ink)}"
           ".web{flex-direction:column;align-items:flex-start;justify-content:flex-start;padding:18px 22px;gap:14px;"
           "background:var(--paper);border:1px solid #D5D9DE}.web .nav{display:flex;width:100%;justify-content:space-between;"
           "align-items:center}.web .nav span{display:flex;gap:12px;font-size:11px;color:#4A525C}.web .nav i{font-style:normal}"
           ".web .d{font-size:26px;color:var(--ink)}.btn{background:var(--ink);color:var(--paper);font-size:12px;"
           "padding:8px 14px;border-radius:5px}")
    head = "".join(f'<div class="h">{html.escape(t[k])}</div>' for k in ("round_tag_large", "round_tag_beside", "round_tag_page"))
    page = (f'<!DOCTYPE html><html><head><meta charset="utf-8">{identity.CSP_META}<style>{SHEET_CSS}{css}</style></head>'
            f'<body><p class="h">{html.escape(t["round_taglines"])}</p>'
            f'<div class="row" style="grid-template-columns:1.1fr 1fr 1fr">{head}</div>{cards}</body></html>')
    src = a.out / "sheet.html"
    src.write_text(page, encoding="utf-8")
    browser.screenshot(src, a.out / "sheet.png", 1300, 130 + 268 * len(items), 1.6)
    src.unlink()
    print(f"wrote {a.out / 'sheet.png'} ({len(items)} lines: {' '.join(x for x, _ in items)})")
    return 0


def cmd_keep(a) -> int:
    r = Round(a.round, "numbers", TOOL)
    kept = r.known(a.labels)
    (primary,) = r.known([a.primary])
    if primary not in kept:
        kept.insert(0, primary)
    uses = {}
    for u in a.use or []:
        label, eq, where = u.partition("=")
        if not eq:
            die(f"--use {u!r}: write NUMBER=where it is used")
        (label,) = r.known([label])
        if label not in kept:
            die(f"--use names {label}, which is not kept")
        uses[label] = where.strip()
    brand = read_brand(a.brand)
    brand["tagline"] = r.data["options"][primary]["text"]
    brand["secondary_taglines"] = [{"text": r.data["options"][x]["text"], **({"use": uses[x]} if x in uses else {})}
                                   for x in kept if x != primary]
    if not brand["secondary_taglines"]:
        del brand["secondary_taglines"]
    a.brand.write_text(json.dumps(brand, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    r.data["picked"] = primary
    r.data["kept"] = kept
    for x in r.data["order"]:
        if x not in kept and x not in r.data["dropped"]:
            r.data["dropped"].append(x)
    r.save()
    print(f"brand.json: tagline is {primary} ({brand['tagline']!r})"
          + (f"; also kept {', '.join(x for x in kept if x != primary)}" if len(kept) > 1 else ""))
    return 0


def main() -> int:
    langs = sorted(p.stem for p in (ASSETS / "strings").glob("*.json"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--round", type=Path, default=Path("logos/taglines"), help="the round's folder (default logos/taglines)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="new lines, each under the next free number")
    s.add_argument("lines", nargs="+")
    s.add_argument("--note", help="a line beside the numbers on the sheet, in the person's language")
    s = sub.add_parser("drop", help="the numbers the person eliminated")
    s.add_argument("labels", nargs="+")
    s = sub.add_parser("sheet", help="every line still in: large, beside the logo, on a page")
    s.add_argument("--brand", type=Path, default=Path("logos/brand.json"))
    s.add_argument("--lockup", type=Path, help="the logo beside the lines (default: brand.json logo.lockup)")
    s.add_argument("--only", nargs="+", help="these numbers only, dropped or not")
    s.add_argument("--out", type=Path, default=Path("out/taglines"))
    s.add_argument("--lang", default="en", choices=langs)
    s = sub.add_parser("keep", help="the lines the person keeps; one is the primary, written into brand.json")
    s.add_argument("labels", nargs="+")
    s.add_argument("--primary", required=True, help="the number every identity piece and mockup prints")
    s.add_argument("--use", action="append", metavar="NUMBER=WHERE", help="where a secondary line is used")
    s.add_argument("--brand", type=Path, default=Path("logos/brand.json"))
    sub.add_parser("list", help="every line and whether it is still in")
    a = ap.parse_args()
    return {"add": cmd_add, "drop": cmd_drop, "sheet": cmd_sheet, "keep": cmd_keep, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
