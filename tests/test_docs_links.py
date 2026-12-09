import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LINK = re.compile(r"(?<!\\)\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(?:<([^>\n]+)>|(\S+))")


def relative_links(text):
    fence = None
    for line_number, line in enumerate(text.splitlines(), start=1):
        marker = FENCE.match(line)
        if marker:
            run, rest = marker.groups()
            if fence is None:
                fence = run
            elif run.startswith(fence) and not rest.strip():
                fence = None
            continue
        if fence is not None or line.startswith(("    ", "\t")):
            continue
        for match in (*LINK.finditer(line), *REFERENCE.finditer(line)):
            target = match.group(1) or match.group(2)
            url = urlsplit(target)
            if not url.scheme and url.path and not url.path.startswith("/"):
                yield line_number, target, unquote(url.path)


class DocsLinksTests(unittest.TestCase):
    def test_relative_markdown_links_resolve(self):
        documents = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *sorted((ROOT / "docs").glob("*.md"))]
        missing = []
        for document in documents:
            for line_number, target, path in relative_links(document.read_text(encoding="utf-8")):
                if not (document.parent / path).exists():
                    missing.append(f"{document.relative_to(ROOT)}:{line_number}: {target}")
        self.assertFalse(missing, "Missing Markdown link targets:\n" + "\n".join(missing))
