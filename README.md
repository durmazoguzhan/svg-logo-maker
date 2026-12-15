![svg-logo-maker](brand/logo.png)

<p align="center">
  A Claude Code plugin that draws six logo concepts for your brand in parallel,<br>
  lets a critic cut the weak ones, shows you the rest in real-world mockups,<br>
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

That is the whole brief. It does not ask which style you want. It writes twelve
one-line ideas, picks six that differ in kind, and has six designer agents draw
them in parallel. A critic agent drops the weak ones, and you see the rest side by
side. The six above came out of one run of that prompt in 15 minutes.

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
brief from context → 12 ideas → 6 designers in parallel → critic → gallery → you pick → kit
```

Run it with Opus or Sonnet; the designer and critic agents always use Opus.
Logos are drawn by hand as SVG, so every file stays editable. Wordmarks use real
open-licence fonts set as paths. Each drawing is rendered and checked before you
see it: contrast, print gamut, one-colour structure and 16 px survival are measured.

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
