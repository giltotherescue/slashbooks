"""The committed Northstar sample report must match a fresh `books demo init` run."""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build-northstar-sample"
PAGE = ROOT / "site" / "sample-report" / "index.html"
TWIN = ROOT / "site" / "sample-report" / "index.md"
SAMPLE = ROOT / "examples" / "northstar-sample"


class NorthstarSampleTests(unittest.TestCase):
    def test_sample_matches_a_fresh_demo_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--check"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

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
        for path, start, end in ((PAGE, 'id="same-title"', "</section>"),
                                 (TWIN, "## Same input, same numbers", "## Try it")):
            text = path.read_text(encoding="utf-8")
            section = text[text.index(start):text.index(end, text.index(start))]
            inits = re.findall(r"books demo init ~\S+(.*)", section)
            with self.subTest(path=path.name):
                self.assertEqual(len(inits), 2, section)
                for rest in inits:
                    self.assertIn(f"--as-of {as_of}", rest)
                self.assertIn("--from 2025-01-01 --to 2025-12-31", section)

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
