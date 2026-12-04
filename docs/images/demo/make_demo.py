#!/usr/bin/env python3
"""Record the "engine refuses a bad entry" demo and render it.

Every command below really runs against a fresh copy of the fictional
Northstar Metrics demo company, using the `books` launcher in this checkout.
The script captures each command's real output and exit code, then draws:

  demo.gif             animated terminal, about 30 seconds
  demo-still.png       the refusal above the correction
  demo-transcript.md   the full terminal text, for screen readers and agents

Output text is never edited. Colors are added by the renderer only.
The script stops if a command's exit code differs from what the story
expects, so a changed CLI shows up as a failed rebuild instead of a
misleading GIF.

Usage (from the repository root):

  python3 -m venv /tmp/demo-venv && /tmp/demo-venv/bin/pip install pillow
  /tmp/demo-venv/bin/python docs/images/demo/make_demo.py

Pillow is needed only to draw the images. It is not a Slashbooks dependency.
`books` itself runs on any Python 3.11+ through scripts/books.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

try:  # Pillow draws the images. Recording and the story test do not need it.
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - dev tool
    Image = ImageDraw = ImageFont = None

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAUNCHER_DIR = REPO / "scripts"

# --------------------------------------------------------------------------
# The story. Captions are public copy; follow the rules in README.md next to
# this script. `expect` is the exit code the story relies on.
# --------------------------------------------------------------------------


@dataclass
class Step:
    cmd: str  # exactly what is typed and run (may use backslash continuations)
    expect: int = 0
    comment: str | None = None  # shell comment typed above the command
    hold: float = 1.6  # seconds to hold after the output appears
    accepted: bool = True  # color "Proposed ..." green as an accepted entry
    warn: str | None = None  # output lines containing this text are amber


@dataclass
class Scene:
    number: int
    title: str
    detail: str
    steps: list[Step] = field(default_factory=list)
    end_hold: float = 0.4
    # The detail line states a result, so it appears only once the output of
    # this step is on screen. Every frame then shows what its caption claims.
    reveal_after: int = 0


TITLE_LINES = ("The agent proposes.", "The engine checks the math.")
TITLE = " ".join(TITLE_LINES)
SUBTITLE = (
    "Real commands and real output from the fictional Northstar Metrics demo. "
    "By default, your books are files in a folder on your computer."
)

# The demo company covers last calendar year plus this year to date, so its
# counts and dates depend on the day. SLASHBOOKS_DEMO_AS_OF (YYYY-MM-DD) pins
# that day for both this script and `books demo init`, so a recording can be
# replayed exactly; tests/test_demo_gif.py replays the committed transcript's
# date. Unset means today.
DEMO_AS_OF_ENV = "SLASHBOOKS_DEMO_AS_OF"
_as_of_raw = os.environ.get(DEMO_AS_OF_ENV, "").strip()
try:
    AS_OF = date.fromisoformat(_as_of_raw) if _as_of_raw else date.today()
except ValueError:
    sys.exit(f"{DEMO_AS_OF_ENV} must be a date like 2026-12-04; got {_as_of_raw!r}.")
# The full year in the report is always last year.
YEAR = AS_OF.year - 1
PNL = (
    f"books report pnl --entity . --from {YEAR}-01-01 --to {YEAR}-12-31 \\\n"
    "    --format text"
)

SCENES = [
    Scene(
        1,
        "Make a demo company",
        "One item waiting for review is a $1,180 charge.",
        [
            Step(
                'books demo init northstar-demo | grep -E "Posted|Queued"',
                hold=0.6,
            ),
            Step("cd northstar-demo", hold=0.1),
            Step(
                "books queue show --entity . --item demo-review-001 \\\n"
                "    | grep -E '\"(description|amount)\"'",
                hold=1.5,
            ),
        ],
        reveal_after=2,
    ),
    Scene(
        2,
        "Agent proposes a split",
        "The parts add up to $1,080. The engine refuses it.",
        [
            Step(
                "books queue propose-split --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                '    --posting "Expenses:Meals=900.00" \\\n'
                '    --posting "Expenses:Travel=180.00" \\\n'
                '    --reasoning "Split venue charge"',
                expect=1,
                comment="Agent: split this charge into meals and travel",
                hold=0.9,
            ),
            Step('echo "exit code $?"', hold=2.0),
        ],
    ),
    Scene(
        3,
        "Agent fixes the split",
        "The parts add up to $1,180. The engine accepts the proposal.",
        [
            Step(
                "books queue propose-split --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                '    --posting "Expenses:Meals=1000.00" \\\n'
                '    --posting "Expenses:Travel=180.00" \\\n'
                '    --reasoning "Split venue charge"',
                comment="Agent: try again with parts that add up",
                hold=1.8,
            ),
        ],
    ),
    Scene(
        4,
        "Same report, run twice",
        "Both runs print the same totals.",
        [
            Step(PNL + " > run1.txt", comment=f"Profit and loss for {YEAR}, two times", hold=0.1),
            Step(PNL + " > run2.txt", hold=0.1),
            Step('grep -E "Total|Net Income" run1.txt run2.txt', hold=1.2),
            Step('diff run1.txt run2.txt && echo "No differences"', hold=2.0),
        ],
        reveal_after=2,
    ),
    Scene(
        5,
        "What it can't catch",
        "A wrong category that adds up is accepted. It stays open for a person.",
        [
            Step(
                "books queue propose-split --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                '    --posting "Expenses:Software=1180.00" \\\n'
                '    --reasoning "Venue charge"',
                comment="Agent: file the whole $1,180 under Software",
                hold=1.0,
                accepted=False,  # accepted, but wrong: do not paint it as a win
            ),
            Step("books queue list --entity .", hold=4.0, warn="demo-review-001"),
        ],
        end_hold=0.3,
        reveal_after=1,
    ),
]

STILL_CAPTION = "The engine refuses a split that doesn't match the charge."
STILL_FOOTNOTE = (
    "Matching totals do not mean the category is right. You confirm each item "
    "in the review queue, and your accountant reviews the books."
)


def _engine_version() -> str:
    """Version of the engine code that scripts/books runs (src/bookkeeping)."""
    text = (REPO / "src" / "bookkeeping" / "__init__.py").read_text()
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.M)
    if not match:
        sys.exit("Could not read __version__ from src/bookkeeping/__init__.py")
    return match.group(1)


# Pin the version and run date on every frame: the demo's numbers depend on both.
VERSION = _engine_version()
RUN_DATE = AS_OF.isoformat()
PROVENANCE = f"Fictional demo data, Slashbooks {VERSION}, recorded {RUN_DATE}"
STILL_SOURCE = (
    f"Fictional Northstar Metrics demo. Real output from Slashbooks {VERSION} "
    f"on {RUN_DATE}, recorded by make_demo.py."
)

# --------------------------------------------------------------------------
# Recording
# --------------------------------------------------------------------------


class StoryChanged(RuntimeError):
    """The CLI no longer behaves the way the demo says it does."""


@dataclass
class Result:
    step: Step
    output: str
    code: int


def record(workdir: Path) -> list[list[Result]]:
    """Run every step in one real bash session, like a person at a terminal.

    One shell keeps `cd` and `$?` working exactly as they would interactively.
    After each command the shell prints a marker with the real exit code.
    """
    env = dict(os.environ)
    env["PATH"] = f"{LAUNCHER_DIR}{os.pathsep}{env.get('PATH', '')}"
    env["HOME"] = str(workdir)  # no personal settings leak into the run
    env["NO_COLOR"] = "1"
    env[DEMO_AS_OF_ENV] = RUN_DATE  # the engine and the captions use the same day
    env.pop("PYTHONPATH", None)
    shell = subprocess.Popen(
        ["bash", "--noprofile", "--norc"],
        cwd=workdir,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert shell.stdin and shell.stdout
    marker = "__SLASHBOOKS_DEMO_DONE__"
    # A failing `books` must not hide behind a `| grep`.
    shell.stdin.write("set -o pipefail\n")
    # Kill a stuck run (for example a command waiting for input) after a while.
    watchdog = threading.Timer(120, shell.kill)
    watchdog.start()

    def run(cmd: str) -> tuple[str, int]:
        # Commands get no stdin, so none can swallow the marker line below.
        shell.stdin.write("{ " + cmd + "\n} </dev/null\n")
        # Report the exit code, then restore it so the next `$?` is the real one.
        shell.stdin.write(f"__code=$?; printf '\\n{marker} %d\\n' $__code; (exit $__code)\n")
        shell.stdin.flush()
        out = []
        for line in shell.stdout:
            if line.startswith(marker):
                return "".join(out).rstrip("\n"), int(line.split()[1])
            out.append(line)
        raise StoryChanged("bash exited before the command finished")

    recorded: list[list[Result]] = []
    try:
        for scene in SCENES:
            results = []
            for step in scene.steps:
                output, code = run(step.cmd)
                if code != step.expect:
                    raise StoryChanged(
                        f"Scene {scene.number}: `{step.cmd}` exited {code}, "
                        f"expected {step.expect}.\n{output}\n"
                    )
                results.append(Result(step, output, code))
            recorded.append(results)
    finally:
        watchdog.cancel()
        shell.stdin.close()
        shell.wait(timeout=30)
        shell.stdout.close()
    for word in ("sqlite", "SQLite", str(workdir)):
        for results in recorded:
            for r in results:
                if word in r.output:
                    raise StoryChanged(f"Output contains {word!r}; crop that command before publishing.")
    return recorded


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------

# Font folders, searched recursively. SLASHBOOKS_DEMO_FONT_DIRS (separated by
# os.pathsep) replaces this list, for example to check the DejaVu-only fallback.
FONT_DIRS = [
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    str(Path.home() / ".local/share/fonts"),
    str(Path.home() / ".fonts"),
    "/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
    str(Path.home() / "Library/Fonts"),
    "C:/Windows/Fonts",
    str(Path.home() / "AppData/Local/Microsoft/Windows/Fonts"),
]
# Headings use a Palatino-style serif to match slashbooks.org. DejaVu Serif is
# the fallback; headings shrink to fit whichever font is found.
SERIF_BOLD = ("P052-Bold.otf", "palab.ttf", "Palatino Linotype Bold.ttf", "DejaVuSerif-Bold.ttf")
FONT_HELP = (
    "The demo needs the DejaVu fonts (DejaVuSans, DejaVuSansMono, DejaVuSerif). "
    "Debian/Ubuntu: apt install fonts-dejavu. Fedora: dnf install dejavu-sans-fonts "
    "dejavu-sans-mono-fonts dejavu-serif-fonts. macOS: brew install --cask font-dejavu. "
    "Or download them from dejavu-fonts.github.io and point SLASHBOOKS_DEMO_FONT_DIRS at the folder."
)
_FONT_INDEX: dict[str, Path] | None = None


def _font_index() -> dict[str, Path]:
    global _FONT_INDEX
    if _FONT_INDEX is None:
        override = os.environ.get("SLASHBOOKS_DEMO_FONT_DIRS")
        dirs = override.split(os.pathsep) if override else FONT_DIRS
        _FONT_INDEX = {}
        for d in dirs:
            root = Path(d)
            if not root.is_dir():
                continue
            try:
                found = sorted(root.rglob("*"))
            except OSError:  # an unreadable folder should not stop the build
                continue
            for path in found:
                if path.suffix.lower() in (".ttf", ".otf", ".ttc"):
                    _FONT_INDEX.setdefault(path.name.lower(), path)
    return _FONT_INDEX


def font(names: str | tuple[str, ...], size: int) -> ImageFont.FreeTypeFont:
    for name in (names,) if isinstance(names, str) else names:
        path = _font_index().get(name.lower())
        if path:
            return ImageFont.truetype(str(path), size)
    sys.exit(f"None of the fonts {names} were found. {FONT_HELP}")


def fit_font(names: tuple[str, ...], size: int, texts: list[str], width: float, floor: int = 18):
    """Largest size up to `size` at which every text fits in `width`."""
    while size > floor:
        f = font(names, size)
        if all(f.getlength(t) <= width for t in texts):
            return f
        size -= 1
    f = font(names, floor)
    if any(f.getlength(t) > width for t in texts):
        sys.exit(f"Heading too long to fit at {floor}px: shorten {texts}")
    return f


# Palette follows site/css/style.css (warm paper, deep green accent).
PAPER = (250, 249, 247)
INK = (26, 26, 24)
MUTED = (92, 90, 84)
ACCENT = (45, 74, 62)
TERM_BG = INK  # the site's ink, so the GIF and the still match exactly
TERM_TEXT = (226, 224, 216)
TERM_DIM = (150, 156, 146)
PROMPT = (132, 196, 160)
ERROR = (240, 140, 120)
OK = (150, 214, 170)
WARN = (226, 184, 110)
BORDER = (221, 217, 210)
FIXED_COLORS = [PAPER, INK, MUTED, ACCENT, TERM_BG, TERM_TEXT, TERM_DIM, PROMPT, ERROR, OK, WARN, BORDER]

MONO_SIZE = 22
LINE_H = 31
ROWS = 15
PAD = 28
INSET = 14
HEADER_H = 112
WIDTH = 1012


@dataclass
class Line:
    text: str
    kind: str  # prompt | cont | comment | out
    color: tuple | None = None


def wrap_line(raw: str, cols: int) -> list[str]:
    """Wrap one output line at spaces so numbers stay whole. Text is unchanged."""
    pieces = []
    while len(raw) > cols:
        cut = raw.rfind(" ", 0, cols + 1)
        if cut <= 0:
            cut = cols - 1
        pieces.append(raw[: cut + 1].rstrip())
        raw = raw[cut + 1 :]
    pieces.append(raw)
    return pieces


def output_color(line: str, step: Step) -> tuple:
    """Renderer-only highlight for the lines the story is about."""
    if step.warn and step.warn in line:
        return WARN
    if line.startswith(("Error:", "exit code 1")):
        return ERROR
    if step.accepted and line.startswith(("Proposed", "No differences")):
        return OK
    return TERM_TEXT


def colored_output(text: str, step: Step, cols: int) -> list[tuple[str, tuple]]:
    """Wrapped pieces keep their line's color."""
    if not text:
        return []
    rows = []
    for raw in text.split("\n"):
        colr = output_color(raw, step)
        rows.extend((piece, colr) for piece in wrap_line(raw, cols))
    return rows


class Term:
    def __init__(self, rows: int = ROWS) -> None:
        self.mono = font("DejaVuSansMono.ttf", MONO_SIZE)
        self.mono_b = font("DejaVuSansMono-Bold.ttf", MONO_SIZE)
        self.badge_f = font("DejaVuSans.ttf", 20)
        self.title_x = PAD + self.badge_f.getlength("5/5") + 16
        # One size for every scene title, so the headers match each other.
        self.title_f = fit_font(SERIF_BOLD, 30, [sc.title for sc in SCENES], WIDTH - PAD - self.title_x)
        self.sans = font("DejaVuSans.ttf", 20)
        self.tag_font = font("DejaVuSans.ttf", 16)
        self.char_w = self.mono.getlength("M")
        self.cols = int((WIDTH - 2 * INSET - 2 * PAD) / self.char_w)
        self.rows = rows
        self.height = HEADER_H + PAD + rows * LINE_H + PAD + INSET

    def header(self, d: ImageDraw.ImageDraw, scene: Scene, reveal: bool = True) -> None:
        d.rectangle([0, 0, WIDTH, HEADER_H], fill=PAPER)
        x = self.title_x
        d.text((PAD, 46), f"{scene.number}/{len(SCENES)}", font=self.badge_f, fill=ACCENT, anchor="ls")
        d.text((x, 46), scene.title, font=self.title_f, fill=INK, anchor="ls")
        if reveal:
            d.text((x, 62), scene.detail, font=self.sans, fill=MUTED)
        d.line([0, HEADER_H - 1, WIDTH, HEADER_H - 1], fill=BORDER, width=2)

    def panel(self, d: ImageDraw.ImageDraw, top: int, bottom: int, tag: bool = True) -> None:
        d.rounded_rectangle([INSET, top, WIDTH - INSET, bottom], radius=12, fill=TERM_BG)
        if not tag:
            return
        tag = PROVENANCE
        tw = self.tag_font.getlength(tag)
        d.text((WIDTH - INSET - PAD - tw, bottom - PAD - 6), tag, font=self.tag_font, fill=TERM_DIM)

    def draw_lines(self, d: ImageDraw.ImageDraw, lines: list[Line], y: int, cursor: bool) -> None:
        x0 = INSET + PAD
        last_end = (x0, y)
        for ln in lines:
            x = x0
            if ln.kind == "prompt":
                d.text((x, y), "$ ", font=self.mono_b, fill=PROMPT)
                x += self.char_w * 2
                d.text((x, y), ln.text, font=self.mono_b, fill=TERM_TEXT)
            elif ln.kind == "cont":
                d.text((x, y), ln.text, font=self.mono_b, fill=TERM_TEXT)
            elif ln.kind == "comment":
                d.text((x, y), ln.text, font=self.mono, fill=TERM_DIM)
            else:
                d.text((x, y), ln.text, font=self.mono, fill=ln.color or TERM_TEXT)
            last_end = (x + self.mono.getlength(ln.text), y)
            y += LINE_H
        if cursor:
            cx, cy = last_end
            d.rectangle([cx + 2, cy + 3, cx + self.char_w, cy + LINE_H - 6], fill=TERM_DIM)

    def frame(
        self, scene: Scene, lines: list[Line], cursor: bool = True, reveal: bool = False
    ) -> Image.Image:
        img = Image.new("RGB", (WIDTH, self.height), PAPER)
        d = ImageDraw.Draw(img)
        self.header(d, scene, reveal)
        top = HEADER_H + INSET
        self.panel(d, top, self.height - INSET)
        self.draw_lines(d, lines[-self.rows :], top + PAD - 6, cursor)
        return img

    def title_card(self) -> Image.Image:
        img = Image.new("RGB", (WIDTH, self.height), PAPER)
        d = ImageDraw.Draw(img)
        big = fit_font(SERIF_BOLD, 50, list(TITLE_LINES), WIDTH - 2 * 64)
        sub = font("DejaVuSans.ttf", 22)
        y = self.height // 2 - 100
        for part in TITLE_LINES:
            d.text((64, y), part, font=big, fill=INK)
            y += 64
        y += 24
        for part in textwrap.wrap(SUBTITLE, 64):
            d.text((64, y), part, font=sub, fill=MUTED)
            y += 32
        tw = self.tag_font.getlength(PROVENANCE)
        d.text((WIDTH - INSET - PAD - tw, self.height - INSET - PAD - 6), PROVENANCE, font=self.tag_font, fill=MUTED)
        return img


def command_lines(step: Step) -> list[Line]:
    rows = []
    if step.comment:
        rows.append(Line("# " + step.comment, "comment"))
    for i, cl in enumerate(step.cmd.split("\n")):
        rows.append(Line(cl, "prompt" if i == 0 else "cont"))
    return rows


def build_gif(recorded: list[list[Result]], out: Path, fps: int = 12) -> float:
    term = Term()
    frames: list[Image.Image] = []
    durations: list[int] = []

    def add(img: Image.Image, seconds: float) -> None:
        frames.append(img)
        durations.append(max(20, int(round(seconds * 1000))))

    add(term.title_card(), 2.0)
    tick = 1.0 / fps
    for scene, results in zip(SCENES, recorded):
        lines: list[Line] = []
        shown = False  # has the step that proves the detail line run yet?
        add(term.frame(scene, lines, reveal=shown), 0.3)
        for n, res in enumerate(results):
            step = res.step
            if step.comment:
                lines.append(Line("# " + step.comment, "comment"))
                add(term.frame(scene, lines, reveal=shown), 0.4)
            cmd_lines = step.cmd.split("\n")
            total = sum(len(c) for c in cmd_lines)
            # Type fast enough that long commands finish in well under a second.
            per_frame = max(4, -(-total // int(0.6 * fps)))
            for i, cl in enumerate(cmd_lines):
                kind = "prompt" if i == 0 else "cont"
                lines.append(Line("", kind))
                typed = 0
                while typed < len(cl):
                    typed = min(len(cl), typed + per_frame)
                    lines[-1] = Line(cl[:typed], kind)
                    add(term.frame(scene, lines, reveal=shown), tick)
            add(term.frame(scene, lines, reveal=shown), 0.2)
            for o, colr in colored_output(res.output, step, term.cols):
                lines.append(Line(o, "out", colr))
            shown = shown or n >= scene.reveal_after
            add(term.frame(scene, lines, cursor=False, reveal=shown), step.hold)
        lines.append(Line("", "prompt"))
        add(term.frame(scene, lines, reveal=shown), scene.end_hold)

    # One shared palette: the exact brand colors first, then the best matches
    # for the anti-aliased edges. Colors stay steady and the file stays small.
    picks = [0] + [i for i, d in enumerate(durations) if d >= 1500]
    sample = Image.new("RGB", (WIDTH, term.height * len(picks)))
    for row, idx in enumerate(picks):
        sample.paste(frames[idx], (0, term.height * row))
    edges = sample.quantize(colors=64 - len(FIXED_COLORS), method=Image.Quantize.MEDIANCUT)
    raw = edges.getpalette()[: 3 * (64 - len(FIXED_COLORS))]
    extra = [tuple(raw[i : i + 3]) for i in range(0, len(raw), 3)]
    # Drop edge colors that nearly copy a brand color, so flat areas such as
    # the paper map to the exact brand value instead of a near neighbor.
    extra = [
        c for c in extra
        if min(sum(abs(a - b) for a, b in zip(c, f)) for f in FIXED_COLORS) > 12
    ]
    flat = [v for rgb in FIXED_COLORS + extra for v in rgb]
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat + [0] * (768 - len(flat)))
    quant = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    quant[0].save(
        out,
        save_all=True,
        append_images=quant[1:],
        duration=durations,
        loop=0,
        optimize=False,
        disposal=1,
    )
    return sum(durations) / 1000.0


def build_still(recorded: list[list[Result]], out: Path) -> None:
    """Refusal above, fix below, at the GIF's width and type sizes."""
    term = Term()
    label_f = font("DejaVuSans-Bold.ttf", 20)
    foot_f = font("DejaVuSans.ttf", 20)
    margin = 28
    cap_f = fit_font(SERIF_BOLD, 30, [STILL_CAPTION], WIDTH - 2 * margin)

    def panel_rows(res_list: list[Result]) -> list[Line]:
        rows = []
        for r in res_list:
            rows.extend(command_lines(r.step))
            rows.extend(Line(o, "out", c) for o, c in colored_output(r.output, r.step, term.cols))
        return rows

    panels = [
        (panel_rows(recorded[1]), "Refused: the parts add up to $1,080", ERROR),
        (panel_rows(recorded[2]), "Accepted: the parts add up to $1,180", OK),
    ]
    gap = 20
    heights = [PAD + 34 + len(rows) * LINE_H + PAD - 6 for rows, _, _ in panels]
    foot = textwrap.wrap(STILL_FOOTNOTE, 86)
    source = textwrap.wrap(STILL_SOURCE, 118)
    top = margin + 44
    height = top + sum(heights) + gap + 20 + len(foot) * 28 + 12 + len(source) * 24 + margin
    img = Image.new("RGB", (WIDTH, height), PAPER)
    d = ImageDraw.Draw(img)
    d.text((margin, margin + 30), STILL_CAPTION, font=cap_f, fill=INK, anchor="ls")
    y = top
    for i, ((rows, label, colr), h) in enumerate(zip(panels, heights)):
        term.panel(d, y, y + h, tag=False)  # the source line below carries it
        d.text((INSET + PAD, y + PAD - 6), label, font=label_f, fill=colr)
        term.draw_lines(d, rows, y + PAD + 28, cursor=False)
        y += h + gap
    for f in foot:
        d.text((margin, y), f, font=foot_f, fill=MUTED)
        y += 28
    y += 12
    for f in source:
        d.text((margin, y), f, font=term.tag_font, fill=MUTED)
        y += 24
    img.save(out, optimize=True)


def build_transcript(recorded: list[list[Result]], out: Path) -> None:
    parts = [
        "# Slashbooks demo transcript: the engine refuses a bad entry",
        "",
        "This is the full terminal text shown in `demo.gif`. It comes from a real run",
        "against the fictional Northstar Metrics LLC demo company. The output is",
        "copied as printed. Lines that start with `#` are captions typed as shell",
        "comments. To rebuild it, follow `README.md` in this folder.",
        "",
        f"Recorded with Slashbooks {VERSION} on {RUN_DATE}. The demo company covers",
        "last year plus this year to date, so its counts and dates depend on that day.",
        "",
        f"**{TITLE}** {SUBTITLE}",
        "",
    ]
    for scene, results in zip(SCENES, recorded):
        parts.append(f"## {scene.number}. {scene.title}")
        parts.append("")
        parts.append(scene.detail)
        parts.append("")
        parts.append("```console")
        for r in results:
            if r.step.comment:
                parts.append("# " + r.step.comment)
            first, *rest = r.step.cmd.split("\n")
            parts.append("$ " + first)
            parts.extend(rest)
            if r.output:
                parts.append(r.output)
        parts.append("```")
        parts.append("")
        notes = {
            2: (
                "The command exits with code 1 and the engine saves nothing. The parts add up "
                "to $1,080, and the charge was $1,180."
            ),
            3: "The command exits with code 0. The split waits in the review queue until a person confirms it.",
            4: "Both runs print the same totals, and `diff` finds no differences between the two files.",
            5: (
                "The engine accepts this split because its one part adds up to $1,180. It cannot "
                "tell a venue from a software bill. The item stays open in the review queue: you "
                "confirm or fix each one there, and your accountant reviews the books. This step "
                "replaced the split proposed in step 3. Nothing from this review item was posted."
            ),
        }
        if scene.number in notes:
            parts.append(notes[scene.number])
            parts.append("")
    parts.append(
        "In step 1 the output of `books demo init` goes through `grep` so the frame shows only "
        "the entry and review counts. `books queue show` prints the whole review item as JSON; "
        "`grep` keeps the two lines that matter here."
    )
    parts.append("")
    out.write_text("\n".join(parts))


def main() -> int:
    if Image is None:
        sys.exit("Pillow is required to draw the demo images: pip install pillow")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=HERE)
    ap.add_argument("--keep", action="store_true", help="keep the temporary demo folder")
    args = ap.parse_args()
    workdir = Path(tempfile.mkdtemp(prefix="slashbooks-demo-"))
    try:
        try:
            recorded = record(workdir)
        except StoryChanged as exc:
            sys.exit(f"{exc}\nThe CLI changed. Update the story before rebuilding.")
        args.out.mkdir(parents=True, exist_ok=True)
        seconds = build_gif(recorded, args.out / "demo.gif")
        build_still(recorded, args.out / "demo-still.png")
        build_transcript(recorded, args.out / "demo-transcript.md")
    finally:
        if args.keep:
            print(f"kept {workdir}")
        else:
            shutil.rmtree(workdir, ignore_errors=True)
    size = (args.out / "demo.gif").stat().st_size
    print(f"demo.gif: {seconds:.1f} s, {size / 1_000_000:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
