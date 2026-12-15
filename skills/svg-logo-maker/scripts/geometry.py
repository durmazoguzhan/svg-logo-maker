#!/usr/bin/env python3
"""Measure the vector geometry of a mark: points, notches, near misses.

check.py reads the file; legibility.sh reads the pixels. This reads the
outlines, where the craft rules in references/craft.md §7 actually live:

  sharp-corner   a convex point under 40 degrees that is not blunted to
                 1/64 of the mark's larger side (a needle)
  notch          a small V or zigzag cut into an edge, under 1/32 of the
                 larger side deep or wide: invisible at 64 px, a printing
                 defect at 512
  near-touch     a point that stops short of another edge, closer than the
                 gap floor (1/16 of the mark's width) without touching it
  near-align     a point that stops a few units short of the line of an
                 edge it points at (a tip 8 above the baseline)
  gap-floor      a paper gap between two separate pieces of ink that is
                 narrower than the gap floor (mark-types.md)
  kink           a node whose two tangents differ by 0.5-15 degrees: a
                 corner too small to read as one, a join that is not smooth
  corner-mix     needles, square corners and rounded corners in one mark;
                 more than two corner radii
  centroid-offset  the filled area's centroid against the viewBox centre

All lengths scale with the mark, so a 512 board and a 48 board are judged
alike. Paths with id="glyph-..." (letters set by fontpath.py) are skipped,
so a lockup is measured on its drawn shapes only. Stroked shapes are skipped
with a note: outline them first (scripts/outline.sh).

Usage:  python3 geometry.py icon.svg [more.svg ...]
Exit code is 0: everything here is WARN or INFO. check.py imports
analyse() and prints these rows with its own.
"""

import math
import re
import sys
import xml.etree.ElementTree as ET

# --- thresholds, as fractions of the mark (see the module docstring) --------
SHARP_DEG = 40.0          # craft.md §7: no point sharper than about 40 degrees
BLUNT_SHARE = 1 / 64      # craft.md §7: end the taper at a width of 1/64
NOTCH_SHARE = 1 / 32      # under this a cut does not read at 64 px
GAP_SHARE = 1 / 16        # mark-types.md: gap floor, 1 device pixel at 16 px
TIP_DEG = 75.0            # a vertex narrower than this is a point for near-touch
ALIGN_TIP_DEG = 60.0      # ... and for near-align
KINK_MIN_DEG, KINK_MAX_DEG = 0.5, 15.0
CENTROID_WARN = 0.04      # share of the viewBox side
NEAR_EQUAL = (0.75, 0.90) # smaller/larger: 9 beside 11 is a mistake, 8 beside 16 a decision
SYM_MIN, SYM_MAX = 0.002, 0.03   # mirror mismatch, share of the ink
SNAP_STEP_DEG, SNAP_MIN_DEG, SNAP_MAX_DEG = 15.0, 1.0, 4.0
NEAR_FILL_DE = 6.0        # CIE76 distance under which two fills are one colour drifted

SKIP_CONTAINERS = {"defs", "clipPath", "mask", "symbol", "marker", "pattern",
                   "linearGradient", "radialGradient", "filter", "metadata",
                   "title", "desc", "style"}


def local(tag):
    return tag.split("}", 1)[-1]


# --- transforms -------------------------------------------------------------

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)  # a b c d e f, as in SVG matrix()


def mat_mul(m, n):
    """m then n is applied first: returns m * n."""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B,
            a * C + c * D, b * C + d * D,
            a * E + c * F + e, b * E + d * F + f)


def parse_transform(text):
    m = IDENTITY
    if not text:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
        v = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", args)]
        if name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0.0)
        elif name == "scale":
            sx = v[0]
            sy = v[1] if len(v) > 1 else sx
            t = (sx, 0, 0, sy, 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            co, si = math.cos(r), math.sin(r)
            t = (co, si, -si, co, 0, 0)
            if len(v) == 3:
                cx, cy = v[1], v[2]
                t = mat_mul(mat_mul((1, 0, 0, 1, cx, cy), t), (1, 0, 0, 1, -cx, -cy))
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY":
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = mat_mul(m, t)
    return m


def apply(m, p):
    a, b, c, d, e, f = m
    return (a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f)


def apply_vec(m, v):
    a, b, c, d, _, _ = m
    return (a * v[0] + c * v[1], b * v[0] + d * v[1])


# --- path data --------------------------------------------------------------

_NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def tokenize(d):
    """Commands and numbers; arc flags are read one character at a time later."""
    i, out = 0, []
    while i < len(d):
        ch = d[i]
        if ch.isspace() or ch == ",":
            i += 1
        elif ch.isalpha():
            out.append(ch)
            i += 1
        else:
            m = _NUM.match(d, i)
            if not m:
                raise ValueError(f"bad path data near {d[i:i + 12]!r}")
            out.append(m.group(0))
            i = m.end()
    return out


def parse_path(d):
    """Return a list of subpaths; each is (segments, closed). Segments are
    ('L', p0, p1), ('C', p0, c1, c2, p1), ('Q', p0, c, p1) or
    ('A', p0, rx, ry, phi, large, sweep, p1), in local coordinates."""
    toks = tokenize(d)
    # Arc flags may be written without separators ("a5 5 0 01 10 0"): split
    # any number token that is read as a flag into its first digit and rest.
    subpaths, segs = [], []
    cur = start = (0.0, 0.0)
    last_c = last_q = None
    cmd = None
    i = 0

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    def flag():
        nonlocal i
        t = toks[i]
        if t in ("0", "1"):
            i += 1
            return int(t)
        if t[0] in "01":
            toks[i] = t[1:]
            return int(t[0])
        raise ValueError("bad arc flag")

    def close_sub(closed):
        nonlocal segs
        if segs:
            subpaths.append((segs, closed))
        segs = []

    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                if segs:
                    if math.dist(cur, start) > 1e-9:
                        segs.append(("L", cur, start))
                    close_sub(True)
                cur = start
                last_c = last_q = None
                continue
        elif cmd is None:
            raise ValueError("path data does not start with a command")
        rel = cmd.islower()
        C = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)
        if C == "M":
            close_sub(False)
            cur = start = (ox + num(), oy + num())
            cmd = "l" if rel else "L"
            last_c = last_q = None
            continue
        if C == "L":
            p = (ox + num(), oy + num())
            segs.append(("L", cur, p))
            cur = p
            last_c = last_q = None
        elif C == "H":
            x = num() + (ox if rel else 0.0)
            p = (x, cur[1])
            segs.append(("L", cur, p))
            cur = p
            last_c = last_q = None
        elif C == "V":
            y = num() + (oy if rel else 0.0)
            p = (cur[0], y)
            segs.append(("L", cur, p))
            cur = p
            last_c = last_q = None
        elif C == "C":
            c1 = (ox + num(), oy + num())
            c2 = (ox + num(), oy + num())
            p = (ox + num(), oy + num())
            segs.append(("C", cur, c1, c2, p))
            last_c, last_q, cur = c2, None, p
        elif C == "S":
            c1 = (2 * cur[0] - last_c[0], 2 * cur[1] - last_c[1]) if last_c else cur
            c2 = (ox + num(), oy + num())
            p = (ox + num(), oy + num())
            segs.append(("C", cur, c1, c2, p))
            last_c, last_q, cur = c2, None, p
        elif C == "Q":
            c = (ox + num(), oy + num())
            p = (ox + num(), oy + num())
            segs.append(("Q", cur, c, p))
            last_q, last_c, cur = c, None, p
        elif C == "T":
            c = (2 * cur[0] - last_q[0], 2 * cur[1] - last_q[1]) if last_q else cur
            p = (ox + num(), oy + num())
            segs.append(("Q", cur, c, p))
            last_q, last_c, cur = c, None, p
        elif C == "A":
            rx, ry, phi = abs(num()), abs(num()), num()
            large, sweep = flag(), flag()
            p = (ox + num(), oy + num())
            if math.dist(cur, p) > 1e-9:
                if rx < 1e-9 or ry < 1e-9:
                    segs.append(("L", cur, p))
                else:
                    segs.append(("A", cur, rx, ry, phi, large, sweep, p))
            cur = p
            last_c = last_q = None
        else:
            raise ValueError(f"unknown path command {cmd!r}")
    close_sub(False)
    return subpaths


def arc_center(seg):
    """SVG arc endpoint form to centre form (SVG 1.1 implementation notes F.6.5)."""
    _, p0, rx, ry, phi, large, sweep, p1 = seg
    ph = math.radians(phi)
    co, si = math.cos(ph), math.sin(ph)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1 = co * dx + si * dy
    y1 = -si * dx + co * dy
    lam = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num_ = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    k = math.sqrt(max(0.0, num_ / den)) if den else 0.0
    if large == sweep:
        k = -k
    cx1 = k * rx * y1 / ry
    cy1 = -k * ry * x1 / rx
    cx = co * cx1 - si * cy1 + (p0[0] + p1[0]) / 2
    cy = si * cx1 + co * cy1 + (p0[1] + p1[1]) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1 - cx1) / rx, (y1 - cy1) / ry)
    dt = ang((x1 - cx1) / rx, (y1 - cy1) / ry, (-x1 - cx1) / rx, (-y1 - cy1) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    return cx, cy, rx, ry, co, si, t1, dt


def seg_point(seg, t, arc=None):
    k = seg[0]
    if k == "L":
        p0, p1 = seg[1], seg[2]
        return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
    if k == "C":
        p0, c1, c2, p1 = seg[1:]
        u = 1 - t
        return (u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
                u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1])
    if k == "Q":
        p0, c, p1 = seg[1:]
        u = 1 - t
        return (u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0],
                u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1])
    cx, cy, rx, ry, co, si, t1, dt = arc
    a = t1 + dt * t
    x, y = rx * math.cos(a), ry * math.sin(a)
    return (co * x - si * y + cx, si * x + co * y + cy)


def seg_tangents(seg, arc=None):
    """Unit-free tangent vectors at t=0 and t=1, robust to coincident controls."""
    k = seg[0]
    if k == "L":
        v = (seg[2][0] - seg[1][0], seg[2][1] - seg[1][1])
        return v, v
    if k in ("C", "Q"):
        pts = seg[1:]

        def first_diff(seq):
            for q in seq[1:]:
                v = (q[0] - seq[0][0], q[1] - seq[0][1])
                if math.hypot(*v) > 1e-9:
                    return v
            return (0.0, 0.0)
        t0 = first_diff(pts)
        r = first_diff(pts[::-1])
        return t0, (-r[0], -r[1])
    cx, cy, rx, ry, co, si, t1, dt = arc
    sgn = 1 if dt > 0 else -1

    def d(a):
        x, y = -rx * math.sin(a) * sgn, ry * math.cos(a) * sgn
        return (co * x - si * y, si * x + co * y)
    return d(t1), d(t1 + dt)


def seg_length_est(seg, arc=None):
    k = seg[0]
    if k == "L":
        return math.dist(seg[1], seg[2])
    if k == "A":
        return abs(arc[7]) * max(arc[2], arc[3])
    pts = seg[1:]
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# --- shapes into path data --------------------------------------------------

def fnum(el, name, default=0.0):
    v = el.get(name)
    if v is None:
        return default
    try:
        return float(re.sub(r"[a-z%]+$", "", v.strip()))
    except ValueError:
        return default


def shape_to_d(el):
    n = local(el.tag)
    if n == "path":
        return el.get("d") or ""
    if n == "rect":
        x, y, w, h = fnum(el, "x"), fnum(el, "y"), fnum(el, "width"), fnum(el, "height")
        if w <= 0 or h <= 0:
            return ""
        rx, ry = el.get("rx"), el.get("ry")
        rx = fnum(el, "rx") if rx is not None else None
        ry = fnum(el, "ry") if ry is not None else None
        if rx is None:
            rx = ry or 0.0
        if ry is None:
            ry = rx
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if rx <= 0 or ry <= 0:
            return f"M{x},{y} H{x + w} V{y + h} H{x} Z"
        return (f"M{x + rx},{y} H{x + w - rx} A{rx},{ry} 0 0 1 {x + w},{y + ry} "
                f"V{y + h - ry} A{rx},{ry} 0 0 1 {x + w - rx},{y + h} H{x + rx} "
                f"A{rx},{ry} 0 0 1 {x},{y + h - ry} V{y + ry} A{rx},{ry} 0 0 1 {x + rx},{y} Z")
    if n in ("circle", "ellipse"):
        cx, cy = fnum(el, "cx"), fnum(el, "cy")
        if n == "circle":
            rx = ry = fnum(el, "r")
        else:
            rx, ry = fnum(el, "rx"), fnum(el, "ry")
        if rx <= 0 or ry <= 0:
            return ""
        return (f"M{cx + rx},{cy} A{rx},{ry} 0 0 1 {cx},{cy + ry} A{rx},{ry} 0 0 1 {cx - rx},{cy} "
                f"A{rx},{ry} 0 0 1 {cx},{cy - ry} A{rx},{ry} 0 0 1 {cx + rx},{cy} Z")
    if n in ("polygon", "polyline"):
        v = [float(x) for x in _NUM.findall(el.get("points") or "")]
        if len(v) < 6:
            return ""
        pts = list(zip(v[0::2], v[1::2]))
        return "M" + " L".join(f"{p[0]},{p[1]}" for p in pts) + " Z"
    return ""


def style_prop(el, name):
    style = el.get("style") or ""
    m = re.search(rf"(?:^|;)\s*{name}\s*:\s*([^;]+)", style)
    if m:
        return m.group(1).strip()
    return el.get(name)


# --- the model: contours in viewBox coordinates -------------------------------

class Contour:
    """One closed subpath, flattened, with its nodes kept exact."""

    def __init__(self, elem_index, label, pts, node_idx, node_tan, segkinds, closed):
        self.elem = elem_index
        self.label = label          # element id or tag, for messages
        self.pts = pts              # flattened polyline, last point != first
        self.node_idx = node_idx    # polyline index of each segment start
        self.node_tan = node_tan    # (tangent_in, tangent_out) per node
        self.segkinds = segkinds    # per segment: (kind, radius or None)
        self.closed = closed
        n = len(pts)
        self.s = [0.0] * n
        for i in range(1, n):
            self.s[i] = self.s[i - 1] + math.dist(pts[i - 1], pts[i])
        self.length = self.s[-1] + math.dist(pts[-1], pts[0]) if n else 0.0
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))


class Element:
    def __init__(self, label, contours, evenodd):
        self.label = label
        self.contours = contours
        self.evenodd = evenodd


def iter_shapes(node, m, include_glyphs, skipped):
    """Yield (element, matrix) for every filled drawing element."""
    for ch in node:
        name = local(ch.tag)
        if name in SKIP_CONTAINERS:
            continue
        cm = mat_mul(m, parse_transform(ch.get("transform")))
        if name in ("g", "svg", "a"):
            yield from iter_shapes(ch, cm, include_glyphs, skipped)
            continue
        if name == "use":
            skipped["use"] = skipped.get("use", 0) + 1
            continue
        if name not in ("path", "rect", "circle", "ellipse", "polygon", "polyline"):
            continue
        if not include_glyphs and (ch.get("id") or "").startswith("glyph-"):
            skipped["glyph"] = skipped.get("glyph", 0) + 1
            continue
        fill = style_prop(ch, "fill")
        if fill is None:
            # inherited: walk up is not available in ElementTree, so read the
            # nearest ancestor value the caller recorded on the matrix pass
            fill = ch.attrib.get("_inherited_fill", "black")
        if fill.strip() == "none":
            stroke = style_prop(ch, "stroke") or ch.attrib.get("_inherited_stroke")
            if stroke and stroke != "none":
                skipped["stroke"] = skipped.get("stroke", 0) + 1
                sw = style_prop(ch, "stroke-width")
                try:
                    w = float(re.sub(r"[a-z%]+$", "", sw.strip())) if sw else 1.0
                    skipped.setdefault("stroke_widths", []).append(
                        w * math.sqrt(abs(cm[0] * cm[3] - cm[1] * cm[2])))
                except ValueError:
                    pass
            continue
        yield ch, cm


def mark_inheritance(node, fill="black", stroke=None, rule="nonzero"):
    """ElementTree has no parent links; push fill, stroke and fill-rule down."""
    for ch in node:
        f = style_prop(ch, "fill") or fill
        s = style_prop(ch, "stroke") or stroke
        r = style_prop(ch, "fill-rule") or rule
        if local(ch.tag) in ("path", "rect", "circle", "ellipse", "polygon", "polyline"):
            ch.attrib["_inherited_fill"] = f
            if s:
                ch.attrib["_inherited_stroke"] = s
            ch.attrib["_inherited_rule"] = r
        mark_inheritance(ch, f, s, r)


def find_icon(node, m=IDENTITY):
    """The <g id="icon"> group and the matrix of its ancestors, or None."""
    for ch in node:
        if local(ch.tag) in SKIP_CONTAINERS:
            continue
        if local(ch.tag) == "g" and ch.get("id") == "icon":
            return ch, m
        found = find_icon(ch, mat_mul(m, parse_transform(ch.get("transform"))))
        if found:
            return found
    return None


def build(root, include_glyphs=False, whole_file=False):
    vb = None
    if root.get("viewBox"):
        parts = [float(x) for x in re.split(r"[,\s]+", root.get("viewBox").strip()) if x]
        if len(parts) == 4:
            vb = parts
    mark_inheritance(root)
    skipped = {}
    icon = None if whole_file else find_icon(root)
    if icon:
        # The icon group with its own transform; the rest of a lockup (letters,
        # a descriptor line) is type, which this check does not judge.
        group, m = icon
        shapes = list(iter_shapes([group], m, include_glyphs, skipped))
        everything = list(iter_shapes(root, IDENTITY, True, {}))
        skipped["outside_icon"] = len(everything) - len(shapes) - skipped.get("glyph", 0)
    else:
        shapes = list(iter_shapes(root, IDENTITY, include_glyphs, skipped))
    ref = max(vb[2], vb[3]) if vb else 512.0
    step = ref / 600.0
    elements = []
    for el, m in shapes:
        try:
            subs = parse_path(shape_to_d(el))
        except (ValueError, IndexError) as exc:
            skipped["unparsed"] = skipped.get("unparsed", 0) + 1
            skipped.setdefault("unparsed_why", str(exc))
            continue
        label = el.get("id") or local(el.tag)
        lin_scale = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0
        contours = []
        for segs, closed in subs:
            # A filled open subpath is closed by the renderer.
            if not closed and math.dist(segs[-1][-1], segs[0][1]) > 1e-9:
                segs = segs + [("L", segs[-1][-1], segs[0][1])]
            pts, node_idx, outs, ins, kinds = [], [], [], [], []
            for seg in segs:
                arc = arc_center(seg) if seg[0] == "A" else None
                t0, t1 = seg_tangents(seg, arc)
                outs.append(apply_vec(m, t0))
                ins.append(apply_vec(m, t1))
                radius = None
                if arc:
                    radius = math.sqrt(arc[2] * arc[3]) * lin_scale
                kinds.append((seg[0], radius, seg_length_est(seg, arc) * lin_scale,
                              abs(arc[7]) if arc else None))
                node_idx.append(len(pts))
                pts.append(apply(m, seg_point(seg, 0.0, arc)))
                if seg[0] != "L":
                    n = int(min(400, max(6, math.ceil(seg_length_est(seg, arc) * lin_scale / step))))
                    for j in range(1, n):
                        pts.append(apply(m, seg_point(seg, j / n, arc)))
            # drop duplicates, remapping node indices
            clean, remap = [], {}
            for i, p in enumerate(pts):
                if clean and math.dist(clean[-1], p) < 1e-7:
                    remap[i] = len(clean) - 1
                    continue
                remap[i] = len(clean)
                clean.append(p)
            if len(clean) > 1 and math.dist(clean[-1], clean[0]) < 1e-7:
                clean.pop()
                remap = {k: (v if v < len(clean) else 0) for k, v in remap.items()}
            if len(clean) < 3:
                continue
            nidx = [remap[i] for i in node_idx]
            ntan = [(ins[k - 1], outs[k]) for k in range(len(segs))]
            contours.append(Contour(len(elements), label, clean, nidx, ntan, kinds, True))
        rule = style_prop(el, "fill-rule") or el.attrib.get("_inherited_rule", "nonzero")
        if contours:
            elements.append(Element(label, contours, rule.strip() == "evenodd"))
    return vb, elements, skipped


# --- geometry helpers ---------------------------------------------------------

def winding(pt, contour):
    x, y = pt
    w = 0
    p = contour.pts
    n = len(p)
    for i in range(n):
        x0, y0 = p[i]
        x1, y1 = p[(i + 1) % n]
        if y0 <= y < y1 or y1 <= y < y0:
            xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if xi > x:
                w += 1 if y1 > y0 else -1
    return w


def inside_element(pt, el):
    if el.evenodd:
        return sum(abs(winding(pt, c)) % 2 for c in el.contours) % 2 == 1
    return sum(winding(pt, c) for c in el.contours) != 0


def ink_at(pt, elements, exclude=None):
    for i, el in enumerate(elements):
        if i == exclude:
            continue
        if inside_element(pt, el):
            return True
    return False


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.dist(p, a), a
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    q = (a[0] + t * dx, a[1] + t * dy)
    return math.dist(p, q), q


def turn_angle(a, b, c):
    v1 = (b[0] - a[0], b[1] - a[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    return math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])


def unit(v):
    L = math.hypot(*v)
    return (v[0] / L, v[1] / L) if L else (0.0, 0.0)


def fmt(p):
    return f"({p[0]:.1f},{p[1]:.1f})"


class Grid:
    """Spatial hash of contour segments for distance queries."""

    def __init__(self, contours, cell):
        self.cell = cell
        self.cells = {}
        for ci, c in enumerate(contours):
            n = len(c.pts)
            for i in range(n):
                a, b = c.pts[i], c.pts[(i + 1) % n]
                x0, x1 = sorted((a[0], b[0]))
                y0, y1 = sorted((a[1], b[1]))
                for gx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                    for gy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                        self.cells.setdefault((gx, gy), []).append((ci, i))
        self.contours = contours

    def near(self, p, radius):
        r = int(math.ceil(radius / self.cell))
        gx, gy = int(math.floor(p[0] / self.cell)), int(math.floor(p[1] / self.cell))
        seen = set()
        for x in range(gx - r, gx + r + 1):
            for y in range(gy - r, gy + r + 1):
                for item in self.cells.get((x, y), ()):
                    if item not in seen:
                        seen.add(item)
                        yield item


# --- the checks ---------------------------------------------------------------

def find_tips(c, window, min_turn_deg):
    """Places where the contour turns by more than min_turn_deg within an arc
    length of `window`. Returns dicts with the apex, the total turn, and the
    directions in and out of the window."""
    p = c.pts
    n = len(p)
    turns = [turn_angle(p[i - 1], p[i], p[(i + 1) % n]) for i in range(n)]
    s = c.s
    L = c.length

    def arc(i, j):  # forward arc length from i to j
        d = s[j] - s[i]
        return d if d >= 0 else d + L

    cands = []
    j = 0
    for i in range(n):
        # window [i, i + window]
        total, best, k, cnt = 0.0, i, i, 0
        while cnt < n and arc(i, k) <= window + 1e-9:
            total += turns[k]
            if abs(turns[k]) > abs(turns[best]):
                best = k
            k = (k + 1) % n
            cnt += 1
        if abs(math.degrees(total)) >= min_turn_deg:
            last = (k - 1) % n
            cands.append((abs(total), total, i, last, best))
    cands.sort(reverse=True)
    taken, tips = [], []
    for mag, total, i0, i1, best in cands:
        clash = False
        for t in taken:
            d = min(abs(s[best] - s[t]), L - abs(s[best] - s[t]))
            if d <= 2 * window:
                clash = True
                break
        if clash:
            continue
        taken.append(best)
        din = unit((p[i0][0] - p[i0 - 1][0], p[i0][1] - p[i0 - 1][1]))
        nxt = (i1 + 1) % n
        dout = unit((p[nxt][0] - p[i1][0], p[nxt][1] - p[i1][1]))
        tips.append({"apex": p[best], "index": best, "turn": total,
                     "angle": 180.0 - math.degrees(mag), "din": din, "dout": dout,
                     "turns": turns})
    return tips, turns


def classify_tip(tip, c, elements, eps):
    """Ink or paper inside the tip, and whether another shape hides it."""
    bis = unit((-tip["din"][0] + tip["dout"][0], -tip["din"][1] + tip["dout"][1]))
    if bis == (0.0, 0.0):
        return None
    a = tip["apex"]
    probe = (a[0] + bis[0] * eps, a[1] + bis[1] * eps)
    tip["bisector"] = bis
    tip["convex"] = ink_at(probe, elements)
    # hidden: the apex sits inside another element's ink
    tip["hidden"] = ink_at((a[0] - bis[0] * eps * 0.25, a[1] - bis[1] * eps * 0.25),
                           elements, exclude=c.elem) and ink_at(a, elements, exclude=c.elem)
    return tip


def analyse_root(root, include_glyphs=False, palette=None, whole_file=False):
    rows = []
    vb, elements, skipped = build(root, include_glyphs, whole_file)
    if skipped.get("outside_icon"):
        rows.append(("INFO", "geometry-skip",
                     f'measured <g id="icon"> only; {skipped["outside_icon"]} shape(s) outside it '
                     "not measured (--all to include them)"))
    if skipped.get("stroke"):
        rows.append(("INFO", "geometry-skip",
                     f"{skipped['stroke']} stroked shape(s) not measured; outline them "
                     "(scripts/outline.sh) to include them"))
    if skipped.get("use"):
        rows.append(("INFO", "geometry-skip", f"{skipped['use']} <use> element(s) not measured"))
    if skipped.get("unparsed"):
        rows.append(("WARN", "geometry-parse",
                     f"{skipped['unparsed']} shape(s) not parsed: {skipped['unparsed_why']}"))
    rows += fill_rows(root, palette)
    contours = [c for e in elements for c in e.contours]
    if not contours:
        rows.append(("INFO", "geometry", "no filled shapes to measure"))
        return rows

    x0 = min(c.bbox[0] for c in contours)
    y0 = min(c.bbox[1] for c in contours)
    x1 = max(c.bbox[2] for c in contours)
    y1 = max(c.bbox[3] for c in contours)
    width, height = x1 - x0, y1 - y0
    side = max(width, height)
    blunt = side * BLUNT_SHARE
    notch_floor = side * NOTCH_SHARE
    gap_floor = width * GAP_SHARE
    touch = side / 512.0
    rows.append(("INFO", "geometry",
                 f"mark {width:.0f} x {height:.0f}; blunt end >= {blunt:.1f}, notch >= "
                 f"{notch_floor:.1f}, gap floor {gap_floor:.1f} units"))

    sharp_hits, notch_hits, near_hits, align_hits, gap_hits, kink_hits = [], [], [], [], [], []
    tips_all = []      # (contour index, tip) for points under TIP_DEG
    pointed = square = 0
    radii = []         # (radius, size of its contour)

    for ci, c in enumerate(contours):
        # -- points, measured over a window of the blunt width -------------
        tips, turns = find_tips(c, blunt, 180.0 - TIP_DEG)
        for t in tips:
            if classify_tip(t, c, elements, max(blunt, touch * 4)) is None or t["hidden"]:
                continue
            tips_all.append((ci, t))
            if t["convex"] and t["angle"] < SHARP_DEG:
                sharp_hits.append(t)

        # -- notches: a concave turn flanked closely by convex turns -------
        n = len(c.pts)
        for k in range(n):
            if abs(math.degrees(turns[k])) < 25:
                continue
            prev, nxt = c.pts[k - 1], c.pts[(k + 1) % n]
            t = {"apex": c.pts[k], "index": k, "turn": turns[k],
                 "din": unit((c.pts[k][0] - prev[0], c.pts[k][1] - prev[1])),
                 "dout": unit((nxt[0] - c.pts[k][0], nxt[1] - c.pts[k][1]))}
            if classify_tip(t, c, elements, touch * 3) is None or t["hidden"] or t["convex"]:
                continue
            sign = 1 if t["turn"] > 0 else -1
            flanks = []
            for direction in (-1, 1):
                j, walked = k, 0.0
                found = None
                while walked < notch_floor:
                    nj = (j + direction) % n
                    walked += math.dist(c.pts[j], c.pts[nj])
                    j = nj
                    if walked > notch_floor:
                        break
                    if turns[j] * sign < 0 and abs(math.degrees(turns[j])) >= 10:
                        found = j
                        break
                flanks.append(found)
            if None in flanks:
                continue
            a, b = flanks
            idxs = []
            j = a
            while True:
                idxs.append(j)
                if j == b:
                    break
                j = (j + 1) % n
                if len(idxs) > n:
                    break
            net = math.degrees(sum(turns[j] for j in idxs))
            if abs(net) > 20:
                continue
            pa, pb = c.pts[a], c.pts[b]
            wdt = math.dist(pa, pb)
            depth = max(seg_dist(c.pts[j], pa, pb)[0] for j in idxs)
            if wdt < notch_floor or depth < notch_floor:
                notch_hits.append((t["apex"], wdt, depth))

        # -- kinks at nodes; corner classes --------------------------------
        for ni, pi in enumerate(c.node_idx):
            tin, tout = c.node_tan[ni]
            if math.hypot(*tin) < 1e-12 or math.hypot(*tout) < 1e-12:
                continue
            ang = math.degrees(math.atan2(tin[0] * tout[1] - tin[1] * tout[0],
                                          tin[0] * tout[0] + tin[1] * tout[1]))
            p = c.pts[pi]
            if ink_at(p, elements, exclude=c.elem):
                continue
            if KINK_MIN_DEG <= abs(ang) <= KINK_MAX_DEG:
                kink_hits.append((p, abs(ang)))
            elif abs(ang) > KINK_MAX_DEG:
                bis = unit((-unit(tin)[0] + unit(tout)[0], -unit(tin)[1] + unit(tout)[1]))
                probe = (p[0] + bis[0] * touch * 3, p[1] + bis[1] * touch * 3)
                if bis != (0.0, 0.0) and ink_at(probe, elements):
                    if 180 - abs(ang) < 80:
                        pointed += 1
                    else:
                        square += 1
        # rounded corners: an arc or curve between two straight segments,
        # joined smoothly on both sides, turning toward the ink
        k = len(c.segkinds)
        for si in range(k):
            kind, radius, seglen, sweep = c.segkinds[si]
            if kind == "L":
                continue
            prev, nxt = c.segkinds[si - 1][0], c.segkinds[(si + 1) % k][0]
            if prev != "L" or nxt != "L":
                continue
            tin0, tout0 = c.node_tan[si]
            tin1, tout1 = c.node_tan[(si + 1) % k]

            def dev(u, v):
                return abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0],
                                                   u[0] * v[0] + u[1] * v[1])))
            if dev(tin0, tout0) > KINK_MAX_DEG or dev(tin1, tout1) > KINK_MAX_DEG:
                continue
            turn = math.radians(dev(tout0, tin1))
            if turn < math.radians(30):
                continue
            p0, p1 = c.pts[c.node_idx[si]], c.pts[c.node_idx[(si + 1) % k]]
            chord_mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            # convex if the chord's midpoint is ink
            if not ink_at(chord_mid, elements):
                continue
            r = radius if radius else math.dist(p0, p1) / (2 * math.sin(turn / 2))
            size = min(c.bbox[2] - c.bbox[0], c.bbox[3] - c.bbox[1])
            radii.append((r, size))

    # -- closest approach of every pair of contours, within a quarter mark --
    reach = side / 4
    grid = Grid(contours, max(gap_floor, touch))
    wide = Grid(contours, max(reach / 2, touch))
    closest = {}
    for ci, c in enumerate(contours):
        for pi, p in enumerate(c.pts):
            for oc, si in wide.near(p, reach):
                if oc <= ci:
                    continue
                c2 = contours[oc]
                d, q = seg_dist(p, c2.pts[si], c2.pts[(si + 1) % len(c2.pts)])
                if d >= reach:
                    continue
                cur = closest.get((ci, oc))
                if cur is None or d < cur[0]:
                    closest[(ci, oc)] = (d, p, q, pi)
    joined = {k for k, v in closest.items() if v[0] <= touch}

    # -- near-touch: a point closer than the gap floor to another edge -----
    reported = []
    for ci, t in tips_all:
        a = t["apex"]
        own = contours[ci]
        best = None
        for oc, si in grid.near(a, gap_floor):
            c2 = contours[oc]
            if oc == ci:
                # the tip's own flanks are the point itself
                d_arc = abs(own.s[si] - own.s[t["index"]])
                d_arc = min(d_arc, own.length - d_arc)
                if d_arc < 2 * gap_floor + blunt:
                    continue
            elif (min(ci, oc), max(ci, oc)) in joined:
                continue  # the two shapes already meet: this is their crotch
            d, q = seg_dist(a, c2.pts[si], c2.pts[(si + 1) % len(c2.pts)])
            if best is None or d < best[0]:
                best = (d, q, oc)
        if best and touch < best[0] < gap_floor - touch:
            kind = "point" if t["convex"] else "paper wedge"
            near_hits.append((a, t["angle"], kind, best[0], best[1], contours[best[2]].label))
            reported.append(a)

    # -- near-align: a point that stops just short of an edge's line ------
    # Lines come from the point's own element: across separate shapes the
    # same near miss is a near-touch or a gap, measured above.
    lines = []  # (element, axis, coord, extent lo, extent hi, what)
    for c in contours:
        bx0, by0, bx1, by1 = c.bbox
        for axis, coord, k in (("y", by0, 1), ("y", by1, 1), ("x", bx0, 0), ("x", bx1, 0)):
            ext = [q[1 - k] for q in c.pts if abs(q[k] - coord) <= touch]
            side_name = {("y", by0): "top", ("y", by1): "bottom",
                         ("x", bx0): "left", ("x", bx1): "right"}[(axis, coord)]
            lines.append((c.elem, axis, coord, min(ext), max(ext), f"{side_name} of {c.label}"))
        for ni, pi in enumerate(c.node_idx):
            if c.segkinds[ni][0] != "L":
                continue
            p, q = c.pts[pi], c.pts[c.node_idx[(ni + 1) % len(c.node_idx)]]
            if math.dist(p, q) < gap_floor / 2:
                continue
            if abs(p[1] - q[1]) < 1e-6:
                lines.append((c.elem, "y", p[1], min(p[0], q[0]), max(p[0], q[0]), f"edge of {c.label}"))
            elif abs(p[0] - q[0]) < 1e-6:
                lines.append((c.elem, "x", p[0], min(p[1], q[1]), max(p[1], q[1]), f"edge of {c.label}"))
    for ci, t in tips_all:
        if t["angle"] >= ALIGN_TIP_DEG:
            continue
        a = t["apex"]
        u = (-t["bisector"][0], -t["bisector"][1])  # direction the point points
        best = None
        for elem, axis, coord, lo, hi, what in lines:
            if elem != contours[ci].elem:
                continue
            if axis == "y":
                along, pos, lat = u[1], a[1], a[0]
            else:
                along, pos, lat = u[0], a[0], a[1]
            if abs(along) < math.cos(math.radians(45)):
                continue
            delta = coord - pos
            if delta * along <= 0 or not (touch * 2 <= abs(delta) < gap_floor / 2):
                continue
            lateral = max(lo - lat, 0, lat - hi)
            if lateral > side / 4:
                continue
            if best is None or abs(delta) < best[0]:
                best = (abs(delta), what, axis, coord)
        if best:
            align_hits.append((a, t["angle"], best))

    # -- paper gaps between separate contours: gap-floor, and the gap list --
    paper_gaps, seen = [], set()
    for key, (d, p, q, pi) in closest.items():
        if d <= touch:
            continue  # touching or crossing: one shape, or a seam
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if ink_at(mid, elements):
            continue  # ink between: a neck, not a gap
        sig = (round(d, 1), round(mid[0]), round(mid[1]))
        if sig in seen:
            continue  # two contours of one ring facing the same neighbour
        seen.add(sig)
        # A gap is a channel when the two edges run on together, within 10 %
        # of the gap, for at least the gap's own width; where two corners
        # merely face each other the distance is incidental, not a gap to match.
        if d <= side / 8 and channel_run(contours[key[0]], pi, contours[key[1]], d) >= d:
            paper_gaps.append(d)
        if d >= gap_floor - touch:
            continue
        if any(math.dist(mid, r) < gap_floor * 1.5 or math.dist(p, r) < gap_floor * 1.5
               or math.dist(q, r) < gap_floor * 1.5 for r in reported):
            continue  # already a near-touch
        gap_hits.append((d, p, q, contours[key[0]].label, contours[key[1]].label))

    for t in sharp_hits:
        rows.append(("WARN", "sharp-corner",
                     f"{t['angle']:.0f} deg point at {fmt(t['apex'])}, not blunted to "
                     f"{blunt:.1f} (1/64 of the mark): blunt it or cut it, unless the point is the idea"))
    for apex, wdt, depth in notch_hits:
        rows.append(("WARN", "notch",
                     f"cut at {fmt(apex)} is {wdt:.1f} wide, {depth:.1f} deep (floor {notch_floor:.1f}, "
                     "1/32 of the mark): unreadable at 64 px, a defect at 512. Remove it or make it a feature"))
    for a, ang, kind, d, q, other in near_hits:
        rows.append(("WARN", "near-touch",
                     f"{ang:.0f} deg {kind} at {fmt(a)} stops {d:.1f} from {other} at {fmt(q)} "
                     f"(gap floor {gap_floor:.1f}): make it touch or open the gap"))
    for a, ang, (delta, what, axis, coord) in align_hits:
        rows.append(("WARN", "near-align",
                     f"{ang:.0f} deg point at {fmt(a)} stops {delta:.1f} short of {axis}={coord:.1f} "
                     f"({what}): align it or move it clearly away"))
    for d, p, q, la, lb in sorted(gap_hits):
        rows.append(("WARN", "gap-floor",
                     f"paper gap {d:.1f} between {la} {fmt(p)} and {lb} {fmt(q)} is under the gap floor "
                     f"{gap_floor:.1f} (1/16 of the mark's width): it closes at 16 px"))
    for p, ang in kink_hits:
        rows.append(("WARN", "kink",
                     f"{ang:.1f} deg change of direction at {fmt(p)}: make the join smooth or a real corner"))

    # -- corner mix ---------------------------------------------------------
    needles = len(sharp_hits)
    families = cluster([r for r, _ in radii])
    ratios = cluster([r / s for r, s in radii if s > 0])
    msg = (f"{pointed} pointed corner(s) under 80 deg ({needles} needle), {square} square-ish, "
           f"{len(radii)} rounded with {len(families)} radius value(s)"
           + (f" {', '.join(f'{r:.1f}' for r in families)}" if families else ""))
    mixed = []
    if pointed and radii:
        mixed.append("pointed corners beside rounded ones")
    if len(families) > 2 and len(ratios) > 2:
        mixed.append("more than two radii, not one proportion of their shapes")
    if mixed:
        rows.append(("WARN", "corner-mix", msg + ": " + "; ".join(mixed)
                     + ". One terminal language for the mark, or two with a reason (craft.md §7)"))
    else:
        extra = (" (one proportion of their shapes)" if len(families) > 2 and len(ratios) <= 2 else "")
        rows.append(("INFO", "corner-mix", msg + extra))

    # -- near-equal: two values of one kind that differ by 10-25 % ----------
    for what, values in (("gaps", paper_gaps), ("corner radii", [r for r, _ in radii]),
                         ("stroke widths", skipped.get("stroke_widths", []))):
        pair = near_equal(values)
        if pair:
            rows.append(("WARN", "near-equal",
                         f"{what} {pair[0]:.1f} and {pair[1]:.1f} differ by "
                         f"{(1 - pair[0] / pair[1]) * 100:.0f}%: equal where they mean equal, "
                         "clearly different (25%+) where they mean different (craft.md §4)"))

    # -- snap: straight edges a few degrees off a 15-degree step --------------
    off = []
    for c in contours:
        for ni, pi in enumerate(c.node_idx):
            if c.segkinds[ni][0] != "L":
                continue
            p, q = c.pts[pi], c.pts[c.node_idx[(ni + 1) % len(c.node_idx)]]
            if math.dist(p, q) < gap_floor:
                continue
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if ink_at(mid, elements, exclude=c.elem):
                continue
            ang = math.degrees(math.atan2(-(q[1] - p[1]), q[0] - p[0])) % 180
            dev = ang - SNAP_STEP_DEG * round(ang / SNAP_STEP_DEG)
            if SNAP_MIN_DEG <= abs(dev) <= SNAP_MAX_DEG:
                off.append((p, q, ang, dev))
    if off:
        ex = "; ".join(f"{fmt(p)}-{fmt(q)} at {a:.1f} deg" for p, q, a, _ in off[:4])
        rows.append(("INFO", "snap",
                     f"{len(off)} straight edge(s) {SNAP_MIN_DEG:g}-{SNAP_MAX_DEG:g} deg off a "
                     f"{SNAP_STEP_DEG:g}-degree step: {ex}. Snap them unless the angle is meant"))

    # -- near-symmetry: almost a mirror image reads as a mistake -------------
    for axis, mis in symmetry(elements, (x0, y0, x1, y1)):
        if mis is None:
            continue
        name = "left-right" if axis == "x" else "top-bottom"
        msg = f"{name} mirror mismatch {mis * 100:.2f}% of the ink"
        if SYM_MIN < mis < SYM_MAX:
            rows.append(("WARN", "near-symmetry", msg + ": make it exactly symmetric or "
                         "clearly asymmetric"))
        elif mis <= SYM_MIN:
            rows.append(("INFO", "near-symmetry", msg + " (symmetric)"))

    # -- centroid ----------------------------------------------------------------
    if vb and not skipped.get("glyph") and not skipped.get("stroke") \
            and not skipped.get("outside_icon"):
        cx, cy, area = centroid(elements, vb)
        if area > 0:
            vside = max(vb[2], vb[3])
            dx = (cx - (vb[0] + vb[2] / 2)) / vside
            dy = (cy - (vb[1] + vb[3] / 2)) / vside
            off = math.hypot(dx, dy)
            msg = (f"ink centroid ({cx:.1f},{cy:.1f}) is {off * 100:.1f}% of the side from the "
                   f"viewBox centre (dx {dx * 100:+.1f}%, dy {dy * 100:+.1f}%)")
            # A symmetric mark is centred by its box, so a top- or bottom-heavy one is
            # off by its own shape: this is a question for the eye, never a gate.
            if off > CENTROID_WARN:
                msg += "; for an asymmetric mark, check by eye that it does not sit off-centre"
            rows.append(("INFO", "centroid-offset", msg))
    return rows



def channel_run(c1, i, c2, d):
    """Arc length of c1 around point i that stays within 1.1 d of c2."""
    n = len(c1.pts)
    run = 0.0
    for direction in (-1, 1):
        j = i
        for _ in range(n):
            k = (j + direction) % n
            p = c1.pts[k]
            m = min(seg_dist(p, c2.pts[t], c2.pts[(t + 1) % len(c2.pts)])[0]
                    for t in range(len(c2.pts)))
            if m > 1.1 * d:
                break
            run += math.dist(c1.pts[j], p)
            j = k
            if run > 4 * d:
                return run
    return run


def near_equal(values):
    """The closest pair of distinct values whose ratio lies in NEAR_EQUAL."""
    vals = cluster(values, tol=0.03)
    best = None
    for i, a in enumerate(vals):
        for b in vals[i + 1:]:
            r = a / b if b else 0
            if NEAR_EQUAL[0] <= r <= NEAR_EQUAL[1] and (best is None or r > best[2]):
                best = (a, b, r)
    return best


def row_spans(elements, y):
    """Merged ink spans of all fills along the horizontal line y."""
    spans = []
    for el in elements:
        xs = []
        for c in el.contours:
            p = c.pts
            n = len(p)
            for i in range(n):
                (xa, ya), (xb, yb) = p[i], p[(i + 1) % n]
                if ya <= y < yb or yb <= y < ya:
                    xs.append((xa + (y - ya) * (xb - xa) / (yb - ya), 1 if yb > ya else -1))
        xs.sort()
        w = 0
        start = None
        for x, dirn in xs:
            before = (w % 2 == 1) if el.evenodd else (w != 0)
            w += dirn
            after = (w % 2 == 1) if el.evenodd else (w != 0)
            if not before and after:
                start = x
            elif before and not after and start is not None:
                spans.append((start, x))
    if not spans:
        return []
    spans.sort()
    merged = [list(spans[0])]
    for a, b in spans[1:]:
        if a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def symmetry(elements, bbox, n=512):
    """Mirror mismatch (XOR over ink) about the mark's own centre lines,
    on an n x n sample grid whose cell centres are symmetric about them."""
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return [("x", None), ("y", None)]
    rows = []
    for r in range(n):
        y = y0 + (r + 0.5) * h / n
        bits = 0
        for a, b in row_spans(elements, y):
            c0 = max(0, math.ceil((a - x0) * n / w - 0.5))
            c1 = min(n - 1, math.floor((b - x0) * n / w - 0.5))
            if c1 >= c0:
                bits |= ((1 << (c1 - c0 + 1)) - 1) << c0
        rows.append(bits)
    ink = sum(bin(b).count("1") for b in rows)
    if not ink:
        return [("x", None), ("y", None)]
    fmtn = "0%db" % n
    lr = sum(bin(b ^ int(format(b, fmtn)[::-1], 2)).count("1") for b in rows)
    tb = sum(bin(rows[i] ^ rows[n - 1 - i]).count("1") for i in range(n))
    # every differing cell is counted from both sides: halve it
    return [("x", lr / 2 / ink), ("y", tb / 2 / ink)]


NAMED = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
         "green": (0, 128, 0), "blue": (0, 0, 255)}


def parse_colour(text):
    t = (text or "").strip().lower()
    if t.startswith("#"):
        h = t[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6 and all(ch in "0123456789abcdef" for ch in h):
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        return None
    m = re.match(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", t)
    if m:
        return tuple(int(v) for v in m.groups())
    return NAMED.get(t)


def lab(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(float(v)) for v in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))


def fill_rows(root, palette):
    """Distinct fills; near-duplicates and, with a palette, fills outside it."""
    fills = {}
    for el in root.iter():
        if local(el.tag) not in ("path", "rect", "circle", "ellipse", "polygon", "polyline"):
            continue
        f = style_prop(el, "fill") or el.attrib.get("_inherited_fill", "black")
        rgb = parse_colour(f)
        if rgb:
            fills.setdefault(rgb, f.strip())
    rows = []
    if not fills:
        return rows
    names = sorted(fills.values(), key=str.lower)
    rows.append(("INFO", "fills", f"{len(fills)} fill colour(s): {', '.join(names)}"))
    keys = list(fills)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            de = math.dist(lab(a), lab(b))
            if 0 < de < NEAR_FILL_DE:
                rows.append(("WARN", "near-duplicate-fill",
                             f"{fills[a]} and {fills[b]} are {de:.1f} apart (CIE76): one colour "
                             "drifted between parts. Use one value"))
    if palette:
        for k in keys:
            if min(math.dist(lab(k), lab(p)) for p in palette) > 0.5:
                rows.append(("WARN", "off-palette", f"fill {fills[k]} is not in the palette"))
    return rows


def cluster(values, tol=0.1):
    out = []
    for v in sorted(values):
        if out and abs(v - out[-1]) <= tol * max(v, out[-1]):
            continue
        out.append(v)
    return out


def centroid(elements, vb, rows=400):
    """Area centroid of the union of all fills, by scanlines."""
    y0, h = vb[1], vb[3]
    sx = sy = area = 0.0
    dy = h / rows
    for r in range(rows):
        y = y0 + (r + 0.5) * dy
        for a, b in row_spans(elements, y):
            L = b - a
            area += L * dy
            sx += (a + b) / 2 * L * dy
            sy += y * L * dy
    if area == 0:
        return 0.0, 0.0, 0.0
    return sx / area, sy / area, area


def analyse(path, include_glyphs=False, palette=None, whole_file=False):
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        return [("ERROR", "unreadable", str(exc))]
    return analyse_root(root, include_glyphs, palette, whole_file)


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg", nargs="+")
    ap.add_argument("--glyphs", action="store_true",
                    help="measure glyph-* letter paths too (skipped by default)")
    ap.add_argument("--all", action="store_true", dest="whole_file",
                    help='measure every shape, not only <g id="icon"> when there is one')
    ap.add_argument("--palette", default="",
                    help="comma-separated brand colours; a fill outside them is WARN off-palette")
    args = ap.parse_args()
    palette = [c for c in (parse_colour(x) for x in args.palette.split(",") if x.strip()) if c]
    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    for path in args.svg:
        print(f"\n=== {path} ===")
        rows = analyse(path, args.glyphs, palette, args.whole_file)
        for lvl, code, msg in sorted(rows, key=lambda r: order[r[0]]):
            print(f"  {lvl:<5} {code:<18} {msg}")
    print()


if __name__ == "__main__":
    main()
