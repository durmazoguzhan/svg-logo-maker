# Security

## What this project is

`svg-logo-maker` is a set of Markdown instruction files, two subagent
definitions and twenty-one scripts. Installing it copies those files into a
plugin or skills directory; using it means a model reads the Markdown, starts
sketching and checking subagents, and runs the scripts on files in your working
directory. Claude Code's own permission prompt shows each command unless you
have allowed it.

That second half is the difference from a pure prose skill and it shapes the
threat model. The scripts shell out to `inkscape`, `resvg`, `rsvg-convert`,
`fc-match`, ImageMagick and a headless Chromium, and they take file paths and
brand text (name, tagline, contact lines) from the conversation.

Three scripts reach the network, and the skill runs them without asking first:

- `fontpath.py` downloads font files and their licence metadata from
  `raw.githubusercontent.com/google/fonts` and caches them.
- `setup.sh` installs Pillow, numpy, fontTools, uharfbuzz and psd-tools from
  PyPI (through `uv` or `pip`) into a private environment,
  `${XDG_DATA_HOME:-~/.local/share}/svg-logo-maker/venv`, when `doctor.sh`
  reports them missing. It never touches the system Python.
- `mockup.py` downloads free PSD mockups from mockups-design.com, mrmockup.com
  and psdsuckers.com: it reads an item's page, follows that site's own download
  link, unpacks only the PSD files into a cache
  (`${XDG_CACHE_HOME:-~/.cache}/svg-logo-maker/mockups`) and identifies itself
  as `svg-logo-maker mockup fetch`. A direct call downloads only with
  `--allow-download`.

Nothing is uploaded anywhere: no brand text, file or usage data leaves the
machine.

The plausible risks:

- **Prompt injection through the reference files.** A change that lands
  instructions unrelated to logo design would be executed by every user the
  next time a model reads the file. This is the one that matters most.
- **Argument injection into a rendering tool.** A crafted filename reaching a
  script's `$1` reaches a subprocess. The scripts quote their variables; a
  place where one does not is a real finding.
- **A malicious SVG.** SVG is a programmable format. The renderers here are
  the mitigation, not this project: `resvg` executes no script and loads no
  external resource, which is one reason it is first in the detection order.
  `check.py` reports external references and embedded rasters as errors partly
  for this reason. The identity pages inline the logo, which may be the
  person's own file, into HTML a headless browser renders with file access:
  `identity.py` keeps only drawing elements (an allowlist compared in lower
  case, because the HTML parser reads `<SCRIPT>` as `<script>`), drops event
  attributes, non-local `href`s and any CSS using a function other than
  colours, `var()`, `calc()` and `url(#id)`, or a quoted string or an escape, and the pages carry a Content-Security-Policy whose
  default is `'none'`. CI feeds it a logo full of them.
- **Markup injection into the rendered pages.** The gallery, the stationery
  and the social images are HTML built from `brand.json` and rendered by a
  headless browser with file access. A brand name or contact line that reaches
  the page unescaped is a real finding.
- **Workflow injection** in `.github/workflows/`, via untrusted input such as a
  pull request title or branch name interpolated into a `run:` block.

## Reporting

Report privately through GitHub's **Report a vulnerability** button on the
Security tab of <https://github.com/durmazoguzhan/svg-logo-maker>, which opens a
private advisory.

Please do not open a public issue for anything you believe is exploitable.

Include what you found, the file and line, and what an attacker gets. A working
reproduction helps but is not required; a clear description of the mechanism is
enough.

I maintain this in my own time, so I will not promise a response window I cannot
keep. I will acknowledge what I receive and say plainly if I am not going to act
on it.

## Scope

**In scope**

- Instructions in `skills/svg-logo-maker/` that do anything other than describe
  or perform logo design.
- Any script in `skills/svg-logo-maker/scripts/` where an attacker-controlled
  path, filename or SVG attribute reaches a shell.
- Anything in `.github/workflows/` that lets untrusted input reach a shell.
- A `plugin.json` or `marketplace.json` that would cause Claude Code to fetch
  from somewhere other than this repository.

**Out of scope**

- The skill producing a logo you do not like. That is a quality issue; open a
  normal issue.
- Vulnerabilities in Inkscape, ImageMagick, librsvg or resvg. Report those
  upstream. If this project invokes one of them in a way that widens the
  exposure, that part is in scope.
- Behaviour of Claude Code itself. Report that to Anthropic.

## For users installing this

Two things worth knowing regardless of this project:

1. A skill is instructions your assistant will follow, and this one also ships
   scripts it will run. Read them before installing. Everything is plain text;
   `SKILL.md` is under 300 lines and the longest script, `mockup.py`, about
   1,600.
2. Install from this repository, not from a mirror. The marketplace name is
   `durmazoguzhan-design` and the source is
   <https://github.com/durmazoguzhan/svg-logo-maker>.
