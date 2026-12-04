# Demo: the engine refuses a bad entry

A short terminal demo for the Slashbooks README and site. An agent proposes
entries for the fictional Northstar Metrics demo company, and the `books`
engine decides:

1. A split whose parts add up to $1,080 for a $1,180 charge is refused.
2. The fixed split that adds up to $1,180 is accepted as a proposal.
3. The same profit and loss report, run twice, prints the same totals.
4. A wrong category that still adds up is accepted. A person confirms each
   item in the review queue, and the accountant reviews the books.

| File | What it is |
| --- | --- |
| `demo.gif` | The animated terminal, about 30 seconds |
| `demo-still.png` | The refusal above the fix, with a one-line caption |
| `demo-transcript.md` | Every command and its output as text |
| `make_demo.py` | Runs the commands for real and draws the files above |

## Rebuild

Run this from the repository root after a CLI change:

```sh
python3 -m venv /tmp/demo-venv
/tmp/demo-venv/bin/pip install pillow
/tmp/demo-venv/bin/python docs/images/demo/make_demo.py
```

The images also need the DejaVu fonts (Sans, Sans Mono and Serif). Most
Linux desktops have them. Otherwise install `fonts-dejavu` (Debian,
Ubuntu), `dejavu-sans-fonts dejavu-sans-mono-fonts dejavu-serif-fonts`
(Fedora) or `brew install --cask font-dejavu` (macOS). Headings use a
Palatino-style serif when one is installed and DejaVu Serif when not; they
shrink to fit either way. To use fonts from another folder, or to check the
DejaVu-only look, set `SLASHBOOKS_DEMO_FONT_DIRS` to that folder and pass
`--out` with a scratch folder:

```sh
SLASHBOOKS_DEMO_FONT_DIRS=/path/to/dejavu \
  /tmp/demo-venv/bin/python docs/images/demo/make_demo.py --out /tmp/demo-check
```

Pillow only draws the images; Slashbooks itself does not need it. The script
runs each command in one real bash session through `scripts/books` and stops
if an exit code is not the one the story expects. `tests/test_demo_gif.py`
runs the same recording in CI, so a CLI change that breaks the story fails a
test instead of leaving a stale GIF.

The demo company covers last year and this year to date. Its entry count
and some review dates change as the months pass, and the report step uses
last year's dates. Rebuild after a CLI change and at least once a year in
January so the frames match a fresh demo.

## Caption rules

These follow the Slashbooks winning-formats reference (Dec 4, 2026):
short step captions in a fixed spot (lazygit), the script that made the GIF
linked next to it (VHS), and a still with a one-line caption (uv, Ruff).

- Each step caption is 2 to 5 words. The line under it names only what the
  frame shows.
- Every frame carries the version and the run date, because the demo's
  numbers depend on both.

- Use real recorded output only. Never edit output or stage a failure.
- Lead with the engine doing the math and the books being local files.
- Plain words, short sentences, no em dashes.
- Do not show storage internals. If a command prints a storage file name,
  filter it with a visible `grep` or leave the command out.
- Do not say the checks prove the books are correct. Say who reviews them.
