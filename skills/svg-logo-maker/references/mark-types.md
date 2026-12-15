# Mark types

The kinds of mark a concept can be. The run explores several at once and the
person chooses by looking, so this file is for the designer: what each type
is good at, how to make it ownable, and how it fails. Construction detail that
holds for every type is in `craft.md`; the moves behind the strongest classic
marks are in `classics.md`.

| Type | What it is | Strong when | Fails as |
|---|---|---|---|
| Wordmark | the name, set and altered | the name is short, new and sayable | stock type at default tracking |
| Letterform | one letter as a symbol | the mark lives as an app icon or avatar | a letter in a box, the same as forty others |
| Monogram | two or three initials as one shape | the full name is long; initials are what people say | a knot where neither letter reads |
| Abstract | a form that depicts nothing | a clear idea (fit, flow, tension) with no object | a shape that means nothing even after explaining |
| Pictorial | a recognisable thing, simplified | the name or story holds a vivid, ownable image | clip art: the sector's object, drawn literally |
| Negative space | two figures sharing one edge | a pair of forms that genuinely belong together | forced, or only visible once explained |
| Emblem | type locked inside a badge | heritage, craft, membership, packaging | text so small it is texture |
| Mascot | a character with one expression | warmth, community, food, play | cute as the whole idea; dies at 32 px |
| Combination | a symbol and a wordmark as a pair | most new brands | two weak halves pretending to be one strong mark |

---

## Wordmark

The most under-used answer, because it is the least fun to make and the most
likely to be right for a young company with a short name.

**Start from a real typeface**, set as paths with `scripts/fontpath.py` (one
path per glyph, so one letter can be edited), never from letters improvised
out of rectangles. `typography.md` lists families by what they say.

**Then make one decision the typeface did not make**, at most two: a cut
counter, two letters joined, one terminal redrawn, a swapped glyph from a
stylistic set, a case mix. A single altered letter is a logotype; four altered
letters is a typeface you did not design.

**Track and kern it for display.** Default tracking is the single most common
tell of an unconsidered wordmark. Tighten as the size grows, and even out the
apparent space (area, not distance) in AV, LT, To, Ya, rn.

**Case is a decision.** All caps reads institutional, lowercase approachable,
mixed neutral; small caps exist and are almost never tried.

A wordmark is never the favicon. Seven letters in a 16 px cell is a grey bar:
pair it with a letterform or a symbol.

## Letterform

One letter carrying the whole identity, the standard answer to "we need
something square".

**The counter is the design.** The enclosed space of a, e, o, g, p, R, B is
where a letter becomes this brand's letter: enlarge it, open it, square it,
make it hold something. Leave it alone and it is a letter in a box.

**Rebuild the letter on the mark's grid.** Take the skeleton from a typeface,
then redraw stroke weights and terminals so it belongs to the identity.

**Skip the container unless the letter cannot hold a square area alone.** A
circle or rounded square guarantees a clean app icon and costs most of the
distinctiveness, because every app icon is already a rounded square.

Test the reading: rotated or mirrored letters stop being letters (b/d/p/q,
C/G, M/W, S/5, O/Q). Ask what letter it is at 32 px; a hesitation means it is a
shape, and a shape has to earn its meaning the hard way.

## Monogram

Two or three initials as one shape. One letter is usually stronger than two,
and two stronger than three: each extra letter costs legibility at small sizes
and buys little. Interlocking is a craft move with a narrow window; outside it
the result is a knot. The strongest monograms make a picture from the letters
(see `classics.md`, "A monogram that makes a picture").

## Abstract

A form that depicts nothing, carrying an idea: fit, flow, a turn, a tension, a
rhythm. It needs a sentence that a stranger would accept after hearing it
once ("two halves that only fit one way, because the product matches
records"). Without that sentence it is decoration. Build it from one
geometric move done with total confidence (`classics.md`, "One primitive")
rather than several moves done politely.

An abstract mark carries no meaning until people learn it. That is a cost a
small brand pays in exposure, so pair it with a strong wordmark.

## Pictorial

A thing everybody can name, simplified until it could be drawn from memory.
**Relevant, not literal**: the attitude of the brand, not its product. A dentist
does not need a tooth; a coffee roaster does not need a bean. When the name
itself is an object (Kestrel, Harbor, Anvil), that object is fair game, drawn
boldly, because the name already made it ownable.

Silhouette first: fill everything black and check that it still reads as the
thing. Two features carry recognition, three at most.

## Negative space

Two figures sharing one edge, so the eye finds the second inside the first.
The hardest type and the most rewarding. Design the negative shape first (the
arrow, the letter, the animal) and build the positive forms around it, so the
hidden form is clean. The pair must belong together conceptually; a hidden
shape that has nothing to do with the brand is a puzzle, not a logo. Gaps must
survive 16 px: the smallest at least 1/16 of the mark's width, one device pixel
at 16 px (`00-invariants.md` §3). A hidden shape that needs a narrower gap gets
the simplified small variant instead.

## Emblem

Type locked inside a shape: seals, crests, roundels, badges. Read from the
outside in: outer rule, a ring of type, an inner rule, the device. Keep to
three bands. Set the top arc of type along the outside of the curve and the
bottom arc along the inside so it reads upright; open the letter spacing on a
curve. The central device should be something you could draw from memory.

An emblem is a display mark. It ships with a reduced version (outer ring of
type dropped) and a device-only square for favicons, and the guidelines say
where each cuts over. Rules thinner than 8 units in a 512 viewBox die in print.

Banners, laurels and sunbursts are signifiers of craft, not evidence of it.

## Mascot

A character built from a few primitives: one creature, one expression, front
on. A drawn mascot with poses is an illustration commission and this skill
says so rather than faking one.

Silhouette first, then two features (ears and eyes, beak and eyes). The eyes
decide the character: solid dots read calm, a catchlight reads alert, a larger
eye reads younger. Round eyes with catchlights, a perfect-circle head and a
stuck-on hook beak make any animal cute and cartoonish; when the brief says
precise, alert or serious, cut the eye as a slot or a wedge of negative space
and build the head from the animal's own angles. Keep symmetry with one break:
a tilt, one different ear.
Flat fills only; separate the features with real gaps, not with colour, or the
one-colour version is a blob.

## Combination

A symbol and a wordmark designed as a pair from the start. Decide the
relationship: the symbol's height to the cap height (often the symbol spans
cap height plus descender, or 1.5 to 2 times cap height), the gap (often the
width of the wordmark's own counter or stem module), and the alignment (optical
centres, not bounding boxes). Name the shared line in the file: the icon's base
on the name's baseline, its top on the cap line (a round top passes it by 1 to
3 %), or both centred on the cap band. Match the icon's stem weight to the
letters' stems or make it a clear multiple. Ship the horizontal lockup, a
stacked lockup, the symbol alone and the wordmark alone.

Most brands end up here, which is exactly why each half has to stand alone:
the symbol is the favicon and the avatar, the wordmark is the invoice header.

---

## Moves that work across types

From `classics.md`, the moves behind marks that lasted decades: negative space,
one primitive carried with confidence, a repetition rule, a monogram that makes
a picture, a letter that carries a symbol, reduction from a detailed ancestor,
a landmark abstracted to a few strokes. Every concept names its move; two
concepts in one round do not share a move.
