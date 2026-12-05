"""Checks for the public site in `site/` (served by Cloudflare Pages).

Covers what AI agents rely on: real 404s, Markdown negotiation (through the
Node tests for `site/_worker.js`), FAQ structured data that matches the page,
and llms.txt / sitemap links that point at pages that exist.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import site_jsonld  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ORIGIN = "https://slashbooks.org"
HTML_PAGES = ["", "setup/", "contact/", "sample-report/", "privacy/", "terms/", "vs-bench/", "vs-quickbooks/"]
INNER_PAGES = HTML_PAGES[1:]
# Prose files written for agents and people in this change; held to the copy rules.
NEW_COPY = ["setup/index.html", "setup/index.md", "contact/index.html", "contact/index.md",
            "404.html", "404.md", "index.md", "llms.txt", "sample-report/index.md"]


def site_file_for(url: str) -> Path | None:
    """Map a slashbooks.org URL path to the file Pages would serve, if any."""
    path = urlparse(url).path or "/"
    if path.endswith("/"):
        candidate = SITE / path.lstrip("/") / "index.html"
    else:
        candidate = SITE / path.lstrip("/")
    if path.split("/")[-1] in ("_worker.js", "_routes.json"):
        return None
    return candidate if candidate.is_file() else None


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self.meta: dict[str, str] = {}
        self.links: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel"):
            self.links[a["rel"]] = a.get("href", "")


def parse(rel: str) -> _Links:
    parser = _Links()
    parser.feed((SITE / rel).read_text(encoding="utf-8"))
    return parser


class NotFoundTests(unittest.TestCase):
    def test_no_spa_rewrite_to_the_homepage(self):
        # Pages serves index.html with 200 for unknown paths when there is no
        # top-level 404.html. A _redirects rewrite would do the same.
        self.assertTrue((SITE / "404.html").is_file())
        redirects = SITE / "_redirects"
        if redirects.exists():
            for line in redirects.read_text(encoding="utf-8").splitlines():
                parts = line.split("#", 1)[0].split()
                if len(parts) >= 2 and parts[0] in ("/*", "/:path*"):
                    self.assertNotIn(parts[1], ("/", "/index.html"), line)

    def test_404_pages_point_home_sitemap_and_llms(self):
        html = (SITE / "404.html").read_text(encoding="utf-8")
        self.assertNotIn('id="hero-title"', html)
        self.assertIn('content="noindex"', html)
        hrefs = parse("404.html").hrefs
        for target in ("/", "/sitemap.xml", "/llms.txt"):
            self.assertIn(target, hrefs)
        md = (SITE / "404.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(md.strip()), 20)
        for target in ("https://slashbooks.org/)", "/sitemap.xml", "/llms.txt"):
            self.assertIn(target, md)

    def test_404_uses_root_relative_assets(self):
        # The 404 page is served at any depth, so relative paths would break.
        html = (SITE / "404.html").read_text(encoding="utf-8")
        self.assertIn('href="/css/style.css"', html)
        self.assertNotIn('href="../', html)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class WorkerTests(unittest.TestCase):
    def test_worker_node_suite(self):
        result = subprocess.run(
            ["node", "--test", str(ROOT / "tests" / "site" / "worker.test.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_routes_keep_html_and_markdown_on_the_worker(self):
        routes = json.loads((SITE / "_routes.json").read_text(encoding="utf-8"))
        self.assertEqual(routes["include"], ["/*"])
        for excluded in routes["exclude"]:
            self.assertFalse(excluded in ("/", "/*") or excluded.endswith(".md"), excluded)


class StructuredDataTests(unittest.TestCase):
    def setUp(self):
        self.html = (SITE / "index.html").read_text(encoding="utf-8")
        self.graph = site_jsonld.jsonld_graph(self.html)

    def node(self, kind):
        nodes = [n for n in self.graph if n.get("@type") == kind]
        self.assertEqual(len(nodes), 1, kind)
        return nodes[0]

    def test_single_jsonld_block(self):
        self.assertEqual(self.html.count('type="application/ld+json"'), 1)

    def test_faqpage_matches_visible_faq_exactly(self):
        visible = site_jsonld.visible_faq(self.html)
        self.assertGreaterEqual(len(visible), 5)
        entities = self.node("FAQPage")["mainEntity"]
        structured = [
            {"question": e["name"], "answer": e["acceptedAnswer"]["text"]} for e in entities
        ]
        for e in entities:
            self.assertEqual(e["@type"], "Question")
            self.assertEqual(e["acceptedAnswer"]["@type"], "Answer")
        self.assertEqual(
            structured, visible,
            "FAQ JSON-LD drifted from the visible FAQ; run python3 tests/site_jsonld.py --write",
        )

    def test_software_application(self):
        app = self.node("SoftwareApplication")
        self.assertEqual(app["name"], "Slashbooks")
        self.assertEqual(app["url"], ORIGIN + "/")
        self.assertTrue(app["description"])
        self.assertIn("LICENSE-2.0", app["license"])
        for invented in ("offers", "aggregateRating", "review"):
            self.assertNotIn(invented, app)
        self.assertIsNotNone(site_file_for(app["installUrl"]))


class LinkTests(unittest.TestCase):
    def test_llms_txt_links_exist(self):
        text = (SITE / "llms.txt").read_text(encoding="utf-8")
        urls = re.findall(r"\]\((https?://[^)\s]+)\)", text)
        site_urls = [u for u in urls if u.startswith(ORIGIN)]
        for page in ("/setup/", "/contact/", "/sample-report/", "/vs-quickbooks/", "/vs-bench/", "/privacy/"):
            self.assertIn(ORIGIN + page, site_urls)
        for url in site_urls:
            self.assertIsNotNone(site_file_for(url), url)
        self.assertIn(
            "https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md", urls
        )
        self.assertTrue((ROOT / "docs" / "doing-your-books.md").is_file())

    def test_sitemap_lists_every_public_page_and_nothing_missing(self):
        xml = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        locs = re.findall(r"<loc>([^<]+)</loc>", xml)
        self.assertEqual(sorted(locs), sorted(ORIGIN + "/" + p for p in HTML_PAGES))
        for loc in locs:
            self.assertIsNotNone(site_file_for(loc), loc)

    def test_every_markdown_twin_is_listed_and_exists(self):
        worker = (SITE / "_worker.js").read_text(encoding="utf-8")
        block = worker[worker.index("MARKDOWN_PAGES = {"):worker.index("};")]
        pairs = re.findall(r'"(/[^"]*)":\s*"(/[^"]*\.md)"', block)
        self.assertIn(("/sample-report/", "/sample-report/index.md"), pairs)
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        llms = (SITE / "llms.txt").read_text(encoding="utf-8")
        for page, twin in pairs:
            self.assertTrue((SITE / twin.lstrip("/")).is_file(), twin)
            self.assertIn(f"<loc>{ORIGIN}{page}</loc>", sitemap, page)
            if page != "/":
                self.assertIn(f"]({ORIGIN}{page})", llms, page)
                self.assertIn(f"]({ORIGIN}{twin})", llms, twin)
            html = parse(page.lstrip("/") + "index.html")
            self.assertEqual(html.links.get("alternate"), ORIGIN + twin, page)

    def test_robots_stays_open(self):
        robots = (SITE / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertNotRegex(robots, r"(?m)^Disallow:\s*/\s*$")
        self.assertIn("Sitemap: https://slashbooks.org/sitemap.xml", robots)

    def test_internal_html_links_resolve(self):
        for page in HTML_PAGES + ["404.html"]:
            rel = page if page.endswith(".html") else page + "index.html"
            base = ORIGIN + "/" + ("" if page == "404.html" else page)
            for href in parse(rel).hrefs:
                url = urljoin(base, href)
                if not url.startswith(ORIGIN) or urlparse(url).path.startswith("/#"):
                    continue
                self.assertIsNotNone(site_file_for(url.split("#")[0]), f"{rel}: {href}")


class InstallCopyTests(unittest.TestCase):
    CLAUDE_CODE = "/plugin marketplace add giltotherescue/slashbooks\n/plugin install slashbooks@slashbooks"
    CLI_INSTALL = (
        "python3 -c 'import os, sys\n"
        "if sys.version_info < (3, 11):\n"
        '    sys.exit("Python 3.11 or newer is needed")\n'
        'if os.path.lexists(os.path.expanduser("~/.slashbooks/venv")):\n'
        '    sys.exit("~/.slashbooks/venv already exists; reuse it or move it to a backup")\' &&\n'
        "git clone https://github.com/giltotherescue/slashbooks ~/slashbooks &&\n"
        "python3 -m venv ~/.slashbooks/venv &&\n"
        "~/.slashbooks/venv/bin/python -m pip install -e ~/slashbooks'[xlsx]' &&\n"
        "~/.slashbooks/venv/bin/books --help"
    )
    WINDOWS_CLONE = r'git clone https://github.com/giltotherescue/slashbooks "%USERPROFILE%\slashbooks"'
    WINDOWS_VENV = r'py -3 -m venv "%USERPROFILE%\.slashbooks\venv"'
    WINDOWS_INSTALL = (
        r'"%USERPROFILE%\.slashbooks\venv\Scripts\python.exe" -m pip install -e "%USERPROFILE%\slashbooks[xlsx]" && ^'
        '\n'
        r'"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" --help && ^'
        '\n'
        r'"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" demo init "%USERPROFILE%\Documents\books\northstar-demo"'
    )

    def test_llms_and_setup_carry_the_install_steps(self):
        for rel in ("llms.txt", "setup/index.md", "setup/index.html", "index.md"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertIn(self.CLAUDE_CODE, text, rel)
            self.assertIn("codex plugin marketplace add giltotherescue/slashbooks", text, rel)
            self.assertIn(self.CLI_INSTALL, unescape(text) if rel.endswith(".html") else text, rel)
            self.assertIn("git clone https://github.com/giltotherescue/slashbooks", text, rel)

    @unittest.skipUnless(shutil.which("sh"), "requires a POSIX shell")
    def test_posix_setup_checks_python_and_environment_before_cloning(self):
        setup = (SITE / "setup/index.html").read_text(encoding="utf-8")
        code = unescape(re.search(r"<pre><code>(python3 -c .*?)</code></pre>", setup, re.DOTALL)[1])
        harness = """
python3() {
    if [ "$1" = -c ]; then
        "$TEST_PYTHON" -c "import sys; sys.version_info = ($TEST_VERSION); $2"
    else
        printf '%s\\n' 'venv reached'
    fi
}
git() { printf '%s\\n' 'clone reached'; return 42; }
"""
        cases = (
            ("3, 10", "absent", 1, "Python 3.11 or newer is needed"),
            ("3, 11", "directory", 1, "reuse it or move it to a backup"),
            ("3, 11", "dangling symlink", 1, "reuse it or move it to a backup"),
            ("3, 11", "absent", 42, ""),
        )
        for version, existing, exit_code, error in cases:
            with self.subTest(version=version, existing=existing), tempfile.TemporaryDirectory() as home:
                venv = Path(home) / ".slashbooks/venv"
                if existing == "directory":
                    venv.mkdir(parents=True)
                elif existing == "dangling symlink":
                    venv.parent.mkdir()
                    venv.symlink_to(venv.parent / "missing")
                result = subprocess.run(
                    ["sh", "-c", harness + code],
                    env={**os.environ, "HOME": home, "TEST_PYTHON": sys.executable, "TEST_VERSION": version},
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, exit_code, result.stderr)
                self.assertEqual(result.stdout, "clone reached\n" if exit_code == 42 else "")
                if error:
                    self.assertIn(error, result.stderr)
                else:
                    self.assertEqual(result.stderr, "")

    def test_cli_installs_use_a_virtual_environment_and_stop_on_error(self):
        # Ubuntu 24.04, Homebrew and other PEP 668 Pythons refuse a bare pip install.
        for path in SITE.rglob("*"):
            if path.suffix not in (".html", ".md", ".txt"):
                continue
            text = path.read_text(encoding="utf-8")
            for block in re.findall(r"```\n(.*?)```|<pre><code>(.*?)</code></pre>", text, re.DOTALL):
                code = block[0] or unescape(block[1])
                if "pip install" not in code:
                    continue
                rel = path.relative_to(SITE)
                self.assertIn(code.strip(), (self.CLI_INSTALL, self.WINDOWS_INSTALL), rel)
                self.assertNotRegex(code, r"(?m)^pip install", rel)
                self.assertNotIn("--clear", code, rel)

    def test_windows_setup_includes_clone_environment_install_and_demo(self):
        for rel in ("setup/index.html", "setup/index.md"):
            with self.subTest(page=rel):
                text = (SITE / rel).read_text(encoding="utf-8")
                windows = text.split("Windows (Command Prompt)", 1)[1]
                blocks = re.findall(r"```\n(.*?)```|<pre><code>(.*?)</code></pre>", windows, re.DOTALL)
                self.assertEqual(
                    [markdown.strip() if markdown else unescape(html) for markdown, html in blocks],
                    [self.WINDOWS_CLONE, self.WINDOWS_VENV, self.WINDOWS_INSTALL],
                )

    def test_codex_cowork_and_local_copy_steps_match_the_homepage(self):
        codex = "codex plugin marketplace add giltotherescue/slashbooks\ncodex plugin add slashbooks@slashbooks"
        for rel in ("index.html", "setup/index.html", "setup/index.md", "llms.txt", "index.md"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertIn(codex, text, rel)
            self.assertIn("Add from a repository", text, rel)
        local = (
            "git clone https://github.com/giltotherescue/slashbooks ~/slashbooks",
            "/plugin marketplace add ~/slashbooks\n/plugin install slashbooks@slashbooks",
            "codex plugin marketplace add ~/slashbooks\ncodex plugin add slashbooks@slashbooks",
            "https://github.com/giltotherescue/slashbooks/issues",
        )
        for rel in ("index.html", "setup/index.html", "setup/index.md", "llms.txt", "index.md"):
            text = (SITE / rel).read_text(encoding="utf-8")
            for snippet in local[:3]:
                self.assertIn(snippet, text, f"{rel}: {snippet}")
        for rel in ("index.html", "setup/index.html", "setup/index.md"):
            text = (SITE / rel).read_text(encoding="utf-8")
            for snippet in local:
                self.assertIn(snippet, text, f"{rel}: {snippet}")

    def test_setup_page_repeats_every_homepage_install_command(self):
        home = (SITE / "index.html").read_text(encoding="utf-8")
        block = home[home.index('<h2 id="install">'):home.index('class="final-cta"')]
        setup = (SITE / "setup" / "index.html").read_text(encoding="utf-8")
        for code in re.findall(r"<pre><code>(.*?)</code></pre>", block, re.DOTALL):
            self.assertIn(code, setup)

    def test_one_marketplace_id_everywhere(self):
        for rel in ("index.html", "setup/index.html", "llms.txt"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertNotIn("marketplace add https://github.com", text, rel)
            self.assertIn("giltotherescue/slashbooks</code>", (SITE / "index.html").read_text(encoding="utf-8"))


class MetaTests(unittest.TestCase):
    def test_inner_pages_have_canonical_and_open_graph(self):
        for page in INNER_PAGES:
            meta = parse(page + "index.html")
            url = f"{ORIGIN}/{page}"
            self.assertEqual(meta.links.get("canonical"), url, page)
            self.assertEqual(meta.meta.get("og:url"), url, page)
            for key in ("og:title", "og:description", "og:type", "og:image:alt"):
                self.assertTrue(meta.meta.get(key), f"{page} {key}")
            self.assertEqual(meta.meta.get("og:image"), f"{ORIGIN}/images/og.png", page)
            self.assertEqual(meta.meta.get("og:image:width"), "1200", page)
            self.assertEqual(meta.meta.get("og:image:height"), "630", page)

    def test_homepage_twitter_image(self):
        meta = parse("index.html")
        self.assertEqual(meta.meta.get("twitter:image"), f"{ORIGIN}/images/og.png")
        self.assertTrue((SITE / "images" / "og.png").is_file())


class CopyRuleTests(unittest.TestCase):
    def test_no_engine_internals_or_other_products_in_public_copy(self):
        for path in SITE.rglob("*"):
            if path.suffix not in (".html", ".md", ".txt", ".xml"):
                continue
            text = path.read_text(encoding="utf-8").lower()
            for word in ("sqlite", "clozy", "filmore"):
                self.assertNotIn(word, text, f"{path.relative_to(SITE)} mentions {word}")

    def test_new_copy_has_no_em_dashes(self):
        for rel in NEW_COPY:
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertNotIn("—", text, rel)
            self.assertNotIn("&mdash;", text, rel)


if __name__ == "__main__":
    unittest.main()
