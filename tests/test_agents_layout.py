"""The `.agents/` compatibility layout lets copied skill folders find `scripts/books`.

Each skill ships a small launcher, `skills/<skill>/scripts/books`, that runs the
repo's `scripts/books` three folders up. It follows the path it was called by
and does not resolve symlinks. Agents that copy single skill folders (Gemini
CLI `skills install`, Cline `skill add`) put them somewhere new, and the
launcher then fails with exit 127.

The fix is a layout where the skills and a `scripts/books` link sit side by
side under `.agents/`. The repo carries that layout, and the setup guides on
slashbooks.org tell people to build the same one in their books folder:

    .agents/skills/<skill>  -> ../../skills/<skill>   (or a copy of it)
    .agents/scripts/books   -> ../../scripts/books

These tests fail if the layout is missing or wrong, or if a copied skill in
that layout cannot run the books launcher.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
AGENTS = ROOT / ".agents"
SKILL_NAMES = sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file())


def run_launcher(launcher: Path, cwd: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "CLAUDE_PLUGIN_DATA")}
    return subprocess.run(
        [str(launcher), "--help"], cwd=cwd, env=env, capture_output=True, text=True, timeout=60,
    )


@unittest.skipIf(os.name == "nt", "the layout uses symlinks; Windows still needs a test")
class RepoLayoutTests(unittest.TestCase):
    def test_every_skill_is_linked_under_agents_skills(self):
        linked = sorted(p.name for p in (AGENTS / "skills").iterdir())
        self.assertEqual(linked, SKILL_NAMES)
        for name in SKILL_NAMES:
            link = AGENTS / "skills" / name
            self.assertTrue(link.is_symlink(), f"{link} should be a symlink")
            self.assertEqual(os.readlink(link), f"../../skills/{name}", "links must be relative")
            self.assertEqual(link.resolve(), (SKILLS / name).resolve())

    def test_agents_scripts_books_points_at_the_repo_launcher(self):
        link = AGENTS / "scripts" / "books"
        self.assertTrue(link.is_symlink(), f"{link} should be a symlink")
        self.assertEqual(os.readlink(link), "../../scripts/books", "link must be relative")
        self.assertEqual(link.resolve(), (ROOT / "scripts" / "books").resolve())

    def test_every_linked_skill_launcher_runs_books(self):
        for name in SKILL_NAMES:
            if not (SKILLS / name / "scripts" / "books").exists():
                continue  # this skill has no launcher of its own
            launcher = AGENTS / "skills" / name / "scripts" / "books"
            self.assertTrue(launcher.is_file(), f"{launcher} does not resolve")
            with self.subTest(skill=name):
                result = run_launcher(launcher, ROOT)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage: books", result.stdout)


@unittest.skipIf(os.name == "nt", "the layout uses symlinks; Windows still needs a test")
class CopiedSkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="slashbooks-layout-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def books_folder(self, name="books") -> Path:
        """Build the layout the setup guides describe, inside a books folder.

        `.slashbooks` stands in for the git clone. It links to the real source
        folders so the test does not copy the whole repo.
        """
        books = self.tmp / name
        clone = books / ".slashbooks"
        clone.mkdir(parents=True)
        for part in ("skills", "scripts", "src"):
            (clone / part).symlink_to(ROOT / part, target_is_directory=True)
        (books / ".agents" / "skills").mkdir(parents=True)
        (books / ".agents" / "scripts").mkdir()
        for skill in SKILL_NAMES:
            (books / ".agents" / "skills" / skill).symlink_to(f"../../.slashbooks/skills/{skill}")
        (books / ".agents" / "scripts" / "books").symlink_to("../../.slashbooks/scripts/books")
        return books

    def test_launcher_without_the_layout_fails(self):
        # A plain copy with no scripts/books beside it reproduces the bug the
        # layout fixes, so a passing test below means the layout did the work.
        skill = self.tmp / ".gemini" / "skills" / "books"
        shutil.copytree(SKILLS / "books", skill)
        result = run_launcher(skill / "scripts" / "books", self.tmp)
        # dash exits 127 ("not found"); macOS sh exits 1 ("No such file").
        self.assertIn(result.returncode, (1, 126, 127), result.stderr)
        self.assertIn(".gemini/scripts/books", result.stderr)

    def test_linked_skills_in_a_books_folder_run_books(self):
        books = self.books_folder()
        result = run_launcher(books / ".agents" / "skills" / "books" / "scripts" / "books", books)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage: books", result.stdout)

    def test_a_copied_skill_still_runs_books(self):
        # Cline's `skill add` copies skill folders over the links.
        books = self.books_folder()
        target = books / ".agents" / "skills" / "books"
        target.unlink()
        shutil.copytree(SKILLS / "books", target)
        self.assertFalse(target.is_symlink())
        result = run_launcher(target / "scripts" / "books", books)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage: books", result.stdout)

    def test_moving_the_books_folder_keeps_the_links(self):
        books = self.books_folder("before")
        moved = books.rename(self.tmp / "after")
        result = run_launcher(moved / ".agents" / "skills" / "books-close" / "scripts" / "books", moved)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_copy_of_the_repo_layout_runs_a_copied_skill(self):
        # Copy the committed `.agents/` folder as-is (links stay links), then
        # replace one skill link with a real copy, as a skill installer would.
        repo = self.tmp / "clone"
        repo.mkdir()
        for part in ("skills", "scripts", "src"):
            (repo / part).symlink_to(ROOT / part, target_is_directory=True)
        shutil.copytree(AGENTS, repo / ".agents", symlinks=True)
        target = repo / ".agents" / "skills" / "books"
        target.unlink()
        shutil.copytree(SKILLS / "books", target)
        result = run_launcher(target / "scripts" / "books", self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage: books", result.stdout)


if __name__ == "__main__":
    unittest.main()
