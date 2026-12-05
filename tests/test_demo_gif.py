"""The README demo GIF tells a story about real CLI behavior. Keep it true.

docs/images/demo/make_demo.py records the demo by running real commands.
This test runs the same recording (without drawing images) and checks that
the engine still refuses the unbalanced split, accepts the fix, repeats the
report exactly, and accepts a balanced split in a wrong category. It records
on the day the committed transcript names, so the whole transcript (commands,
dates, counts and totals) must match a fresh recording exactly. If one of
these fails, the CLI changed: update the story and regenerate the assets.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "docs" / "images" / "demo"
TRANSCRIPT = DEMO_DIR / "demo-transcript.md"
PROVENANCE = re.compile(r"^Recorded with Slashbooks (\S+) on (\d{4}-\d{2}-\d{2})\.", re.M)
DEMO_AS_OF_ENV = "SLASHBOOKS_DEMO_AS_OF"
REFUSAL = (
    "Error: Split allocations must total the inverse of the source amount "
    "(1180.00); received 1080.00."
)


def load_make_demo():
    spec = importlib.util.spec_from_file_location("make_demo", DEMO_DIR / "make_demo.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(shutil.which("bash"), "the demo recorder drives bash")
class DemoGifStoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.transcript = TRANSCRIPT.read_text()
        match = PROVENANCE.search(cls.transcript)
        if not match:
            raise AssertionError(f"{TRANSCRIPT.name} must say 'Recorded with Slashbooks X on YYYY-MM-DD.'")
        cls.recorded_version, cls.recorded_on = match.groups()
        # Replay the committed recording's day: the demo's counts, review dates
        # and report year all follow it.
        cls._saved_as_of = os.environ.get(DEMO_AS_OF_ENV)
        os.environ[DEMO_AS_OF_ENV] = cls.recorded_on
        cls.make_demo = load_make_demo()
        cls.tmp = Path(tempfile.mkdtemp(prefix="slashbooks-demo-test-"))
        cls.recorded = cls.make_demo.record(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
        if cls._saved_as_of is None:
            os.environ.pop(DEMO_AS_OF_ENV, None)
        else:
            os.environ[DEMO_AS_OF_ENV] = cls._saved_as_of

    def outputs(self, scene: int) -> list[str]:
        return [r.output for r in self.recorded[scene - 1]]

    def test_unbalanced_split_is_refused_with_exit_code_one(self):
        refused, echoed = self.recorded[1]
        self.assertEqual(refused.code, 1)
        self.assertEqual(refused.output, REFUSAL)
        self.assertEqual(echoed.output, "exit code 1")

    def test_balanced_split_is_accepted(self):
        self.assertEqual(self.outputs(3), ["Proposed split: demo-review-001"])

    def test_same_report_twice_has_identical_totals(self):
        _, _, totals, diff = self.outputs(4)
        lines = totals.splitlines()
        self.assertEqual(len(lines), 6)
        first = [line.split(":", 1)[1] for line in lines if line.startswith("run1.txt:")]
        second = [line.split(":", 1)[1] for line in lines if line.startswith("run2.txt:")]
        self.assertEqual(first, second)
        self.assertTrue(any("Net Income" in line for line in first))
        self.assertEqual(diff, "No differences")

    def test_wrong_but_balanced_category_is_accepted_and_left_open(self):
        proposed, listing = self.outputs(5)
        self.assertEqual(proposed, "Proposed split: demo-review-001")
        self.assertRegex(listing, r"\[open\] demo-review-001 .* Split transaction")

    def test_recording_uses_the_transcript_day(self):
        self.assertEqual(self.make_demo.RUN_DATE, self.recorded_on)
        self.assertEqual(self.make_demo.YEAR, int(self.recorded_on[:4]) - 1)

    def test_committed_transcript_matches_a_fresh_recording_exactly(self):
        # Only the version in the provenance line is taken from the committed
        # file, so a version bump alone does not force a rebuild. Every
        # command, caption, date, count and total must match byte for byte.
        live_version = self.make_demo.VERSION
        self.make_demo.VERSION = self.recorded_version
        try:
            out = self.tmp / "demo-transcript.md"
            self.make_demo.build_transcript(self.recorded, out)
        finally:
            self.make_demo.VERSION = live_version
        self.maxDiff = None
        self.assertMultiLineEqual(out.read_text(), self.transcript)
        self.assertIn(REFUSAL, self.transcript)
        self.assertNotIn("sqlite", self.transcript.lower())

    def test_frames_show_no_storage_internals(self):
        for results in self.recorded:
            for result in results:
                self.assertNotIn("sqlite", result.output.lower())


def folder_fingerprint(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@unittest.skipUnless(shutil.which("bash"), "the books launcher is a shell script")
class RefusedSplitSavesNothingTests(unittest.TestCase):
    """The transcript says the refused split saves nothing. Check every file."""

    def test_refused_split_leaves_company_folder_byte_identical(self):
        # Use the exact command the GIF shows, so the test follows the story.
        refused_step = load_make_demo().SCENES[1].steps[0]
        self.assertEqual(refused_step.expect, 1)
        books = str(ROOT / "scripts" / "books")
        env = dict(os.environ, PATH=f"{ROOT / 'scripts'}{os.pathsep}{os.environ.get('PATH', '')}")
        env.pop("PYTHONPATH", None)
        with tempfile.TemporaryDirectory(prefix="slashbooks-demo-refusal-") as tmp:
            env["HOME"] = tmp
            company = Path(tmp) / "northstar-demo"
            subprocess.run([books, "demo", "init", str(company)], env=env, check=True, capture_output=True)
            before = folder_fingerprint(company)
            self.assertIn("entity.json", before)
            self.assertIn("review-queue/demo-review-001.json", before)
            refused = subprocess.run(
                ["bash", "-c", refused_step.cmd],
                cwd=company, env=env, capture_output=True, text=True,
            )
            self.assertEqual(refused.returncode, 1)
            self.assertIn(REFUSAL, refused.stdout + refused.stderr)
            self.assertEqual(folder_fingerprint(company), before)

if __name__ == "__main__":
    unittest.main()
