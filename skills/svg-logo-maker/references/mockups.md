# Photo mockups

Where the photos come from, the rule about downloads, and how to run, check and extend the set.

---

## Sources and licences

The photo mockups are free PSD files from three sites. The catalogue is `assets/scenes/psd-items.json`: one entry
per item page, with its `source`, group, sector scores and zip size; its `sources` block holds each licence URL.

| source | licence | what it says |
|---|---|---|
| mockups-design.com (`md-` ids) | https://mockups-design.com/license/ | use "for any purpose, including commercial purposes", "No Source Attribution Requirement"; "You may not distribute Mockup files ... in an open format, such as PSD"; "After modifying (replacing the sample design with your own) and saving the Mockup as a flattened graphic file, further distribution in this form is permitted." |
| mrmockup.com (`mr-` ids) | https://mrmockup.com/licenses/ | "All our freebie products are royalty free for use in both personal and commercial projects", no attribution required; "You cannot however resell or redistribute our product as is (PSD files)." |
| psdsuckers.com (`ps-` ids), its own items only | https://www.psdsuckers.com/license/ | "royalty free for use in both personal and commercial projects"; "You cannot redistribute(even for free), resell, lease, license, sub-license or offer our resources to any third party." A download that redirects to another site is refused. |

So no PSD and no blank image from these sites is ever committed or copied into `out/`. The script downloads a PSD
onto the user's machine through the site's own free download steps, keeps it in a cache
(`${CLAUDE_PLUGIN_DATA}/mockups`, else `${XDG_CACHE_HOME:-~/.cache}/svg-logo-maker/mockups`, then
`<source>/<item>`), and writes only the flattened JPEG with the user's design. That JPEG is theirs to use.

Two offline scenes ship in `assets/scenes/` (generated images, see `SOURCES.md`). They are what you get with no
cache, no network or no psd-tools.

## Downloads

Each zip is 4 to 290 MB. The skill passes `--allow-download` without asking, and the README says that the plugin
downloads these files. The flag exists so that a direct call (CI, another script) never downloads by surprise.
If the person says not to download, leave it out: the script then names the chosen scenes that need a download and
their total size, and renders the cached and offline ones. Once downloaded, an item is reused from the cache.

A download fetches one named file for this run, with the User-Agent `svg-logo-maker mockup fetch`; it does not
follow links. robots.txt rules are written for crawlers (RFC 9309: "Crawlers are automated clients"), so they do
not decide which sources are used here; each site's licence does.

## Run it

    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --brand logos/brand.json --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --brand logos/brand.json --allow-download --count 10 --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --brand logos/brand.json --scenes md-coffee-cup,mr-storefront-cafe --allow-download --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --brand logos/brand.json --psd ~/Downloads/mockup.psd --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --concepts logos/concepts.json --quick --out out/mockups
    python3 ${CLAUDE_SKILL_DIR}/scripts/mockup.py --list

`--quick` picks three scenes per concept (a paper piece, the sector's best object, one more from another group),
cached and offline scenes first, so the gallery does not wait on a download. A PSD scene takes 15-25 s to
flatten; an offline scene under a second. PSD scenes need psd-tools (`bash scripts/setup.sh`); without it the
script says so and uses the offline scenes.

Paper surfaces (cards, letterhead, envelope) print `business-card-front.png`, `business-card-back.png`,
`letterhead.png` and `envelope.png` from `--identity-dir` (default `out/identity/`). Build the identity first. When
one is missing, the script draws a plain placeholder and says so. A `pattern` surface repeats
`pattern/pattern-<ground>.png` from the same folder, or stays one flat colour without it.

## How scenes are picked

`sector` in brand.json is free text. The script maps it to one of coffee, bakery, food, fashion, beauty, health,
tech, fitness, finance, realestate, hospitality, retail, logistics, furniture, education, or general. `psd-items.json` holds
two tiers:

- `sector_sets`: for each sector, 3-5 objects a business of that sector really uses (for coffee: a takeaway cup,
  a coffee bag, a café front, a mug, a menu). The gallery and the full set start here.
- `universal_set`: pieces every brand has (business card, stationery, tote, t-shirt, office wall logo, phone app
  screen, laptop website, sign, notebook). The full set fills from here.

`--quick` (the gallery, three images a concept) takes three sector-tier scenes, cached and smaller downloads
first, and no business card unless the sector leads with paper (finance, real estate); `--count 1`, the sketch sheet's picture, keeps
the same rule. `--count 12` takes the
whole sector tier, then the universal tier, with at most two paper scenes. A sector with fewer than three
sector-tier scenes fills from the universal tier and the script says so; general or unknown sectors get the
universal tier. Pass `--scenes` when the brief names other objects; `--list` shows each scene's tiers.

Gaps (no fitting free item found on the three sources): a medical uniform or scrubs (health uses a polo), a gym
bag (fitness), a barista wearing an apron in a café (coffee uses the bib apron on its own and a cup in a hand).

## What to look at

Open every JPEG. Drop a scene when the mark is too large or too small for the object, sits on the wrong part of
it (over a seam, under a handle), shows the site's sample design on a surface the script missed, or the object
does not fit the brand.

## Adding an item

1. Pick an item page on one of the three sites. Add an entry to `psd-items.json` with `id` (`md-`, `mr-` or
   `ps-`), `source` (`mockups-design`, `mrmockup` or `psdsuckers`), `page`, `title`, `group` and `sectors`.
2. Run `python3 tools/scenes/survey_items.py --ids <id>`. It checks the page and records the zip name and size;
   it downloads nothing.
3. Render it once with each test brand: `mockup.py --scenes <id> --allow-download --out /tmp/x`. If something
   is wrong, read the layers with `tools/scenes/inspect_psd.py <cached psd>` and fix it in the entry:
   - `design`: a regular expression on smart-object names, when the default choice is wrong. By default the
     script takes the smart objects inside a group named Design, else those under a group named Mockup, else
     the ones whose name says design, logo, your image, smart object or screen.
   - `surfaces`: a list of `match` (a regular expression on the smart object's name) and/or `group_match` (on its
     group's name; first entry that matches wins) with
     `shows` (`card-front`, `card-back`, `letterhead`, `envelope`, `lockup`, `icon`, `pattern`, `panel`, `app-screen`,
     `web-hero`) and optional `fill`, `anchor` ([x, y] as fractions), `max_h`, `panel_fill`, `panel_logo`,
     `panel_text`, `material`, `across` (for `pattern`: how many marks fit the width; its ground is `panel_fill`), or `skip: true` to leave that face blank. psd-tools does not draw Photoshop layer
     effects, so `shade` (darken, e.g. 0.55 for a 3D logo's extrusion copies), `blur` (pixels, for a shadow copy)
     and `alpha` stand in for them.
   - `recolour`: layer-name pattern to a palette key or hex, for colour-fill and shape layers (a mug's glaze, the
     backdrop). `hide`: patterns of layers to switch off (colour overlays, a lace colour smart object).
   - `material`: the object's colour where the logo sits, when it is not light (a black shirt). The script cannot
     read it from the PSD, whose preview shows the author's sample artwork.
   - `psd`: which file of a multi-PSD zip to use (1-based).
   Set `checked: true` once it looks right with both brands, or `unusable: "<reason>"` to keep a broken item out of every set.
4. Run `python3 tools/scenes/build_catalogue.py`. It checks the entries and rebuilds `SOURCES.md`.

The script reads the smart object's custom warp (the 4x4 Bezier mesh) and its transform box, and copies its
blend mode, opacity, mask and clipping, so curved and clipped surfaces need no entry. Photoshop's preset warps
(arc, flag) are placed flat.
