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

    def test_no_workflow_filters_by_path(self):
        # main requires "Python unit tests" and "Gitleaks". A path-filtered
        # workflow never starts, so its required check stays pending and the
        # pull request cannot merge. A secret in a Markdown file is still a
        # secret, and most Markdown here is test input anyway.
        for name in GATED:
            self.assertNotRegex(self.read(name), r"(?m)^\s+(paths|paths-ignore|branches-ignore):", name)


if __name__ == "__main__":
    unittest.main()
