---
name: svg-logo-maker
description: |
  Designs original logos and complete brand identities. Each logo is drawn from
  scratch as SVG, around what the brand does and who it is for, and shown on a
  real product of the sector, so the person chooses by looking. The finished
  identity includes photoreal mockups, business cards, letterhead, envelope,
  email signature, a pattern, social images, brand guidelines, colour variants,
  favicons, a .ico and print files. Use when the user asks to create,
  design or redesign a logo, wordmark, monogram, brand mark, app icon or
  favicon, wants a brand identity, brand kit, stationery or logo mockups, or
  asks for a logo for a repo or product. Needs no API key and no account.
license: MIT
model: opus
effort: medium
---

# SVG Logo Maker

Draw a lot, let the person choose by looking, and ship everything a brand
handoff is made of. Three commitments shape the run:

- **Show, don't ask.** Nobody can choose between "geometric" and "emblem" in
  words. The only question before the sheet is a fact that cannot be inferred,
  usually the name.
- **Their taste decides, not yours.** You do not recommend a sketch, rank the
  sheet or leave one out because you find it average: what is plain to one
  person is right to another. You only catch faults, such as a name that reads
  wrong, a place too thin to print or an accident in the drawing.
- **No paid service, no account.** Everything runs offline on free tools; a
  missing tool costs one feature and says which.

Speak to the person in their language. Files, ids and code stay in English.

## The run

    1  Brand      who it is, who chooses it, where the logo lives
    2  Manners    four ways of drawing that suit this customer
    3  Sketch     one sketcher per manner, in parallel: many tries, four finals each
    4  Check      a reader who does not know the name; each faulty sketch goes back once
    5  Choose     one numbered sheet; the person picks
    6  Refine     clean the pick, put it in scenes, iterate
    7  Deliver    master files, identity, sector mockups, guidelines

Work in the user's project: `logos/` for sources, `out/` for deliverables.

    logos/brief.md  brand.json  sketches/  concepts.json  concepts/  iterations/  final.svg
    out/sketches/  out/gallery/  out/digital/  out/print/  out/identity/  out/mockups/

Somebody who already has a logo and wants the kit starts at step 7.

---

## 1. Brand

Follow `references/brand-world.md` §1-§3: infer from the repository or the
conversation, ask in one message only for what cannot be inferred (**never for a
style, a kind of mark or colours**), write `logos/brief.md` with the list of
things from the brand's world, and a first `logos/brand.json`
(`references/brand-json.md`).

Check the tools once, so the person hears early what will be missing:

    bash ${CLAUDE_SKILL_DIR}/scripts/doctor.sh

If `doctor.sh` reports missing Python libraries, install them without asking:
`bash ${CLAUDE_SKILL_DIR}/scripts/setup.sh` puts them in a private environment
under the user's data folder (the size `doctor.sh` prints), never into the
system Python. Say in one line what was installed and where. The photographic
mockups download without a question too: pass `--allow-download`
(`references/mockups.md` names the sources; tens to hundreds of MB the first
time, cached after). Skip either only if the person said not to install or not
to download.

## 2. Manners

Follow `references/brand-world.md` §4: four manners for this customer, two or
three sentences each, written into `brief.md`. Tell the person in one or two
sentences who you are drawing for, so a wrong assumption surfaces early, and go
on without waiting.

## 3. Sketch

If the Agent tool offers `svg-logo-maker:logo-sketcher`, start one per manner
**in one message**, so they run in parallel. Each prompt carries only:

    SKILL_DIR: ${CLAUDE_SKILL_DIR}
    Brief: logos/brief.md
    Manner: <its two or three sentences>
    Folder: logos/sketches/r1-<manner>/

Add no idea, subject, example or favourite: a sentence that says what to draw
gives an illustration of the sentence. Without subagents, follow
`references/sketch.md` yourself, one manner after the other.

Each folder has to pass `scripts/sketches.py check`; send a folder that does not
back to its sketcher with the output.

## 4. Check

    python3 ${CLAUDE_SKILL_DIR}/scripts/sketches.py read logos/sketches/r1-* --out out/sketches

numbers the sketches in shuffled order and writes the readers' pictures. Start
`svg-logo-maker:sketch-checker` twice in one message, once as it is and once with
`model: opus`: Sonnet is the better judge of what does not look like a logo, Opus
of letters, thin places and shapes in the gaps. Give each exactly this, with
absolute paths and **without the brand's name or sector**:

    Instructions: ${CLAUDE_SKILL_DIR}/references/check-sketches.md
    Pictures: out/sketches/read/
    Output: out/sketches/checks-1.json   (checks-2.json for the second)
    Languages: <the languages the brand's customers read, besides English, e.g. Turkish>

Without subagents, do it yourself and say so to the person: you know the name,
so you will miss a letter that reads wrong. Then:

    python3 ${CLAUDE_SKILL_DIR}/scripts/sketches.py faults --brand logos/brand.json --out out/sketches

prints per folder what to FIX and what to LOOK at. Send each sketcher its lines
once (SendMessage to the same agent, or a new one with the folder and the lines).
Afterwards run `check` and `read` again and have two new checkers read the
pictures again. One round; what is left is shown as it is, and the sheet says at its
number when a name is still misread, or when something rude still comes to mind:
on average to at least five of ten, or to every reader at all.
Tell the person in plain words what it is: they decide, but they must know.

## 5. Choose

    python3 ${CLAUDE_SKILL_DIR}/scripts/sketches.py sheet logos/sketches/r1-* --brand logos/brand.json --out out/sketches --allow-download --lang <en|tr>

prints each logo on one product of the sector (from a few seconds to half a
minute each, three at a time) and writes `out/sketches/sheet.png`. Look at it yourself, only for
faults. Then open it for the person (`xdg-open`, `open`, `wslview` or `start`,
whichever exists) and say in two or three lines who the logos were drawn for,
what you assumed, and how the sheet is read. Do not describe the sketches and do
not say which one you like.

Ask one question: which numbers they like, or which ones they would never use
and why. Both answers work, and the reasons are worth the most. Then:

- **They pick one:** go on to step 6.
- **They like two to six, or parts of them** ("the emblem of 30, the letters of
  25"): put the finalists side by side, `30+25` being emblem + lettering:

      python3 ${CLAUDE_SKILL_DIR}/scripts/finalists.py 19 30 30+25 --sketches out/sketches --brand logos/brand.json --out out/finalists --lang <en|tr>

  Open `out/finalists/places.png` for them: on white, on near-black, small and in
  one ink, with nothing but the logo changing. A sketch on a coloured ground adds
  a column that shows each one on its own ground. With two to four left, show
  `grounds.png` too: twelve grounds. The script's `--help` shows how to set one
  drawing in two palettes. Pass on what it prints, above all a logo without an
  emblem, which is often unreadable as an icon. Here you may say which one holds
  up best and why, from what the pictures show. A combination starts step 6 from
  `out/finalists/30+25.svg`.
- **They like an emblem but not the letters beside it** ("16 with other
  lettering"): show the emblem beside several letterings, chosen by eliminating
  letters. Start with the sketch's own letters and six to ten typefaces of
  different kinds (`references/typography.md`), each set by `fontpath.py`:

      python3 ${CLAUDE_SKILL_DIR}/scripts/lettering.py start --emblem 16 --sketches out/sketches --brand logos/brand.json
      python3 ${CLAUDE_SKILL_DIR}/scripts/lettering.py add --sketch 16 --note "<in their language>"
      python3 ${CLAUDE_SKILL_DIR}/scripts/lettering.py add --font "<family>" --weight 700 --tracking -15
      python3 ${CLAUDE_SKILL_DIR}/scripts/lettering.py sheet --lang <en|tr>

  Open `out/lettering/sheet.png` for them and ask which letters to drop. Then
  `drop H J`. A request about one option is a new option under the next letter,
  with `--of`: a lighter weight is `--weight`, a capital or lower case is
  `--text`, a hand-drawn change (a thinner stroke of the sketch's own letters) is
  an SVG with `<g id="wordmark">` given by `--file`. Run `sheet` again after each
  answer. When they choose, `pick M`; step 6 starts from `out/lettering/M.svg`.
- **They like one but want to see more of it:** start one `logo-sketcher` with
  `Variation of: <the files of that number>` and their words instead of a
  manner, folder `logos/sketches/r2-<number>/`, and repeat steps 4 and 5 for
  that folder. Numbers go on counting, so "17" stays 17.
- **They keep some and object to others, without a pick:** put what their reasons
  say about the brand into `brief.md` in their words. Draw a second round of up to
  four folders `logos/sketches/r2-<name>/`: one `Variation of:` for each of up to
  three kept sketches or ideas, the rest in new manners. Then steps 4 and 5 for
  those folders; numbers go on counting.
- **They turn everything down:** take their reasons, choose new manners and
  draw a new round. Never argue for a sketch.

Do not build the kit before they choose, unless they said to deliver everything
without stopping.

## 6. Refine

**Clean the pick.** For each chosen number (`out/sketches/key.json` names its
files) follow `references/craft.md` and write `logos/concepts/<number>-icon.svg`
(512 x 512, no ground) and `logos/concepts/<number>-lockup.svg`, with the groups
`icon` and `wordmark`. Keep the form the person chose; look at the clean version
beside the sketch. A logo that is the name alone has no icon yet: say so,
and draw one from a detail of its own lettering (a cut, a terminal, the way two
letters meet), or let them choose an emblem from the sheet with `finalists.py`.
A single letter only when the brief's `Heart` line gives it a reason. Clean the one-ink version too,
`logos/concepts/<number>-mono.svg` and `<number>-icon-mono.svg`, from the sketch's `final-N-lockup.svg` or the
finalist's `<name>-ink.svg`: what colour told apart is a real hole there. Every one-colour logo (on the accent, in one
ink, on a product that prints one colour) is painted from it, and `gallery.py` and `identity.py` stop when a logo with
parts that only colour sets apart has none. List the picks and these files in `logos/concepts.json`
(`references/brand-json.md`), then measure:

    python3 ${CLAUDE_SKILL_DIR}/scripts/check.py --favicon-size 16 logos/concepts/*.svg
    bash    ${CLAUDE_SKILL_DIR}/scripts/legibility.sh logos/concepts/<number>-icon.svg
    python3 ${CLAUDE_SKILL_DIR}/scripts/gamut.py '#ACCENT' --find

`check.py` errors are fixed before anything is shown. Its geometry WARNs
(`sharp-corner`, `notch`, `near-touch`, `near-align`, `gap-floor`) are fixed
unless that place is what the person chose the mark for. Read
`references/colour.md` before acting on a contrast or gamut result. Then show
the picks in their sector's scenes:

    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --concepts logos/concepts.json --quick --allow-download --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/gallery.py logos/concepts.json --out out/gallery --png --lang <en|tr>

Look at every `out/gallery/gallery*.png` yourself, then open
`out/gallery/index.html` for the person and ask which one, or what to change.

**Iterate.** Copy the chosen lockup to `logos/iterations/iteration-1.svg` (its
icon to `iteration-1-icon.svg`). Each new file starts from the one the person
picked and keeps its group ids, so "make the icon bigger" is a traceable change
and "go back to iteration 3" is a copy of `iteration-3.svg`.

- **A specific note** ("make the icon bigger"): make the change yourself as the
  next `iteration-<N>.svg`.
- **An open note** ("warmer", "try other tails"): pick 3-5 different readings of
  it and draw them as `iteration-<N>a.svg` to `iteration-<N>e.svg`, each from
  the picked file, keeping every group id. Draw them yourself, one after the
  other; `references/craft.md` is the procedure.

- **A colour note** ("a coloured negative space", "gradient versions", "the
  emblem in colour and the name plain", "other palettes and grounds"): the
  drawing stays and only colour changes, so show colourways of the picked file.
  Give each reading of the note its own number, three to eight at a time:

      python3 ${CLAUDE_SKILL_DIR}/scripts/colourways.py start --lockup logos/iterations/iteration-<N>.svg
      python3 ${CLAUDE_SKILL_DIR}/scripts/colourways.py add "icon=#3124ED>#1CA1CF@135" "y=#1CA1CF" --note "<in their language>"
      python3 ${CLAUDE_SKILL_DIR}/scripts/colourways.py sheet --lang <en|tr>

  `--help` lists the parts and paints. A colour on a shape that is not in the
  drawing yet (a coloured negative space, one part of a letter) needs that shape
  drawn first, as the next iteration with its own id; give the round that file
  with `--lockup`. Open `out/colourways/sheet.png`, ask which numbers to drop,
  and pass on its LOOK lines. A variant of one number is `add --of 26`, which
  makes 26a. With one to four left, show `grounds 22 26` too. Never make up a
  shade for a dark or coloured ground: give `--dark` colours from the brand's
  palette, or let the rule turn the part into the name's colour (a gradient
  keeps its stops that still read and swaps the others for its own colours). When they
  choose, `pick 26a`, and copy `out/colourways/26a.svg` in as the next iteration.
  A gradient is for screens: `26a-flat.svg` beside it is the flat master for
  print (each gradient part in its stop that reads best on white). Show it to
  the person, and list it as `logo.lockup_flat` in `brand.json`.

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
`logos/brand.json`: the logo files with its one-ink versions (`mono_dark`, `icon_mono`), palette, fonts with their files, contact details, `lang`
(the person's language), and under `texts` the words this brand would print: its
menu, its button, a short letter it would send. Under `story` goes what the logo
says, in the same language: the `idea` from `logos/concepts.json` in one
sentence, then which part of the drawing says what and where it is (`show`).
Take a part's meaning from the approved drawing, the sketcher's `notes.md` and
what the person said; a part drawn for its form alone, or only in the manner's
style, is left out, and a mark without an idea gets no `story`. Before writing
it, read what strangers saw in the chosen sketch (two numbers for an emblem
joined to another's lettering):

    python3 ${CLAUDE_SKILL_DIR}/scripts/sketches.py seen <number> --out out/sketches

A thing they saw that is still in the approved drawing either gets its meaning
in the story, or you tell the person and, with their yes, change the drawing so
it is gone. Never invent a meaning the drawing does not have. Read the story to
the person with the final logo, so they can correct it.

**The tagline.** Every identity piece and mockup prints `tagline`. When the
person did not give one, or asks for another, offer a tagline round before step
7. Write ten to sixteen lines from what the brand is and wants to become: the
brief's vision and the person's own words about where it is going, not the
narrowest reading of its sector (a platform that will predict many things is
not "know when your customer churns"). Vary the kind of line: a promise, a
question it answers, an image, a short claim, and the languages its customers
read. Do not rank them.

    python3 ${CLAUDE_SKILL_DIR}/scripts/taglines.py add "<line>" "<line>" ...
    python3 ${CLAUDE_SKILL_DIR}/scripts/taglines.py sheet --brand logos/brand.json --lang <en|tr>

Open `out/taglines/sheet.png` and ask which numbers to drop. Then `drop 1 2 3`,
and add new lines when they ask; numbers go on counting. When they turn every
line down, write all new ones from their reasons. A brand may keep several
lines: `keep 34 17 30 --primary 34 --use 17="<where>"` writes the primary into
`tagline` and the others into `secondary_taglines` (`references/brand-json.md`).

## 7. Deliver

**Master files**, outlined first and delivered from the outlined file:

    bash    ${CLAUDE_SKILL_DIR}/scripts/outline.sh   logos/final.svg logos/final-outlined.svg
    python3 ${CLAUDE_SKILL_DIR}/scripts/variants.py  logos/final-outlined.svg out/digital/ --bg
    python3 ${CLAUDE_SKILL_DIR}/scripts/icon-extract.py logos/final-outlined.svg out/digital/icon.svg
    bash    ${CLAUDE_SKILL_DIR}/scripts/render.sh    out/digital/final-outlined-full.svg out/digital/
    bash    ${CLAUDE_SKILL_DIR}/scripts/ico.sh       out/digital/icon.svg out/digital/favicon.ico
    bash    ${CLAUDE_SKILL_DIR}/scripts/print.sh     logos/final.svg out/print/

When the logo has a gradient, give `print.sh` its flat master
(`logo.lockup_flat`) instead of `final.svg`: print cannot carry a gradient.
Read what `print.sh` prints at the end and pass it on: colour separation, spot
colours and rich black stay manual, because SVG has no CMYK.

**Corporate identity** (`references/identity.md`): business card front and
back with bleed, letterhead, envelope, email signature, social images and the
mark as a seamless pattern (mockups print it on bags and boxes):

    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity

When the person asks for a lacquered, varnished or spot-UV card, add the optional back whose large mark is clear gloss:
`--only spot-uv` writes the inks, the varnish separation for the printer, a picture of the card in light and
`spot-uv/PRINTER.txt`. Pass on what `PRINTER.txt` says about the varnish at the edge and the share it covers;
`references/identity.md` names what print shops ask for. Mention once at the handover that this back exists.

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

**Guidelines and the carousel** last, so they can show the mockups. The carousel
is five frames to post in order (`social/series-1.png` to `-5.png`); its last
frame is the first mockup, or the one you name with `--series-photo` when
another shows the logo better in a tall crop:

    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity --only guidelines,series

Look at the mockups, the identity PNGs, the five frames and, when there is a
`story`, page 2 of `brand-guidelines.pdf` before handing over (is the coloured
part the one its text names?); regenerate any that look wrong. Then tell the
person what is where, in a short list. Where each social image is uploaded is in
`social/UPLOAD.txt`; for a repository's link card it is GitHub's own setting, not a
file in the repository.

### Putting it in a product's repository

If the logo is for a product with a repository, list every place it shows:

    python3 ${CLAUDE_SKILL_DIR}/scripts/logo-places.py <repo> --name "<Brand>"

It only reads. It prints the icon files, the lines that point at icons and link previews, pages with no icon, README
logos, the name written as text where a logo could stand, the lists that decide what ships, and the places outside
the repository. `references/product-repo.md` says which delivered file goes where. Replace what exists, give a page
without an icon the standard three links, and add no icon file a product does not use. Make the changes in a branch of
that repository, never with the plugin's scripts. Open one pull request that says what was replaced, what was added and
what is left outside the repository (a sign-in provider, GitHub's social preview, app stores). Merge and deploy only
when the person asks.

---

## References

| File | Read when |
|---|---|
| `references/brand-world.md` | steps 1-2: the brief, the brand's world, the manners |
| `references/sketch.md` | step 3: the sketcher's whole instruction |
| `references/check-sketches.md` | step 4: the blind reader's whole instruction |
| `references/craft.md` | step 6: cleaning the chosen sketch, optical corrections, the lockup |
| `references/typography.md` | letters; picking fonts for the identity |
| `references/00-invariants.md` | the rules every finished mark passes, each with its check |
| `references/colour.md` | before acting on a contrast or gamut result |
| `references/classics.md` | why some marks last, when the person asks or a refinement stalls |
| `references/identity.md`, `references/mockups.md` | step 7 |
| `references/product-repo.md` | step 7, putting the logo into a product's repository |
| `references/print-handoff.md` | print deliverables and guidelines numbers |
| `references/brand-json.md` | the shape of brand.json, concepts.json and the readers' checks |

## Tools, and what happens without them

`scripts/doctor.sh` reports all of this in one go. Nothing needs an account.

| Tool | Needed for | Without it |
|---|---|---|
| resvg *or* Inkscape *or* librsvg *or* ImageMagick | PNG renders (`render.sh`, the checks) | SVG files only; nothing rendered |
| resvg *or* librsvg *or* Inkscape, plus Pillow and numpy | the sketch sheet (`sketches.py`) | no sheet; open the sketch SVGs one by one |
| a Chromium-family browser | the finalists, gallery PNG, identity PDFs, social images | the gallery HTML still opens; no PDFs |
| Python: Pillow + numpy | the sketch sheet, the finalists, photoreal mockups | none of those three; everything else works |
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
