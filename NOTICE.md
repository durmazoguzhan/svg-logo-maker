# Prior art and attribution

This skill was written after reading the other Claude Code logo and brand
skills. What was taken from each, and under which licence, is listed here. The
surveys, with the measurements behind each claim, are in
[`docs/prior-art.md`](docs/prior-art.md).

## Ideas and phrasing reused in version 2

No file was copied. Where a reference file follows another skill's structure
or restates its advice in new words, it says so at its foot and the source is
listed here with its notice.

| Source | Licence | What came from it |
|---|---|---|
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) | MIT, Copyright (c) 2026 kaankiziltug | The idea-first funnel (word map, a longlist of one-sentence concepts, three types compared), the render-and-look instruction, a critique pass before presenting, and the optical-correction checklist that `references/craft.md` restates. |
| [fatihaydost/brand-identity-skill](https://github.com/fatihaydost/brand-identity-skill) | MIT, Copyright (c) 2026 Fatih Aydost | Keeping an explicit list of the defaults a model reaches for, and testing every concept against it (`references/ideation.md` §3). |
| [cihantopac/markilo](https://github.com/cihantopac/markilo) | Apache-2.0 | The idea only: one designer subagent per concept, and concepts that differ in kind. No text or code. |
| [neonwatty/logo-designer-skill](https://github.com/neonwatty/logo-designer-skill) | MIT, Copyright (c) 2026 Jeremy Watt | Ideas only, studied at commit `589b412`: refining with variations drawn in parallel and shown side by side, newest first; continuing from the person's own hand edit; a README row that shows a run from concepts to the final mark. No text or code. |
| [krVatsal/logo-mockup-skill](https://github.com/krVatsal/logo-mockup-skill) | MIT | Confirmation of an approach, not code: offline mockups from a base photo, a surface quad and the photo's own shading. The compositor here was written and tested before that repository was read. |

The MIT licences require their notice in copies or substantial portions. No
substantial portion is copied; the notices are reproduced above anyway, so the
question never has to be argued.

## Code adapted in version 2

Four functions in `skills/svg-logo-maker/scripts/mockup.py` are adapted from
`skills/brand-studio/scripts/psd_mockup.py` in
[shadowtor/BrandDesign](https://github.com/shadowtor/BrandDesign) (the
`brand-studio` plugin), read at commit `177bb77`: the mockups-design.com download
steps (`fetch_mockup`), finding the smart-object layers (`find_design_layers`),
the cylinder map, and the layer handling in `build()`. Each says so in its
docstring. Its licence:

    MIT License

    Copyright (c) 2026 Shadowtor

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

## Mockup photographs

The photographic mockups are free PSD files from mockups-design.com,
mrmockup.com and psdsuckers.com. They are not in this repository: `mockup.py`
downloads each one onto the user's machine when a run needs it and writes only
the flattened image with the user's design, which all three licences allow.
`skills/svg-logo-maker/assets/scenes/SOURCES.md` lists every item and quotes
each licence. The README images in `docs/img/` are such flattened images, made
with a logo this plugin drew.

The two offline scenes in that folder (`card-desk-pair.jpg`, `card-hand.jpg`)
were generated for this repository with
[Qwen-Image](https://huggingface.co/Qwen/Qwen-Image) (Apache-2.0) and contain no
third-party marks. They are used only when nothing can be downloaded; prompt,
seed and date are in `provenance.json`.

## The logos the owner admires

`references/classics.md` describes how sixteen well-known marks are built, in
words. None of their files is in this repository: each is a trademark of its
owner, and several owners' guidelines forbid other uses.

## Licence status of the skills surveyed in September 2026

| Skill | Licence | What we could have reused |
|---|---|---|
| [neonwatty/logo-designer-skill](https://github.com/neonwatty/logo-designer-skill) | MIT | Reusable with attribution. We reimplemented instead, but the favicon size-check idea and the converter-fallback idea both come from here. |
| [ReScienceLab/opc-skills](https://github.com/ReScienceLab/opc-skills) (`logo-creator`) | Apache-2.0 | Reusable with attribution. Not reused: its pipeline is image-generation first and needs three paid API keys. |
| [op7418/logo-generator-skill](https://github.com/op7418/logo-generator-skill) | **none declared** | Nothing. With no licence file the default is all rights reserved, so its `design_patterns.md` could not be copied into an MIT repository. The design doctrine here was written from scratch. |
| [rknall/claude-skills](https://github.com/rknall/claude-skills) (`svg-logo-designer`) | **none declared** | Nothing, same reason. Its print vocabulary (clear space, spot colour, reversed variants) is standard brand-identity practice and is documented independently here. |
| [sennabruno/claude-skills](https://github.com/sennabruno/claude-skills) (`community/svg-logo-designer`) | Apache-2.0 for the repository (LICENSE added 2026-02-09; the September survey wrongly said none) | Nothing. Its logo skill is an abridged copy of the unlicensed rknall text, so the repository's licence cannot grant rights over that file. |

If you are one of these authors and you think something here crosses a line,
open an issue and it comes out.
