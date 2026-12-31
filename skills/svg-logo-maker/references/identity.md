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
| Social | `social/avatar.png` 800x800, `x-header.png` 1500x500, `linkedin-cover.png` 1584x396, `og-image.png` 1200x630, `instagram-post.png` 1080x1080, `slide-title.png` 1920x1080, `github-preview.png` 1280x640; `UPLOAD.txt` says where each goes | px | profiles, link previews, a GitHub repository, a first post, a deck |
| Pattern | `pattern/pattern-{paper,ink,accent}.{svg,png}` | one seamless tile each | wrapping paper, a box lining, the side of a bag, a fabric print |
| Carousel | `social/series-1.png` to `series-5.png` | 1080 x 1350 px (4:5) | one swipe post that launches the logo |
| Guidelines | `brand-guidelines.{html,pdf}` | A4 / Letter landscape | the rules, for whoever uses the logo next |
| Spot-UV back (optional) | `spot-uv/business-card-back-spot-uv.{pdf,png}`, `-varnish.{pdf,png}`, `-gloss.png`, `-scene.jpg`, `PRINTER.txt` | the card's size | a card back whose large mark is clear gloss on a matte ground |

The flat PNGs have the piece's own aspect ratio without bleed. The card PNG is 1200 px wide (about 360 dpi), the
letterhead 1700 px and the envelope 1600 px. The mockup compositor prints these onto paper surfaces. The letterhead PNG
carries a sample letter because a blank sheet looks unreal in a photo; the PDFs are blank templates.

`source/` keeps the HTML each piece was printed from. Edit brand.json and re-run rather than editing those files.

## Words

Every word on the pieces comes from `assets/identity/strings/<lang>.json`; `lang` in brand.json picks the file and
`texts` replaces single entries (`brand-json.md`). The mockup screens use the same file. Never copy or patch the scripts
to translate a piece.

## Spot-UV card back

Only `--only spot-uv` makes it; the default run leaves it out. SKILL.md step 7 says when to render it.

The back carries the small logo in the lower left, printed, and the icon at 1.33 times the card's height in clear
varnish with no ink, so it shows only as gloss against the matte ground and runs off the top, the bottom and the right.
The large mark starts at 28 % of the card's width, or further right until none of it falls within 2 mm of the printed
logo. It is drawn from the one-ink icon (`icon_mono`), so a hole that colour stood for stays a hole in the varnish. The
ground is ink in layout `a` and the accent in layout `b`.

A printer needs the varnish as a separation of its own. The script writes it as a second PDF with the same page,
bleed and crop marks as the inks, black where the varnish goes and white elsewhere, and converts it to DeviceGray with
Ghostscript, so the black separates to the K plate alone. Chromium's RGB black separates to all four plates (Ghostscript's
`inkcov` device reads the same coverage on C, M, Y and K), and a shop that makes its screen from K would get a partial
one. Without Ghostscript the PDF stays RGB and `PRINTER.txt` asks the printer to read it as 100 % K.

What print shops ask for in that file, read on 2026-12-31:

- A separate file, 100 % K, the same alignment and bleed: "All Spot UV areas must be set to 100% black (C: 0%, M: 0%,
  Y: 0%, K: 100%). Provide the SPOT UV file as a separate PDF file containing only SPOT UV elements. Ensure perfect
  alignment between the SPOT UV file and the main artwork. Include a 0.125-inch (3mm) bleed".
  https://axiomprint.com/pages/file-preparation-guide
- Black and white only: "Use exactly 100% K (C:0 M:0 Y:0 K:100) to indicate where you would like the foil or uv added.
  White will indicate no UV. Spot UV or foil mask files are always uploaded as a separate file."
  https://vermillionsilkcards.com/pages/file-preparation
- The same crop marks: "This second file must register with the first one (same crop marks). [...] No half-tones, no
  gradients. Only 100% black is admissible." https://www.colorcopiesusa.com/raised-print-spot-uv-business-cards
- A limit for raised spot UV: "Raised Spot UV should not fill more than 30% of the business card surface or there is
  potential for your cards to stick together." (Vermillion Silk, above); "Do not apply spot UV on more than 30% of the
  area on the side." (ColorCopiesUSA, above, for raised UV on velvet cards).
- A bare edge at some shops: "Leave at least a 5mm (approximately 0.20″) varnish-free area around the edges. Extending
  the varnish to the edge of the card creates a high possibility of the varnish peeling off."
  https://businessnow.ca/instructions-for-spot-uv-business-cards

Shops differ on the edge: Axiom asks for the varnish to bleed, Business Now for 5 mm without it. The design runs off
the card as it was chosen; `--uv-inset 5` keeps the varnish 5 mm inside the trim for a shop that wants that.
`PRINTER.txt` gives the share of the side under varnish, says when it is over the 30 % raised-UV limit, and says
whether the varnish reaches the trim.

The gloss picture lights the flat print and the separation together: matte stock spreads the light, the varnish
mirrors bright bands and has a thin edge. The scene lays that card on a grey desk. Neither is a photographic template,
so they never stand in for one in `out/mockups/`.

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
- GitHub social preview 1280x640: "Your image should be a PNG, JPG, or GIF file under 1 MB in size. For the best quality
  rendering, we recommend a size of at least 640 by 320 pixels (1280 by 640 pixels for best display)." Where: "Under
  your repository name, click Settings [...] Under "Social preview", click Edit." Which repositories: "You can upload an
  image to a public repository, or to a private repository to which you have previously uploaded an image. Your image
  can only be shared from a public repository." The page also says "If you aren't sure, we recommend using an image with
  a solid background", so the image is opaque.
  https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview
  Who: the repository roles table gives "Create and edit repository social cards" to Maintain and Admin only.
  https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization
  The image uses the link preview's layout at GitHub's 2:1 size; `og-image.png` (1.91:1) is not the file for it.

Pages read on 2026-12-14; GitHub's two pages on 2026-12-31. Sizes change: read the pages again before you trust these numbers for a launch.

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
