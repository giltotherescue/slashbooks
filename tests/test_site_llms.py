"""Regression tests for site/llms.txt, the note read by AI assistants."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LLMS = ROOT / "site" / "llms.txt"
PRIVACY = ROOT / "site" / "privacy" / "index.html"


class LlmsTxtStoragePromiseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = LLMS.read_text(encoding="utf-8")

    def test_local_storage_is_stated_as_the_default_not_unconditional(self) -> None:
        self.assertIn("By default, your books stay in files on your own computer.", self.text)
        self.assertNotIn("> Slashbooks is a free, open-source tool for keeping your books. Your books stay", self.text)

    def test_optional_online_server_exception_matches_privacy_page(self) -> None:
        self.assertIn("optional online server", self.text)
        self.assertIn("https://slashbooks.org/privacy/", self.text)
        privacy = PRIVACY.read_text(encoding="utf-8")
        self.assertIn("Optional online server", privacy)
        self.assertIn("unless you choose an online server", privacy)


if __name__ == "__main__":
    unittest.main()
