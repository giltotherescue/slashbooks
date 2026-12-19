"""The committed Northstar sample report must match a fresh `books demo init` run."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build-northstar-sample"
PAGE = ROOT / "site" / "sample-report" / "index.html"
TWIN = ROOT / "site" / "sample-report" / "index.md"
SAMPLE = ROOT / "examples" / "northstar-sample"


def load_script():
    loader = importlib.machinery.SourceFileLoader("build_northstar_sample", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def rewrite_workbook(source: Path, target: Path, edit) -> None:
    """Copy an .xlsx, passing each part's bytes through edit(name, data)."""
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            dst.writestr(name, edit(name, src.read(name)))


class NorthstarSampleTests(unittest.TestCase):
    def test_sample_matches_a_fresh_demo_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--check"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_workbook_check_ignores_only_the_run_timestamps(self) -> None:
        script = load_script()
        committed = SAMPLE / "export" / script.WORKBOOK
        with tempfile.TemporaryDirectory() as tmp:
            # A rerun at another time: new creation stamps and a new "Generated" cell.
            rerun = Path(tmp) / "rerun.xlsx"

            restamped = []

            def restamp(name: str, data: bytes) -> bytes:
                new = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", rb"\g<1>2031-07-09T01:02:03Z", data)
                new = re.sub(rb">\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC<", b">2031-07-09 01:02 UTC<", new)
                if new != data:
                    restamped.append(name)
                return new

            rewrite_workbook(committed, rerun, restamp)
            self.assertEqual(sorted(restamped), ["docProps/core.xml", "xl/sharedStrings.xml"])
            self.assertEqual(script.workbook_problems(rerun, committed), [])

            # Two identical stale copies (examples/ and site/ agree) must still fail
            # against a fresh run whose numbers moved.
            moved = Path(tmp) / "moved.xlsx"
            changed = []

            def move_a_number(name: str, data: bytes) -> bytes:
                if name == "xl/worksheets/sheet2.xml" and b"<v>368290.00</v>" in data:  # P&L total revenue
                    changed.append(name)
                    return data.replace(b"<v>368290.00</v>", b"<v>368291.00</v>", 1)
                return data

            rewrite_workbook(committed, moved, move_a_number)
            self.assertEqual(changed, ["xl/worksheets/sheet2.xml"])
            problems = script.workbook_problems(moved, committed)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("xl/worksheets/sheet2.xml differs from a fresh run", problems[0])

            # A missing or broken committed workbook is reported, not crashed on.
            self.assertIn("is missing", script.workbook_problems(committed, Path(tmp) / "absent.xlsx")[0])
            broken = Path(tmp) / "broken.xlsx"
            broken.write_bytes(b"not a zip")
            self.assertIn("not a valid workbook", script.workbook_problems(committed, broken)[0])

    def test_page_shows_the_override_and_known_totals(self) -> None:
        page = PAGE.read_text(encoding="utf-8")
        self.assertIn("--override", page)
        self.assertIn("This export was generated with --override.", page)
        for amount in ("368,290.00", "95,944.17", "272,345.83", "266,129.69", "404,073.86", "558.99", "6,707.88"):
            self.assertIn(amount, page)
        for item in ("North Pier Event Space", "Wire Transfer - Aster Labs"):
            self.assertIn(item, page)
        self.assertIn('Package status,OVERRIDE', (SAMPLE / "export" / "csv" / "Summary.csv").read_text(encoding="utf-8"))

    def test_repeat_steps_pin_the_sample_date(self) -> None:
        # A rolling demo starts a year later after New Year, so the 2025 report would be empty.
        as_of = re.search(r'^AS_OF = "([0-9-]+)"', SCRIPT.read_text(encoding="utf-8"), re.MULTILINE).group(1)
        # The commands live in "For agents and developers"; the main path links there.
        for path, start, end in ((PAGE, 'id="check-title"', 'id="terminal-demo-title"'),
                                 (TWIN, "### Check the numbers yourself", "### Make the demo from a terminal")):
            text = path.read_text(encoding="utf-8")
            section = text[text.index(start):text.index(end, text.index(start))]
            inits = re.findall(r"books demo init ~\S+(.*)", section)
            with self.subTest(path=path.name):
                self.assertEqual(len(inits), 2, section)
                for rest in inits:
                    self.assertIn(f"--as-of {as_of}", rest)
                self.assertIn("--from 2025-01-01 --to 2025-12-31", section)

    def test_phone_layout_keeps_wide_tables_inside_their_scroll_box(self) -> None:
        # A bare `1fr` column grows to its tables' min-content width, so the whole
        # page became 388px wide on 320-375px phones. Every .pair column must be
        # allowed to shrink (minmax(0, ...)) so only .table-scroll scrolls.
        css = (ROOT / "site" / "css" / "style.css").read_text(encoding="utf-8")
        rules = re.findall(r"\.pair\s*\{([^}]*)\}", css)
        self.assertGreaterEqual(len(rules), 2, "expected the desktop and the phone .pair rules")
        for body in rules:
            columns = re.search(r"grid-template-columns:\s*([^;]+);", body)
            if columns:
                with self.subTest(columns=columns.group(1)):
                    self.assertIn("minmax(0, 1fr)", columns.group(1))
        self.assertRegex(css, re.compile(r"\.table-scroll\s*\{[^}]*overflow-x:\s*auto", re.DOTALL))

    def test_public_copy_follows_site_rules(self) -> None:
        for path in (PAGE, TWIN, SAMPLE / "README.md"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn("—", text)  # em dash
                self.assertNotIn("pip install agent-books", text)
                self.assertNotRegex(text, re.compile(r"replace quickbooks", re.IGNORECASE))
        for path in (PAGE, TWIN):
            self.assertNotRegex(path.read_text(encoding="utf-8"), re.compile(r"sqlite", re.IGNORECASE))
        for path in sorted((ROOT / "site" / "sample-report" / "files").rglob("*.csv")):
            self.assertNotRegex(path.read_text(encoding="utf-8"), re.compile(r"sqlite|/tmp/|/home/|/Users/", re.IGNORECASE),
                                path.name)


if __name__ == "__main__":
    unittest.main()
