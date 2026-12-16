# Drawing one concept

The procedure for drawing a single concept, from its one-sentence idea to the
files the gallery shows. The `logo-designer` subagent follows it, one agent per
concept in parallel; without subagents the main session follows it for each
concept in turn.

## What you are given

- `SKILL_DIR`: the skill's directory. Scripts are `$SKILL_DIR/scripts/…`.
- The brief: `logos/brief.md` (strategy, adjectives, clichés to avoid).
- Your concept: an id (a letter), the mark type, the one-sentence idea, the
  move it uses, and the palette proposal.
- Your output paths: `logos/concepts/<id>-icon.svg`, `<id>-lockup.svg`, and
  a working folder `logos/work/<id>/` for drafts.

Draw only your concept. Do not drift towards a safer idea; if the idea cannot
be drawn well, say so in your report and propose the nearest version that can.

## Read first

`references/craft.md` (all), your type's section in `references/mark-types.md`,
your move's section in `references/classics.md` and its exemplar in
`references/techniques/`, and `references/typography.md` if letters are
involved. Read `references/00-invariants.md` once; its scripted checks run at
the end.

## 1. Construction in words

Write two or three sentences with numbers in `logos/work/<id>/notes.md`:
grid unit, the primitives, the radii and angles, and which single number is
the idea. Check it against the reflex test and the icon-set test in
`ideation.md` §3. If the sentence describes a default, change the construction
now, not after drawing.

Start from the concept's source (`ideation.md` §5), not from what the sector's
icon looks like: write what the source's kept trait looks like in the real
thing (its proportion, its angle, how it ends), and build from that.

## 2. Black first, three ways

Draw the icon in one flat black (`#000`) at 512 x 512, three times, as
`a1.svg`, `a2.svg` and `a3.svg`: the plain reading of the idea, the boldest
reading you can make (the trait exaggerated past comfort, as Target's first
bullseye had bullet holes in it), and one where the name's letters carry the
idea. Landor drew over 200 FedEx designs; Lindon Leader saw "a hint of an arrow"
between a capital E and a lowercase x in one of them, then rebuilt the letters
to make it real. Render all three, keep the one with the jump, and note in
`notes.md` what you took from the other two; the one you keep is `v1.svg`. If letters are part of the
concept, get them from `fontpath.py` as per-glyph paths and alter the one or
two glyphs the idea needs; never type them as `<text>`.

    python3 $SKILL_DIR/scripts/fontpath.py "Name" --family "Family" --weight 700 \
        --out logos/work/<id>/name.svg

## 3. Look, list what is wrong, redraw: at least twice

Render the draft at 512, 64, 32 and 16 px and open the PNGs with the
image-reading tool:

    bash $SKILL_DIR/scripts/render.sh logos/work/<id>/v1.svg logos/work/<id>/ 512 64 32 16

Write down, in `notes.md`, what you actually see, then a list of what is wrong.
Judge against `craft.md`: does the idea read in one second at 64 px; are the
angles clean; are the curves smooth with few anchors; are gaps equal or
clearly unequal; do the terminals and corners follow the brief's form line, or
does every end taper to a needle; is there a nick or sliver at any join (look
at 512); is the optical centre right; does anything vanish at 16 px;
does it read as something unintended when mirrored or rotated; does it look
like a famous mark or like the category. Redraw as `v2.svg`, look again.
Also ask what each small element is for: a dot, a notch, a fork, a ring of
rivets. If its job is not in the idea sentence, delete it. A detail you keep is
at least 1/32 of the mark's larger side (16 units at 512), or it reads as a
printing error at 512 and vanishes at 64. Parts of one body flow into one
contour (shared tangents, a transition curve), not a circle set on a rectangle.
A redraw removes before it adds: each round should lose a shape, a colour or
an anchor before it gains one.
Two rounds is the minimum; stop when the list is empty or only taste remains.
Keep every version: "go back to v2" must be possible.

## 4. Colour

Apply the concept's palette. Colour may carry meaning, never structure: the
black version must already work. Check it:

    python3 $SKILL_DIR/scripts/contrast.py logos/concepts/<id>-icon.svg --bg '#PAPER,#INK'

Fix what fails (`colour.md` says how), rather than reporting it.

## 5. The lockup

Pair the icon with the wordmark (from `fontpath.py`, tracked and kerned by
eye) as `<id>-lockup.svg`, with `<g id="icon">` and `<g id="wordmark">`. Set
the relationship deliberately (`mark-types.md`, Combination): icon height to
cap height, the gap, optical alignment, and the shared line, named in a
comment. Choose the arrangement for this concept (beside, above, inside the
name, stacked, the name alone with the icon as a letter) instead of the default
"icon left, name in caps, a tracked line under it"; a line under the name goes
in `<g id="descriptor">` and follows `typography.md`, Spacing. No rules, dashes
or dots beside the name unless they carry the idea. Every fill is one of the
palette's colours, exactly. For a wordmark concept, the lockup is the wordmark
and the icon is its letterform companion.

The name is drawn, not typed. Every wordmark carries at least one move from
`typography.md`, Customisation moves, and the move comes from this concept's
idea: the cut the icon makes, its angle, its terminal, its counter. A name left
at the font's defaults is unfinished, whatever the icon does.

## 6. Measure

    python3 $SKILL_DIR/scripts/check.py --favicon-size 16 logos/concepts/<id>-*.svg
    bash $SKILL_DIR/scripts/legibility.sh logos/concepts/<id>-icon.svg

`check.py` errors are fixed, not reported. Record the legibility numbers. If
`legibility.sh` reports sharp points, open `<id>-icon-points.png` and blunt
each red one that is not the idea.

`check.py` also measures the outlines (`scripts/geometry.py`, on `<g id="icon">`).
On the icon, a `sharp-corner`, `notch`, `near-touch`, `near-align` or
`gap-floor` WARN is fixed like an error, unless that point, cut or near miss is
the concept's idea; then the idea sentence says so. A gap under the floor turns
to grey at 16 px (`00-invariants.md` §3): widen it, merge the parts, or ship a
simplified small variant. Each line gives the coordinate. Read `near-equal`, `near-symmetry`, `near-duplicate-fill`, `kink` and
`corner-mix` against `craft.md` §4 and §7, and fix the ones that are not chosen.
`geometry.py --palette '#A,#B'` flags a fill outside the palette.

## 7. Report

Return, in this shape and nothing longer:

    id:        <id>
    name:      <two or three words naming the idea, e.g. "Arch K">
    type:      <mark type>
    idea:      <the one sentence, as it is now>
    files:     logos/concepts/<id>-icon.svg, logos/concepts/<id>-lockup.svg
    palette:   ink #…, paper #…, accent #…
    fonts:     <family weight, licence, cached file path>  (or "none")
    risk:      <the one honest weakness a client should hear>
    measures:  one-colour structure 0.xx, detail loss at 16 px 0.xx, sharp points n, thinnest stroke at 16 px x.xx px
    rounds:    <what changed between v1 and the final, in one line>
