<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.png">
    <img alt="svg-logo-maker" src="brand/logo.png" width="440">
  </picture>
</p>

<p align="center">
  A Claude Code plugin that designs original logos and complete brand identities.<br>
  Each logo is drawn from scratch as SVG, around what your brand does and who it is for.<br>
  You get realistic mockups, business cards, stationery, social images, print files and brand guidelines.
</p>

<p align="center">
  <b>English</b> · <a href="README.tr.md">Türkçe</a>
</p>

<p align="center">
  <a href="https://skills.sh/durmazoguzhan/svg-logo-maker"><img alt="skills.sh" src="https://www.skills.sh/b/durmazoguzhan/svg-logo-maker"></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-0A1030"></a>
  <img alt="No API key" src="https://img.shields.io/badge/API%20key-none-00A056">
</p>

![Nine of the sixteen logo sketches for Pergel, a furniture workshop in Ankara, with their numbers](docs/img/hero.png)

## Install

```
/plugin marketplace add durmazoguzhan/svg-logo-maker
/plugin install svg-logo-maker@durmazoguzhan-design
```

Other agents: `npx skills add durmazoguzhan/svg-logo-maker`

## Ask

> I'm opening a small workshop in Ankara called Pergel that makes wooden furniture by hand. Can you design a logo?

That is the whole brief. It does not ask which style you want. It works out who your
customer is, picks four manners of drawing that suit them, and gives each to a sketching
agent. Every agent makes at least 24 rough drawings before it submits four. You see all
sixteen and pick by number. It never tells you which one it likes.

![The run in four steps: the prompt, sixteen numbered sketches, the pick (12), the kit in real scenes](docs/img/journey.png)

## What you get

| The sheet you pick from | In real scenes | The whole kit |
|:--:|:--:|:--:|
| ![The first eight of sixteen numbered sketches, each as an emblem, with the name, on a wooden wall and at small sizes](docs/img/sheet.png) | ![The chosen logo in nine scenes for a furniture workshop](docs/img/mockups.jpg) | ![Business card front and back, letterhead, envelope, social image and email signature](docs/img/identity.png) |
| each logo large, with the name, on a real product and small | photographic mockups matched to your sector | business card, letterhead, envelope, pattern, social posts, guidelines |

The kit is written in your language (English and Turkish are built in). You also get the master SVG and its colour variants, favicons and a real `.ico`,
and print files (PDF, EPS) with the type converted to paths.

## How it works

```
brand and customer → 4 manners → 4 sketchers, 24+ tries each
→ fault check → numbered sheet → you pick → kit
```

Run it with Opus or Sonnet; the sketchers always use Opus. Before you see the sheet, two
separate agents that do not know your brand's name read every sketch. A logo that spells
the name wrong, falls apart when small or looks like something rude goes back once. Nothing is dropped for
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
