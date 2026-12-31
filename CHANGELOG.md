# Changelog

## 0.1.7 — the guidelines show every kept tagline

The tagline round lets a brand keep a primary line and up to three others, but
the guidelines printed only the primary. The Churnify run added that page by
hand, and the owner asked for it in the plugin.

- **A tagline page** follows the typography page when `brand.json` has
  `secondary_taglines`: the primary line large on the ink with the reversed
  logo, each secondary line on paper beside it, captioned with its `use`, and
  one rule under them. English and Turkish texts.
- No page without secondary lines. `identity.py` stops at a fourth secondary
  line, which the page cannot hold.

## 0.1.6 — gradients keep the brand's colour, and print gets a flat master

On cream, yellow, pink or light blue one end of a light gradient falls under
3:1, and `colourways.py` turned the whole part into the name's ink: the Churnify
blue emblem came out black on four of twelve grounds. The owner saw both rules
side by side and chose to keep what still reads.

- **Only the failing stops change.** Each stop under 3:1 takes the nearest
  colour that keeps 3:1, from the colourway's own colours and the ink. Stops
  that read stay. A two-stop gradient with one failing end becomes the flat
  brand colour of the other end; a part with no stop left takes the name's ink
  as before. No shade is made up.
- White and pale grey still keep every colour as drawn.
- **A gradient logo gets a flat master for print.** The owner chose "gradient
  on screen, flat in print". Each gradient part of the flat master takes the one
  stop of its own gradient that reads best on paper, so it shows only colours the
  person chose. `colourways.py` writes `<number>-flat.svg`; `brand.json` takes
  it as `logo.lockup_flat` and `logo.icon_flat`, and `identity.py` derives them
  when they are missing. The business card, letterhead, envelope and spot-UV
  plate come from the flat master; the social images and the signature keep the
  gradient.

## 0.1.5 — lettering, colour and tagline rounds

The Churnify run needed three rounds the plugin did not have, and built each one
by hand: the chosen emblem beside ten letterings, thirty colourways of the
finished lockup on twelve grounds, and four rounds of taglines. The owner chose in
each one by naming numbers to drop. All three are now scripts with the same shape:
options keep their label for good, a dropped option is never reused, and nothing
is ranked.

- **`lettering.py`**: one emblem beside each lettering, at the same size against
  the letters' body and the same gap. A lettering is a font set by `fontpath.py`,
  a sketch's own letters, or a hand-drawn file. Options are lettered A, B, C.
- **`colourways.py`**: one lockup painted part by part (`icon`, `wordmark`,
  `all`, `#id`, a letter, a piece of a letter such as `i/1`), with colours or
  gradients that run across the whole part. On dark and coloured grounds a
  colour stays only while it keeps 3:1, and the name's ink follows the ground;
  `--dark` names the brand's colours for near-black. `grounds` sets one to four
  on twelve grounds and on their own colours. Variants of 26 are 26a, 26b.
- **`taglines.py`**: each line large, beside the logo and as a page headline, in
  the brand's type. `keep --primary` writes `tagline` and the new
  `secondary_taglines` into `brand.json`; `identity.py` stops on secondary lines
  without a primary.
- `SKILL.md` offers each round where the run needed it: lettering in step 5,
  colourways as a colour note in step 6, taglines before step 7.
- **Brand text cannot end a page's style.** Palette values are read as colours
  and written as `#RRGGBB`, and a font family with a quote, `<`, `>`, a brace,
  `;` or a backslash is refused. This covers the tagline sheet and every
  identity page, which put both into the CSS of pages the browser opens with
  file access.

## 0.1.4 — colour that lived in the ground

Two sketches of a run carried their colour in the sheet's ground, a yellow and a
purple plate behind the logo. The finalists sheet removes the ground, so both
looked colourless everywhere, and the owner asked where the colour had gone.

- **On its own ground.** When a finalist's sketch stands on a coloured ground,
  `places.png` adds a column that shows every finalist on its own ground: a
  single sketch as drawn, a joined or recoloured one by the colour rule.
- **Every colour of a drawing can be named.** `finalists.py` takes `mark2`,
  `accent2` and further, with their `dark-` forms. A run had patched the script
  from outside to give an emblem's second colour a dark-ground colour.
- **A part in the ground's colour is a hole.** A star drawn in the blue of its
  own sheet now takes the colour of whatever ground the logo stands on: white on
  white, near-black on near-black. A colour named for that part still wins.
- **Brand colours hold on near-black down to 1.5:1.** A deep blue at 2.1:1 turned
  light; a colour of the emblem with no `dark-` form now stays, and only what
  would read as the ground takes the light ink.

## 0.1.3 — a varnished card, GitHub's preview, the logo in the product

Three things a run did by hand now come with the kit.

- **Spot-UV card back.** `identity.py --only spot-uv` writes a card back whose
  large mark is clear gloss on a matte ground, the small logo printed in a
  corner. The varnish is a separate PDF with the same page, bleed and crop
  marks, converted to 100 % K with Ghostscript: Chromium's RGB black separates
  to all four plates. A picture shows the card in light, and `PRINTER.txt`
  gives the share under varnish and whether it reaches the trim. `--uv-inset`
  keeps a bare edge for shops that ask for one. It stays optional.
- **GitHub social preview.** `social/github-preview.png` is 1280 x 640, GitHub's
  size, and `social/UPLOAD.txt` says where each social image goes: GitHub's is
  set under the repository's Settings, by Maintain or Admin, and only for a
  public repository or one that had an image before.
- **The logo in the product.** `logo-places.py` lists a repository's favicons,
  touch icons, manifests, link-preview tags, pages with no icon, README logos,
  the name written as text where a logo could stand, and the allowlists that
  decide what ships. It only reads. `references/product-repo.md` says which
  delivered file goes where and what stays outside the repository.

## 0.1.2 — what the blind readers saw reaches the person

In one run the owner struck out a sketch for a rude shape when it was turned.
Both blind readers had already written that reading, but they gave it 1 and 5 of
ten, and the sheet labels a number only from an average of five. In the same run
all the readers saw an eye in the chosen mark, and its story did not mention one.

- **Every reader is enough for the label.** The sheet also labels a number when
  every reader named something embarrassing in it, whatever the scores, and
  `sketches.py sheet` prints what they named. When a sketch goes back to its
  sketcher is unchanged.
- **The story is written beside the readers' notes.** `sketches.py seen <number>`
  prints what each reader saw in it and in its empty space, and step 6 runs it
  before the story: a thing they saw gets its meaning in the story, or the
  drawing is changed, with the person's yes, so it is gone.
- **Notes outlive the next readers.** `sketches.py read` first copies the
  `checks*.json` already there into `out/sketches/earlier/`, so a number from an
  earlier round is still found after a variation round.

## 0.1.1 — one-colour logos from the one-ink drawing

The concept board, the mockups and the identity painted the coloured logo one
colour wherever one colour was needed: on the accent, in the one-ink tiles, on a
phone screen in the accent. A part that only its colour set apart (a star on a
card, a fill inside its outline, letters inside a thick contour) melted into a
block, and the owner saw a silhouette with no star and a name that could not be
read.

- **The one-ink drawing travels.** Step 6 cleans the one-ink version beside each
  pick, from the sketch's `final-N-lockup.svg` or the finalist's
  `<name>-ink.svg`, where what colour told apart is a real hole. It is
  `files.mono` and `files.icon_mono` in `concepts.json` and `logo.mono_dark` and
  `logo.icon_mono` in `brand.json`.
- **Every one-colour logo is painted from it**: the board's one-ink tiles and its
  icon on the accent, a mockup surface that takes one colour, and the identity's
  one-colour, on-accent and reversed fallbacks.
- **No blob without it.** `gallery.py` and `identity.py` stop, and name the file
  to give, when a logo has parts that only colour sets apart and no one-ink
  drawing. A logo whose colours set no part apart is painted as before.

## 0.1.0 — the dark ground keeps the brand's colours

0.0.9 stopped the finalists sheet from inventing shades, and on near-black that
turned every outlined logo into one ink: an outline as dark as the ground took
the name's light ink, met a cream part on the same ink, and the "parts would
melt" rule replaced the whole emblem. The owner chose the fix by looking at
renders.

- **The name keeps its drawn colours on near-black**, except its main ink,
  which turns light. A dark outline merges into the ground and the yellow
  letters read on their own; an outline turned light rang them in white.
- **The emblem's lost parts take the light ink** on near-black, so a beam or a
  frame drawn in the outline colour stays visible.
- **One ink only when nothing keeps its colour.** The emblem switches to a single
  ink only when none of its parts keeps its own colour.

## 0.0.9 — what an app icon run taught

Lessons from a run that drew a phone app's launcher icon: the owner rejected 13
of 16 sketches, and the reasons pointed at the plugin.

- **An emblem on every final for an app icon.** `"app_icon_first": true` in
  `brand.json` asks each manner for four emblems; `sketches.py check` fails a
  folder whose final has none. Before, one sketch in four was the name alone,
  which an app icon cannot be.
- **The readers' guess of the trade reaches the sketcher.** The blind readers
  always wrote which kind of business a mark looks like ("car dashboard app"
  for a game helper), and nothing read it. `faults` now sets it beside the
  brand's `sector`, so a mark that tells another trade's story is redrawn before
  the sheet.
- **A near miss of the centre is pointed out.** `check` notes a shape inside
  another one that sits a little off that one's centre, and says to keep it if
  that is meant. A shape placed far off counts as meant and gets no note.
- **No colour the guide does not have.** On white and pale grey, the finalists
  sheet darkened any colour under 3:1 within its own hue, and a brand's yellow
  came out as a mustard olive that no guide has. Colours now stay as drawn on
  those grounds; on another ground a colour under 3:1 takes the name's ink.
- **A swear word is read too.** The blind readers now also look for a swear
  word the letters and the shapes beside them spell, a bleeped one too (a star
  in an F-word's place), in English and the customers' languages.
- **A name on two lines is no longer marked as misread.** The readers write
  only the largest line, and every line was compared with the whole name, so
  every two-line logo carried a red label on the sheet. A run of the name's
  whole words now counts as read right; a shape read as a letter still does not.

## 0.0.8 — the plugin's own guidelines as a PDF

`brand/brand-guidelines.pdf` is the plugin's own identity, made by the plugin
from `brand/brand.json`: the same document it delivers to any brand.

- **A logo's own minimum size.** The guidelines derive the smallest sizes from
  the drawing's proportions. `minimum` in `brand.json` sets them instead, with
  the reason, for a thin part the rule cannot see.

## 0.0.7 — say what it makes

The README, the plugin's listings and the social preview opened with how many
sketches a run draws. They now say what a person gets: original logos, drawn for
the brand, and the complete identity around the chosen one. Nothing in the run
changed.

## 0.0.6 — show, don't ask; then deliver the whole kit

The owner's verdict on 0.0.5: the logos were bland, the skill asked "which
style do you want?" instead of showing styles, and it stopped at the logo. This
release rebuilds the run around that.

- **No style question.** Step 1 infers the brief from context and asks only for
  a fact it cannot infer, usually the name. A person picks by looking.
- **Drawing before ideas.** The run no longer writes concept sentences and draws
  the best ones. It names the brand's customer, picks four manners of drawing
  that suit them (`references/brand-world.md`), and starts one
  `agents/logo-sketcher.md` per manner. Each makes at least 24 rough drawings
  from a gesture, the name's letters or plain geometry and submits four finals
  (`references/sketch.md`). In the owner's blind scoring of 84 emblems for two
  brands, marks that started from form were kept 24 times out of 32, marks that
  started from a subject 20 times out of 52.
- **Finalists side by side** (`scripts/finalists.py`). Two to six sketches in the
  same layout: on white, on near-black, small, in one ink, then on twelve
  grounds. `30+25` puts the emblem of one beside the lettering of another, and
  one drawing can stand in two palettes. A colour stays while it keeps 3:1.
- **A new logo, drawn by the skill itself** (`brand/`): a pen cut in pixel steps on
  one side and in a single curve on the other.
- **The logo's story in the guidelines.** An optional `story` in `brand.json`
  adds a page that says what the logo means, with one drawing per part: that
  part in colour, the rest faded.
- **A pattern and a launch carousel.** The kit repeats the mark in a seamless
  tile (SVG and PNG, three grounds), shows it in the guidelines and prints it on
  the bag and box mockups. Five 4:5 frames tell the logo in one swipe post.
- **Allowed angles, like allowed colours.** The guidelines name the tilt and the
  quarter turn the logo may take instead of forbidding every rotation.
- **Initials may build one form.** When the name itself is initials, a sketcher
  may let the letters make one shape together. It is a suggestion, not a rule.
- **What the skill learned from drawing its own logo.** The brief has a `Heart`
  line: what the brand is about, and whether its name only describes the product.
  Such a name gets no single-letter emblem. An object needs a tie the customer
  sees unaided, a coloured crossing needs a meaning, and what makes a mark
  special has to survive one ink. A round where the person keeps some sketches
  and objects to others leads to a second round with variations.
- **Nothing is dropped for taste.** All sixteen sketches go on one numbered
  sheet, shuffled, each alone, with the name, on a product of the sector and at
  32 px (`scripts/sketches.py`). The skill does not recommend one.
- **A reader who does not know the name.** `agents/sketch-checker.md` sees only
  numbered pictures and writes down how the name reads when it is small, what
  each emblem looks like and what its empty space shows. `sketches.py` compares
  that with the name and measures thin joints and the detail lost at 32 px. A
  faulty sketch goes back to its sketcher once.
- **Craft for the mark that was chosen.** The five style modules are gone.
  `craft.md` cleans the picked sketch without redesigning it, and `classics.md`
  tells why some well-known marks last. No trademarked file is committed.
- **Real typography.** `scripts/fontpath.py` sets a name in an open-licence font
  from Google Fonts as one editable path per glyph, with kerning and features,
  and refuses fonts whose licence is not OFL or Apache.
- **A presentation gallery** (`scripts/gallery.py`, English and Turkish) replaces
  `preview.py`: every concept large, on its dark and accent colours, in one
  colour, at true 64/32/16 px, with contrast figures and mockups, and a
  comparison strip. It shows the sketches the person picked.
- **Corporate identity** (`scripts/identity.py`): business card front and back
  with bleed and crop marks, letterhead, envelope, email signature, social
  images and a multi-page brand guidelines PDF, all from `brand.json`.
- **The kit speaks the person's language.** `lang` in `brand.json` sets the
  sample letter, the guidelines and the mockup screens to English or Turkish,
  and `texts` replaces any single line. Before, a Turkish run copied the
  scripts and translated them by hand.
- **A logo placed by a `transform` stays in place on the identity pieces.** The
  step that strips scripts from a logo also dropped `matrix(...)`, so an icon
  drawn by Inkscape landed on top of the name. `tests/identity.sh` covers it.
- **Photoreal mockups matched to the sector** (`scripts/mockup.py`): free PSD
  mockups from mockups-design.com, mrmockup.com and psdsuckers.com, downloaded
  at run time into a local cache and never committed. A catalogue of 100 items
  in a universal tier and 15 sector sets, so a coffee brand sees a paper cup, a
  coffee bag and a café window, not a business card. Smart-object placement
  follows each PSD's own warp, mask and blend; code adapted from
  shadowtor/BrandDesign (MIT) is credited in `NOTICE.md`.
- **Nothing to answer before the sheet.** Missing Python libraries go into a
  private environment (`scripts/setup.sh`) and mockups download without a
  question; the README says what is installed and fetched, and "don't install"
  or "don't download" is honoured.
- **Refining by looking.** An open note ("warmer") is drawn as 3-5 variations
  and shown on one page, newest round first, each with its 64/32/16
  strip (`gallery.py --iterations`). A file the person edited in Inkscape or
  Figma becomes the next iteration as it is. Gallery mockups open at full size.
- **`scripts/browser.py`** drives a headless Chromium for every HTML page;
  **`scripts/doctor.sh`** reports what the machine can do.
- **`check.py`** counts font glyphs apart from drawn paths, so a serif wordmark
  is not reported as a traced bitmap.
- **Sharp points are measured.** The first full test run gave a "warm" coffee
  brand four marks whose every wing, beak and tail tapered to a needle. Nothing
  measured it: the stroke check sees strokes, and these were fills.
  `legibility.sh` now counts needle points and thin bars with a morphological
  opening and paints them red.
- **A designer's eye, then numbers.** A blind studio-style critique of the
  first full run found more than needles: marks that read as something else
  first (a cross, a skull), cartoon anatomy (a circle head with a dot eye),
  decorative 3-6 unit notches that look like printing errors, points that stop
  just short of an edge, and one lockup template in every concept. Practitioners'
  writing (type designers, icon systems, working designers' critiques of AI
  logos) gave the rules. `scripts/geometry.py`, run by `check.py`, measures them
  on the path data: sharp corners, notches, near-touches, gap floor, kinks, mixed
  corner language, near-symmetry, near-equal gaps and near-duplicate fills.
- **Type:** a logotype set large is not tracked open; a line under the name gets
  +50 to +120 and is never stretched to the name's width. `fontpath.py` passes
  the language to HarfBuzz (`--lang`, automatic for Turkish letters), so a
  Turkish `fi` keeps the dot of its `i`. The guidelines' minimum size now counts
  the line under the name.
- **Evals** for `claude plugin eval` in `evals/`: no style question, a brief
  inferred from a repository, a kit for an existing logo, and no trigger on a
  CSS question.
- **`docs/prior-art.md`** gains the December survey and corrects a wrong licence
  row: sennabruno/claude-skills has carried an Apache-2.0 licence since
  2026-02-09.

## 0.0.4 — colour, which the skill had been treating as a risk and never as a choice

Found by using the skill on a second project. The review page put a near-black
mark on a near-black plate, presented it as a colourway, and said nothing; the
contrast there is 1.01:1.

- **`references/colour.md`.** The skill mentioned colour only as something to
  remove — do not let hue carry structure, turn the gradient off, test it in one
  ink. Correct, and half the subject. `contrast`, `WCAG`, `luminance`,
  `harmonious`, `complementary`, `analogous`, `triadic`, `monochromatic` and
  `colour blind` appeared zero times in the whole skill. The module covers the
  three questions that have answers, says why five of the seven classical
  harmony schemes are solving an interface's problem rather than a logo's, and
  ends with what the checks do not measure.
- **`scripts/contrast.py`.** WCAG contrast for every ink against every surface
  the brand named plus white, black and mid grey; a greyscale merge test, which
  is not the one-colour test and catches a different failure; and the three
  dichromacies, reported as the proportion of separation kept rather than
  against an absolute floor, because a pair that falls from dE 109 to 13 has
  lost everything while clearing any floor worth setting.
- **`scripts/gamut.py`.** Whether a press can reach the colour at all, which no
  other check here can see. Round-trips through a CMYK profile and reports
  CIEDE2000. `--find` holds the hue and walks the chroma to the boundary, so a
  failing colour gets located rather than desaturated. Skips with an install
  hint when `transicc` is absent.
- **A new invariant, at 2, and everything below it renumbered.** Contrast and
  gamut are the sibling of "the mark survives one colour" and belong beside it.
  The one reference to a moved number, in `examples/self/README.md`, moved with
  it.
- **`preview.py` reports contrast per card and adds a mid-grey band.** The dark
  panel now says what it is: the full-colour file on a dark plate, which is what
  a reader without the reversed variant will do, with the number that explains
  why `mono-light` exists. Mid grey is there because a mark that clears white
  and black can still fail it, and nobody previews it.
- **Outline before variants, in `SKILL.md` and in CI.** The documented order ran
  `variants.py` on the live-text master and `print.sh` last, so every delivered
  digital SVG carried live text and `check.py` failed all of them. The skill's
  own linter was rejecting the skill's own output. CI now runs the corrected
  order and lints what it produced.
- **CI installs `liblcms2-utils`, `icc-profiles-free` and `ghostscript`**, so the
  measured path runs there rather than the skip path, and gates on two controls:
  a colour known to be out of gamut has to be caught, and a luminance-matched
  red and green have to be reported as merging.

## 0.0.3 — the changelog stopped claiming a release that never happened

- The initial commit shipped a hand-written `0.1.0` and was never tagged. The
  entry that described it as `0.0.1` was describing a release that does not
  exist. This entry exists because 0.0.3 was itself missing from the file until
  0.0.4 went to write above it.

## 0.0.2 — governance, versioning and a manifest fix

- **WendtVer, derived from the commit count.** `scripts/version.sh` computes the
  version rather than anyone maintaining it, and CI checks it on both sides: a
  pull request must bump PATCH by exactly one, and a push to `main` must match
  the commit count exactly. The version in `plugin.json` is Claude Code's update
  key, so a stale one means installed users silently stop receiving anything.
- **A merge to `main` is a release.** The `release` job tags `v<version>` and
  generates notes. Nothing about a release is decided by hand.
- **`marketplace.json` no longer carries a `version` on its plugin entry.** That
  field pins the plugin, which made it a second update key to forget. Checked by
  `scripts/check-structure.sh` so it cannot come back.
- **`$schema` dropped from `marketplace.json`.** The URL inherited from another
  skill's manifest redirects and could not be verified to resolve. Claude Code
  ignores the field at load time, so shipping an unverified URL bought nothing.
- **Marketplace renamed to `durmazoguzhan-design`.** A user can register only one
  marketplace per name and `durmazoguzhan` already belongs to `turkish-humanify`,
  so the two would have collided on install.
- **`scripts/check-structure.sh`** asserts the layout the plugin loader expects,
  including the one that fails silently: the skill's invocation name comes from
  the `SKILL.md` frontmatter first and the directory second, so the two
  disagreeing renames the skill between installs.
- **Squash-only, protected `main`, maintainer-only merge.** `CONTRIBUTING.md`
  records the settings rather than the intention.
- **`CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue and pull
  request templates** added.

## Before 0.0.2 — the initial commit, never released

Kept for the record rather than as a release. That commit carried `0.1.0`, a
number written by hand, and no release job existed yet to tag it. **v0.0.2 is
the first release** and contains everything below.

- **The skill**, five style modules and ten checkable invariants, written from
  scratch: the two strongest prior skills ship no licence file, so nothing could
  be copied from either. `NOTICE.md` records what could have been reused and was
  not.
- **Nine standalone scripts**, no API key anywhere, each degrading around a
  missing tool rather than blocking the run: `check.py`, `legibility.sh`,
  `outline.sh`, `variants.py`, `icon-extract.py`, `render.sh`, `ico.sh`,
  `print.sh`, `preview.py`.
- **The font-substitution audit**, which nothing else in the survey does.
  Text-to-path freezes the font fontconfig actually resolved, not the one the
  file names.
- **`docs/prior-art.md`**, five skills measured with the commands to reproduce
  every number.
- **`examples/self`**, a real run of the workflow including one iteration that
  changed nothing and is kept because that is also a result.
