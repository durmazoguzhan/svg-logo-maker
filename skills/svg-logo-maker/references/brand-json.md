# brand.json, concepts.json and the readers' checks

Small files carry every fact the scripts share, so the sheet, the gallery, the
identity and the mockups cannot disagree about a colour or a file. Relative
paths inside a file resolve against that file's own directory.

## logos/brand.json

Written in step 1 with what is known, completed in step 6 when a concept is
approved. `identity.py` and `mockup.py` read it.

```json
{
  "schema": 1,
  "name": "Kiln",
  "what": "a small coffee roastery in Istanbul",
  "customer": "Chosen by people who pick a small roaster over the chains",
  "tagline": "Small-batch coffee roasters",
  "secondary_taglines": [{"text": "Roasted on Tuesday, in your cup by Friday.", "use": "packaging"}],
  "sector": "coffee",
  "paper_standard": "iso",
  "lang": "en",
  "texts": {"web_nav": ["Coffee", "Visit", "Contact"], "web_button": "See the beans"},
  "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A", "accent2": "#E9B44C"},
  "type": {
    "display": {"family": "Fraunces", "weight": 700, "file": "/abs/path/from/fontpath.ttf"},
    "text": {"family": "Inter", "weight": 400, "file": "/abs/path/from/fontpath.ttf"}
  },
  "logo": {
    "lockup": "final-outlined.svg",
    "lockup_reversed": "../out/digital/final-outlined-mono-light.svg",
    "icon": "../out/digital/icon.svg",
    "icon_reversed": "...",
    "lockup_flat": "...",
    "mono_dark": "concepts/17-mono.svg",
    "icon_mono": "concepts/17-icon-mono.svg",
    "mono_light": "..."
  },
  "story": {
    "idea": "A K whose leg is the kiln's arched firing mouth.",
    "parts": [{"part": "The arch", "says": "The mouth of the kiln, where the beans go in.",
               "show": [[40, 210, 180, 190]]}]
  },
  "contact": {"person": "Alex Morgan", "role": "Founder", "email": "alex@kiln.coffee",
              "phone": "+90 212 000 00 00", "web": "kiln.coffee", "address": "..."}
}
```

- `paper_standard`: `iso` (85 x 55 mm card, A4, DL envelope) or `us` (3.5 x 2 in
  card, Letter, #10 envelope). Infer it from the person's country; ask only if
  the identity is about to be printed and it is unclear.
- `lang` is the language of the words printed on the kit: the sample letter, the
  guidelines, the mockup screens. Set it to the person's language. `en` (the
  default) and `tr` are written; `assets/identity/strings/en.json` lists every text.
- `texts` replaces single entries of that list: the brand's own menu and button,
  a sample letter it would really send, its names for its colours
  (`colour_ink`, `colour_accent`). For a language without a file, write all of
  them here; `identity.py` says how many are still English.
- `tagline` is the primary line: every identity piece and mockup prints it.
  `secondary_taglines` is optional: the other lines the person kept, each with
  `use`, where it is used. `taglines.py keep` writes both from the tagline
  round; `identity.py` stops when there are secondary lines and no `tagline`.
  With secondary lines the guidelines get a tagline page: the primary large on
  the ink, each secondary line beside it with its `use` as the caption. The
  page holds three; `identity.py` stops at a fourth.
- `sector` is free text; the mockup scripts map it to their scene tags and fall
  back to a general set.
- `type.*.file` is the path `fontpath.py` prints on its last line. Without it
  the identity uses the family named in `type.*.family` when it is installed on the
  machine, and says so. If that family is not installed either, it falls back to a
  system sans and says so.
- `name` is required: `identity.py` stops with a message when it is missing or empty.
  `palette.ink`, `palette.paper`, `palette.accent` and `logo.lockup` are required too.
- `what` and `customer` are printed above the sketch sheet, in the person's
  language. The blind readers write only the logo's largest line, so the name
  and every run of its whole words count as read right ("Facts of" for "Facts of
  Dungeon Rush"); a reading with a shape in square brackets never does.
  `also_reads` is an optional list of other correct readings of that line, such
  as an abbreviation the logo spells.
- `sector` is also what `sketches.py faults` sets beside each reader's guess of
  the trade, so a sketcher sees a mark that tells another trade's story.
- `app_icon_first` is `true` when the first place in the brief's `Lives on` is an
  app icon (a phone launcher, a desktop app). Every final then has an emblem, and
  `sketches.py check` fails a folder where one is missing: a name alone cannot be
  an app icon.
- `story` is optional and prints as the guidelines' first page after the cover:
  `idea` is one sentence (120 characters), `parts` up to six parts of the
  drawing (40) with what each says (120). Each part gets its own drawing of the
  lockup, that part in colour and the rest faded. `show` lists where the part
  is: the id of any element in the lockup (`icon`, `wordmark`, or the id of a
  single shape) or, where one shape holds several parts, `[x, y, width, height]`
  in the lockup's viewBox units. Show whole letters rather than slices of them.
  `"empty": true` marks a hole or a gap: its rectangles are painted in the
  accent behind the logo, so keep them inside the shape that surrounds the hole.
  `identity.py` stops when a text is too long or when nothing is drawn at a
  place. Only meanings the drawing has; without `story` there is no such page.
- `minimum` is optional: `logo_px`, `logo_mm`, `mark_px`, `mark_mm` and `why`.
  The guidelines derive the smallest sizes from the drawing's proportions; a thin
  part (a slit, a counter, a fine line) can need more. Measure it with
  `legibility.sh`, then set the sizes and name that part in `why`.
- Optional keys may be missing (`accent2`, `icon_reversed`, `mono_*`); scripts
  derive what they need and say what they derived.
- `lockup_flat` and `icon_flat` are the lockup and the icon without gradients,
  for print. A logo with a gradient is for screens; the business card, the
  letterhead, the envelope and the print files use the flat master. Without
  these keys `identity.py` derives them: each gradient part takes the one stop
  of its own gradient that reads best on paper, and it says so.
  `colourways.py` writes `<number>-flat.svg` the same way.
- `mono_dark` and `icon_mono` are the lockup and the icon in one ink, with real
  holes where the colours told parts apart (a star on a card, a fill inside its
  outline, letters inside a thick contour). Every one-colour version is painted
  from them: on the accent, the one-ink tiles, a product that prints one colour.
  Without them the coloured drawing is painted one colour, and `identity.py`
  stops when that would melt a part into the part around it. In `concepts.json`
  the same files are `files.mono` and `files.icon_mono`.
- Contact details are placeholders until the person gives real ones. Never
  invent a real-looking phone number or address for a real company.

## logos/concepts.json

Written in step 6: the one to three sketches the person picked, cleaned. The id
is the sketch's number. `gallery.py` and `mockup.py --concepts` read it.

```json
{
  "schema": 1,
  "brand": "brand.json",
  "concepts": [
    {"id": "17", "name": "17 · Arch K", "mark_type": "letterform",
     "idea": "A K whose leg is the kiln's arched firing mouth.",
     "files": {"lockup": "concepts/17-lockup.svg", "icon": "concepts/17-icon.svg",
               "mono": "concepts/17-mono.svg", "icon_mono": "concepts/17-icon-mono.svg"},
     "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A"},
     "mockups": ["../out/mockups/17/card-desk.jpg"],
     "risk": "Reads as an R at 16 px if the arch closes."}
  ]
}
```

## out/sketches/checks-1.json, checks-2.json

Written in step 4 by the two blind readers, one entry per sketch number;
`sketches.py faults`, `sheet` and `seen` read both. `sketches.py read` first copies
those already there into `out/sketches/earlier/`, so `seen` still finds a number
the latest readers were not shown. `check-sketches.md` says what each field
holds. `out/sketches/key.json`, written by `sketches.py read`, maps each number
to its files (`…/final-2` stands for `final-2-sheet.svg` and the others).

## logos/iterations/notes.json

Optional, written in step 6. It maps an iteration's file name to the one
sentence that says what changed in it; `gallery.py --iterations` prints that
sentence under the tile. A file without an entry shows no note.

```json
{
  "iteration-1.svg": "Concept B as it left the gallery.",
  "iteration-2a.svg": "The kiln arch is wider, so the K's leg stays open at 16 px.",
  "iteration-2b.svg": "The arch becomes a pointed Gothic arch.",
  "iteration-3.svg": "The person's own edit in Figma: the wordmark is lighter."
}
```

The files beside it follow one naming rule: `iteration-<N>.svg` for a round of
one change, `iteration-<N>a.svg` to `iteration-<N>e.svg` for a round of
variations, and an optional `iteration-<N>[a-e]-icon.svg` for a file's icon.
Without that icon file the page lifts `<g id="icon">` out of a lockup with
`icon-extract.py` (needs Inkscape); otherwise it shows the whole file at
64, 32 and 16 px.
