# Craft: turning a chosen sketch into a logo

Read when the person has picked a sketch, and again while refining it. The
sketch was chosen for its form, so the work here is to make that form exact,
not to improve on it: put the clean version beside the sketch, and if it lost
what made it alive, the sketch was right. The rules every mark must pass, with
their checks, are in `00-invariants.md`.

## Contents

1. Find the construction in the sketch
2. Writing the SVG
3. Optical corrections
4. Weight, balance and rhythm
5. Negative space and compound paths
6. Strokes and fills
7. Points, terminals and corners
8. The lockup
9. Look at it

---

## 1. Find the construction in the sketch

Say in one or two sentences with numbers what the sketch already is: "a disc,
r=168, cut once at 30°; the lower part is shifted by 48." That tells which
irregularities are the idea and which are accidents. Pick a unit (8 or 16 in a
512 viewBox), bring the accidents onto it, and keep radii and angles to a small
set. An element at 43° looks like a mistake; at 45° it looks placed. Leave a
drawn, hand-cut irregularity alone when the manner asks for it, but make it
clearly intended. A construction drawing with forty circles is a presentation
trick, not rigour.

## 2. Writing the SVG

- Root: `viewBox` only, no width or height. 512 x 512 for symbols; lockups keep
  a fixed height and let the width follow.
- Group by role: `<g id="icon">`, `<g id="wordmark">`. Iteration, icon
  extraction and every later script depend on these ids.
- Primitives where they are exact (`circle`, `rect`, `polygon`), `<path>` for
  everything else. Use `A` arcs for circular geometry: radii stay consistent
  and checkable. Use cubic Béziers for organic curves, anchors at the extremes
  (top, bottom, left, right) with handles horizontal or vertical there; a
  quarter circle's handle is 0.5523 of the radius.
- Few anchors. Every extra point is a chance for a wobble.
- One or two decimals at most. `127.99999` hides a misalignment.
- Colours as `fill` attributes, not `<style>` blocks: some tools drop styles.
- No `<text>` in anything that is shown or shipped: letters come from
  `fontpath.py` as paths. No filters, no embedded images, no external refs.
- A comment beside each element says why it is there and which number is the
  idea: `<!-- 48 gap: the bay; below 40 it closes at 16 px -->`.

## 3. Optical corrections

The eye does not measure. These are where a mark goes from correct to right.

**Overshoot.** Round and pointed shapes look smaller than flat ones of the
same height. Let curves pass the baseline and cap line by 1 to 3 % of the
height, points by 3 to 6 %. An O beside an H needs it; so does a circle beside
a square in a mark.

**Same apparent size.** A circle, a square and a triangle with one bounding box
do not look the same size: the circle needs to be slightly larger than the
square, the triangle larger still.

**Horizontals look heavier.** A horizontal stroke reads thicker than a vertical
of the same width. Thin horizontals by 5 to 10 %. Where strokes meet at an
acute angle, thin them near the joint so the junction does not blot at small
sizes.

**The bone effect.** Where a straight side meets an arc tangentially (capsules,
rounded rectangles), the straight part seems to pinch. On a prominent corner,
replace the plain arc with a continuous-curvature corner: start the curve about
1.3 times the corner size before the corner, handles about 0.6 of it.

**Irradiation.** Light on dark looks bolder than dark on light. The reversed
version wants strokes 2 to 5 % thinner, or it looks heavier than the positive.

**Optical centre.** A symmetric mark stays geometrically centred in its
square. An asymmetric shape (a play triangle, an arrow, a mark whose weight
sits low) is centred on its visual mass, not its bounding box. `geometry.py`
prints the ink centroid's offset as a hint; the eye decides.

## 4. Weight, balance and rhythm

- Two or three stroke weights in the whole mark, never five. Thick beside very
  thin reads as imbalance unless contrast is the idea.
- Gaps: equal where they mean equal, clearly unequal where they mean different.
  9 beside 11 reads as a mistake; 8 beside 16 reads as a decision.
- A footprint close to square is easiest to use; very tall or very wide symbols
  fight every container.
- Sharp reads assertive and technical, round reads friendly. A small radius
  often reads more premium than a pill. Mixing (a sharp outside, a soft inside)
  can say "secure but friendly" on purpose.
- Solid marks hold up at distance and small sizes; line marks look lighter and
  break first. If the mark exists both ways, choose the primary.
- Perfect symmetry is stable and often inert. One deliberate break keeps the
  eye moving.

## 5. Negative space and compound paths

- Outer contour and holes in one `<path>` with `fill-rule="evenodd"`, or holes
  wound the opposite way under the default rule.
- For a hidden figure, draw the negative shape first, then build the positive
  forms around it so the hidden shape is clean.
- Where two same-colour shapes touch, merge them into one path: no hairline
  seam on screen or in a cutter.
- Masks and clip paths are fine while exploring and are baked into paths before
  delivery.

## 6. Strokes and fills

Explore with strokes (`stroke-linecap="round"` is quick), deliver with fills.
`scripts/outline.sh` expands strokes and converts text when Inkscape is
present; otherwise construct the outlined geometry directly. A monoline mark
that must read at 24 px needs a stroke of at least 8 % of the mark's width.

## 7. Points, terminals and corners

A shape that tapers to nothing is the most common tell of a mark drawn by
coordinates: every wing, beak, leaf, flame and tail ends in a needle, because
two lines meeting at a point is the easiest thing to write. Large, needles read
aggressive and brittle; small, they turn to grey fuzz.

- Decide the terminal once, from the brief's form line, and use it everywhere:
  a round end (an arc whose radius is the stroke's half width), a flat cut
  perpendicular to the stroke, or a slanted cut at one angle from the set.
- A point sharper than about 40° stays only when it is deliberate. Blunt the rest:
  end the taper at a width of at least 1/64 of the mark (8 units in 512) and
  round or cut that end.
- One corner radius for the whole mark, or two with a reason. A soft wing
  beside a razor tail reads as two drawings.
- Nicks and slivers (a notch at a join, a hairline gap where two paths almost
  meet) are construction errors, not details. Look for them at 512 and above,
  where they are visible; at 64 they hide, and in print they return.

`legibility.sh` counts the needle points and thin bars and paints them red in
`<file>-points.png`, so the one to blunt is easy to find. `geometry.py`
measures the same rules on the outline. It gives the angle and coordinate of
each needle and the size of each notch. It also reports each near miss:
a point closer than the gap floor to another edge, or a few units short of
an edge's line.

## 8. The lockup

The symbol and the name are a pair. Decide the symbol's height against the cap
height (often 1.5 to 2 times), the gap (often the width of a counter or a stem)
and the line they share: base on baseline, top on cap line (a round top passes
it by 1 to 3 %), or both centred on the cap band. Align by eye, not by bounding
box, and name the shared line in a comment. Match the symbol's weight to the
letters' stems, or make it a clear multiple. When the symbol could be read as a
letter in front of the name, put it above. The name is drawn for this mark
(`typography.md`, Customisation moves); a font at its defaults beside a symbol
is unfinished. Each half also has to stand alone: the symbol is the avatar, the
name is the invoice header.

The smallest gap that must stay open is 1/16 of the mark's width, one device
pixel at 16 px. If the form needs a narrower one, ship a simplified small
variant as well.

## 9. Look at it

Drawing in SVG is drawing blind. After every change, render and look:

    bash ${CLAUDE_SKILL_DIR}/scripts/render.sh drawing.svg logos/work/<id>/ 512 64 32 16

then open the PNGs with the image-reading tool and describe what you see before
deciding anything. Look at it in black first (colour hides weak form), at 512
for nicks and needle points, at 32 and 16 px, and mirrored and rotated by 90°
(unintended readings appear there). Look at the empty space as well: a heart or
a face that nobody meant is a fault.

The ideas in §3 and §4 are standard practice in identity design; the way they
are phrased here owes a debt to kaankiziltug/logo-design-skill (MIT), credited
in NOTICE.md.
