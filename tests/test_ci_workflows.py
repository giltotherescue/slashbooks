"""CI cost controls in .github/workflows must not weaken the merge gate.

Parsed as text so the check needs no YAML library.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
GATED = ("test.yml", "plugin-security-scan.yml", "secret-scan.yml")
GROUP = "  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.run_id }}\n"
CANCEL = "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}\n"


def trigger_block(text, event):
    """Lines nested under ``on: -> event:`` (empty when the event has no settings)."""
    on = text[text.index("\non:\n"):]
    match = re.search(rf"^  {event}:\n((?:    .*\n|\s*\n)*)", on, re.MULTILINE)
    return match.group(1) if match else None


def paths_ignore(text, event):
    block = trigger_block(text, event) or ""
    if "paths-ignore:" not in block:
        return []
    entries = re.findall(r"^      - (.+)$", block.split("paths-ignore:", 1)[1], re.MULTILINE)
    return [entry.strip('"') for entry in entries]


class WorkflowCostControlTests(unittest.TestCase):
    def read(self, name):
        return (WORKFLOWS / name).read_text(encoding="utf-8")

    def test_pull_request_runs_cancel_superseded_runs_but_main_runs_never_do(self):
        for name in GATED:
            with self.subTest(workflow=name):
                text = self.read(name)
                self.assertEqual(text.count("concurrency:"), 1)
                block = text[text.index("\nconcurrency:\n"):].split("\n\n", 1)[0] + "\n"
                self.assertIn(GROUP, block)
                self.assertIn(CANCEL, block)

    def test_draft_pull_requests_still_run(self):
        # Default activity types include drafts; a types: list or a draft
        # condition could silently drop them.
        for name in GATED:
            text = self.read(name)
            with self.subTest(workflow=name):
                self.assertIsNotNone(trigger_block(text, "pull_request"))
                self.assertNotIn("types:", trigger_block(text, "pull_request"))
                self.assertNotIn("draft", text)

    def test_every_job_has_a_timeout(self):
        for name in GATED:
            text = self.read(name)
            jobs = re.split(r"^  (?=[A-Za-z_-]+:\n)", text[text.index("\njobs:\n"):], flags=re.MULTILINE)[1:]
            self.assertTrue(jobs, name)
            for job in jobs:
                with self.subTest(workflow=name, job=job.split(":", 1)[0]):
                    self.assertRegex(job, r"\n    timeout-minutes: \d+\n")

    def test_scans_see_every_change(self):
        # A secret in a Markdown file is still a secret.
        for name in ("secret-scan.yml", "plugin-security-scan.yml"):
            self.assertNotRegex(self.read(name), r"(?m)^\s+paths(-ignore)?:", name)

    def test_unit_tests_skip_only_files_no_test_reads(self):
        text = self.read("test.yml")
        ignored = paths_ignore(text, "pull_request")
        self.assertTrue(ignored)
        self.assertEqual(ignored, paths_ignore(text, "push"))
        self.assertNotIn("paths:", text)
        # Tests reach files directly or through src/ and scripts/.
        test_sources = {
            path: path.read_text(encoding="utf-8", errors="replace")
            for folder in ("tests", "src", "scripts")
            for path in (ROOT / folder).rglob("*")
            if path.is_file() and (path.suffix in {".py", ".mjs", ".js"} or path.parent.name == "scripts")
        }
        for entry in ignored:
            with self.subTest(entry=entry):
                # Top-level files or folders only; anything deeper or wider
                # (docs/**, **.md) would hide test inputs.
                self.assertRegex(entry, r"^[A-Za-z.][A-Za-z.]*(/\*\*)?$")
                literal = entry.removesuffix("/**")
                self.assertTrue((ROOT / literal).exists(), entry)
                for path, source in test_sources.items():
                    if path == Path(__file__).resolve():
                        continue
                    # A GitHub link to the file (site footer) is not a read.
                    self.assertNotRegex(source, rf"(?<!/blob/main/){re.escape(literal)}", path)


if __name__ == "__main__":
    unittest.main()
