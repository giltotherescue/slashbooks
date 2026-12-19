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
import textwrap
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
# The per-agent setup guides, in the order of the build spec.
AGENT_SLUGS = [
    "claude-cowork", "claude-code", "codex", "gemini-cli",
    "windsurf", "cline", "opencode", "amp", "goose", "openclaw", "hermes",
    "antigravity", "aider", "kilo-code", "qwen-code", "crush", "zed",
]
# Dropped on purpose: no guides for discontinued products.
DROPPED_SLUGS = ["roo-code"]
AGENT_PAGES = [f"setup/{slug}/" for slug in AGENT_SLUGS]
# Pages added in the multi-page redesign; each has a Markdown twin.
DOC_PAGES = ["how-it-works/", "faq/", "sample-report/"]
COMPARE_PAGES = ["vs-bench/", "vs-quickbooks/", "vs-beancount/", "vs-hledger/"]
QA_PAGES = ["switch-from-quickbooks/", "can-an-ai-agent-do-bookkeeping/", "accountant-tax-handoff/"]
HTML_PAGES = ["", "setup/", *DOC_PAGES, "contact/", "privacy/", "terms/", *COMPARE_PAGES, *QA_PAGES, *AGENT_PAGES]
INNER_PAGES = HTML_PAGES[1:]
# Prose files written for agents and people in this change; held to the copy rules.
NEW_COPY = ["setup/index.html", "setup/index.md", "contact/index.html", "contact/index.md",
            "404.html", "404.md", "index.html", "index.md", "llms.txt",
            *[page + name for page in (*COMPARE_PAGES, *QA_PAGES) for name in ("index.html", "index.md")],
            *[page + name for page in DOC_PAGES for name in ("index.html", "index.md")],
            *[page + "index.html" for page in AGENT_PAGES], *[page + "index.md" for page in AGENT_PAGES]]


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

    def test_faq_page_jsonld_matches_its_visible_faq(self):
        html = (SITE / "faq" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('type="application/ld+json"'), 1)
        graph = site_jsonld.jsonld_graph(html)
        faq = [n for n in graph if n.get("@type") == "FAQPage"]
        self.assertEqual(len(faq), 1)
        visible = site_jsonld.visible_faq(html)
        self.assertGreaterEqual(len(visible), 10)
        structured = [{"question": e["name"], "answer": e["acceptedAnswer"]["text"]} for e in faq[0]["mainEntity"]]
        self.assertEqual(structured, visible, "run python3 tests/site_jsonld.py --write")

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
        sitemap = re.findall(r"<loc>([^<]+)</loc>", (SITE / "sitemap.xml").read_text(encoding="utf-8"))
        for loc in sitemap:
            self.assertIn(loc, site_urls, "llms.txt must list every public page")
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
        r'"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" --help'
    )
    WINDOWS_DEMO = r'"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" demo init "%USERPROFILE%\Documents\books\slashbooks-northstar-demo"'
    POSIX_DEMO = "~/.slashbooks/venv/bin/books demo init ~/Documents/books/slashbooks-northstar-demo"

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
                # Markdown list items indent their code blocks; compare the command itself.
                code = textwrap.dedent(block[0]) if block[0] else unescape(block[1])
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
                # Stop at the next section; the skill-layout section follows on /setup/,
                # one level down inside "For agents and developers".
                windows = re.split(r"<h[23][ >]|\n#{2,3} ", windows, maxsplit=1)[0]
                blocks = re.findall(r"```\n(.*?)```|<pre><code>(.*?)</code></pre>", windows, re.DOTALL)
                self.assertEqual(
                    [markdown.strip() if markdown else unescape(html) for markdown, html in blocks],
                    [self.WINDOWS_CLONE, self.WINDOWS_VENV, self.WINDOWS_INSTALL, self.WINDOWS_DEMO],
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
        # The install section plus the install steps in "For agents and developers".
        block = home[home.index('<h2 id="install">'):home.index('id="commands-behind-this-page"')]
        setup = (SITE / "setup" / "index.html").read_text(encoding="utf-8")
        for code in re.findall(r"<pre><code>(.*?)</code></pre>", block, re.DOTALL):
            self.assertIn(code, setup)

    def test_one_marketplace_id_everywhere(self):
        for rel in ("index.html", "setup/index.html", "llms.txt"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertNotIn("marketplace add https://github.com", text, rel)
            self.assertIn("giltotherescue/slashbooks</code>", (SITE / "index.html").read_text(encoding="utf-8"))


class ChromeTests(unittest.TestCase):
    """Shared top bar, footer and guide sidebar, written by scripts/site-chrome."""

    def test_every_page_carries_the_current_chrome(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "site-chrome"), "--check"],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _hrefs(self, html: str) -> list[str]:
        parser = _Links()
        parser.feed(html)
        return parser.hrefs

    def test_top_bar_reaches_the_main_pages_and_footer_the_rest(self):
        for page in HTML_PAGES + ["404.html"]:
            rel = page if page.endswith(".html") else page + "index.html"
            html = (SITE / rel).read_text(encoding="utf-8")
            header = html[html.index('<header class="site-header">'):html.index("</header>")]
            footer = html[html.index('<footer class="site-footer">'):html.index("</footer>")]
            for target in ("/", "/how-it-works/", "/setup/", "/sample-report/", "/faq/", "/vs-quickbooks/",
                           "/contact/", "https://github.com/giltotherescue/slashbooks"):
                self.assertIn(target, self._hrefs(header), f"{rel} top bar lacks {target}")
            for target in ("/privacy/", "/terms/", "/vs-bench/", "/llms.txt", "/sitemap.xml"):
                self.assertIn(target, self._hrefs(footer), f"{rel} footer lacks {target}")

    def test_every_setup_page_has_the_guide_sidebar_after_its_content(self):
        for page in ["setup/", *AGENT_PAGES]:
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            self.assertEqual(html.count('class="guide-nav"'), 1, page)
            # Reading order matches the phone layout: content first, then the sidebar.
            self.assertLess(html.index('<div class="narrow">'), html.index('class="guide-nav"'), page)
            self.assertLess(html.index('class="guide-nav"'), html.index("</main>"), page)
            for slug in AGENT_SLUGS:
                self.assertIn(f'href="/setup/{slug}/"', html, f"{page} sidebar lacks {slug}")

    def test_same_site_anchors_exist(self):
        ids_cache: dict[str, str] = {}
        for page in HTML_PAGES:
            for href in parse(page + "index.html").hrefs:
                url = urljoin(f"{ORIGIN}/{page}", href)
                if not url.startswith(ORIGIN) or "#" not in url:
                    continue
                target, frag = url.split("#", 1)
                file = site_file_for(target)
                self.assertIsNotNone(file, f"{page}: {href}")
                html = ids_cache.setdefault(str(file), file.read_text(encoding="utf-8"))
                self.assertIn(f'id="{frag}"', html, f"{page}: {href} has no #{frag} target")

    def test_static_assets_skip_the_worker(self):
        routes = json.loads((SITE / "_routes.json").read_text(encoding="utf-8"))
        for prefix in ("/css/*", "/fonts/*", "/js/*", "/images/*"):
            self.assertIn(prefix, routes["exclude"])

    def test_new_pages_follow_the_copy_rules(self):
        for page in ["", *DOC_PAGES, *COMPARE_PAGES, *QA_PAGES]:
            for name in ("index.html", "index.md"):
                text = (SITE / page / name).read_text(encoding="utf-8")
                self.assertNotRegex(text, r"(?i)\bnot\b[^.\n<]{0,60}\bbut\b", page + name)
                self.assertNotRegex(text, r"(?i)replac\w* (?:quickbooks|your (?:outsourced )?bookkeep)", page + name)

    def test_star_count_is_never_hardcoded(self):
        for page in HTML_PAGES:
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            self.assertIn("<span data-star-number></span>", html, page)
            self.assertRegex(html, r"data-star-count hidden", page)

    def test_every_page_has_a_markdown_twin_the_worker_serves(self):
        worker = (SITE / "_worker.js").read_text(encoding="utf-8")
        for page in HTML_PAGES:
            self.assertTrue((SITE / page / "index.md").is_file(), page)
            self.assertRegex(worker, rf'(?m)^\s*"/{re.escape(page)}": "/{re.escape(page)}index\.md",$', page)
            self.assertEqual(parse(page + "index.html").links.get("alternate"), f"{ORIGIN}/{page}index.md", page)

    def test_no_replacement_framing_in_titles_headlines_or_alt_text(self):
        for path in SITE.rglob("*.html"):
            html = path.read_text(encoding="utf-8")
            heads = re.findall(r"<title>(.*?)</title>|<h1[^>]*>(.*?)</h1>|alt=\"([^\"]*)\"|image:alt\" content=\"([^\"]*)\"", html, re.S)
            for parts in heads:
                text = " ".join(parts).lower()
                self.assertNotRegex(text, r"replac\w* (quickbooks|your (outsourced )?bookkeep)", path.relative_to(SITE))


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


UNTESTED = "Not tested end to end yet"
TESTED = "Tested end to end"
# Guides with a recorded clean-HOME setup and demo run. Every other guide stays UNTESTED.
TESTED_SLUGS = ("opencode", "kilo-code")
# Real terminal captures from the build spec. Each one must be committed and used.
CAPTURED_SHOTS = [
    "claude-code/01-plugin-install-cli",
    "codex/01-plugin-install-cli",
    "antigravity/01-plugin-install-cli", "gemini-cli/01-skills-install-user",
    "cline/01-skill-add-local-clone", "opencode/01-debug-skill-discovers-books",
    "goose/01-layout-and-skills-list",
    "hermes/01-external-dirs-skills-list",
    "kilo-code/01-debug-skill-discovers-books", "qwen-code/01-debug-skills-loaded",
    "crush/01-logs-skills-loaded", "zed/01-agent-slash-menu", "zed/02-project-tree",
]
# Gil declined to sign in to these apps, so their guides carry no app screenshots.
NO_GUI_SHOTS = ["claude-cowork"]


class _Figures(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.imgs: list[dict] = []
        self.sources: list[str] = []
        self.placeholders: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img":
            self.imgs.append(a)
        if tag == "source" and a.get("srcset"):
            self.sources.append(a["srcset"])
        if tag == "figure" and "shot-placeholder" in (a.get("class") or ""):
            self.placeholders.append(a.get("data-shot", ""))


def figures(rel: str) -> _Figures:
    parser = _Figures()
    parser.feed((SITE / rel).read_text(encoding="utf-8"))
    return parser


def setup_copy() -> dict[str, str]:
    files = ["setup/index.html", "setup/index.md", "llms.txt"]
    files += [page + name for page in AGENT_PAGES for name in ("index.html", "index.md")]
    return {rel: (SITE / rel).read_text(encoding="utf-8") for rel in files}


class SetupGuideTests(unittest.TestCase):
    def test_every_agent_has_an_html_page_and_a_markdown_twin(self):
        self.assertEqual(len(AGENT_SLUGS), 17)
        for page in AGENT_PAGES:
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            self.assertIn("<h1>Set up Slashbooks in ", html, page)
            self.assertTrue(md.startswith("# Set up Slashbooks in "), page)
            self.assertEqual(parse(page + "index.html").links.get("alternate"), f"{ORIGIN}/{page}index.md")

    def test_worker_maps_every_guide_to_its_markdown_twin(self):
        worker = (SITE / "_worker.js").read_text(encoding="utf-8")
        for page in AGENT_PAGES:
            self.assertIn(f'"/{page}": "/{page}index.md",', worker, page)

    def test_llms_txt_lists_every_guide_and_its_markdown(self):
        text = (SITE / "llms.txt").read_text(encoding="utf-8")
        for page in AGENT_PAGES:
            self.assertIn(f"({ORIGIN}/{page})", text, page)
            self.assertIn(f"({ORIGIN}/{page}index.md)", text, page)

    def test_markdown_homepage_lists_the_setup_index_and_every_guide(self):
        text = (SITE / "index.md").read_text(encoding="utf-8")
        self.assertIn(f"({ORIGIN}/setup/)", text)
        for page in AGENT_PAGES:
            self.assertIn(f"({ORIGIN}/{page})", text, page)

    def test_setup_index_links_every_guide_with_a_status_label(self):
        html = (SITE / "setup" / "index.html").read_text(encoding="utf-8")
        md = (SITE / "setup" / "index.md").read_text(encoding="utf-8")
        llms = (SITE / "llms.txt").read_text(encoding="utf-8")
        for slug in AGENT_SLUGS:
            if slug in TESTED_SLUGS:
                self.assertRegex(html, rf'<a href="{slug}/">[^<]+</a> <span class="status-label">{re.escape(TESTED)}</span>', slug)
                self.assertRegex(md, rf"\]\({ORIGIN}/setup/{slug}/\): {re.escape(TESTED)}\.", slug)
                self.assertRegex(llms, rf"\]\({ORIGIN}/setup/{slug}/index\.md\)\): {re.escape(TESTED)}\.", slug)
            else:
                self.assertRegex(html, rf'<a href="{slug}/">[^<]+</a> <span class="status-label">(Install checked|Partly checked|From docs only)</span>', slug)
                # Each label names the evidence we have, never "Works".
                self.assertRegex(md, rf"\]\({ORIGIN}/setup/{slug}/\): (Install checked|Partly checked|From docs only)\.", slug)
                self.assertRegex(llms, rf"\]\({ORIGIN}/setup/{slug}/index\.md\)\): (Install checked|Partly checked|From docs only)\.", slug)
        self.assertNotIn("Works (", html + md + llms)
        for anchor in ('id="pick-your-agent"', 'id="skill-layout"', 'id="demo"', 'id="cli"'):
            self.assertIn(anchor, html)

    def test_every_setup_page_says_it_is_not_tested_end_to_end(self):
        for rel in ("setup/index.html", "setup/index.md", "llms.txt"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertIn(UNTESTED, text, rel)
            self.assertIn(TESTED, text, rel)
        for slug in AGENT_SLUGS:
            page = f"setup/{slug}/"
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            status = html[html.index('class="setup-status'):html.index('class="lead"')]
            if slug in TESTED_SLUGS:
                self.assertIn('class="setup-status setup-status-recorded"', status, page)
                self.assertIn(f'<span class="status-label">{TESTED}</span>', status, page)
                self.assertNotIn(UNTESTED, html, page)
                self.assertNotIn(UNTESTED, md, page)
                self.assertIn("December 2026", status, page)
                self.assertIn("December 2026", md, page)
            else:
                self.assertNotIn("setup-status-recorded", status, page)
                self.assertIn(UNTESTED, status, f"{page}: status line must sit at the top")
                self.assertIn(UNTESTED, md, page)
                self.assertNotIn(TESTED, html, page)
                self.assertNotIn(TESTED, md, page)

    def test_no_claims_of_testing_or_support(self):
        tested_files = {"setup/index.html", "setup/index.md", "llms.txt"}
        tested_files |= {f"setup/{slug}/{name}" for slug in TESTED_SLUGS for name in ("index.html", "index.md")}
        for rel, text in setup_copy().items():
            text = text.replace(UNTESTED, "").replace("tested end to end yet", "")
            if rel in tested_files:
                text = text.replace(TESTED, "")
            self.assertNotRegex(text, r"(?i)\b(tested|tests? (?:it|ok)|support(?:s|ed)?|verif(?:y|ied|ies))\b", rel)

    def test_windsurf_is_always_named_with_devin_desktop(self):
        for path in SITE.rglob("*"):
            if path.suffix in (".html", ".md", ".txt"):
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"Windsurf(?! \(now Devin Desktop\))", path.relative_to(SITE))

    def test_dropped_agents_have_no_pages_or_links(self):
        for slug in DROPPED_SLUGS:
            self.assertFalse((SITE / "setup" / slug).exists(), slug)
            for rel in ("setup/index.html", "setup/index.md", "llms.txt", "sitemap.xml", "_worker.js"):
                self.assertNotIn(f"/setup/{slug}/", (SITE / rel).read_text(encoding="utf-8"), rel)

    def test_aider_uses_read_and_run(self):
        text = (SITE / "setup" / "aider" / "index.md").read_text(encoding="utf-8")
        self.assertIn("aider --read ", text)
        self.assertIn("/run books ", text)

    def test_each_guide_cites_its_own_official_docs(self):
        seen: dict[str, str] = {}
        for page in AGENT_PAGES:
            hrefs = parse(page + "index.html").hrefs
            docs = [h for h in hrefs if h.startswith("https://") and "slashbooks" not in h
                    and "python.org" not in h]
            self.assertTrue(docs, page)
            first = docs[0]
            self.assertNotIn(first, seen, f"{page} shares its docs link with {seen.get(first)}")
            seen[first] = page

    def test_guides_are_not_clones_of_each_other(self):
        import difflib
        from collections import Counter
        # Compare the prose only. Shared command blocks and the footer lines
        # every guide carries are allowed to repeat.
        bodies = {}
        for page in AGENT_PAGES:
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            prose, in_code = [], False
            for line in md.splitlines():
                if line.strip().startswith("```"):
                    in_code = not in_code
                elif line.strip() and not in_code:
                    prose.append(line.strip())
            bodies[page] = prose
        common = Counter(line for prose in bodies.values() for line in set(prose))
        shared = {line for line, count in common.items() if count > len(bodies) // 2}
        bodies = {page: [line for line in prose if line not in shared] for page, prose in bodies.items()}
        pages = list(bodies)
        for i, a in enumerate(pages):
            for b in pages[i + 1:]:
                ratio = difflib.SequenceMatcher(None, bodies[a], bodies[b]).ratio()
                self.assertLess(ratio, 0.5, f"{a} and {b} are {ratio:.0%} the same")

    def test_captured_screenshots_are_committed_small_and_used(self):
        used = set()
        for page in AGENT_PAGES + ["setup/"]:
            for img in figures(page + "index.html").imgs:
                used.add(img["src"].split("images/setup/", 1)[-1].rsplit(".", 1)[0])
        for shot in CAPTURED_SHOTS:
            png = SITE / "images" / "setup" / f"{shot}.png"
            webp = SITE / "images" / "setup" / f"{shot}.webp"
            self.assertTrue(png.is_file(), shot)
            self.assertTrue(webp.is_file(), shot)
            self.assertLess(png.stat().st_size, 100_000, shot)
            self.assertLess(webp.stat().st_size, png.stat().st_size, shot)
            self.assertIn(shot, used, f"{shot} is not used on any setup page")

    def test_images_have_real_files_sizes_and_alt_text(self):
        for page in AGENT_PAGES + ["setup/"]:
            found = figures(page + "index.html")
            base = f"{ORIGIN}/{page}"
            for img in found.imgs:
                self.assertIsNotNone(site_file_for(urljoin(base, img["src"])), f"{page}: {img['src']}")
                self.assertGreater(len(img.get("alt", "")), 30, f"{page}: {img['src']} needs alt text")
                self.assertTrue(img.get("width") and img.get("height"), f"{page}: {img['src']}")
            for src in found.sources:
                self.assertIsNotNone(site_file_for(urljoin(base, src)), f"{page}: {src}")

    def test_no_screenshot_placeholders_are_left(self):
        for page in AGENT_PAGES + ["setup/"]:
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            self.assertEqual(figures(page + "index.html").placeholders, [], page)
            for text in (html, md):
                self.assertNotIn("Screenshot needed", text, page)

    def test_no_app_screenshots_where_gil_declined_sign_in(self):
        for slug in NO_GUI_SHOTS:
            self.assertEqual(figures(f"setup/{slug}/index.html").imgs, [], slug)
            self.assertFalse((SITE / "images" / "setup" / slug).exists(), slug)

    # The key commands each guide must carry, in both the HTML page and its twin.
    KEY_COMMANDS = {
        "claude-cowork": ["giltotherescue/slashbooks", "Add from a repository"],
        "claude-code": ["/plugin marketplace add giltotherescue/slashbooks\n/plugin install slashbooks@slashbooks",
                        "claude plugin install slashbooks@slashbooks"],
        "codex": ["codex plugin marketplace add giltotherescue/slashbooks\ncodex plugin add slashbooks@slashbooks"],
        "antigravity": ["agy plugin install https://github.com/giltotherescue/slashbooks"],
        "gemini-cli": ["gemini skills install https://github.com/giltotherescue/slashbooks --path skills",
                       "ln -s ~/slashbooks/scripts/books ~/.gemini/scripts/books"],
        "cline": ["ln -s ../../.slashbooks/scripts/books .agents/scripts/books",
                  "cline skill add ~/Documents/books/.slashbooks"],
        "opencode": ["opencode debug skill", '{ "skills": ['],
        "goose": ["ln -s ~/slashbooks ~/.agents/plugins/slashbooks", "goose skills list"],
        "openclaw": ["openclaw config get skills.load.extraDirs",
                     "openclaw config set 'skills.load.extraDirs[0]' '~/Documents/books/.slashbooks/skills'",
                     "openclaw gateway restart", "openclaw skills list"],
        "hermes": ["skills:\n  external_dirs:\n    - ~/Documents/books/.slashbooks/skills"],
        "aider": ["aider --read ~/slashbooks/skills/books/SKILL.md"],
        "kilo-code": ["npm install -g @kilocode/cli", "kilo debug skill"],
        "qwen-code": ["npm install -g @qwen-code/qwen-code@latest", "/books"],
        "crush": ["npm install -g @charmland/crush", "crush logs", "Successfully loaded skill name=books"],
        "zed": ["https://zed.dev/docs/ai/skills", "trust the folder"],
    }
    LAYOUT_PAGES = ["windsurf", "amp", "goose", "opencode", "kilo-code", "qwen-code", "crush", "zed"]
    LAYOUT_LINK = "ln -s ../../.slashbooks/scripts/books .agents/scripts/books"

    def test_each_guide_carries_its_commands_in_both_twins(self):
        import html as htmllib
        for slug in AGENT_SLUGS:
            page_html = htmllib.unescape((SITE / "setup" / slug / "index.html").read_text(encoding="utf-8"))
            page_md = (SITE / "setup" / slug / "index.md").read_text(encoding="utf-8")
            expected = list(self.KEY_COMMANDS.get(slug, []))
            if slug in self.LAYOUT_PAGES:
                expected.append(self.LAYOUT_LINK)
            self.assertTrue(expected, slug)
            for snippet in expected:
                self.assertIn(snippet, page_html, f"{slug} html: {snippet}")
                self.assertIn(snippet, page_md, f"{slug} md: {snippet}")
            label = re.search(r'<span class="status-label">([^<]+)</span>', page_html).group(1)
            self.assertIn(f"Status: {label}.", page_md, slug)

    def test_openclaw_guide_does_not_replace_existing_skill_folders(self):
        for name in ("index.html", "index.md"):
            text = unescape((SITE / "setup" / "openclaw" / name).read_text(encoding="utf-8"))
            self.assertNotIn("openclaw config set skills.load.extraDirs ", text)
            self.assertNotIn("02-extradirs-skills", text)
            self.assertIn("the number of folders listed", text)
            self.assertIn("only if the list is empty or the setting is not found", text)
            self.assertIn("If the Slashbooks folder is already listed, skip", text)

    def test_setup_index_does_not_show_retired_cli_capture(self):
        for name in ("index.html", "index.md"):
            text = (SITE / "setup" / name).read_text(encoding="utf-8")
            self.assertNotIn("01-install-books-cli-and-demo", text)

    def test_setup_demo_commands_use_dedicated_folder_and_stand_alone(self):
        layout_demo = "cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo"
        goose_plugin_demo = "mkdir -p ~/Documents/books && ~/slashbooks/scripts/books demo init ~/Documents/books/slashbooks-northstar-demo"
        opencode_json_demo = "cd ~/Documents/books && .slashbooks/scripts/books demo init slashbooks-northstar-demo"
        expected = {slug: [layout_demo] for slug in self.LAYOUT_PAGES}
        expected.update({
            "": [InstallCopyTests.POSIX_DEMO, InstallCopyTests.WINDOWS_DEMO, layout_demo],
            "aider": ["/run books demo init ~/Documents/books/slashbooks-northstar-demo"],
            "goose": [goose_plugin_demo, layout_demo],
            "opencode": [layout_demo, opencode_json_demo],
        })
        for slug, commands in expected.items():
            for name in ("index.html", "index.md"):
                path = SITE / "setup" / slug / name
                with self.subTest(page=path.relative_to(SITE)):
                    text = path.read_text(encoding="utf-8")
                    blocks = re.findall(r"```\n(.*?)```|<pre><code>(.*?)</code></pre>", text, re.DOTALL)
                    demos = [unescape((markdown or html).strip()) for markdown, html in blocks
                             if "demo init" in (markdown or html)]
                    self.assertEqual(demos, commands)
                    self.assertIn("If the demo folder already exists, choose a different unused name.", text)

    def test_opencode_and_kilo_guide_fixes(self):
        for name in ("index.html", "index.md"):
            opencode = unescape((SITE / "setup" / "opencode" / name).read_text(encoding="utf-8"))
            self.assertIn("OpenCode CLI 1.19.6", opencode, name)
            self.assertIn("If you prefer not to create", opencode, name)
            self.assertLess(
                opencode.index("Or point opencode.json at the skills"),
                opencode.index("Check that OpenCode sees the skills"),
                name,
            )
            self.assertIn(".slashbooks/scripts/books demo init slashbooks-northstar-demo", opencode, name)
            kilo = unescape((SITE / "setup" / "kilo-code" / name).read_text(encoding="utf-8"))
            self.assertIn("Kilo CLI 7.8.44 and 7.9.0", kilo, name)
            self.assertIn("/connect", kilo, name)

    def test_setup_copy_avoids_not_x_but_y(self):
        for rel, text in setup_copy().items():
            self.assertNotRegex(text, r"(?i)\bnot\b[^.\n]{0,60}\bbut\b", rel)


class SearchAndComparisonPageTests(unittest.TestCase):
    NEW_SEARCH_PAGES = ["vs-beancount/", "vs-hledger/", *QA_PAGES]

    def test_each_new_page_has_real_report_provenance_and_reachable_links(self):
        faq_hrefs = parse("faq/index.html").hrefs
        qb_hrefs = parse("vs-quickbooks/index.html").hrefs
        for page in self.NEW_SEARCH_PAGES:
            html = (SITE / page / "index.html").read_text(encoding="utf-8")
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            self.assertIn('class="report"', html, page)
            self.assertIn("Slashbooks 0.10.0", html, page)
            self.assertIn("Slashbooks 0.10.0", md, page)
            self.assertRegex(html, r'class="comparison\b', page)
            self.assertIn("data-label=", html, page)
            self.assertTrue(md.startswith("# "), page)
            self.assertIn(f"/{page}", faq_hrefs, f"faq/index.html lacks /{page}")
            if page != "vs-quickbooks/":
                self.assertIn(f"/{page}", qb_hrefs, f"vs-quickbooks/index.html lacks /{page}")

    def test_comparison_and_qa_pages_are_not_thin_or_duplicate(self):
        import difflib
        bodies = {}
        for page in [*COMPARE_PAGES, *QA_PAGES]:
            md = (SITE / page / "index.md").read_text(encoding="utf-8")
            self.assertGreaterEqual(len(md.split()), 450, f"{page} is too thin")
            bodies[page] = [line.strip() for line in md.splitlines() if line.strip()]
        pages = list(bodies)
        for i, a in enumerate(pages):
            for b in pages[i + 1:]:
                ratio = difflib.SequenceMatcher(None, bodies[a], bodies[b]).ratio()
                self.assertLess(ratio, 0.35, f"{a} and {b} overlap ({ratio:.0%})")

    @staticmethod
    def _non_report_blocks(rel: str) -> list[str]:
        text = (SITE / rel).read_text(encoding="utf-8")
        if rel.endswith(".html"):
            without_reports = re.sub(r'<figure class="report">.*?</figure>', "", text, flags=re.DOTALL)
            return [unescape(m.group(1)).strip()
                    for m in re.finditer(r"<pre[^>]*><code>(.*?)</code></pre>", without_reports, re.DOTALL)]
        blocks = [m.group(1).strip() for m in re.finditer(r"```\n(.*?)```", text, re.DOTALL)]
        return [b for b in blocks if not b.startswith("$ ")]

    @staticmethod
    def _install_bin_stubs(bin_dir: Path, scripts: dict[str, str]) -> str:
        bin_dir.mkdir(parents=True, exist_ok=True)
        for name, body in scripts.items():
            script = bin_dir / name
            script.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
            script.chmod(0o755)
        return f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"

    @unittest.skipUnless(os.name != "nt" and shutil.which("sh"), "requires a POSIX shell")
    def test_beancount_migration_recipe_reserves_folder_stages_flatten_and_guards_import(self):
        html_blocks = self._non_report_blocks("vs-beancount/index.html")
        md_blocks = self._non_report_blocks("vs-beancount/index.md")
        self.assertEqual(html_blocks, md_blocks)
        self.assertEqual(len(html_blocks), 6)
        init_cmd, currency_preview_cmd, currency_apply_cmd, dry_cmd, flatten_cmd, import_cmd = html_blocks
        self.assertNotIn("--force", import_cmd)
        self.assertIn("books entity set-currency", currency_preview_cmd)
        self.assertNotIn("--apply", currency_preview_cmd)
        self.assertIn("--apply --plan-hash PLAN_HASH", currency_apply_cmd)
        for name in ("index.html", "index.md"):
            raw = unescape((SITE / "vs-beancount" / name).read_text(encoding="utf-8"))
            self.assertNotIn("> books.beancount", raw, name)
            self.assertNotIn("migrate --entity ~/Documents/books/maple-lane --force", raw, name)

        stub_scripts = {
            "bean-check": '[ "${BEAN_CHECK_FAIL:-0}" = 1 ] && exit 1; [ -f "$1" ]',
            "bean-query": (
                '[ "${BEAN_QUERY_MODE:-ok}" = fail ] && exit 1\n'
                '[ "${BEAN_QUERY_MODE:-ok}" = empty ] && exit 0\n'
                "printf '%s\\n' '2025-01-01 open Assets:Bank:Checking USD'"
            ),
            "books": (
                'printf \'books %s\\n\' "$*" >> "$HOME/books.log"\n'
                'if [ "$1 $2" = "ledger migrate" ]; then\n'
                '    case "$*" in\n'
                '        *--dry-run*) [ "${DRY_RUN_FAIL:-0}" = 1 ] && exit 1 ;;\n'
                '    esac\n'
                'fi\n'
                'exit 0'
            ),
        }
        for existing in ("directory", "dangling symlink"):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as home:
                home_path = Path(home)
                path_env = self._install_bin_stubs(home_path / "bin", stub_scripts)
                (home_path / "main.beancount").write_text("2025-01-01 open Assets:Bank:Checking USD\n", encoding="utf-8")
                dest = home_path / "Documents/books/maple-lane"
                dest.parent.mkdir(parents=True)
                if existing == "directory":
                    dest.mkdir()
                    (dest / "books.beancount").write_text("existing-company\n", encoding="utf-8")
                else:
                    dest.symlink_to(dest.parent / "missing-target")
                res = subprocess.run(
                    ["sh", "-c", f"{init_cmd}\n{dry_cmd}\n{import_cmd}"],
                    env={**os.environ, "HOME": home, "PATH": path_env},
                    capture_output=True, text=True, timeout=10,
                )
                self.assertNotEqual(res.returncode, 0)
                self.assertFalse((home_path / "books.log").exists())
                if existing == "directory":
                    self.assertEqual((dest / "books.beancount").read_text(encoding="utf-8"), "existing-company\n")

        for mode in ("fail", "empty"):
            with self.subTest(flatten=mode), tempfile.TemporaryDirectory() as home:
                home_path = Path(home)
                path_env = self._install_bin_stubs(home_path / "bin", stub_scripts)
                (home_path / "main.beancount").write_text("original-ledger\n", encoding="utf-8")
                script = (
                    f"{init_cmd}\n"
                    f"DRY_RUN_FAIL=1\nexport DRY_RUN_FAIL\n{dry_cmd}\n"
                    f"DRY_RUN_FAIL=0\nBEAN_QUERY_MODE={mode}\nexport DRY_RUN_FAIL BEAN_QUERY_MODE\n{flatten_cmd}\n"
                    f"{import_cmd}"
                )
                res = subprocess.run(
                    ["sh", "-c", script],
                    env={**os.environ, "HOME": home, "PATH": path_env},
                    capture_output=True, text=True, timeout=10,
                )
                self.assertNotEqual(res.returncode, 0)
                installed = home_path / "Documents/books/maple-lane/books.beancount"
                self.assertEqual(installed.read_text(encoding="utf-8"), "original-ledger\n")
                log = (home_path / "books.log").read_text(encoding="utf-8")
                self.assertNotIn(f"books ledger migrate --entity {installed.parent}\n", log)

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            path_env = self._install_bin_stubs(home_path / "bin", stub_scripts)
            (home_path / "main.beancount").write_text("original-ledger\n", encoding="utf-8")
            script = (
                f"{init_cmd}\n"
                f"DRY_RUN_FAIL=1\nexport DRY_RUN_FAIL\n{dry_cmd}\n"
                f"DRY_RUN_FAIL=0\nBEAN_QUERY_MODE=ok\nexport DRY_RUN_FAIL BEAN_QUERY_MODE\n{flatten_cmd}\n"
                f"{import_cmd}"
            )
            res = subprocess.run(
                ["sh", "-c", script],
                env={**os.environ, "HOME": home, "PATH": path_env},
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            installed = home_path / "Documents/books/maple-lane/books.beancount"
            self.assertIn("Assets:Bank:Checking", installed.read_text(encoding="utf-8"))
            log = (home_path / "books.log").read_text(encoding="utf-8")
            self.assertIn(f"books ledger migrate --entity {installed.parent}\n", log)

        fixture_dir = ROOT / "tests" / "fixtures" / "beancount_interop"
        with self.subTest(engine="real-books"), tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            shutil.copyfile(fixture_dir / "ordinary.beancount", home_path / "main.beancount")
            path_env = self._install_bin_stubs(home_path / "bin", {"bean-check": '[ -s "$1" ]'})
            (home_path / "bin" / "books").symlink_to(ROOT / "scripts" / "books")
            env = {
                **os.environ,
                "HOME": home,
                "PATH": path_env,
                "SLASHBOOKS_PYTHON": sys.executable,
                "PYTHONPATH": str(ROOT / "src"),
            }
            first = subprocess.run(
                ["sh", "-c", f"{init_cmd} &&\n{dry_cmd} &&\n{import_cmd}"],
                env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            self.assertIn("entries:  6", first.stdout)
            # Re-running against the existing company folder must refuse and preserve its 6 entries.
            (home_path / "main.beancount").write_text("2025-01-01 open Assets:Bank:Checking USD\n", encoding="utf-8")
            second = subprocess.run(
                ["sh", "-c", f"{init_cmd} &&\n{dry_cmd} &&\n{import_cmd}"],
                env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(second.returncode, 0)
            snap = home_path / "snapshot.beancount"
            subprocess.run(
                [str(home_path / "bin" / "books"), "ledger", "snapshot",
                 "--entity", str(home_path / "Documents/books/maple-lane"), "--output", str(snap)],
                env=env, check=True, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(
                snap.read_text(encoding="utf-8"),
                (fixture_dir / "ordinary.snapshot.beancount").read_text(encoding="utf-8"),
            )

            # Run the final block again in the same shell after adding a seventh entry.
            # Restore the original source so a forced replacement would drop the new entry.
            source = home_path / "main.beancount"
            shutil.copyfile(fixture_dir / "ordinary.beancount", source)
            later_entry = (
                '\n2025-02-02 * "Later design sale"\n'
                '  Assets:Bank:Checking  25.00 USD\n'
                '  Income:Design  -25.00 USD\n'
            )
            (home_path / "with-sale.beancount").write_text(
                source.read_text(encoding="utf-8") + later_entry, encoding="utf-8",
            )
            add_activity = (
                'entity="$HOME/Documents/books/maple-lane"\n'
                'cp "$HOME/with-sale.beancount" "$entity/books.beancount" &&\n'
                'books ledger migrate --entity "$entity" --force &&\n'
                'cp "$HOME/main.beancount" "$entity/books.beancount"'
            )
            snapshot = 'books ledger snapshot --entity "$entity" --output "$HOME/snapshot.beancount"'
            for phase in ("before first import", "before replay"):
                with self.subTest(activity=phase):
                    shutil.rmtree(home_path / "Documents/books/maple-lane")
                    steps = [init_cmd, dry_cmd]
                    if phase == "before replay":
                        steps.append(import_cmd)
                    steps.append(add_activity)
                    script = "\n".join(f"{{\n{step}\n}} || exit 2" for step in steps)
                    script += f"\nif {{\n{import_cmd}\n}}; then exit 3; fi\n{snapshot}"
                    result = subprocess.run(
                        ["sh", "-c", script], env=env, capture_output=True, text=True, timeout=30,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("entries:  7", result.stdout)
                    self.assertIn(later_entry.strip(), snap.read_text(encoding="utf-8"))

        with self.subTest(engine="real-books-eur"), tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            eur_source = re.sub(r"\bUSD\b", "EUR", (fixture_dir / "ordinary.beancount").read_text(encoding="utf-8"))
            (home_path / "main.beancount").write_text(eur_source, encoding="utf-8")
            path_env = self._install_bin_stubs(home_path / "bin", {"bean-check": '[ -s "$1" ]'})
            (home_path / "bin" / "books").symlink_to(ROOT / "scripts" / "books")
            env = {
                **os.environ,
                "HOME": home,
                "PATH": path_env,
                "SLASHBOOKS_PYTHON": sys.executable,
                "PYTHONPATH": str(ROOT / "src"),
            }
            without_currency = subprocess.run(
                ["sh", "-c", f"{init_cmd} &&\n{dry_cmd}"],
                env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(without_currency.returncode, 0)
            shutil.rmtree(home_path / "Documents/books/maple-lane")

            preview = subprocess.run(
                ["sh", "-c", f"{{\n{init_cmd}\n}} > \"$HOME/init.log\" &&\n{currency_preview_cmd}"],
                env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
            plan_hash = json.loads(preview.stdout)["plan_hash"]
            confirmed_apply = currency_apply_cmd.replace("PLAN_HASH", plan_hash)
            eur_import = subprocess.run(
                ["sh", "-c", f'new_books="$HOME/Documents/books/maple-lane" &&\n{confirmed_apply} &&\n{dry_cmd} &&\n{import_cmd}'],
                env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(eur_import.returncode, 0, eur_import.stdout + eur_import.stderr)
            self.assertIn("entries:  6", eur_import.stdout)
            eur_snap = home_path / "eur-snapshot.beancount"
            subprocess.run(
                [str(home_path / "bin" / "books"), "ledger", "snapshot",
                 "--entity", str(home_path / "Documents/books/maple-lane"), "--output", str(eur_snap)],
                env=env, check=True, capture_output=True, text=True, timeout=30,
            )
            expected_eur = re.sub(
                r"\bUSD\b", "EUR", (fixture_dir / "ordinary.snapshot.beancount").read_text(encoding="utf-8"),
            )
            self.assertEqual(eur_snap.read_text(encoding="utf-8"), expected_eur)

    @unittest.skipUnless(os.name != "nt" and shutil.which("sh"), "requires a POSIX shell")
    def test_hledger_migration_recipe_checks_virtual_postings_before_export(self):
        html_blocks = self._non_report_blocks("vs-hledger/index.html")
        md_blocks = self._non_report_blocks("vs-hledger/index.md")
        self.assertEqual(html_blocks, md_blocks)
        self.assertEqual(len(html_blocks), 1)
        convert_cmd = html_blocks[0]
        tb_cmd = "books report trial-balance --entity ~/Documents/books/maple-lane --as-of 2025-12-31"
        for name in ("index.html", "index.md"):
            raw = unescape((SITE / "vs-hledger" / name).read_text(encoding="utf-8"))
            self.assertNotIn("/dev/stdin", raw, name)
            self.assertNotIn("hledger bal -N", raw, name)
            self.assertIn("hledger -f ~/main.journal bal -N", raw, name)
            self.assertIn(tb_cmd, raw, name)
            migrate_part = raw.split("How the hledger-to-Slashbooks import works today", 1)[1]
            self.assertLess(
                migrate_part.index("docs/migrate-from-hledger.md"),
                migrate_part.index("2025-01-01 open Assets:Bank:Checking"),
                name,
            )

        hledger_stubs = {
            "hledger": (
                'printf \'hledger %s\\n\' "$*" >> "$HOME/hledger.log"\n'
                'case "$*" in\n'
                '    *" reg real:0"*)\n'
                '        [ "${HAS_VIRTUAL:-0}" = 1 ] && printf \'%s\\n\' \'2025-01-05 (budget:rent) $-8.00\'\n'
                '        exit 0 ;;\n'
                '    *" print --export -x -O beancount"*)\n'
                '        printf \'%s\\n\' \'2025-01-01 open Assets:Bank:Checking\'\n'
                '        exit 0 ;;\n'
                'esac\n'
                'exit 0'
            ),
            "bean-check": '[ -s "$1" ]',
            "bean-query": 'cat "$1"',
        }
        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            path_env = self._install_bin_stubs(home_path / "bin", hledger_stubs)
            (home_path / "main.journal").write_text("2025-01-01 Opening\n", encoding="utf-8")
            res = subprocess.run(
                ["sh", "-c", convert_cmd],
                env={**os.environ, "HOME": home, "PATH": path_env, "HAS_VIRTUAL": "1"},
                capture_output=True, text=True, timeout=10,
            )
            self.assertNotEqual(res.returncode, 0)
            log = (home_path / "hledger.log").read_text(encoding="utf-8")
            self.assertIn("reg real:0", log)
            self.assertNotIn("print --export", log)

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            path_env = self._install_bin_stubs(home_path / "bin", hledger_stubs)
            (home_path / "main.journal").write_text("2025-01-01 Opening\n", encoding="utf-8")
            res = subprocess.run(
                ["sh", "-c", f"{convert_cmd} && test -s \"$migration_dir/import.beancount\""],
                env={**os.environ, "HOME": home, "PATH": path_env, "HAS_VIRTUAL": "0"},
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            (home_path / "bin" / "books").symlink_to(ROOT / "scripts" / "books")
            company = home_path / "Documents/books/maple-lane"
            company.mkdir(parents=True)
            shutil.copyfile(
                ROOT / "tests/fixtures/beancount_interop/hledger-export-flattened.beancount",
                company / "books.beancount",
            )
            real_env = {
                **os.environ,
                "HOME": home,
                "PATH": path_env,
                "SLASHBOOKS_PYTHON": sys.executable,
                "PYTHONPATH": str(ROOT / "src"),
            }
            tb_res = subprocess.run(
                ["sh", "-c", f'books entity init "{company}" --name "Maple Lane Design" && books ledger migrate --entity "{company}" && {tb_cmd}'],
                env=real_env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(tb_res.returncode, 0, tb_res.stdout + tb_res.stderr)
            self.assertIn("Trial Balance  as of  2025-12-31", tb_res.stdout)

    def test_quickbooks_cutover_states_buffer_limits_at_claim(self):
        for name, splitter in (("index.html", '<h2 id="two-routes">'), ("index.md", "## Choose how to switch")):
            raw = unescape((SITE / "switch-from-quickbooks" / name).read_text(encoding="utf-8"))
            self.assertNotIn("never counted twice", raw, name)
            intro = raw.split(splitter, 1)[0].lower()
            self.assertIn("3", intro, name)
            self.assertIn("45", intro, name)
            self.assertIn("reconcile", intro, name)
            self.assertIn("split", intro, name)

    def test_quickbooks_opening_requires_balance_sheet_tieout_and_after_boundary(self):
        for name, splitter in (("index.html", '<h2 id="two-routes">'), ("index.md", "## Choose how to switch")):
            raw = unescape((SITE / "switch-from-quickbooks" / name).read_text(encoding="utf-8"))
            lower = raw.lower()
            self.assertNotIn("matches quickbooks to the cent", lower, name)
            self.assertNotIn("checks that your starting balance sheet", lower, name)
            intro = lower.split(splitter.lower(), 1)[0]
            self.assertIn("tie", intro, name)
            self.assertIn("quickbooks balance sheet", intro, name)
            self.assertIn("resolve any differences before relying on the new books", intro, name)
            self.assertIn("--boundary 2025-12-31 --side after", raw, name)
            self.assertNotRegex(raw, r"--boundary(?!\s+2025-12-31\s+--side\s+after)", name)

        if str(ROOT / "src") not in sys.path:
            sys.path.insert(0, str(ROOT / "src"))
        from bookkeeping import statement_import
        txns = [{"date": "2025-12-31"}, {"date": "2026-01-01"}]
        kept_default, _ = statement_import._apply_boundary(txns, {"boundary_date": "2025-12-31"})
        self.assertEqual([t["date"] for t in kept_default], ["2025-12-31"])
        kept_after, _ = statement_import._apply_boundary(txns, {"boundary_date": "2025-12-31", "side": "after"})
        self.assertEqual([t["date"] for t in kept_after], ["2026-01-01"])


if __name__ == "__main__":
    unittest.main()
