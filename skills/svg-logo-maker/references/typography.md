# Typography for wordmarks

Read this before setting a name. A wordmark is a drawing, not typed text: choose a face for what it says, then change it
until it is the brand's own. Set it with `fontpath.py` (per-glyph paths, no `<text>`), look at the render, then edit paths.

```
python3 ${CLAUDE_SKILL_DIR}/scripts/fontpath.py "Kiln" --family "Fraunces" --weight 700 --axis opsz=144 \
    --tracking -10 --out logos/work/wordmark.svg
```

The last line it prints is the font file; store it in `brand.json` `type.display.file`. `--list` prints this page's
families. Flags: `--features=ss01,-liga` (write the `=`: a leading `-` confuses the parser), `--axis opsz=144`,
`--cap-height`, `--pad`, `--fill`, `--font-file`. Ligatures and stylistic sets need `uharfbuzz`; without it the script
still kerns and says so.

All families below are OFL or Apache 2.0 and live in the google/fonts repository. Columns: what it says, the weights that
hold up in a logo (small sizes break thin ones), where it fits or fights.

## Geometric sans

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Jost** | Bauhaus, calm, a little Futura | 400-600 | design studios, fashion; fights anything warm or rustic |
| **Outfit** | friendly circles, app-era | 500-700 | consumer apps, fintech; common, so customise it |
| **Poppins** | round, safe, global | 500-700 | education, retail; very common, reads generic |
| **Urbanist** | tidy, modern, light | 500-700 | SaaS, real estate; weak at 16 px under 500 |

## Grotesk

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Space Grotesk** | technical, quirky terminals | 500-700 | developer tools, hardware; fights heritage |
| **Bricolage Grotesque** | ink-trap personality, editorial | 600-800 (`--axis opsz=96`) | media, food, agencies; fights banking |
| **Familjen Grotesk** | neutral Swedish, dry | 500-700 | consultancies, architecture |
| **Archivo** | sturdy, industrial, has width axis | 600-800 (`--axis wdth=75` condenses) | logistics, sport, manufacturing |
| **Inter** | the UI default | 600-800 | only inside product UI; as a logo it says "no brand yet" |

## Humanist sans

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Figtree** | open, kind | 500-700 | health, community, education |
| **Source Sans 3** | plain, trustworthy | 600-700 | public sector, legal; dull alone |
| **Fira Sans** | warm and technical, Mozilla lineage | 500-700 | open source, science |
| **Alegreya Sans** | calligraphic, bookish | 500-800 | publishers, cultural bodies, tea |

## Didone (high contrast serif)

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Playfair Display** | fashion-magazine drama | 700-900 | beauty, hospitality; hairlines vanish below 24 px |
| **Bodoni Moda** | luxury, sharp (has opsz axis) | 600-800 (`--axis opsz=96`) | jewellery, perfume; fights playful or cheap |
| **DM Serif Display** | fat, friendly Didone | 400 only | bakeries, boutiques; one weight, so tune with tracking |

## Old-style serif

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Fraunces** | soft, wonky, 1970s warmth (axes SOFT, WONK, opsz) | 600-800, `--axis opsz=144` | coffee, craft, wellness; fights cold tech |
| **Cormorant Garamond** | delicate, classical | 600-700 only | wine, publishing; fights small sizes |
| **EB Garamond** | bookish, scholarly | 500-700 | law, universities, bookshops |
| **Newsreader** | modern editorial | 500-700 | journalism, think tanks |
| **Lora** | sturdy contemporary | 600-700 | non-profits, blogs |

## Slab

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Zilla Slab** | hand-built, Mozilla | 500-700 | outdoor, tools, makers |
| **Roboto Slab** | engineered, neutral (Apache 2.0) | 600-800 | industrial, utilities |
| **Bitter** | readable, calm | 600-800 | news, education |
| **Arvo** | geometric, typewriter-ish | 700 | workshops, garages, retro tech |

## Wedge and flare (stone-cut, inscriptional)

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Marcellus** | flared Roman, quiet authority | 400 | spas, architecture, hotels |
| **Cinzel** | monumental capitals only | 500-700 | wine, law, heritage; caps only, lowercase is small caps |
| **Belleza** | humanist flare, fashion | 400 | cosmetics, boutiques |

## Display

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Bebas Neue** | tall condensed caps | 400 | sport, events, music; overused, customise |
| **Abril Fatface** | fat Didone poster | 400 | food, markets, editorial |
| **Unbounded** | wide, rounded, web3-era | 500-800 | crypto, games, youth brands |
| **Syne** | art-gallery oddity (wide at 800) | 600-800 | studios, cultural venues |
| **Righteous** | retro-futurist signage | 400 | cafes, diners, radio |

## Script

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **Pacifico** | surf, friendly, round | 400 | cafes, kids, beach; fights serious |
| **Yellowtail** | 1950s sign painter (Apache 2.0) | 400 | barbers, diners, vintage |
| **Dancing Script** | lively handwriting | 600-700 | bakeries, weddings |
| **Great Vibes** | formal copperplate | 400 | invitations, couture; unreadable at 32 px |
| **Caveat** | casual pen | 600-700 | personal brands, notes apps |

Script is one connected stroke. Never track it (tracking breaks the joins), and test the Turkish letters before choosing:
a script without `ğ ş ı İ` gets a `.notdef` warning from `fontpath.py`.

## Mono

| Family | Says | Weights | Fits / fights |
|---|---|---|---|
| **JetBrains Mono** | modern code | 500-800 | developer tools |
| **IBM Plex Mono** | corporate engineering | 500-700 | infrastructure, data |
| **Space Mono** | retro-geometric, quirky | 400, 700 | studios, indie software |
| **DM Mono** | soft, light | 400-500 | design tools, notes |

## Customisation moves: from "typed" to "owned"

`fontpath.py` writes `<path id="glyph-2-l">` per glyph, indexed from 0 across the string (spaces count, ligatures are one
glyph). Open the SVG, find the glyph, edit its `d`, render, look. Move one thing, not five. Each logo gets one or two of
these, never none: a name at the font's defaults is typed, not designed. The move comes from the
mark beside it (its cut, its angle, its curve), so both are visibly one hand's work.

- **Cut a counter or a stroke.** Draw a `<rect>` or `<path>` in the paper colour over the glyph, or better, build a
  `<mask>` so the cut is real on any background. A K whose arm stops short of the stem; an A with no crossbar. Keep the
  cut at least as wide as the stroke's thinnest part at 16 px.
- **Join two letters.** Delete the colliding serifs by editing the two `d` attributes, or add a small path that bridges
  them. Join only where the letters already almost touch after tightening the tracking.
- **A custom terminal.** The ends of strokes carry the personality: clip a glyph with a `<clipPath>` at an angle (a 20
  degree slice on every terminal says "cut"), or replace a round terminal with a circle path.
- **A ligature**, only where it closes a pocket of white between two letters, never for cleverness. Use `--features=liga,dlig` (uharfbuzz) to see what the font offers; if it has none for your pair, join as
  above and keep the result as one `<path id="glyph-1-fi">`.
- **A swapped glyph.** `--features=ss01` (or ss02, salt, cv01) swaps in the font's alternates. Run it with and without and
  diff the renders; pick the one letter that changes (a single-storey a, a curly y) and keep it.
- **Case mix.** All lowercase says friendly, all caps says institutional, one oversized initial says editorial. Mixing a
  caps initial with lowercase is the cheapest change that reads as chosen. Turkish: set `İ`/`ı` deliberately; capital
  `I` of `ısı` is `I`, and uppercasing `i` gives `İ`, not `I`.
- **Turkish text** is set with `--lang tr` (automatic when the text has a Turkish letter; pass it for a Turkish name
  that has none, such as "fincan"). Without it the `fi` ligature drops the dot of `i` and the word reads "fıncan".
  `Ğ İ Ü` rise about 30 % of the cap height above the caps and `Ş Ç` hang about 30 % below the baseline: leave at least
  0.35 of the name's cap height between its baseline and a line below it.
- **Two weights in one name.** Set the halves with two calls (`--weight 300`, `--weight 800`) and place the groups side by
  side in one SVG; the join point is where the name splits in meaning.

Whatever is done to one letter's corners or terminals is done to every letter, and to the icon in a lockup: rounding
two corners of a name reads as a mistake, rounding all of them reads as a voice.

A variable font with an `opsz` axis: set the name at the display end (`--axis opsz=72` or more) and a descriptor at the
text end (24 or less), so the small line keeps open spacing and low contrast.

Always render after an edit and look at it at 16 px as well as large.

## Spacing

- A logotype is a block, not a line of text: tighten as size grows. A name set large needs no tracking in caps (0 to
  +30, 1/1000 em) and 0 to -40 in lowercase; the font's default spacing is for text sizes.
- A small caps line under the name (a descriptor or tagline) gets +50 to +120, never more: if another letter would fit
  between two letters, it is too loose. Never track a line to end flush with the name's width; let it be shorter, or
  change its size instead.
- Kerning is already applied; judge the gaps by eye with the squint test (blur the render: the gaps between letters
  should be even grey). The usual offenders are round-next-to-straight pairs (`ol`, `ro`), diagonals (`AV`, `Ty`) and
  caps with an open side (`EL`, `LT`, `FA`), whose white is area, not distance.
- Fix an uneven pair by moving the second glyph's whole `<path>` with `transform="translate(dx 0)"` on that path.

## Pairing the display face with a text face

The identity needs one display face (the wordmark and headlines) and one text face (cards, letterhead, guidelines).
- Pair by contrast: an expressive display face (Fraunces, Syne, Bebas Neue) with a quiet text face (Inter, Figtree, Source
  Sans 3). Two expressive faces fight.
- A serif display pairs with a sans text face and the reverse; two faces of one class (two grotesks) look like a mistake.
- Match x-height roughly so mixed lines sit evenly. Use two weights of the text face at most.
- Record both in `brand.json` under `type.display` and `type.text` with their font files.

## Licence facts for logos

- Every family here is OFL 1.1 or Apache 2.0. Ubuntu (UFL) and the like are refused by `fontpath.py` unless
  `--allow-licence` is passed.
- The OFL FAQ 1.1 answers the question directly: "Can I use the fonts for a book or other print publication, to create
  logos or other graphics or even to manufacture objects based on their outlines? Yes. You are very welcome to do so. ...
  No additional license or permission is required ... Some examples of these uses are: logos, posters, business cards,
  stationery ..." and "You remain the author and copyright holder of that newly derived graphic or object."
  https://openfontlicense.org/ofl-faq/ (section 1.1, 1.1.1)
- Acknowledgement is not required (FAQ 1.1.2).
- The conditions apply when you redistribute, bundle or modify the font itself: "It is only when you redistribute, bundle
  or modify the font itself that other conditions of the license have to be respected." A logo of outlines is not the font.
  The full text, with "to use, study, copy, merge, embed, modify, redistribute, and sell modified and unmodified copies",
  ships as OFL.txt beside each font in google/fonts.
- Do not put the raw `.ttf` in a delivered package without its `OFL.txt` (the font itself is then being redistributed).
  Brand guidelines may name the family and link to its page instead.
- Apache 2.0 (Roboto Slab, Yellowtail) also allows use, modification and redistribution; the same rule about shipping the
  font file with its licence applies.
- A font file from elsewhere (a foundry, a "free for personal use" site) is not covered by any of this. Use `--font-file`
  only when its licence allows commercial logo use, and say which licence in the brand notes.
