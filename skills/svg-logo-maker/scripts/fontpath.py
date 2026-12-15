#!/usr/bin/env python3
"""Set a name in an open-licence font as editable per-glyph SVG paths.

What it does: fetches a font (local file, or the family from the google/fonts
GitHub repository), checks its licence, shapes the text (uharfbuzz if
installed, else fontTools pair kerning, else advance widths) and writes an SVG
whose <g id="wordmark"> holds one <path id="glyph-<index>-<char>"> per glyph.
There is no <text> element, so the result needs no font on the viewer's machine
and a designer can cut, move or swap a single letter.

What it does not do: right-to-left or complex-script layout without
uharfbuzz, colour fonts, or optical-size choice beyond --axis. It does not
install anything.

Needs fontTools (python3 -m pip install --user fonttools). uharfbuzz is optional
(python3 -m pip install --user uharfbuzz) and gives ligatures and all features.
"""
import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from xml.sax.saxutils import quoteattr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pyenv import ensure  # noqa: E402

ensure("fontTools", "uharfbuzz")

try:
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("fontpath.py needs fontTools. Install the skill's Python libraries once with:\n"
             f"  bash {Path(__file__).resolve().parent / 'setup.sh'}\n"
             "or only this one: sudo apt-get install -y python3-fonttools (Debian, Ubuntu),\n"
             "python3 -m pip install --user fonttools (macOS, other systems).")

try:
    import uharfbuzz as hb
except ImportError:
    hb = None

RAW = "https://raw.githubusercontent.com/google/fonts/main/"
TURKISH_LETTERS = set("çğıİöşüÇĞŞÖÜ")
# ufl (Ubuntu Font Licence) is searched so the licence check can name it and refuse.
LICENCE_DIRS = ("ofl", "apache", "ufl")
ALLOWED = {"OFL", "APACHE2"}
TYPOGRAPHY_MD = Path(__file__).resolve().parent.parent / "references" / "typography.md"


def cache_dir():
    base = os.environ.get("CLAUDE_PLUGIN_DATA")
    root = Path(base) if base else Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "svg-logo-maker"
    d = root / "fonts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch(url, dest=None):
    req = urllib.request.Request(url, headers={"User-Agent": "svg-logo-maker-fontpath"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if dest:
        # write-then-rename so an interrupted download never leaves a truncated font in the cache
        tmp = dest.with_suffix(dest.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
    return data


def parse_metadata(text):
    """Pull licence and font file entries out of a METADATA.pb (protobuf text)."""
    lic = re.search(r'^license:\s*"([^"]+)"', text, re.M)
    fonts = []
    for block in re.findall(r"^fonts\s*\{(.*?)^\}", text, re.M | re.S):
        style = re.search(r'style:\s*"([^"]+)"', block)
        weight = re.search(r"weight:\s*(\d+)", block)
        fname = re.search(r'filename:\s*"([^"]+)"', block)
        if style and weight and fname:
            fonts.append((style.group(1), int(weight.group(1)), fname.group(1)))
    return (lic.group(1) if lic else None), fonts


def resolve_family(family, weight, italic, dest):
    """Return (font path, licence, source note). Downloads into the cache."""
    slug = re.sub(r"[^a-z0-9]", "", family.lower())
    # The licence directory is part of the cache name. A family cached under
    # any directory is tried first, so it resolves offline without probing the
    # directories it is not in; the network is probed only for the rest.
    cached = [d for d in LICENCE_DIRS if (dest / f"{d}-{slug}.METADATA.pb").exists()]
    for d in cached + [d for d in LICENCE_DIRS if d not in cached]:
        base = f"{RAW}{d}/{slug}/"
        meta_path = dest / f"{d}-{slug}.METADATA.pb"
        if meta_path.exists():
            text = meta_path.read_text()
        else:
            try:
                text = fetch(base + "METADATA.pb").decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
                raise
            meta_path.write_text(text)
        licence, fonts = parse_metadata(text)
        want = "italic" if italic else "normal"
        pool = [f for f in fonts if f[0] == want] or fonts
        if not pool:
            sys.exit(f"{family}: METADATA.pb lists no font files.")
        # A variable file covers every weight; otherwise the nearest static weight.
        var = [f for f in pool if "[" in f[2]]
        pick = var[0] if var else min(pool, key=lambda f: abs(f[1] - weight))
        fname = pick[2]
        local = dest / fname
        if not local.exists():
            fetch(base + urllib.parse.quote(fname), local)
        return local, licence, f"google/fonts {d}/{slug}"
    sys.exit(f'Family "{family}" not found under ofl/, apache/ or ufl/ in google/fonts. '
             f"Check the spelling (see --list), or pass --font-file.")


def licence_from_font(font):
    """Best-effort licence read from a local file's name table."""
    name = font["name"]
    text = ""
    for nid in (13, 14):
        rec = name.getName(nid, 3, 1, 0x409) or name.getName(nid, 1, 0, 0)
        if rec:
            text += " " + rec.toUnicode()
    t = text.lower()
    if "open font license" in t or "sil " in t:
        return "OFL"
    if "apache" in t:
        return "APACHE2"
    return text.strip()[:80] or "unknown"


def instance_variable(path, weight, axes_override, dest):
    """Pin every axis of a variable font; wght to the request, others to default."""
    font = TTFont(path)
    if "fvar" not in font:
        return path
    from fontTools.varLib import instancer
    limits = {}
    for ax in font["fvar"].axes:
        v = ax.defaultValue
        if ax.axisTag == "wght":
            v = min(max(weight, ax.minValue), ax.maxValue)
        if ax.axisTag in axes_override:
            v = min(max(axes_override[ax.axisTag], ax.minValue), ax.maxValue)
        limits[ax.axisTag] = v
    tag = "-".join(f"{k}{v:g}" for k, v in sorted(limits.items()))
    out = dest / f"{Path(path).stem.split('[')[0]}-{tag}.ttf"
    if not out.exists():
        inst = instancer.instantiateVariableFont(font, limits, inplace=False)
        inst.save(out)
    return out


# ---- shaping -------------------------------------------------------------

def gpos_pair_kerning(font):
    """Return f(left, right) -> x adjustment from the GPOS 'kern' feature, or None."""
    if "GPOS" not in font:
        return None
    gpos = font["GPOS"].table
    if not gpos.FeatureList or not gpos.LookupList:
        return None
    idx = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "kern":
            idx.update(fr.Feature.LookupListIndex)
    subs = []
    for i in sorted(idx):
        for st in gpos.LookupList.Lookup[i].SubTable:
            if st.LookupType == 9:
                st = st.ExtSubTable
            if st.LookupType == 2:
                subs.append(st)
    if not subs:
        return None

    def adj(a, b):
        for st in subs:
            cov = st.Coverage.glyphs
            if a not in cov:
                continue
            if st.Format == 1:
                for pvr in st.PairSet[cov.index(a)].PairValueRecord:
                    if pvr.SecondGlyph == b:
                        v = pvr.Value1
                        return (getattr(v, "XAdvance", 0) or 0) if v else 0
            else:
                c1 = st.ClassDef1.classDefs.get(a, 0)
                c2 = st.ClassDef2.classDefs.get(b, 0)
                v = st.Class1Record[c1].Class2Record[c2].Value1
                if v is not None and getattr(v, "XAdvance", 0):
                    return v.XAdvance
        return 0
    return adj


def kern_table_kerning(font):
    if "kern" not in font:
        return None
    pairs = {}
    for t in font["kern"].kernTables:
        pairs.update(getattr(t, "kernTable", {}))
    return (lambda a, b: pairs.get((a, b), 0)) if pairs else None


def hb_buffer(text, lang):
    buf = hb.Buffer()
    buf.add_str(text)
    if lang:
        # Without a language the font's locl rules never run (Turkish i keeps the fi ligature).
        buf.language = lang
    buf.guess_segment_properties()
    return buf


def ligates_i(buf, text):
    """True when one glyph stands for several characters including an i (fi, ffi)."""
    clusters = [g.cluster for g in buf.glyph_infos]
    for n, start in enumerate(clusters):
        end = next((c for c in clusters[n + 1:] if c > start), len(text))
        if end - start > 1 and "i" in text[start:end]:
            return True
    return False


def shape(font, fontfile, text, features, lang=None):
    """Return ([(glyph_name, x, y, source_text)], method, total advance)."""
    order = font.getGlyphOrder()
    cmap = font.getBestCmap()
    if hb is not None:
        hb_font = hb.Font(hb.Face(hb.Blob.from_file_path(str(fontfile))))
        buf = hb_buffer(text, lang)
        hb.shape(hb_font, buf, features)
        if lang and lang.lower().startswith(("tr", "az")) and "liga" not in features \
                and ligates_i(buf, text):
            # A font without Turkish locl drops the dot of i inside fi/ffi: set those letters apart.
            buf = hb_buffer(text, lang)
            hb.shape(hb_font, buf, {**features, "liga": False})
        out, x = [], 0
        infos, poss = buf.glyph_infos, buf.glyph_positions
        for n, (i, p) in enumerate(zip(infos, poss)):
            start = i.cluster
            later = [j.cluster for j in infos[n + 1:] if j.cluster != start]
            end = later[0] if later and later[0] > start else (start + 1 if later else len(text))
            out.append((order[i.codepoint], x + p.x_offset, p.y_offset, text[start:end]))
            x += p.x_advance
        return out, "uharfbuzz (kerning, ligatures, features)", x
    kern = gpos_pair_kerning(font)
    method = "fontTools GPOS pair kerning (no ligatures or features)"
    if kern is None:
        kern = kern_table_kerning(font)
        method = "fontTools legacy kern table (no ligatures or features)"
    if kern is None:
        method = "advance widths only (font has no pair kerning)"
    if features:
        print("note: --features ignored without uharfbuzz "
              "(python3 -m pip install --user uharfbuzz)", file=sys.stderr)
    hmtx = font["hmtx"]
    out, x, prev = [], 0, None
    for ch in text:
        g = cmap.get(ord(ch), ".notdef")
        if prev is not None and kern:
            x += kern(prev, g)
        out.append((g, x, 0, ch))
        x += hmtx[g][0]
        prev = g
    return out, method, x


def cap_height(font):
    os2 = font["OS/2"] if "OS/2" in font else None
    ch = getattr(os2, "sCapHeight", 0) if os2 else 0
    if ch:
        return ch
    gs = font.getGlyphSet()
    bp = BoundsPen(gs)
    gs[font.getBestCmap()[ord("H")]].draw(bp)
    return bp.bounds[3] if bp.bounds else font["head"].unitsPerEm * 0.7


def char_id(s):
    out = "".join(c if re.match(r"[A-Za-z0-9]", c) else f"u{ord(c):04X}" for c in s)
    return out or "x"


def build(args):
    t0 = time.time()
    dest = cache_dir()
    licence = None
    if args.font_file:
        fpath = Path(args.font_file).expanduser().resolve()
        if not fpath.exists():
            sys.exit(f"--font-file not found: {fpath}")
        source = "local file"
    else:
        fpath, licence, source = resolve_family(args.family, args.weight, args.italic, dest)
    if licence is None:
        licence = licence_from_font(TTFont(fpath))
    print(f"licence: {licence} ({source})")
    if licence not in ALLOWED and not args.allow_licence:
        sys.exit(f"Licence {licence} is not OFL or Apache. Pass --allow-licence only after reading it; "
                 f"logo use may be restricted.")
    axes = {}
    for kv in args.axis or []:
        k, _, v = kv.partition("=")
        axes[k.strip()] = float(v)
    used = instance_variable(fpath, args.weight, axes, dest)
    font = TTFont(used)
    upm = font["head"].unitsPerEm
    feats = {}
    for f in filter(None, (s.strip() for s in (args.features or "").split(","))):
        feats[f.lstrip("-+")] = not f.startswith("-")
    lang = args.lang or ("tr" if any(c in TURKISH_LETTERS for c in args.text) else None)
    glyphs, method, _ = shape(font, used, args.text, feats, lang)
    print(f"shaping: {method}")

    scale = args.cap_height / cap_height(font)
    track = args.tracking / 1000 * upm
    gs = font.getGlyphSet()
    nm = font["name"]
    fam = nm.getName(16, 3, 1, 0x409) or nm.getName(1, 3, 1, 0x409)
    family = fam.toUnicode() if fam else (args.family or fpath.stem)
    ver = nm.getName(5, 3, 1, 0x409)
    version = ver.toUnicode() if ver else "unknown"

    paths, minx, miny, maxx, maxy = [], 1e18, 1e18, -1e18, -1e18
    fmt = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    for i, (g, x, y, chars) in enumerate(glyphs):
        if g == ".notdef" and chars.strip():
            print(f"warning: the font has no glyph for {chars!r}", file=sys.stderr)
        t = (scale, 0, 0, -scale, (x + i * track) * scale, -y * scale)  # SVG y runs down
        sp = SVGPathPen(gs, ntos=fmt)
        gs[g].draw(TransformPen(sp, t))
        bp = BoundsPen(gs)
        gs[g].draw(TransformPen(bp, t))
        if bp.bounds:
            minx, miny = min(minx, bp.bounds[0]), min(miny, bp.bounds[1])
            maxx, maxy = max(maxx, bp.bounds[2]), max(maxy, bp.bounds[3])
        if sp.getCommands():  # a space has no outline; emit no empty path
            paths.append(f'    <path id="glyph-{i}-{char_id(chars)}" d="{sp.getCommands()}"/>')
    if not paths:
        sys.exit("No glyph had an outline; check the text and the font.")
    pad = args.pad
    vw, vh = maxx - minx + 2 * pad, maxy - miny + 2 * pad
    comment = (f"Type: {family} {args.weight}, font version {version}, licence {licence}. "
               f"Set by fontpath.py ({method}), tracking {args.tracking}.").replace("--", "- -")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx - pad:.2f} {miny - pad:.2f} {vw:.2f} {vh:.2f}" '
        f'role="img" aria-label={quoteattr(args.text)}>\n'
        f"  <!-- {comment} -->\n"
        f'  <g id="wordmark" fill="{args.fill}">\n' + "\n".join(paths) + "\n  </g>\n</svg>\n"
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} ({len(paths)} glyph paths, {vw:.0f}x{vh:.0f}, {time.time() - t0:.2f}s)")
    print(f"font file: {used}")


def list_families():
    if not TYPOGRAPHY_MD.exists():
        sys.exit(f"{TYPOGRAPHY_MD} not found.")
    for line in TYPOGRAPHY_MD.read_text().splitlines():
        if line.startswith("## "):
            group = line[3:].strip()
        m = re.match(r"^\|\s*\*\*([^*|]+)\*\*\s*\|(.*)\|\s*$", line)
        if m:
            cells = [c.strip() for c in m.group(2).split("|")]
            print(f"{m.group(1).strip():<22} {group.split(' (')[0]:<18} {cells[0]}  [{cells[1]}]")


def main():
    ap = argparse.ArgumentParser(description="Set text as editable per-glyph SVG paths in an open-licence font.")
    ap.add_argument("text", nargs="?", help="the name to set")
    ap.add_argument("--family", help='Google Fonts family, e.g. "Fraunces"')
    ap.add_argument("--weight", type=int, default=400)
    ap.add_argument("--italic", action="store_true")
    ap.add_argument("--font-file", help="use this local .ttf/.otf instead of downloading")
    ap.add_argument("--axis", action="append", metavar="TAG=VALUE",
                    help="pin a variable axis other than wght, e.g. opsz=144 (repeatable)")
    ap.add_argument("--features", help="OpenType features, e.g. ss01,-liga (needs uharfbuzz)")
    ap.add_argument("--lang", help="language of the text, e.g. tr (default: tr if the text has Turkish letters)")
    ap.add_argument("--tracking", type=float, default=0, help="letter spacing in 1/1000 em (negative tightens)")
    ap.add_argument("--cap-height", type=float, default=200, help="cap height in SVG units (default 200)")
    ap.add_argument("--pad", type=float, default=0, help="padding around the tight viewBox")
    ap.add_argument("--fill", default="#000000")
    ap.add_argument("--out", help="output SVG path")
    ap.add_argument("--allow-licence", action="store_true", help="accept a font whose licence is not OFL/Apache")
    ap.add_argument("--list", action="store_true", help="list the curated families")
    a = ap.parse_args()
    if a.list:
        return list_families()
    if not a.text or not a.out:
        ap.error("text and --out are required")
    if not a.family and not a.font_file:
        ap.error("give --family or --font-file")
    try:
        build(a)
    except urllib.error.URLError as e:
        sys.exit(f"Could not download the font ({e}). Offline? Pass --font-file with a local .ttf; "
                 f"cached fonts work offline.")


if __name__ == "__main__":
    main()
