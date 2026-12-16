![svg-logo-maker](brand/logo.png)

<p align="center">
  A Claude Code plugin that sketches sixteen logos for your brand,<br>
  shows them all on one numbered sheet, on a real product,<br>
  and builds the full kit for the one you pick.
</p>

<p align="center">
  <b>English</b> · <a href="README.tr.md">Türkçe</a>
</p>

<p align="center">
  <a href="https://skills.sh/durmazoguzhan/svg-logo-maker"><img alt="skills.sh" src="https://www.skills.sh/b/durmazoguzhan/svg-logo-maker"></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-2F3A57"></a>
  <img alt="No API key" src="https://img.shields.io/badge/API%20key-none-9F5A39">
</p>

![Six logo concepts for Kestrel, a coffee roastery in Istanbul, from one run](docs/img/hero.png)

## Install

```
/plugin marketplace add durmazoguzhan/svg-logo-maker
/plugin install svg-logo-maker@durmazoguzhan-design
```

Other agents: `npx skills add durmazoguzhan/svg-logo-maker`

## Ask

> I'm opening a small-batch coffee roastery in Istanbul called Kestrel. Can you design a logo for it?

That is the whole brief. It does not ask which style you want. It works out who your
customer is, picks four manners of drawing that suit them, and gives each to a sketching
agent. Every agent makes at least 24 rough drawings before it submits four. You see all
sixteen and pick by number. It never tells you which one it likes.

![The same run in four steps: the prompt, six concepts, three variations of the pick, the kit in mockups](docs/img/journey.png)

## What you get

| Concepts you compare | In real scenes | The whole kit |
|:--:|:--:|:--:|
| ![One concept's gallery page](docs/img/gallery.png) | ![The chosen logo in nine sector mockups](docs/img/mockups.jpg) | ![Business card, letterhead, envelope, social post and email signature](docs/img/identity.png) |
| each mark large, on dark, in one colour, at true 16 px | photographic mockups matched to your sector | business card, letterhead, envelope, social, guidelines |

You also get the master SVG and its colour variants, favicons and a real `.ico`,
and print files (PDF, EPS) with the type converted to paths.

## How it works

```
brand and customer → 4 manners → 4 sketchers, 24+ tries each → fault check → numbered sheet → you pick → kit
```

Run it with Opus or Sonnet; the sketchers always use Opus. Before you see the sheet, a
separate agent that does not know your brand's name reads every sketch, so a logo that
spells the name wrong or falls apart when small goes back once. Nothing is dropped for
taste. The logo you pick is cleaned up and measured: contrast, print gamut, one-colour
structure and 16 px survival. Every file is hand-written SVG and stays editable.

## What it installs and downloads

No API key, no account, and nothing is uploaded. It runs free local tools
(resvg or Inkscape, ImageMagick, a Chromium-family browser), and without asking first it:

- installs Pillow, numpy, fontTools, uharfbuzz and psd-tools from PyPI into a private
  environment (`~/.local/share/svg-logo-maker/venv`, 237 MB) when they are missing;
- downloads open-licence fonts from the Google Fonts repository on GitHub;
- downloads free PSD mockups from mockups-design.com, mrmockup.com and psdsuckers.com
  into `~/.cache/svg-logo-maker` (4 to 290 MB each, once per mockup).

Say "don't install" or "don't download" and it skips that part. [SECURITY.md](SECURITY.md) has the details.

## More

- [How it compares with other logo skills](docs/prior-art.md)
- [Contributing, evals and versioning](CONTRIBUTING.md)
- [Credits](NOTICE.md) · [Security](SECURITY.md) · MIT licence
