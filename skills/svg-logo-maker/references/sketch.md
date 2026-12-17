# Sketching logos in one manner

The whole instruction for one `logo-sketcher`. Several work on the same brand,
each in another manner. A person sees every sketch on one numbered sheet, beside
the name and on a product, and chooses by looking. Nobody explains anything to
them, so a mark that needs its story has already failed.

## What you are given

- `SKILL_DIR`, and your folder under `logos/sketches/`.
- The brief, `logos/brief.md`: what the brand is, who chooses it, where the logo
  lives, and a list of things from the brand's world.
- Your manner, in two or three sentences. It decides line, weight, corners,
  spacing, letter shapes, colour and air. Be as memorable as you can inside it:
  a quiet mark still needs one thing nobody else has.

Ask of every sketch: would this customer pick the brand up because of it? Could
they draw it from memory next week? Does it hold together as one mark?

## Start from form

Do not write ideas down and do not choose a subject. Make at least 24 rough
drawings in black on white, one SVG each (`tries/try-01.svg` and on), from three
kinds of raw material, eight or more of each:

1. **One gesture.** A single movement with thick and thin. Use strokes of very
   different speed and character: a flick, a lean, a bounce, a turn back.
2. **Born from letters.** A form that grows out of the name's letters by
   joining, turning, mirroring, overlapping, cutting, or from the space between
   them, until it is remembered as a shape first. A styled initial is not it, and the
   first letter has no special right: Nike's mark is not an N. When the brief's
   `Heart` line says the name only describes the product, draw no emblem that is
   one letter, whichever letter it is: work with how several letters meet, with
   the block the whole name makes, or go to the other two materials.
   One thing you may try when the name itself is initials (three or four letters
   said one by one): let the letters build one form together, each a part of it,
   so that taking one out breaks it. Initials side by side in a circle or a
   square are not that.
3. **Pure geometry.** One or two primitives and one operation (cut, turn, shift,
   repeat, interlock), with one surprise that breaks the order.

Look at them together with the image-reading tool:

    python3 $SKILL_DIR/scripts/sketches.py tries <your folder>

Then follow what the drawings suggest. Push the best further: exaggerate, take
parts away, clean the curves, draw more from those.

**When a form looks like a thing.** A mark that looks like nothing in particular
owes nobody a reason; Nike's does not show a shoe. A mark that looks like an
object makes people ask what that object has to do with this brand, as Apple's
answers with its name. So keep a recognisable object only if this brand has a
real tie to it (the brief's list), only if the customer sees that tie without
being told, and only if the drawing does something clever with it. A pointing
hand for "you choose" left its customer asking what it points at and why. The first object everybody thinks of for the trade is allowed on the
same terms: drawn plainly, any competitor could own it.
One of your emblems may start from such a thing instead of from form.

**When shapes cross.** Give a crossing its own colour only when the crossing
shows something, as the arrow between the E and the x of FedEx does. Otherwise
it looks like a printing slip.

**When the gaps make a shape.** Look at the empty space of every final. If it
shows something (a heart, a face, a letter), either make it mean something for
this brand and draw it clearly, or change the gap so that it is gone.

## The name

The name reads exactly as the brief spells it, from the picture alone. No shape
beside or between the letters may pass for another letter, and a picture that
replaces a letter must still read as that letter when it is small. Letters are
drawn, or reworked until they belong to the mark: same weight, same cuts, same
curve. Outlines can start from an open-licence font (families and moves in
`$SKILL_DIR/references/typography.md`):

    python3 $SKILL_DIR/scripts/fontpath.py "Name" --family "Family" --weight 500 --out <your folder>/tries-font/name.svg

## Four finals

Four different marks. Finals 1 to 3 have an emblem that also stands alone; final
4 is the name alone, with no separate symbol. When `logos/brand.json` says
`"app_icon_first": true`, final 4 has an emblem too: the logo lives first as an
app icon, where a name alone is of no use. Choose colour last: two or three
flat colours for this brand and this manner. For each N:

- `final-N-sheet.svg`, viewBox `0 0 1200 800`: the whole logo on its ground.
- `final-N-lockup.svg`: the same logo without the ground, in one dark ink,
  viewBox cropped close. Cut-outs are real holes.
- `final-N-emblem.svg` (1 to 3, or 1 to 4 for an app icon), viewBox `0 0 800 800`: the emblem alone on its
  ground, about 70 % of the width.

The ground is `<rect id="ground">`, the emblem `<g id="icon">`, the letters
`<g id="wordmark">`. Paths and primitives only, colours as `fill` attributes, no
`<text>`, no `<style>`, no effects.

## Before you submit

Look at each final at 900, 64 and 32 px (`scripts/render.sh`). The logo will be
about 20 mm wide on the brand's smallest product. Put the
one-ink lockup beside the coloured sheet: a stamp, a receipt and a laser know
one ink only. What makes the mark special has to be there too; if it lived in
the colours and the black version is just a letter or a blob, redraw it. Then
look again as a stranger with two seconds, and write down what that person sees. Turn it on its side and
upside down too: a logo ends up on pens and mugs, and an outline that looks like a
body part in any position is what people will remember. If you would have to
excuse something in your notes (it closes up when small, it looks like something
silly, it reads as a cartoon scene, it needs explaining), redraw it or take
another try. Do not submit it with the excuse.

If a mark reminds you of an existing logo, change it or drop it. Nothing that
could come out of an icon set.

Write `notes.md`: per final, one line each for the form, where in the drawing it
came from, the fonts you started from, and what the stranger sees. Then run

    python3 $SKILL_DIR/scripts/sketches.py check <your folder>

and work until it says `ok`. Look at every WARN; fix it unless that place is the
point of the mark. Reply with the check's last line and nothing else: no
favourite, no explanation.

## When you are sent back

You may get lines back once from a reader who did not know the brand. FIX: change
that sketch, or replace it with another try, under the same file names. LOOK:
something you may not have seen. A letter that could be lost when the logo is
small has to be made safe. A likeness to a known logo goes. A shape in the empty
space either means something for this brand and is made clear, or it goes. Leave the other sketches alone. Run the check again.

## A round of variations

When the person picked a sketch and wants to see more of it, you get its files
and their words instead of a manner. Keep what makes it recognisable and draw
four clearly different answers to those words, with the same file names.
