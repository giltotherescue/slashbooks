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



FILTER_KEY = re.compile(r"""(?:^|[\s{,])["']?(paths|paths-ignore|branches-ignore)["']?\s*:""")


def strip_comment(line):
    return re.sub(r"(^|\s)#.*$", "", line).rstrip()


def unquote(value):
    return value.strip().strip("\"'")


def filter_keys(text):
    """Path or branch-ignore filter keys before ``jobs:``, in any quoting.

    Job steps are skipped: an action input may legitimately be named ``paths``.
    """
    head = re.split(r"(?m)^jobs:", text, maxsplit=1)[0]
    return [m.group(1) for line in head.splitlines() for m in FILTER_KEY.finditer(strip_comment(line))]


def on_events(text):
    """Map each event under the top-level ``on:`` key to (inline value, nested lines)."""
    lines = [strip_comment(line) for line in text.splitlines()]
    start = next((i for i, line in enumerate(lines) if re.fullmatch(r"""["']?on["']?:""", line)), None)
    if start is None:
        return None
    events, current = {}, None
    for line in lines[start + 1:]:
        if not line.strip():
            continue
        if not line.startswith(" "):
            break
        match = re.fullmatch(r"""  ["']?([A-Za-z_]+)["']?:(.*)""", line)
        if match:
            current = match.group(1)
            if current in events:
                # A repeated key would hide a filter from this check.
                current = "?"
            events[current] = (match.group(2).strip(), [])
        elif current is not None:
            events[current][1].append(line.strip())
        else:
            events.setdefault("?", ("", []))[1].append(line.strip())
    return events


def trigger_problems(text):
    """Ways the triggers could skip a required check on some pull requests."""
    events = on_events(text)
    if events is None:
        return ["on: is not a plain block mapping"]
    problems = []
    if "?" in events:
        problems.append("on: has a repeated event key or a line outside any event")
    if "pull_request" not in events:
        problems.append("pull_request trigger missing")
    else:
        inline, nested = events["pull_request"]
        if inline not in ("", "{}", "null", "~") or nested:
            problems.append(f"pull_request is filtered: {inline or nested}")
    if "pull_request_target" in events:
        problems.append("pull_request_target is not allowed")
    if "push" not in events:
        problems.append("push trigger missing")
    else:
        inline, nested = events["push"]
        branches = None
        if not inline and nested:
            key, _, rest = nested[0].partition(":")
            if unquote(key) == "branches":
                rest = rest.strip()
                if rest.startswith("[") and rest.endswith("]") and len(nested) == 1:
                    branches = [unquote(b) for b in rest[1:-1].split(",") if b.strip()]
                elif not rest and all(item.startswith("- ") for item in nested[1:]):
                    branches = [unquote(item[2:]) for item in nested[1:]]
        if branches != ["main"]:
            problems.append(f"push must run on main only: {inline or nested}")
    return problems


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
                events = on_events(text)
                self.assertIn("pull_request", events)
                self.assertNotIn("types:", " ".join(events["pull_request"][1]))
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
            with self.subTest(workflow=name):
                self.assertEqual(filter_keys(self.read(name)), [])

    def test_pull_request_is_unfiltered_and_push_runs_only_on_main(self):
        # A branch filter on pull_request (or any other limit on it) skips the
        # required check for some pull requests just like a path filter does.
        for name in GATED:
            with self.subTest(workflow=name):
                self.assertEqual(trigger_problems(self.read(name)), [])

    def test_guard_catches_filters_in_any_spelling(self):
        # Each variant would skip a required check on some pull requests.
        base = self.read("test.yml")
        pr = "  pull_request:\n"
        variants = {
            "quoted paths-ignore": (pr, pr + '    "paths-ignore": [CHANGELOG.md]\n'),
            "single-quoted paths": (pr, pr + "    'paths': ['src/**']\n"),
            "block paths": (pr, pr + "    paths:\n      - src/**\n"),
            "pull_request branches": (pr, pr + "    branches: [develop]\n"),
            "flow-style pull_request": (pr, "  pull_request: {branches: [develop]}\n"),
            "flow-style paths": (pr, "  pull_request: {paths: [src]}\n"),
            "quoted pull_request key": (pr, '  "pull_request":\n    branches: [develop]\n'),
            "push branches-ignore": ('    branches: ["main"]\n', '    branches: ["main"]\n    branches-ignore: [x]\n'),
            "push widened": ('    branches: ["main"]\n', '    branches: ["main", "develop"]\n'),
            "pull_request removed": (pr, ""),
            "repeated pull_request": (pr, pr + "    branches: [develop]\n" + pr),
            "repeated push": ('  push:\n    branches: ["main"]\n', '  push:\n    branches: [main, dev]\n  push:\n    branches: [main]\n'),
        }
        for label, (old, new) in variants.items():
            with self.subTest(variant=label):
                self.assertIn(old, base)
                text = base.replace(old, new, 1)
                self.assertTrue(filter_keys(text) or trigger_problems(text), label)

    def test_guard_accepts_equivalent_unfiltered_spellings(self):
        base = self.read("test.yml")
        for old, new in (
            ('    branches: ["main"]\n', "    branches:\n      - main\n"),
            ('    branches: ["main"]\n', "    'branches': [main]  # main only\n"),
            ("\non:\n", '\n"on":\n'),
        ):
            with self.subTest(spelling=new):
                text = base.replace(old, new, 1)
                self.assertEqual(filter_keys(text) + trigger_problems(text), [])
        # An action input named paths inside a job is not a trigger filter.
        step = base + "      - uses: example/action@v1\n        with:\n          paths: src\n"
        self.assertEqual(filter_keys(step), [])

if __name__ == "__main__":
    unittest.main()
