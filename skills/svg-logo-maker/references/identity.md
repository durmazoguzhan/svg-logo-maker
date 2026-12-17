# Corporate identity set

`scripts/identity.py` turns `logos/brand.json` into the pieces a studio hands over with a logo. This page says what each
piece is for, the sizes it uses, and the layout rules the templates in `assets/identity/` follow.

    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity
    python3 ${CLAUDE_SKILL_DIR}/scripts/identity.py --brand logos/brand.json --out out/identity --layout b --only card,social

`--layout a` is restrained: paper grounds, and the lockup carries the piece. `--layout b` is bolder: full-bleed brand
colour and a large cropped mark. Render both and show the user both; it is a choice made by looking.
`--no-marks` drops crop marks from the print PDFs and keeps the bleed. Most online printers want that version.

Run the guidelines and the carousel last, or on their own after the other pieces. The applications page uses the identity PNGs that
already exist and up to six images from `out/mockups/`. With a `story` in brand.json, the first page after the cover says
what the logo means and shows one drawing per part, that part in colour and the rest faded; without one the page is left out and the numbers close up.

## Pieces

| Piece | Files | Size (iso / us) | For |
|---|---|---|---|
| Business card | `business-card-front.{pdf,png}`, `-back.*` | 85 x 55 mm / 3.5 x 2 in | the front carries the person, the back the brand |
| Letterhead | `letterhead.pdf` (blank, page 1 and continuation), `letterhead-print.pdf`, `letterhead.png`, `letterhead-continuation.png` | A4 / US Letter | office printing (trim-size PDF) or a print shop (bleed PDF) |
| Envelope | `envelope.{pdf,png}` | DL 220 x 110 mm / #10 9.5 x 4.125 in | return address on made-up envelopes |
| E-mail signature | `email-signature.html`, `-logo.png`, `-icon.png`, `email-signature.png` (preview) | 64 px mark or a 2x lockup | paste into Gmail, Outlook, Apple Mail |
| Social | `social/avatar.png` 800x800, `x-header.png` 1500x500, `linkedin-cover.png` 1584x396, `og-image.png` 1200x630, `instagram-post.png` 1080x1080, `slide-title.png` 1920x1080 | px | profiles, link previews, a first post, a deck |
| Pattern | `pattern/pattern-{paper,ink,accent}.{svg,png}` | one seamless tile each | wrapping paper, a box lining, the side of a bag, a fabric print |
| Carousel | `social/series-1.png` to `series-5.png` | 1080 x 1350 px (4:5) | one swipe post that launches the logo |
| Guidelines | `brand-guidelines.{html,pdf}` | A4 / Letter landscape | the rules, for whoever uses the logo next |

The flat PNGs have the piece's own aspect ratio without bleed. The card PNG is 1200 px wide (about 360 dpi), the
letterhead 1700 px and the envelope 1600 px. The mockup compositor prints these onto paper surfaces. The letterhead PNG
carries a sample letter because a blank sheet looks unreal in a photo; the PDFs are blank templates.

`source/` keeps the HTML each piece was printed from. Edit brand.json and re-run rather than editing those files.

## Words

Every word on the pieces comes from `assets/identity/strings/<lang>.json`; `lang` in brand.json picks the file and
`texts` replaces single entries (`brand-json.md`). The mockup screens use the same file. Never copy or patch the scripts
to translate a piece.

## Pattern and carousel

The pattern repeats the mark, every second column half a row lower, turned by -15 degrees and at 18 % strength: a
texture behind the logo, not a second logo. The guidelines allow three angles, as they allow a set of colours:
upright, tilted by 15 degrees, and turned by 90 degrees. The tile has whole-number sides, so its PNG repeats without a
seam. The guidelines draw the same pattern as vectors.

The carousel's frames: the reversed logo on ink; the logo and the two colours on one wide page cut into frames 2 and 3, so
the cut logo invites a swipe; the pattern on the accent; a photo. The cut may go through the logo, never through the
tagline. Without a mockup the last frame shows the business card and `NOTES.txt` says so.

## Platform sizes, from the platforms' own help pages

- X header 1500x500 and profile photo 400x400: "Recommended dimensions for profile images are 400x400 pixels.
  Recommended dimensions for header images are 1500x500 pixels." The same page warns that "60 pixels on the top and
  bottom could be cropped". https://help.x.com/en/managing-your-account/common-issues-when-uploading-profile-photo
- LinkedIn profile cover 1584x396: "1584 (w) x 396 (h) pixels (recommended)".
  https://www.linkedin.com/help/linkedin/answer/a568217
- Open Graph 1200x630: "Use images that are at least 1200 x 630 pixels for the best display on high resolution
  devices", and "keep your images as close to 1.91:1 aspect ratio as possible".
  https://developers.facebook.com/docs/sharing/webmasters/images/
- Instagram 1080 wide: photos are kept "up to a width of 1080 pixels" when the ratio is "between 1.91:1 and 3:4". A
  square and the carousel's 4:5 are inside that range. https://help.instagram.com/1631821640426723
- The avatar is 800x800, twice X's 400x400. It also covers LinkedIn's 400x400 Page logo.
- The slide is 1920x1080, a 16:9 deck at full HD. No platform defines it.

Pages read on 2026-12-14. Sizes change: read the pages again before you trust these numbers for a launch.

## Layout rules the templates follow

**Grid and margins.** Cards keep all content 6 mm inside the trim (4 mm is the floor). The letterhead text column
starts 25 mm from the left on A4, after DIN 5008, and 1 in on Letter. The recipient block sits where a window envelope
shows it. Fold marks are at 105 and 210 mm on A4 and at thirds on Letter, with a punch mark at mid-height. Envelopes
keep 10 mm clear on every side and keep the right two-thirds free for the address and the postage. The guidelines use
landscape pages with 18 mm margins on a 12-column grid.

**Type.** The brand faces come from `type.*.file` through `@font-face`. Without a file the script uses the installed
family, then a system sans, and writes the substitution to `NOTES.txt`. Nothing prints under 7 pt; contact lines are
7.5 pt and letter body text 10 pt. The display face is for names and headings only.

**Colour.** Paper and ink carry the surfaces. The accent is used for small type only when it clears 4.5:1 against the
paper; otherwise it is kept for rules and marks, and that type is set in ink. Muted greys are mixed from ink toward
paper and stop at 5:1. On the accent, type and the one-colour logo are ink when ink contrasts more than white does;
otherwise they are paper, or white where only white reaches 4.5:1.

**Which logo where.** The lockup goes on light grounds. The reversed lockup goes on ink: the ink turns to paper and the
accent stays. On the accent ground, a one-colour logo is used. A dark mark never sits on a dark ground. A missing
`lockup_reversed`, `icon_reversed` or `mono_*` is derived by recolouring, and `NOTES.txt` says so. Every one-colour
logo is painted from `mono_dark` and `icon_mono`, which keep the holes the colours stood for; without them the coloured
drawing is used only when no part of it is set apart by colour alone, and `identity.py` stops otherwise. Large cropped marks
are tonal: the mark recoloured a few percent off its ground, so it reads as texture and not as a second logo.

**Print.** The PDFs carry 3 mm bleed (iso) or 0.125 in (us). Crop marks are 0.3 pt, which is above the 0.25 pt hairline
floor. They start one bleed outside the trim, so they never print into the bleed. Expected page sizes with marks:
the card is 85+18 x 55+18 mm (iso) or 88.9+18.35 x 50.8+18.35 mm (us); `--no-marks` gives trim + 2 x bleed. Chromium
cannot write PDF/X boxes (TrimBox, BleedBox), so tell the printer the trim size. Colours stay RGB in the PDF; the
printer separates them. The guidelines show the CMYK values for that conversion.

**Clear space and minimum size** are measured from the drawing, not its file box. The lockup is rasterised to find its
visible bounds, and its `icon`, `wordmark` and `descriptor` groups are measured one at a time. Clear space x is half the
height of the mark. The minimum size is the largest of three limits: the mark at 16 px / 5 mm tall, the wordmark at
8 px / 2 mm tall (about the cap height of 8 pt type), and a line under the name (`<g id="descriptor">`) at 6 px / 1.5 mm. Without a rasteriser (resvg, rsvg-convert or Inkscape), the viewBox is used and
`NOTES.txt` says so.

**CMYK** comes from `gamut.py`'s ICC round trip when `transicc` is installed. Without it the values come from a naive
formula and are labelled approximate. With a generic profile, the numbers rank colours; re-run them with the printer's
profile when there is a job.

## E-mail signature

Mail clients block data-URI and attached images, and Outlook for Windows renders with Word. For those reasons the snippet
uses tables, inline styles and system fonts. Its images point at `https://YOUR-SITE.example/brand/`: upload the two
PNGs and replace that address. The comment at the top of the file says the same for the person who opens it.
