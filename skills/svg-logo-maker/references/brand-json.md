# brand.json and concepts.json

Two small files carry every fact the scripts share, so the gallery, the
identity and the mockups cannot disagree about a colour or a file. Relative
paths inside either file resolve against that file's own directory.

## logos/brand.json

Written in step 1 with what is known, completed in step 6 when a concept is
approved. `identity.py` and `mockup.py` read it.

```json
{
  "schema": 1,
  "name": "Kiln",
  "tagline": "Small-batch coffee roasters",
  "sector": "coffee",
  "paper_standard": "iso",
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
    "mono_dark": "...",
    "mono_light": "..."
  },
  "contact": {"person": "Alex Morgan", "role": "Founder", "email": "alex@kiln.coffee",
              "phone": "+90 212 000 00 00", "web": "kiln.coffee", "address": "..."}
}
```

- `paper_standard`: `iso` (85 x 55 mm card, A4, DL envelope) or `us` (3.5 x 2 in
  card, Letter, #10 envelope). Infer it from the person's country; ask only if
  the identity is about to be printed and it is unclear.
- `sector` is free text; the mockup scripts map it to their scene tags and fall
  back to a general set.
- `type.*.file` is the path `fontpath.py` prints on its last line. Without it
  the identity uses the family named in `type.*.family` when it is installed on the
  machine, and says so. If that family is not installed either, it falls back to a
  system sans and says so.
- `name` is required: `identity.py` stops with a message when it is missing or empty.
  `palette.ink`, `palette.paper`, `palette.accent` and `logo.lockup` are required too.
- Optional keys may be missing (`accent2`, `icon_reversed`, `mono_*`); scripts
  derive what they need and say what they derived.
- Contact details are placeholders until the person gives real ones. Never
  invent a real-looking phone number or address for a real company.

## logos/concepts.json

Written in step 3 from the designers' reports, updated in step 4. `gallery.py`
and `mockup.py --concepts` read it.

```json
{
  "schema": 1,
  "brand": "brand.json",
  "concepts": [
    {"id": "a", "name": "Arch K", "mark_type": "letterform",
     "idea": "A K whose leg is the kiln's arched firing mouth.",
     "recommended": true,
     "files": {"lockup": "concepts/a-lockup.svg", "icon": "concepts/a-icon.svg"},
     "palette": {"ink": "#1B1B1B", "paper": "#FAF7F2", "accent": "#C8442A"},
     "mockups": ["../out/mockups/a/card-desk.jpg"],
     "risk": "Reads as an R at 16 px if the arch closes."}
  ]
}
```

Exactly one concept carries `"recommended": true`: the one you would choose and
can defend in one sentence.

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
