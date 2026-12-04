#!/usr/bin/env python3
"""Record the "engine refuses a bad entry" demo and render it.

Every command below really runs against a fresh copy of the fictional
Northstar Metrics demo company, using the `books` launcher in this checkout.
The script captures each command's real output and exit code, then draws:

  demo.gif             animated terminal, about 35 seconds
  demo-still.png       refusal and correction side by side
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
import shutil
import subprocess
import sys
import tempfile
import textwrap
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


@dataclass
class Scene:
    number: int
    title: str
    detail: str
    steps: list[Step] = field(default_factory=list)
    end_hold: float = 0.5


TITLE = "The agent proposes. The engine checks the math."
SUBTITLE = (
    "Real commands and real output from the fictional Northstar Metrics demo. "
    "Your books are files in a folder on your computer."
)

# The demo company covers last calendar year plus this year to date, so the
# full year in the report is always last year.
YEAR = date.today().year - 1
PNL = (
    f"books report pnl --entity . --from {YEAR}-01-01 --to {YEAR}-12-31 \\\n"
    "    --format text"
)

SCENES = [
    Scene(
        1,
        "Make a demo company in a local folder",
        "One review item is a $1,180 charge from North Pier Event Space.",
        [
            Step(
                'books demo init northstar-demo | grep -E "Posted|Queued"',
                hold=0.6,
            ),
            Step("cd northstar-demo", hold=0.1),
            Step(
                "books queue show --entity . --item demo-review-001 \\\n"
                "    | grep -E '\"(description|amount)\"'",
                hold=1.8,
            ),
        ],
    ),
    Scene(
        2,
        "The agent splits the charge. The parts add up to $1,080.",
        "The engine refuses the entry and nothing is saved.",
        [
            Step(
                "books queue propose-split --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                '    --posting "Expenses:Meals=-900.00" \\\n'
                '    --posting "Expenses:Travel=-180.00" \\\n'
                '    --reasoning "Split venue charge"',
                expect=1,
                comment="Agent: split this charge into meals and travel",
                hold=0.9,
            ),
            Step('echo "exit code $?"', hold=2.4),
        ],
    ),
    Scene(
        3,
        "The agent fixes the split so it adds up to $1,180.",
        "The engine accepts it as a proposal. A person still confirms it.",
        [
            Step(
                "books queue propose-split --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                '    --posting "Expenses:Meals=1000.00" \\\n'
                '    --posting "Expenses:Travel=180.00" \\\n'
                '    --reasoning "Split venue charge"',
                comment="Agent: try again with parts that add up",
                hold=2.0,
            ),
        ],
    ),
    Scene(
        4,
        "Run the same report twice. Get the same totals.",
        "Code does the math, so the answer does not change between runs.",
        [
            Step(PNL + " > run1.txt", comment=f"Profit and loss for {YEAR}, two times", hold=0.1),
            Step(PNL + " > run2.txt", hold=0.1),
            Step('grep -E "Total|Net Income" run1.txt run2.txt', hold=1.4),
            Step('diff run1.txt run2.txt && echo "No differences"', hold=2.2),
        ],
    ),
    Scene(
        5,
        "What it can't catch: a wrong category that adds up.",
        "You confirm each item in the review queue. Your accountant reviews the books.",
        [
            Step(
                "books queue propose --entity . \\\n"
                "    --source-id demo-review-001 \\\n"
                "    --category Expenses:Software --reasoning \"Venue charge\"",
                comment="Agent: file the whole $1,180 under Software",
                hold=1.0,
            ),
            Step("books queue list --entity .", hold=3.4),
        ],
        end_hold=0.3,
    ),
]

STILL_CAPTION = (
    "The engine refuses a split that adds up to $1,080 and accepts the fix that adds up to $1,180."
)
STILL_FOOTNOTE = (
    "Matching totals do not mean the category is right. You confirm each item "
    "in the review queue, and your accountant reviews the books."
)

# --------------------------------------------------------------------------
# Recording
# --------------------------------------------------------------------------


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
    shell.stdin.write("exec 2>&1\n")

    def run(cmd: str) -> tuple[str, int]:
        shell.stdin.write(cmd + "\n")
        # Report the exit code, then restore it so the next `$?` is the real one.
        shell.stdin.write(f"__code=$?; printf '\\n{marker} %d\\n' $__code; (exit $__code)\n")
        shell.stdin.flush()
        out = []
        for line in shell.stdout:
            if line.startswith(marker):
                return "".join(out).rstrip("\n"), int(line.split()[1])
            out.append(line)
        sys.exit("bash exited early")

    recorded: list[list[Result]] = []
    try:
        for scene in SCENES:
            results = []
            for step in scene.steps:
                output, code = run(step.cmd)
                if code != step.expect:
                    sys.exit(
                        f"Scene {scene.number}: `{step.cmd}` exited {code}, "
                        f"expected {step.expect}.\n{output}\n"
                        "The CLI changed. Update the story before rebuilding."
                    )
                results.append(Result(step, output, code))
            recorded.append(results)
    finally:
        shell.stdin.close()
        shell.wait(timeout=30)
        shell.stdout.close()
    for word in ("sqlite", "SQLite", str(workdir)):
        for results in recorded:
            for r in results:
                if word in r.output:
                    sys.exit(f"Output contains {word!r}; crop that command before publishing.")
    return recorded


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/TTF",
    "/Library/Fonts",
    str(Path.home() / "Library/Fonts"),
    "C:/Windows/Fonts",
]


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for d in FONT_DIRS:
        p = Path(d) / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    sys.exit(f"Font {name} not found; install DejaVu fonts")


# Palette follows site/css/style.css (warm paper, deep green accent).
PAPER = (250, 249, 247)
INK = (26, 26, 24)
MUTED = (92, 90, 84)
ACCENT = (45, 74, 62)
TERM_BG = (28, 30, 27)
TERM_TEXT = (226, 224, 216)
TERM_DIM = (150, 156, 146)
PROMPT = (132, 196, 160)
ERROR = (240, 140, 120)
OK = (150, 214, 170)
BORDER = (221, 217, 210)

COLS = 72
MONO_SIZE = 22
LINE_H = 31
ROWS = 15
PAD = 28
HEADER_H = 112
WIDTH = 1012


@dataclass
class Line:
    text: str
    kind: str  # prompt | cont | comment | out
    color: tuple | None = None


class Term:
    def __init__(self) -> None:
        self.mono = font("DejaVuSansMono.ttf", MONO_SIZE)
        self.mono_b = font("DejaVuSansMono-Bold.ttf", MONO_SIZE)
        self.sans_b = font("DejaVuSans-Bold.ttf", 27)
        self.sans = font("DejaVuSans.ttf", 20)
        self.tag_font = font("DejaVuSans.ttf", 16)
        self.char_w = self.mono.getlength("M")
        self.height = HEADER_H + PAD + ROWS * LINE_H + PAD + 14

    def header(self, d: ImageDraw.ImageDraw, scene: Scene) -> None:
        d.rectangle([0, 0, WIDTH, HEADER_H], fill=PAPER)
        badge = f"{scene.number}/5"
        d.text((PAD, 22), badge, font=self.sans_b, fill=ACCENT)
        x = PAD + self.sans_b.getlength("5/5") + 18
        if x + self.sans_b.getlength(scene.title) > WIDTH - PAD:
            sys.exit(f"Scene {scene.number} title is too wide for the frame")
        d.text((x, 20), scene.title, font=self.sans_b, fill=INK)
        d.text((x, 62), scene.detail, font=self.sans, fill=MUTED)
        d.line([0, HEADER_H - 1, WIDTH, HEADER_H - 1], fill=BORDER, width=2)

    def lines_color(self, ln: Line) -> tuple:
        if ln.kind == "comment":
            return PROMPT
        return ln.color or TERM_TEXT

    def body(self, img: Image.Image, lines: list[Line], cursor: bool) -> None:
        d = ImageDraw.Draw(img)
        top = HEADER_H + 14
        d.rectangle([0, HEADER_H, WIDTH, self.height], fill=PAPER)
        d.rounded_rectangle(
            [14, top, WIDTH - 14, self.height - 14], radius=12, fill=TERM_BG
        )
        tag = "Fictional demo data"
        tw = self.tag_font.getlength(tag)
        d.text((WIDTH - 14 - PAD - tw, self.height - 14 - PAD - 6), tag, font=self.tag_font, fill=TERM_DIM)
        visible = lines[-ROWS:]
        y = top + PAD - 6
        x0 = 14 + PAD
        last_end = (x0, y)
        for ln in visible:
            x = x0
            if ln.kind == "prompt":
                d.text((x, y), "$ ", font=self.mono_b, fill=PROMPT)
                x += self.char_w * 2
                d.text((x, y), ln.text, font=self.mono_b, fill=TERM_TEXT)
            elif ln.kind == "cont":
                d.text((x, y), ln.text, font=self.mono_b, fill=TERM_TEXT)
            else:
                d.text((x, y), ln.text, font=self.mono, fill=self.lines_color(ln))
            last_end = (x + self.mono.getlength(ln.text), y)
            y += LINE_H
        if cursor:
            cx, cy = last_end
            d.rectangle([cx + 2, cy + 3, cx + self.char_w, cy + LINE_H - 6], fill=TERM_DIM)

    def frame(self, scene: Scene, lines: list[Line], cursor: bool = True) -> Image.Image:
        img = Image.new("RGB", (WIDTH, self.height), PAPER)
        self.header(ImageDraw.Draw(img), scene)
        self.body(img, lines, cursor)
        return img

    def title_card(self) -> Image.Image:
        img = Image.new("RGB", (WIDTH, self.height), PAPER)
        d = ImageDraw.Draw(img)
        big = font("DejaVuSans-Bold.ttf", 40)
        d.text((60, self.height // 2 - 120), "Slashbooks demo", font=self.sans, fill=ACCENT)
        y = self.height // 2 - 84
        for part in textwrap.wrap(TITLE, 40):
            d.text((60, y), part, font=big, fill=INK)
            y += 54
        y += 18
        for part in textwrap.wrap(SUBTITLE, 70):
            d.text((60, y), part, font=self.sans, fill=MUTED)
            y += 30
        return img


def wrap_output(text: str, cols: int) -> list[str]:
    out = []
    for raw in text.split("\n"):
        if not raw:
            out.append("")
            continue
        while len(raw) > cols:
            out.append(raw[:cols])
            raw = raw[cols:]
        out.append(raw)
    return out


def output_color(line: str) -> tuple:
    """Renderer-only highlight for the lines the story is about."""
    if line.startswith(("Error:", "exit code 1")):
        return ERROR
    if line.startswith(("Proposed", "No differences")):
        return OK
    return TERM_TEXT


def colored_output(text: str, cols: int) -> list[tuple[str, tuple]]:
    """Wrap like a terminal; wrapped pieces keep their line's color."""
    if not text:
        return []
    rows = []
    for raw in text.split("\n"):
        colr = output_color(raw)
        rows.extend((piece, colr) for piece in wrap_output(raw, cols))
    return rows


def build_gif(recorded: list[list[Result]], out: Path, fps: int = 12) -> float:
    term = Term()
    frames: list[Image.Image] = []
    durations: list[int] = []

    def add(img: Image.Image, seconds: float) -> None:
        frames.append(img)
        durations.append(max(20, int(round(seconds * 1000))))

    add(term.title_card(), 2.5)
    tick = 1.0 / fps
    for scene, results in zip(SCENES, recorded):
        lines: list[Line] = []
        add(term.frame(scene, lines), 0.3)
        for res in results:
            step = res.step
            if step.comment:
                lines.append(Line("# " + step.comment, "comment"))
                add(term.frame(scene, lines), 0.4)
            cmd_lines = step.cmd.split("\n")
            total = sum(len(c) for c in cmd_lines)
            # Type fast enough that long commands finish in under a second.
            per_frame = max(4, -(-total // int(0.7 * fps)))
            for i, cl in enumerate(cmd_lines):
                kind = "prompt" if i == 0 else "cont"
                lines.append(Line("", kind))
                typed = 0
                while typed < len(cl):
                    typed = min(len(cl), typed + per_frame)
                    lines[-1] = Line(cl[:typed], kind)
                    add(term.frame(scene, lines), tick)
            add(term.frame(scene, lines), 0.2)
            for o, colr in colored_output(res.output, COLS):
                lines.append(Line(o, "out", colr))
            add(term.frame(scene, lines, cursor=False), step.hold)
        lines.append(Line("", "prompt"))
        add(term.frame(scene, lines), scene.end_hold)

    # One shared palette keeps colors steady and the file small.
    picks = [0] + [i for i, d in enumerate(durations) if d >= 1500]
    sample = Image.new("RGB", (WIDTH, term.height * len(picks)))
    for row, idx in enumerate(picks):
        sample.paste(frames[idx], (0, term.height * row))
    pal = sample.quantize(colors=64, method=Image.Quantize.MEDIANCUT)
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
    mono = font("DejaVuSansMono.ttf", 20)
    mono_b = font("DejaVuSansMono-Bold.ttf", 20)
    sans_b = font("DejaVuSans-Bold.ttf", 26)
    sans = font("DejaVuSans.ttf", 20)
    label_f = font("DejaVuSans-Bold.ttf", 20)
    cols = 52
    cw = mono.getlength("M")
    lh = 28
    panel_w = int(cols * cw + 2 * 24)
    gap = 28
    margin = 40
    width = margin * 2 + panel_w * 2 + gap

    def panel_lines(res_list: list[Result]) -> list[tuple[str, str]]:
        rows = []
        for r in res_list:
            if r.step.comment:
                rows.append(("# " + r.step.comment, "comment"))
            for i, c in enumerate(r.step.cmd.split("\n")):
                rows.append((("$ " if i == 0 else "") + c, "cmd"))
            for o, colr in colored_output(r.output, cols):
                rows.append((o, colr))
        return rows

    left = panel_lines(recorded[1])
    right = panel_lines(recorded[2])
    n = max(len(left), len(right))
    panel_h = 24 * 2 + 40 + n * lh
    cap_size = 26
    while font("DejaVuSans-Bold.ttf", cap_size).getlength(STILL_CAPTION) > width - 2 * margin:
        cap_size -= 1
    sans_b = font("DejaVuSans-Bold.ttf", cap_size)
    cap_lines = [STILL_CAPTION]
    foot_lines = textwrap.wrap(STILL_FOOTNOTE, 110)
    top = margin + len(cap_lines) * 36 + 20
    height = top + panel_h + 24 + len(foot_lines) * 28 + margin
    img = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(img)
    y = margin
    for c in cap_lines:
        d.text((margin, y), c, font=sans_b, fill=INK)
        y += 36
    for i, (rows, label, colr) in enumerate(
        [(left, "Refused: parts add up to $1,080", ERROR), (right, "Accepted: parts add up to $1,180", OK)]
    ):
        x = margin + i * (panel_w + gap)
        d.rounded_rectangle([x, top, x + panel_w, top + panel_h], radius=12, fill=TERM_BG)
        d.text((x + 24, top + 20), label, font=label_f, fill=colr)
        ty = top + 20 + 40
        for text, kind in rows:
            if kind == "comment":
                d.text((x + 24, ty), text, font=mono, fill=PROMPT)
            elif kind == "cmd":
                if text.startswith("$ "):
                    d.text((x + 24, ty), "$ ", font=mono_b, fill=PROMPT)
                    d.text((x + 24 + 2 * cw, ty), text[2:], font=mono_b, fill=TERM_TEXT)
                else:
                    d.text((x + 24, ty), text, font=mono_b, fill=TERM_TEXT)
            else:
                d.text((x + 24, ty), text, font=mono, fill=kind)
            ty += lh
    y = top + panel_h + 24
    for f in foot_lines:
        d.text((margin, y), f, font=sans, fill=MUTED)
        y += 28
    img.save(out, optimize=True)


def build_transcript(recorded: list[list[Result]], out: Path) -> None:
    parts = [
        "# Slashbooks demo transcript: the engine refuses a bad entry",
        "",
        "This is the full terminal text shown in `demo.gif`. It comes from a real run",
        "against the fictional Northstar Metrics LLC demo company. The output is",
        "copied as printed. Lines that start with `#` are captions typed as shell",
        "comments. Regenerate it with `python docs/images/demo/make_demo.py`.",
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
            2: "The command exits with code 1. The engine saves nothing.",
            3: "The command exits with code 0. The split waits in the review queue until a person confirms it.",
            4: "Both runs print the same totals, and `diff` finds no differences between the two files.",
            5: (
                "The engine accepts this entry because the amount still adds up. It does not know "
                "a venue from a software bill. The item stays open in the review queue: you confirm "
                "or fix each one there, and your accountant reviews the books. This step replaced the "
                "split proposed in step 3; nothing was posted in this demo."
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
        recorded = record(workdir)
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
