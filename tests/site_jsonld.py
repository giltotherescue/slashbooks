"""Keep each page's FAQPage JSON-LD in step with its visible FAQ.

The homepage and /faq/ keep their questions in `<details>` blocks inside
`section.faq`. Search engines and agents read the same questions from the
FAQPage JSON-LD in the page head, so the two must match word for word. After
editing a FAQ, run:

    python3 tests/site_jsonld.py --write

`tests/test_site.py` fails when they drift apart.
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
INDEX = SITE / "index.html"
FAQ_PAGES = [INDEX, SITE / "faq" / "index.html"]
JSONLD_RE = re.compile(
    r'(<script type="application/ld\+json">\n)(.*?)(\n\s*</script>)', re.DOTALL
)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class _FaqParser(HTMLParser):
    """Collect (question, [paragraphs]) from <details> inside section.faq."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[tuple[str, list[str]]] = []
        self._section_depth = 0
        self._in_faq = False
        self._in_details = False
        self._capture: str | None = None
        self._buf: list[str] = []
        self._question = ""
        self._paragraphs: list[str] = []

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if tag == "section":
            if self._in_faq:
                self._section_depth += 1
            elif "faq" in classes:
                self._in_faq = True
                self._section_depth = 1
        if not self._in_faq:
            return
        if tag == "details":
            self._in_details = True
            self._question, self._paragraphs = "", []
        elif self._in_details and tag in ("summary", "p"):
            self._capture, self._buf = tag, []

    def handle_endtag(self, tag):
        if not self._in_faq:
            return
        if tag == "section":
            self._section_depth -= 1
            if self._section_depth == 0:
                self._in_faq = False
        elif tag == self._capture:
            text = _clean("".join(self._buf))
            if tag == "summary":
                self._question = text
            else:
                self._paragraphs.append(text)
            self._capture = None
        elif tag == "details" and self._in_details:
            self.items.append((self._question, self._paragraphs))
            self._in_details = False

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)


def visible_faq(html: str) -> list[dict[str, str]]:
    parser = _FaqParser()
    parser.feed(html)
    return [{"question": q, "answer": "\n\n".join(ps)} for q, ps in parser.items]


def jsonld_graph(html: str) -> list[dict]:
    match = JSONLD_RE.search(html)
    if not match:
        raise ValueError("no application/ld+json block in site/index.html")
    return json.loads(match.group(2))["@graph"]


def faq_entities(faq: list[dict[str, str]]) -> list[dict]:
    return [
        {
            "@type": "Question",
            "name": item["question"],
            "acceptedAnswer": {"@type": "Answer", "text": item["answer"]},
        }
        for item in faq
    ]


def write_index(page: Path = INDEX) -> bool:
    html = page.read_text(encoding="utf-8")
    match = JSONLD_RE.search(html)
    if not match:
        raise SystemExit("no application/ld+json block in site/index.html")
    data = json.loads(match.group(2))
    for node in data["@graph"]:
        if node.get("@type") == "FAQPage":
            node["mainEntity"] = faq_entities(visible_faq(html))
    indent = re.match(r"[ \t]*", html[match.start(2):]).group(0)
    body = "\n".join(indent + line for line in json.dumps(data, indent=2, ensure_ascii=False).splitlines())
    updated = html[: match.start(2)] + body + html[match.end(2):]
    if updated != html:
        page.write_text(updated, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    if sys.argv[1:] != ["--write"]:
        raise SystemExit(__doc__)
    for page in FAQ_PAGES:
        name = page.relative_to(SITE.parent)
        print(f"updated {name}" if write_index(page) else f"{name} already in step")
