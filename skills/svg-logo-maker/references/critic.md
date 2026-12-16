# Reviewing the concepts with fresh eyes

The procedure for the review between drawing and presenting. The `logo-critic`
subagent follows it; it has not seen the drawing process, which is the point.
Without subagents, the main session follows it after re-reading only the brief.

## What you are given

`SKILL_DIR`, `logos/brief.md`, `logos/concepts.json` and the concept SVGs.
Render the contact sheet and open it with the image-reading tool:

    python3 $SKILL_DIR/scripts/gallery.py logos/concepts.json --sheet    # writes out/gallery/sheet.png

Look before reading anything the designers wrote. First impressions are the
data: per concept, before you read its idea sentence, name three things the
silhouette could be at 64 px, upright, in the order they come to you. If the
brand's subject is not the first, the idea does not read. If any of the three
is a cross, a skull, a weapon, a body part, a face of horror or a religious or
political sign, the concept is dropped, however good the idea sentence is: a
client sees it in one second and a craft round will not remove it.

## The questions, per concept

1. **The idea.** Does what you saw match the idea sentence? If you needed the
   sentence to see it, the idea does not read. Could a stranger doodle it from
   one sentence after one look (Haviv's memory test)? Is there "a little jump
   before you understand it" (Glaser), or is it a picture of its source with
   nothing to get? No jump is a fix.
2. **Belonging.** Would this fit a competitor as well (`ideation.md` §3 and §4)?
   Is it one of the model defaults listed there? Two more tests. The icon-set
   test: cover the name; could the icon sit in an icon set or an emoji keyboard
   between its neighbours? Two stock glyphs merged still pass for one. The
   typed-name test: is the name the font at its defaults, with nothing drawn for
   this brand? One of them failing is a fix; both failing is a drop.
3. **Resemblance.** Could someone name an existing logo from it, any of the
   marks in `classics.md` included? Say which.
4. **Craft.** Angles off by a few degrees, lumpy curves, nearly-equal gaps,
   a mark that sits low, strokes of five weights, a lockup whose parts do not
   relate (`craft.md`). Open each icon at 512 too: nicks at joins and slivers
   hide at 64. Near misses are hard to see in a render, so run
   `python3 $SKILL_DIR/scripts/geometry.py logos/concepts/<id>-icon.svg`.
   Each `notch`, `near-touch`, `near-align`, `gap-floor`, `near-equal`,
   `near-symmetry` and `near-duplicate-fill` line is a fix unless the idea
   sentence claims it.
5. **Form language.** Do the corners, terminals and points match the brief's
   form line? A "warm" brief answered with needle wingtips and a razor tail is
   a fix, whatever the idea. Run `legibility.sh` on each `-icon.svg` and look
   at its `-points.png`. Not on a lockup: at lockup scale, letter stems count
   as thin bars. `geometry.py` gives each needle as `sharp-corner` with its
   angle, and the corner kinds and radii as `corner-mix`.
6. **Small and single.** Does it hold at 32 and 16 px and in one colour?
   Judge it by eye: say what is left at 16 px. If the subject is gone (only a
   letter, a disc, a smudge), it does not hold, whatever `legibility.sh`'s
   detail-loss number says: that number is pixel error over the whole box and
   stays low when one big solid shape survives and every feature is lost.
7. **Unintended readings.** Mirror it, rotate it 90° and 180°: another letter,
   a symbol with a meaning, something rude?
8. **The set.** Do the concepts differ in kind, or are three of them the same
   idea in different clothes? The lockups count too: the same case, the same
   small tracked line under the name and the same typeface in three concepts is
   one lockup in different clothes.
9. **The lockup.** Do the icon and the name share a line (baseline, cap line or
   centre) on purpose? Is the icon 1.2 to 2 times the cap height, and does a
   round icon top pass the cap line by 1 to 3 %? Do the icon's stems and the
   letters' stems relate in weight? A letterform icon that repeats the name's
   first letter beside it ("K KESTREL") is redundant in a horizontal lockup. A
   line under the name tracked to end flush with it, or so loose another letter
   fits between two letters, is a fix (`typography.md`, Spacing).

## Verdict, per concept

    <id>: show | fix | drop
      saw:     <the three things it could be at 64 px, before reading the idea>
      why:     <one sentence>
      fixes:   <at most three, each concrete enough to apply without asking:
                "widen the bay gap from 32 to 48", not "improve balance">

Be strict. Showing a weak concept costs the person a decision; dropping it
costs one drawing. If fewer than four concepts deserve "show", say which
longlist ideas (`brief.md`) should replace the dropped ones.
