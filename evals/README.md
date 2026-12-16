# Evals

Cases for `claude plugin eval` (Claude Code 2.1.269 or later). Each case is a
prompt a person might type plus graders; the run repeats it without the plugin
too, so the score says what the skill adds.

| Case | What it pins |
|---|---|
| `shows-concepts-not-questions` | a name and a sector are enough: no question about style, mark type or colour, at least twelve different sketches on one numbered sheet |
| `infers-brief-from-repo` | a repository with a README needs no design question and yields a brief built from it |
| `kit-for-existing-logo` | an existing logo gets an identity set and photoreal mockups |
| `no-trigger-on-css-fix` | a CSS fix that mentions a logo does not start the skill |

Run from the repository root:

    claude plugin eval . --scaffold \
      --allow-tools Write Edit Bash "WebFetch(domain:raw.githubusercontent.com)"

`--scaffold` runs the cases' own fixture scripts (they only write files into
the empty workspace). Bash runs inside Claude Code's sandbox, so resvg, a
Chromium-family browser, Pillow and numpy must be installed system-wide, not
under your home directory. For the same reason fontTools must be system-wide
too (for example `apt install python3-fonttools`): the sandbox hides home, so
the private environment that `setup.sh` creates under `~/.local/share` is not
visible there. The raw.githubusercontent.com grant lets `fontpath.py` fetch
fonts.

Every run is a real model call on your account, and the first case starts
four sketching subagents, so a full suite costs real money. While editing a
grader, use `--ablation none --runs 1 --case <name>`.
