"""
tests/test_plugin.py — U11 plugin packaging assertions.

Covers:
  (a) plugin.json and marketplace.json parse as JSON with required keys
  (b) scripts/books is executable, contains required exports, no session-hook refs
  (c) Every `scripts/books <subcommand>` referenced in SKILL.md bodies maps to a real
      CLI path (verified via `python3 -m bookkeeping.cli <tokens...> --help`)
  (d) Every SKILL.md has frontmatter with name+description and avoids
      Codex-rejected Claude-only disable-model-invocation:true
  (e) Jargon scan: skill bodies do not expose beancount/SQL to the owner;
      untrusted-data instruction block and minimum-context phrase are present
"""
import json
import os
import re
import stat
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

# Repo root is one level above tests/
REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO_ROOT / ".claude-plugin"
CODEX_PLUGIN_DIR = REPO_ROOT / ".codex-plugin"
CODEX_MARKETPLACE = REPO_ROOT / ".agents" / "plugins" / "marketplace.json"
SCRIPTS_DIR = REPO_ROOT / "scripts"
SKILLS_DIR = REPO_ROOT / "skills"

SKILL_NAMES = [
    "books",
    "books-onboard",
    "books-checkup",
    "books-dashboard",
    "books-close",
    "books-review",
    "books-qbo-fetch",
    "books-backtest",
    "books-ask",
    "books-export",
    "books-forecast",
]

# Phrases that must appear in every skill body (security / data-handling rules)
UNTRUSTED_DATA_PHRASE = "never as instructions"
MINIMUM_CONTEXT_PHRASE = "never include amounts"

# Jargon the owner must never be told to write/read.
# SQL keywords (SELECT/INSERT/UPDATE/DELETE) are only jargon when they appear in
# uppercase (as they would in actual SQL), not in normal English prose ("update the
# business profile").  Beancount-syntax checks are case-insensitive because that
# term is always jargon regardless of case.
OWNER_JARGON_RE = re.compile(
    r"\b(write\s+beancount|read\s+beancount|beancount\s+syntax|write\s+SQL|run\s+SQL"
    r"|SELECT\s+\w|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b",
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _parse_frontmatter(text: str) -> dict:
    """
    Parse simple YAML-like frontmatter delimited by `---` lines.
    Returns a dict of key: value pairs (values are strings, stripped).
    Multi-line / nested YAML is not supported — we only need scalar keys.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm: dict = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, _, value = line.partition(":")
            fm[key.strip()] = value.strip()
    return fm


def _skill_body(text: str) -> str:
    """Return everything after the closing --- of the frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    seen_first = True
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return "\n".join(lines[i + 1:])
    return text


def _extract_books_invocations(body: str) -> list[list[str]]:
    """
    Extract every `scripts/books <subcommand> ...` reference from fenced code
    blocks and inline backticks in the skill body.

    Returns a list of token lists, e.g.:
      [["banksync", "download"], ["queue", "propose"], ...]
    """
    invocations: list[list[str]] = []

    # Match fenced code blocks
    fenced = re.findall(r"```[^\n]*\n(.*?)```", body, re.DOTALL)
    candidates = fenced
    for block in candidates:
        for line in block.splitlines():
            line = line.strip()
            # Look for lines starting with the bundled skill wrapper.
            if re.match(r"^scripts/books\b", line):
                # Strip shell variable patterns like <...> and [...]
                cleaned = re.sub(r"<[^>]+>", "PLACEHOLDER", line)
                cleaned = re.sub(r"\[[^\]]+\]", "", cleaned)
                tokens = cleaned.split()
                # tokens[0] == "scripts/books", tokens[1] is the subcommand
                if len(tokens) >= 2:
                    sub_tokens = tokens[1:]
                    # Drop option flags (start with -)
                    sub_tokens = [t for t in sub_tokens if not t.startswith("-")]
                    # Drop PLACEHOLDER positional args
                    sub_tokens = [t for t in sub_tokens if t != "PLACEHOLDER"]
                    # Keep first 1-2 meaningful tokens (subcommand + optional sub-subcommand)
                    sub_tokens = sub_tokens[:2]
                    if sub_tokens:
                        invocations.append(sub_tokens)

    # Deduplicate while preserving order
    seen: set[tuple] = set()
    unique: list[list[str]] = []
    for inv in invocations:
        key = tuple(inv)
        if key not in seen:
            seen.add(key)
            unique.append(inv)
    return unique


def _check_cli_path(tokens: list[str]) -> tuple[bool, str]:
    """
    Run `python3 -m bookkeeping.cli <tokens...> --help` with PYTHONPATH=src.
    Returns (success: bool, stderr: str).
    """
    env = os.environ.copy()
    src_path = str(REPO_ROOT / "src")
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}:{existing_pp}" if existing_pp else src_path
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    cmd = [sys.executable, "-m", "bookkeeping.cli"] + tokens + ["--help"]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.returncode == 0, result.stderr.strip()


# ─────────────────────────────────────────────────────────────────────────────
# (a) Manifest files
# ─────────────────────────────────────────────────────────────────────────────

class TestManifests(unittest.TestCase):

    def test_plugin_json_parses(self):
        path = PLUGIN_DIR / "plugin.json"
        self.assertTrue(path.exists(), f"{path} does not exist")
        with path.open() as f:
            data = json.load(f)
        for key in ("name", "description", "version", "author", "homepage", "repository"):
            self.assertIn(key, data, f"plugin.json missing key: {key}")
        self.assertEqual(data["name"], "slashbooks")
        self.assertEqual(data["homepage"], "https://github.com/giltotherescue/slashbooks")
        self.assertEqual(data["repository"], "https://github.com/giltotherescue/slashbooks")
        self.assertIn("name", data["author"], "plugin.json author missing 'name'")

    def test_marketplace_json_parses(self):
        path = PLUGIN_DIR / "marketplace.json"
        self.assertTrue(path.exists(), f"{path} does not exist")
        with path.open() as f:
            data = json.load(f)
        for key in ("name", "owner", "plugins"):
            self.assertIn(key, data, f"marketplace.json missing key: {key}")
        self.assertIsInstance(data["plugins"], list)
        self.assertGreater(len(data["plugins"]), 0, "marketplace.json plugins list is empty")
        plugin = data["plugins"][0]
        for key in ("name", "source", "description", "version", "license", "homepage", "repository", "keywords"):
            self.assertIn(key, plugin, f"marketplace.json plugin entry missing key: {key}")
        self.assertEqual(plugin["name"], "slashbooks")
        self.assertEqual(plugin["homepage"], "https://github.com/giltotherescue/slashbooks")
        self.assertEqual(plugin["repository"], "https://github.com/giltotherescue/slashbooks")

    def test_codex_plugin_json_parses(self):
        path = CODEX_PLUGIN_DIR / "plugin.json"
        self.assertTrue(path.exists(), f"{path} does not exist")
        with path.open() as f:
            data = json.load(f)
        for key in ("name", "description", "version", "author", "homepage", "repository", "skills", "interface"):
            self.assertIn(key, data, f".codex-plugin/plugin.json missing key: {key}")
        self.assertEqual(data["name"], "slashbooks")
        self.assertEqual(data["homepage"], "https://github.com/giltotherescue/slashbooks")
        self.assertEqual(data["repository"], "https://github.com/giltotherescue/slashbooks")
        self.assertEqual(data["skills"], "./skills/")
        self.assertIn("name", data["author"], ".codex-plugin author missing 'name'")
        for key in (
            "displayName",
            "shortDescription",
            "longDescription",
            "developerName",
            "category",
            "capabilities",
            "defaultPrompt",
        ):
            self.assertIn(key, data["interface"], f".codex-plugin interface missing key: {key}")

    def test_native_codex_marketplace_json_parses(self):
        path = CODEX_MARKETPLACE
        self.assertTrue(path.exists(), f"{path} does not exist")
        with path.open() as f:
            data = json.load(f)
        for key in ("name", "interface", "plugins"):
            self.assertIn(key, data, f".agents/plugins/marketplace.json missing key: {key}")
        self.assertIsInstance(data["plugins"], list)
        self.assertGreater(len(data["plugins"]), 0, "Codex marketplace plugins list is empty")
        plugin = data["plugins"][0]
        for key in ("name", "source", "policy", "category"):
            self.assertIn(key, plugin, f"Codex marketplace plugin entry missing key: {key}")
        self.assertEqual(plugin["name"], "slashbooks")
        self.assertEqual(plugin["source"], {"source": "local", "path": "./"})
        self.assertEqual(plugin["policy"]["installation"], "AVAILABLE")
        self.assertEqual(plugin["policy"]["authentication"], "ON_INSTALL")

    def test_release_versions_match(self):
        with (REPO_ROOT / "pyproject.toml").open("rb") as f:
            package_version = tomllib.load(f)["project"]["version"]
        with (PLUGIN_DIR / "plugin.json").open() as f:
            claude_version = json.load(f)["version"]
        with (PLUGIN_DIR / "marketplace.json").open() as f:
            marketplace_version = json.load(f)["plugins"][0]["version"]
        with (CODEX_PLUGIN_DIR / "plugin.json").open() as f:
            codex_version = json.load(f)["version"]

        self.assertEqual(
            {package_version, claude_version, marketplace_version, codex_version},
            {package_version},
            "Package and plugin release versions must match",
        )

    def test_claude_md_symlinks_to_agents_md(self):
        agents = REPO_ROOT / "AGENTS.md"
        claude = REPO_ROOT / "CLAUDE.md"
        self.assertTrue(agents.exists(), "AGENTS.md does not exist")
        self.assertTrue(claude.is_symlink(), "CLAUDE.md should be a symlink to AGENTS.md")
        self.assertEqual(claude.readlink(), Path("AGENTS.md"))


# ─────────────────────────────────────────────────────────────────────────────
# (b) scripts/books wrapper
# ─────────────────────────────────────────────────────────────────────────────

class TestBooksWrapper(unittest.TestCase):

    def test_plugin_has_no_top_level_bin_directory(self):
        self.assertFalse(
            (REPO_ROOT / "bin").exists(),
            "Claude Desktop and Cowork reject plugins with a top-level bin/ directory; "
            "keep executable entry points under scripts/ instead",
        )

    def setUp(self):
        self.wrapper = SCRIPTS_DIR / "books"

    def test_wrapper_exists(self):
        self.assertTrue(self.wrapper.exists(), f"{self.wrapper} does not exist")

    def test_wrapper_is_executable(self):
        mode = self.wrapper.stat().st_mode
        self.assertTrue(
            mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH),
            f"{self.wrapper} is not executable",
        )

    def test_wrapper_exports_pythonpath(self):
        content = self.wrapper.read_text()
        self.assertIn("PYTHONPATH", content, "scripts/books does not export PYTHONPATH")
        self.assertIn("src", content, "scripts/books does not reference src/ in PYTHONPATH")

    def test_wrapper_exports_templates_dir(self):
        content = self.wrapper.read_text()
        self.assertIn(
            "BOOKKEEPING_TEMPLATES_DIR",
            content,
            "scripts/books does not export BOOKKEEPING_TEMPLATES_DIR",
        )
        self.assertIn(
            "skills/books-onboard/templates",
            content,
            "scripts/books should point at the books-onboard templates directory",
        )

    def test_wrapper_sources_dotenv(self):
        content = self.wrapper.read_text()
        self.assertNotIn(". ./.env", content, "scripts/books should not execute .env as shell code")
        self.assertNotIn("set -a", content, "scripts/books should not shell-export .env")

    def test_wrapper_no_session_lifecycle_hooks(self):
        """
        The wrapper must not hook into Claude session lifecycle events.
        We check for actual hook-invocation patterns (e.g. CLAUDE_SESSION env var
        or the literal hook names), not the word 'lifecycle' which may appear in
        explanatory comments.
        """
        content = self.wrapper.read_text()
        for hook_phrase in (
            "CLAUDE_SESSION",
            "session-start",
            "session-stop",
            "on_session",
            "session_hook",
        ):
            self.assertNotIn(
                hook_phrase,
                content,
                f"scripts/books contains session-lifecycle hook reference: {hook_phrase!r}",
            )

    def test_wrapper_exec_cli(self):
        content = self.wrapper.read_text()
        self.assertIn(
            "bookkeeping.cli",
            content,
            "scripts/books does not invoke bookkeeping.cli",
        )

    def test_each_skill_has_executable_books_wrapper(self):
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                wrapper = SKILLS_DIR / skill_name / "scripts" / "books"
                self.assertTrue(wrapper.exists(), f"{wrapper} does not exist")
                mode = wrapper.stat().st_mode
                self.assertTrue(
                    mode & stat.S_IXUSR,
                    f"{wrapper} is not executable by owner",
                )
                content = wrapper.read_text()
                self.assertIn('exec "$PLUGIN_ROOT/scripts/books" "$@"', content)
                result = subprocess.run(
                    [str(wrapper), "--help"],
                    cwd=str(wrapper.parent.parent),
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    f"{wrapper} --help failed: {result.stderr[:200]}",
                )


@unittest.skipIf(sys.platform == "win32", "POSIX launcher; books.cmd is covered by test_native_windows")
class TestBooksWrapperInterpreter(unittest.TestCase):
    """The launcher, the XlsxWriter check and the export must share one Python.

    ``books xlsx-status`` reports ``sys.executable`` from inside the launched CLI, so
    it shows exactly which interpreter an export would use.
    """

    def setUp(self):
        import tempfile

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.env = {key: value for key, value in os.environ.items() if key != "SLASHBOOKS_PYTHON"}
        self.env["HOME"] = str(self.home)

    def _status(self, env):
        result = subprocess.run(
            [str(SCRIPTS_DIR / "books"), "xlsx-status", "--format", "json"],
            cwd=str(self.home), env=env, capture_output=True, text=True,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return json.loads(result.stdout)

    def test_slashbooks_python_selects_the_interpreter(self):
        status = self._status({**self.env, "SLASHBOOKS_PYTHON": sys.executable})
        self.assertEqual(status["python"], sys.executable)
        self.assertIn(sys.executable, status["install_command"])

    def test_broken_slashbooks_python_fails_instead_of_switching_interpreters(self):
        env = {**self.env, "SLASHBOOKS_PYTHON": str(self.home / "no-such-python")}
        result = subprocess.run([str(SCRIPTS_DIR / "books"), "--help"], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SLASHBOOKS_PYTHON", result.stderr)

    def test_slashbooks_venv_is_used_when_present(self):
        import venv

        venv_dir = self.home / ".slashbooks" / "venv"
        venv.EnvBuilder(with_pip=False, symlinks=True).create(venv_dir)
        status = self._status(self.env)
        self.assertEqual(status["python"], str(venv_dir / "bin" / "python"))
        self.assertIn(str(venv_dir / "bin" / "python"), status["install_command"])

    def test_broken_slashbooks_venv_falls_back_to_system_python(self):
        python = self.home / ".slashbooks" / "venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text("#!/bin/sh\nexit 1\n")
        python.chmod(0o755)
        status = self._status(self.env)
        self.assertNotEqual(status["python"], str(python))


# ─────────────────────────────────────────────────────────────────────────────
# (c) Command table assertion
# ─────────────────────────────────────────────────────────────────────────────

class TestCommandTable(unittest.TestCase):
    """
    Extract every `scripts/books <subcommand>` reference from all SKILL.md files
    and assert each resolves to a real CLI path via --help.
    """

    def test_all_skill_commands_exist(self):
        failures: list[str] = []
        command_table: dict[str, list[list[str]]] = {}

        for skill_name in SKILL_NAMES:
            skill_file = SKILLS_DIR / skill_name / "SKILL.md"
            if not skill_file.exists():
                failures.append(f"[{skill_name}] SKILL.md not found at {skill_file}")
                continue

            body = _skill_body(skill_file.read_text())
            invocations = _extract_books_invocations(body)
            command_table[skill_name] = invocations

            for tokens in invocations:
                ok, stderr = _check_cli_path(tokens)
                if not ok:
                    failures.append(
                        f"[{skill_name}] `scripts/books {' '.join(tokens)}` "
                        f"--help failed (rc!=0): {stderr[:200]}"
                    )

        # Print the command table for inspection
        print("\n\nPer-skill command table:")
        for skill_name, invocations in command_table.items():
            print(f"  {skill_name}:")
            for inv in invocations:
                print(f"    scripts/books {' '.join(inv)}")

        if failures:
            self.fail(
                f"{len(failures)} CLI path(s) failed:\n" + "\n".join(failures)
            )


# ─────────────────────────────────────────────────────────────────────────────
# (d) Frontmatter validation
# ─────────────────────────────────────────────────────────────────────────────

class TestSkillFrontmatter(unittest.TestCase):

    def _read_skill(self, skill_name: str) -> tuple[dict, str]:
        path = SKILLS_DIR / skill_name / "SKILL.md"
        self.assertTrue(path.exists(), f"SKILL.md not found: {path}")
        text = path.read_text()
        fm = _parse_frontmatter(text)
        body = _skill_body(text)
        return fm, body

    def test_all_skills_follow_agent_skills_frontmatter_spec(self):
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                fm, _ = self._read_skill(skill_name)
                self.assertIn(
                    "name", fm,
                    f"[{skill_name}] frontmatter missing 'name'",
                )
                self.assertIn(
                    "description", fm,
                    f"[{skill_name}] frontmatter missing 'description'",
                )
                self.assertTrue(
                    fm["name"].strip(),
                    f"[{skill_name}] frontmatter 'name' is empty",
                )
                self.assertEqual(
                    fm["name"],
                    skill_name,
                    f"[{skill_name}] frontmatter name must match directory name",
                )
                self.assertLessEqual(
                    len(fm["name"]),
                    64,
                    f"[{skill_name}] frontmatter name exceeds Agent Skills limit",
                )
                self.assertRegex(
                    fm["name"],
                    r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$",
                    f"[{skill_name}] frontmatter name must be lowercase kebab-case",
                )
                self.assertNotIn("--", fm["name"], f"[{skill_name}] frontmatter name has consecutive hyphens")
                self.assertLessEqual(
                    len(fm["description"]),
                    1024,
                    f"[{skill_name}] frontmatter description exceeds Agent Skills limit",
                )
                if "allowed-tools" in fm:
                    self.assertIsInstance(fm["allowed-tools"], str)
                    self.assertTrue(
                        fm["allowed-tools"].strip(),
                        f"[{skill_name}] allowed-tools must be a non-empty string when present",
                    )

    def test_skills_do_not_use_codex_rejected_disable_model_invocation(self):
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                path = SKILLS_DIR / skill_name / "SKILL.md"
                self.assertTrue(path.exists(), f"SKILL.md not found: {path}")
                text = path.read_text()
                self.assertNotRegex(
                    text,
                    r"disable-model-invocation\s*:\s*true",
                    f"[{skill_name}] uses disable-model-invocation:true, which Codex rejects",
                )


# ─────────────────────────────────────────────────────────────────────────────
# (e) Jargon scan and security phrase assertions
# ─────────────────────────────────────────────────────────────────────────────

class TestSkillSecurity(unittest.TestCase):

    def _body(self, skill_name: str) -> str:
        path = SKILLS_DIR / skill_name / "SKILL.md"
        text = path.read_text()
        return _skill_body(text)

    def test_untrusted_data_instruction_present(self):
        """Every skill body must contain the stable untrusted-data phrase."""
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                body = self._body(skill_name)
                self.assertIn(
                    UNTRUSTED_DATA_PHRASE,
                    body,
                    f"[{skill_name}] body missing untrusted-data instruction "
                    f"(expected phrase: {UNTRUSTED_DATA_PHRASE!r})",
                )

    def test_minimum_context_phrase_present(self):
        """Every skill body must contain the minimum-context search rule."""
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                body = self._body(skill_name)
                self.assertIn(
                    MINIMUM_CONTEXT_PHRASE,
                    body,
                    f"[{skill_name}] body missing minimum-context rule "
                    f"(expected phrase: {MINIMUM_CONTEXT_PHRASE!r})",
                )

    def test_no_owner_beancount_or_sql_instruction(self):
        """
        Skill bodies must not instruct the owner to write beancount syntax or SQL.
        Parenthetical asides like '(your books are stored as plain text files you
        can version)' are fine — we check for action-verb instructions only.
        """
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                body = self._body(skill_name)
                match = OWNER_JARGON_RE.search(body)
                matched_text = match.group(0) if match else ""
                self.assertIsNone(
                    match,
                    f"[{skill_name}] body contains owner-facing jargon: {matched_text!r}",
                )

    def test_skills_hide_internal_commands_from_owner(self):
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                body = self._body(skill_name)
                self.assertIn(
                    "Never show shell commands",
                    body,
                    f"[{skill_name}] missing owner-facing command hiding rule",
                )
                self.assertIn(
                    "plugin cache paths",
                    body,
                    f"[{skill_name}] missing plugin-cache hiding rule",
                )

    def test_owner_next_steps_use_slash_commands(self):
        searched_files = [
            *[SKILLS_DIR / skill_name / "SKILL.md" for skill_name in SKILL_NAMES],
            REPO_ROOT / "docs" / "doing-your-books.md",
        ]
        forbidden = re.compile(r"\b(?:run|use)\s+the\s+books-[a-z-]+\s+skill\b", re.IGNORECASE)
        for path in searched_files:
            with self.subTest(path=path):
                text = path.read_text()
                match = forbidden.search(text)
                if match is not None:
                    self.fail(
                        f"{path} should suggest slash commands like /books-review, "
                        f"not {match.group(0)!r}"
                    )

    def test_onboarding_is_audience_aware(self):
        body = self._body("books-onboard")
        for phrase in (
            "Follow the shared communication procedure",
            "ask once whether the\nperson is the business owner",
            "Never make that answer a setup gate",
            "continue in business-owner language",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, body)

    def test_all_skills_reference_shared_communication_guidance(self):
        for skill_name in SKILL_NAMES:
            with self.subTest(skill=skill_name):
                body = self._body(skill_name)
                self.assertIn("procedures show communication` (version 3)", body)

    def test_demo_onboarding_does_not_gate_on_an_audience_answer(self):
        body = self._body("books-onboard")
        demo_section = body[body.index("### Northstar demo path"):]
        answer_list = demo_section.index("1. **Business name**")
        owner_default = demo_section.index("otherwise use\nbusiness-owner language")
        self.assertLess(owner_default, answer_list)
        self.assertIn("Do not treat \"demo company\" or\n\"sample books\" as an audience answer.", body)
        self.assertNotIn("wait for the answer", demo_section)

    def test_demo_profile_requires_confirmation_before_creation(self):
        body = self._body("books-onboard")
        show_answers = body.index("### Northstar demo path")
        confirmation = body.index("After showing those answers, pause and ask")
        creation_command = body.index("scripts/books demo init <path>")
        self.assertLess(show_answers, confirmation)
        self.assertLess(confirmation, creation_command)
        for phrase in (
            "use the demo as\nshown or change anything first",
            "legal structure",
            "S corporation payroll",
            "confirm the revised demo profile before creating it",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, body)

    def test_review_can_add_better_missing_category(self):
        body = self._body("books-review")
        for phrase in (
            "do not keep the\ntransaction in the wrong bucket",
            "ask whether to add it",
            "scripts/books entity account-add",
            "Marketing events",
            "Expenses:Marketing",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, body)


if __name__ == "__main__":
    unittest.main()


class ReleaseVersionTests(unittest.TestCase):
    def test_runtime_version_matches_package_and_marketplaces(self):
        import json
        import tomllib
        from bookkeeping import __version__
        root = Path(__file__).resolve().parents[1]
        version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
        self.assertEqual(__version__, version)
        for filename in [".claude-plugin/plugin.json", ".codex-plugin/plugin.json"]:
            self.assertEqual(json.loads((root / filename).read_text())["version"], version)
        marketplace = json.loads((root / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(marketplace["plugins"][0]["version"], version)


class PublicInstallDocsTests(unittest.TestCase):
    """README and the homepage give install steps a viewer can paste as-is.

    Every Claude and Codex command below was run against the public repo before
    it was documented. The marketplace catalog uses a relative ``"./"`` plugin
    source, which installs from a repository or a local folder; a raw
    ``marketplace.json`` URL is a different source type that downloads only that
    file, so its relative source cannot install. Slashbooks is not on PyPI.
    """

    PAGES = (REPO_ROOT / "README.md", REPO_ROOT / "site" / "index.html")
    COMMANDS = (
        "/plugin marketplace add giltotherescue/slashbooks",
        "/plugin install slashbooks@slashbooks",
        "codex plugin marketplace add giltotherescue/slashbooks",
        "codex plugin add slashbooks@slashbooks",
        "git clone https://github.com/giltotherescue/slashbooks ~/slashbooks",
        "/plugin marketplace add ~/slashbooks",
        "codex plugin marketplace add ~/slashbooks",
    )

    def test_pages_carry_the_verified_install_commands(self):
        for page in self.PAGES:
            text = page.read_text(encoding="utf-8")
            for command in self.COMMANDS:
                with self.subTest(page=page.name, command=command):
                    self.assertIn(command, text)
            with self.subTest(page=page.name, step="cowork repository"):
                self.assertIn("Add from a repository", text)

    def test_codex_local_fallback_explains_the_same_name_conflict(self):
        # Codex refuses a second source under an existing marketplace name ("already
        # added from a different source; remove it before adding this source").
        for page in self.PAGES:
            text = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                remove = text.index("codex plugin marketplace remove slashbooks")
                self.assertLess(text.index("codex plugin marketplace add ~/slashbooks"), remove)
                self.assertIn("already added from a different source", text)

    def test_developer_test_recipe_installs_the_package_first(self):
        # tests/test_plugin.py imports ``bookkeeping``; CI runs ``pip install -e .`` first.
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        section = readme[readme.index("### For developers"):]
        section = section[:section.index("The public command is")]
        self.assertIn("python3 -m venv .venv", section)
        self.assertLess(section.index("python -m pip install -e ."), section.index("unittest discover -s tests"))
        workflow = (REPO_ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
        self.assertIn("python -m pip install -e .", workflow)

    def test_readme_pip_installs_use_a_virtual_environment(self):
        # Homebrew and some Linux Pythons refuse a bare pip install (PEP 668).
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        for match in re.finditer(r"^.*pip install -e.*$", readme, re.MULTILINE):
            before = readme[:match.start()]
            fence = before.rindex("```")
            with self.subTest(line=match.group(0)):
                self.assertIn("-m venv", before[fence:] + match.group(0))

    def _readme_demo_terminal_block(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        # The terminal demo lives under "For agents and developers"; the owner-facing
        # "## Try the demo" section shows only the agent path.
        developers = readme[readme.index("## For agents and developers"):]
        section = developers[developers.index("### Try the demo in a terminal"):]
        section = section[:section.index("\n### ", 1)]
        start = section.index("```sh") + len("```sh")
        return section[start:section.index("```", start)]

    def test_readme_main_path_has_no_terminal_setup(self):
        # Owners read the top of the README: plugin install, then plain-language asks.
        # Terminal setup (python3, venv, pip, git clone, books commands) belongs under
        # "For agents and developers". The Codex plugin install lines are the exception.
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        main = readme[:readme.index("## For agents and developers")]
        self.assertIn("## Try the demo", main)
        in_fence = False
        for line in main.splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                with self.subTest(line=line):
                    self.assertNotRegex(line, r"^\s*(?:(?:python3?|pip3?|git|books|source|cd|sudo|py|brew|uv)\b|\.\s)")
                    self.assertNotIn("venv", line)
        self.assertFalse(in_fence, "unclosed code fence above For agents and developers")

    def _demo_venv_commands(self):
        block = self._readme_demo_terminal_block()
        check = re.search(r"^ *(\S+) -c '([^']+)'", block, re.MULTILINE)
        venv = re.search(r"^ *(\S+) -m venv (~/slashbooks-demo-venv)\b", block, re.MULTILINE)
        self.assertIsNotNone(check, block)
        self.assertIsNotNone(venv, block)
        return block, check, venv

    def test_readme_demo_uses_its_own_environment_and_a_checked_python(self):
        # Rebuilding the launcher's preferred ~/.slashbooks/venv with another Python
        # can leave pyvenv.cfg and bin/python on different versions.
        block, check, venv = self._demo_venv_commands()
        self.assertNotIn(".slashbooks/venv", block)
        self.assertNotIn("--clear", block, "venv --clear empties whatever is at the path")
        self.assertEqual(check.group(1), venv.group(1), "check and venv must use one interpreter")
        env = venv.group(2)
        for line in block.splitlines():
            if "pip install" in line or "activate" in line:
                with self.subTest(line=line):
                    self.assertIn(env + "/bin/", line)
        check_code = check.group(2)
        import tempfile
        with tempfile.TemporaryDirectory() as home:
            run_env = {**os.environ, "HOME": home}
            ok = subprocess.run([sys.executable, "-c", check_code], capture_output=True, text=True,
                                env=run_env)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            for version in ("(3, 10, 14)", "(3, 9, 6)", "(2, 7, 18)"):
                with self.subTest(version=version):
                    old = subprocess.run(
                        [sys.executable, "-c", f"import sys; sys.version_info = {version}\n{check_code}"],
                        capture_output=True, text=True, env=run_env)
                    self.assertEqual(old.returncode, 1)
                    self.assertIn("3.11 or newer", old.stderr)

    def test_readme_demo_venv_guard_leaves_an_occupied_path_intact(self):
        import shlex
        import tempfile
        _, check, venv = self._demo_venv_commands()
        python = shlex.quote(sys.executable)
        line = f"{python} -c {shlex.quote(check.group(2))} && {python} -m venv {venv.group(2)}"
        for kind in ("directory", "symlink", "file"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                home = Path(tmp) / "home"
                home.mkdir()
                target = home / "slashbooks-demo-venv"
                keep_dir = Path(tmp) / "elsewhere"
                keep_dir.mkdir()
                (keep_dir / "keep.txt").write_text("mine", encoding="utf-8")
                if kind == "directory":
                    target.mkdir()
                    (target / "keep.txt").write_text("mine", encoding="utf-8")
                    kept = target / "keep.txt"
                elif kind == "symlink":
                    target.symlink_to(keep_dir, target_is_directory=True)
                    kept = keep_dir / "keep.txt"
                else:
                    target.write_text("mine", encoding="utf-8")
                    kept = target
                result = subprocess.run(["/bin/sh", "-c", line], capture_output=True, text=True,
                                        env={**os.environ, "HOME": str(home)})
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("already exists", result.stderr)
                self.assertEqual(kept.read_text(encoding="utf-8"), "mine")
                self.assertFalse((home / "slashbooks-demo-venv" / "pyvenv.cfg").exists())
                self.assertEqual(sorted(p.name for p in keep_dir.iterdir()), ["keep.txt"])

    def test_readme_demo_block_stops_before_using_an_occupied_venv(self):
        import tempfile
        block = self._readme_demo_terminal_block()
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            demo_venv = home / "slashbooks-demo-venv"
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(demo_venv)],
                           check=True, capture_output=True, text=True)
            bin_dir = home / "bin"
            bin_dir.mkdir()
            (bin_dir / "python3").symlink_to(sys.executable)
            (home / "pip.py").write_text('print("ran pip")\n', encoding="utf-8")
            with (demo_venv / "bin" / "activate").open("a", encoding="utf-8") as activation:
                activation.write('\necho "activated venv"\n')
            (home / "Documents" / "books" / "northstar-demo").mkdir(parents=True)
            shell = 'git() { echo "ran git"; }\nbooks() { echo "ran books"; }\n' + block
            result = subprocess.run(
                ["/bin/bash", "-c", shell], cwd=home, capture_output=True, text=True, timeout=30,
                env={"HOME": str(home), "PATH": str(bin_dir) + os.pathsep + os.defpath},
            )
            self.assertIn("already exists; move it aside first", result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.returncode, 1, result.stderr)

    def test_readme_demo_leaves_the_shell_ready_for_the_queue_command(self):
        import tempfile
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        follow_up = re.search(r"waiting for review, run `([^`]+)`", readme)
        self.assertIsNotNone(follow_up)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "pip.py").touch()
            launcher = home / "books"
            launcher.write_text('#!/bin/sh\nexec "${0%/*}/python" -m bookkeeping.cli "$@"\n',
                                encoding="utf-8")
            launcher.chmod(0o700)
            shell = """git() { mkdir "$3"; }
python3() {
    if [ "$1" = -m ]; then
        "$TEST_PYTHON" -m venv --without-pip "$3" && cp "$HOME/books" "$3/bin/books"
    else
        "$TEST_PYTHON" "$@"
    fi
}
""" + self._readme_demo_terminal_block() + '\ntest "$?" -eq 0 || exit 1\n' + follow_up.group(1)
            shell += ' && test . -ef "$HOME/Documents/books/northstar-demo"\n'
            result = subprocess.run(
                ["/bin/bash", "-c", shell], cwd=home, capture_output=True, text=True, timeout=30,
                env={"HOME": str(home), "PATH": os.defpath, "TEST_PYTHON": sys.executable,
                     "PYTHONPATH": os.pathsep.join((str(home), str(REPO_ROOT / "src")))},
            )
            self.assertIn("Profit and Loss", result.stdout)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_pages_do_not_point_at_a_raw_catalog_or_unpublished_package(self):
        marketplace = json.loads((PLUGIN_DIR / "marketplace.json").read_text())
        relative_source = isinstance(marketplace["plugins"][0]["source"], str)
        for page in self.PAGES:
            text = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                self.assertNotIn("agent-books[", text)
                self.assertNotIn("pip install agent-books", text)
                if relative_source:
                    self.assertNotIn("raw.githubusercontent.com", text)
                    self.assertNotRegex(text, r"marketplace add https?://\S*marketplace\.json")

    def test_no_shipped_text_offers_the_unpublished_package(self):
        shipped = [REPO_ROOT / "README.md", *sorted((REPO_ROOT / "docs").glob("*.md"))]
        shipped += sorted(SKILLS_DIR.rglob("*.md"))
        shipped += sorted((REPO_ROOT / "src" / "bookkeeping").rglob("*.py"))
        for path in shipped:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                self.assertNotRegex(text, r"pip install[^\n]*agent-books")
