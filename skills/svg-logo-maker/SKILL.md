---
name: svg-logo-maker
description: |
  Designs logos as hand-written SVG and delivers the whole brand kit. Draws
  several genuinely different concepts in parallel and shows them side by side
  in a gallery with realistic mockups, so the person chooses by looking; then
  refines the chosen one into colour variants, favicons, a .ico and print files,
  a corporate identity (business card, letterhead, envelope, email signature,
  social images, brand guidelines) and photoreal mockups matched to the sector.
  Use when the user asks to create, design or redesign a logo, wordmark,
  monogram, brand mark, app icon or favicon, wants a brand identity, brand kit,
  stationery or logo mockups, or asks for a logo for a repo or product. Needs no
  API key and no account.
license: MIT
model: opus
effort: medium
---

# SVG Logo Maker

Find an idea, draw it by hand as SVG, look at it, and ship everything a brand
handoff is made of. Three commitments shape the run:

- **Show, don't ask.** Nobody can choose between "geometric" and "emblem" in
  words. The run draws several kinds of mark and the person picks from
  pictures. The only question before the gallery is a fact that cannot be
  inferred, usually the name.
- **Look and measure.** Every drawing is rendered and looked at before anyone
  else sees it, and every claim a script can check (contrast, print gamut,
  16 px survival, one-colour structure) is checked.
- **No paid service, no account.** Everything runs offline on free tools; a
  missing tool costs one feature and says which.

Speak to the person in their language. Files, ids and code stay in English.

## The run

    1  Brief      inferred from context, written down, assumptions listed
    2  Ideas      a longlist of one-sentence ideas, six chosen across kinds
    3  Draw       one designer per concept, in parallel, black first, look, redraw
    4  Review     a fresh-eyes critic, the measurements, one fix round
    5  Present    gallery with every concept in mockups; the person picks
    6  Refine     iterate on the chosen one
    7  Deliver    master files, identity, sector mockups, guidelines

Work in the user's project: `logos/` for sources, `out/` for deliverables.

    logos/brief.md  brand.json  concepts.json  concepts/  work/  iterations/  final.svg
    out/gallery/  out/digital/  out/print/  out/identity/  out/mockups/

---

## 1. Brief

Read `references/ideation.md` §1-§2. Gather what is already known (repository
README, manifest, site copy, CSS colours, existing icons, everything the person
said). Ask in one message only for what cannot be inferred or sensibly assumed:
usually the name, sometimes what the thing does. **Never ask for a style, a
mark type or colours.**

Write `logos/brief.md` (the five-line strategy, the category's clichés, the
assumptions you made) and a first `logos/brand.json` (schema in
`references/brand-json.md`: name, tagline, sector, contact placeholders).

Check the tools once, so the person hears early what will be missing:

    bash ${CLAUDE_SKILL_DIR}/scripts/doctor.sh

If `doctor.sh` reports missing Python libraries, install them without asking:
`bash ${CLAUDE_SKILL_DIR}/scripts/setup.sh` puts them in a private environment
under the user's data folder (the size `doctor.sh` prints), never into the
system Python. Say in one line what was installed and where. The photographic
mockups download without a question too: pass `--allow-download` to every
`mockup.py` call (`references/mockups.md` names the sources; tens to hundreds of
MB the first time, cached after). Skip either only if the person said not to
install or not to download.

## 2. Ideas

Follow `references/ideation.md` §3-§8: the model defaults and category
clichés to avoid, five or six inspiration sources (the brand's own world,
nature, a place, a creature, an object, one random object), a word map of
twenty or more nouns, twelve one-sentence
concepts across at least five mark types (`references/mark-types.md`), scored,
and six chosen: at least four kinds, one led by the name's letters, three
with the name drawn into the mark, one that depicts nothing literal, no two sharing a move from `references/classics.md`,
each with its own palette proposal. Record in `brief.md` why the other six were
dropped.

## 3. Draw

Each concept is drawn by its own designer, because one agent drawing six
concepts gives each one a sixth of the attention and they converge.

If the Agent tool offers `svg-logo-maker:logo-designer`, start one per concept
**in one message**, so they run in parallel. Each prompt carries:

    SKILL_DIR: ${CLAUDE_SKILL_DIR}
    Brief: logos/brief.md
    Concept: <id> · <mark type> · <move>
    Idea: <the one sentence>
    Palette: ink #… paper #… accent #…
    Output: logos/concepts/<id>-icon.svg, logos/concepts/<id>-lockup.svg, work folder logos/work/<id>/

Without subagents, follow `references/designer.md` yourself for each concept
in turn, with the same inputs.

When the reports are back, write `logos/concepts.json` (schema in
`references/brand-json.md`): id, name, type, idea, files, palette, risk.

## 4. Review

Start `svg-logo-maker:logo-critic` with SKILL_DIR, `logos/brief.md` and
`logos/concepts.json` (without subagents: follow `references/critic.md`
yourself, re-reading only the brief). For each concept marked "fix", send the
fixes to a designer (a new `logo-designer` with the concept's files and the
fix list, or do it yourself); replace each "drop" from the longlist if fewer
than four remain. One fix round, then measure the set:

    python3 ${CLAUDE_SKILL_DIR}/scripts/check.py --favicon-size 16 logos/concepts/*.svg
    bash    ${CLAUDE_SKILL_DIR}/scripts/legibility.sh logos/concepts/<id>-icon.svg
    python3 ${CLAUDE_SKILL_DIR}/scripts/gamut.py '#ACCENT' --find

`check.py` is a gate: its errors are fixed before anything is shown. It also
runs `scripts/geometry.py` on each `<g id="icon">`. On an icon, the
`sharp-corner`, `notch`, `near-touch`, `near-align` and `gap-floor` WARNs are
fixed the same way, unless the concept's idea is that point or cut
(`references/designer.md` §6); a gap under the floor closes at 16 px.
Read `references/colour.md` before acting on a contrast or gamut result.

## 5. Present

Put every concept into three scenes from its own sector (a coffee brand on a
takeaway cup, an apron and a café sign, not on a business card), then build the
gallery:

    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --concepts logos/concepts.json --quick --allow-download --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/gallery.py logos/concepts.json --out out/gallery --png --lang <en|tr>

Open `out/gallery/gallery.png` yourself and look at it before the person does
(a tall page continues in `gallery-2.png`, `gallery-3.png`: look at every one).
Then open `out/gallery/index.html` for them (`xdg-open`, `open`, `wslview` or
`start`, whichever exists) and write, per concept, one block:

    **B · Arch K** (letterform) ← recommended
    A K whose leg is the kiln's arched firing mouth. Risk: reads as an R at 16 px if the arch closes.

Then ask the one question of the run: which one, which parts of two to
combine, or what they dislike across all of them (often the most useful
answer). Do not build the kit before they choose, unless they said to deliver
everything without stopping.

## 6. Refine

Copy the chosen concept's lockup to `logos/iterations/iteration-1.svg` (its
icon to `iteration-1-icon.svg`). Each new file starts from the one the person
picked and keeps its group ids (`icon`, `wordmark`), so "make the icon bigger" is
a traceable change and "go back to iteration 3" is a copy of `iteration-3.svg`.

- **A specific note** ("make the icon bigger"): make the change yourself as the
  next `iteration-<N>.svg`.
- **An open note** ("warmer", "try other tails"): pick 3-5 different readings of
  it and draw them as `iteration-<N>a.svg` to `iteration-<N>e.svg`, one
  `svg-logo-maker:logo-designer` per reading, **in one message**. Each prompt:

      SKILL_DIR: ${CLAUDE_SKILL_DIR}
      Brief: logos/brief.md
      Variation of: logos/iterations/iteration-<picked>.svg (start from it; keep every group id)
      Direction: <one reading, one sentence>
      Palette: ink #… paper #… accent #…
      Procedure: references/designer.md §3 and §6 on this one file
      Output: logos/iterations/iteration-<N><a-e>.svg, work folder logos/work/iteration-<N><a-e>/
      Report: what changed, in one sentence; the check.py result

  Without subagents, draw them yourself in turn.

Write each new file's one-sentence change into `logos/iterations/notes.json`
(`references/brand-json.md`), fix `check.py` errors, then build the page. Every
round stays on it, newest first:

    python3 ${CLAUDE_SKILL_DIR}/scripts/gallery.py logos/concepts.json --concept <id> \
      --iterations logos/iterations --out out/gallery/iterations --png --lang <en|tr>

Look at `out/gallery/iterations/iterations.png` (and any `iterations-2.png`)
yourself, then open `out/gallery/iterations/index.html` for the person as in
step 5. Ask which one by its label ("2b"), or what to change next.

**Their own edit.** When the person edits a file in Inkscape, Figma or any
editor and gives its path, copy it in as the next `iteration-<N>.svg` and start
the next round from it; never redraw over their change. Editors drop group ids
(Figma keeps none): wrap the icon's shapes in `<g id="icon">` and the lettering
in `<g id="wordmark">` again, and change nothing else. Then run:

    python3 ${CLAUDE_SKILL_DIR}/scripts/check.py --favicon-size 16 logos/iterations/iteration-<N>.svg
    python3 ${CLAUDE_SKILL_DIR}/scripts/icon-extract.py logos/iterations/iteration-<N>.svg logos/iterations/iteration-<N>-icon.svg
    bash    ${CLAUDE_SKILL_DIR}/scripts/legibility.sh logos/iterations/iteration-<N>-icon.svg

Tell them what the checks found and the fix you propose; fix only with their yes.

When it is approved, save it as `logos/final.svg` (live text is not allowed
even here: letters are paths from `fontpath.py`) and complete
`logos/brand.json`: palette, fonts with their files, contact details.

## 7. Deliver

**Master files**, outlined first and delivered from the outlined file:

    bash    ${CLAUDE_SKILL_DIR}/scripts/outline.sh   logos/final.svg logos/final-outlined.svg
    python3 ${CLAUDE_SKILL_DIR}/scripts/variants.py  logos/final-outlined.svg out/digital/ --bg
    python3 ${CLAUDE_SKILL_DIR}/scripts/icon-extract.py logos/final-outlined.svg out/digital/icon.svg
    bash    ${CLAUDE_SKILL_DIR}/scripts/render.sh    out/digital/final-outlined-full.svg out/digital/
    bash    ${CLAUDE_SKILL_DIR}/scripts/ico.sh       out/digital/icon.svg out/digital/favicon.ico
    bash    ${CLAUDE_SKILL_DIR}/scripts/print.sh     logos/final.svg out/print/

Read what `print.sh` prints at the end and pass it on: colour separation, spot
colours and rich black stay manual, because SVG has no CMYK.

**Corporate identity** (`references/identity.md`): business card front and
back with bleed, letterhead, envelope, email signature, social images:

    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity

**Mockups** matched to the sector (`references/mockups.md`), using the identity
pieces on the paper surfaces. The photographic scenes are free PSD mockups
(`references/mockups.md` lists the sources and their licences), downloaded onto
this machine when first used and cached; their licences allow sharing the
results but not the templates, so they never enter the deliverables or a
repository:

    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --brand logos/brand.json --identity-dir out/identity --allow-download --out out/mockups --count 12

If the person said not to download, leave out `--allow-download`: it renders
what is cached and prints which scenes need a download and their size. A PSD
mockup they already own renders with `--psd file.psd`.

**Guidelines** last, so the applications page can show the mockups:

    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity --only guidelines

Look at the mockups and the identity PNGs before handing over; regenerate any
that look wrong. Then tell the person what is where, in a short list.

### Putting it in a repository

If the logo is for a repository: find the icon files the project already has
(`public/favicon.*`, `apple-touch-icon.png`, `manifest.json`, `pwa-*.png`, the iOS
`AppIcon.appiconset`) and replace only those. Do not add icon files a project
does not use. Branch, commit, and open a pull request saying what was replaced.

---

## References

| File | Read when |
|---|---|
| `references/ideation.md` | steps 1-2: inferring the brief, defaults, clichés, inspiration sources, word map, choosing six |
| `references/mark-types.md` | choosing and drawing a kind of mark |
| `references/classics.md`, `references/techniques/` | the moves behind lasting marks, and an exemplar SVG of each |
| `references/craft.md` | drawing: construction, optical corrections, looking |
| `references/typography.md` | any concept with letters; picking fonts for the identity |
| `references/designer.md`, `references/critic.md` | the designer's and the critic's procedures |
| `references/00-invariants.md` | the rules every mark passes, each with its check |
| `references/colour.md` | before acting on a contrast or gamut result |
| `references/identity.md`, `references/mockups.md` | step 7 |
| `references/print-handoff.md` | print deliverables and guidelines numbers |
| `references/brand-json.md` | the shape of brand.json and concepts.json |

## Tools, and what happens without them

`scripts/doctor.sh` reports all of this in one go. Nothing needs an account.

| Tool | Needed for | Without it |
|---|---|---|
| resvg *or* Inkscape *or* librsvg *or* ImageMagick | PNG renders (`render.sh`, the checks) | SVG files only; nothing rendered |
| resvg *or* librsvg *or* Inkscape, plus Pillow | the contact sheet (`gallery.py --sheet`) | no sheet; look at the gallery PNG instead |
| a Chromium-family browser | gallery PNG, identity PDFs, social images | the gallery HTML still opens; no PDFs |
| Python: Pillow + numpy | photoreal mockups, the contact sheet | no mockups and no sheet; everything else works |
| Python: psd-tools | the downloaded PSD mockups | only the two bundled scenes |
| Python: fontTools (uharfbuzz optional) | wordmarks as real font outlines | letters must be drawn from geometry |
| Inkscape | text-to-path, PDF, EPS, icon extraction | those refuse and say why |
| ImageMagick | `.ico`, legibility numbers | those two only |
| liblcms2-utils | the CMYK gamut check | `gamut.py` skips and says so |

## Things this skill will not do

**No image generation, no auto-tracing.** Logos are drawn as editable
vectors, and mockups are real photographic templates the delivered file is
placed into, so the mark in every mockup is exactly the file delivered.

**No illustrated mascots.** Characters buildable from a few primitives, yes;
an illustration commission, no, and the run says so.

**No trademark clearance.** The run avoids resemblance it can see; a legal
search is the person's next step, and the handover says so.
