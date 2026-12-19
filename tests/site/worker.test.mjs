// Offline tests for site/_worker.js, the Cloudflare Pages worker.
// Run: node --test tests/site/
//
// FakeAssets mimics how Pages serves the uploaded `site/` folder: `/dir/` serves
// `dir/index.html`, `/dir` redirects to `/dir/`, files are served as-is, and an
// unknown path returns `404.html` with status 404 (Pages does this whenever a
// top-level 404.html exists, instead of its single-page-app fallback).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.resolve(here, "../../site");
const worker = (await import(path.join(SITE, "_worker.js"))).default;
const { prefersMarkdown } = await import(path.join(SITE, "_worker.js"));

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
  ".txt": "text/plain; charset=utf-8",
  ".xml": "application/xml",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".js": "text/javascript; charset=utf-8",
  ".woff2": "font/woff2",
};
const HIDDEN = new Set(["/_worker.js", "/_routes.json"]);

async function isFile(p) {
  try { return (await stat(p)).isFile(); } catch { return false; }
}

const FakeAssets = {
  calls: [],
  async fetch(request) {
    const url = new URL(request.url);
    this.calls.push(url.pathname);
    const file = async (rel, status = 200) => {
      const body = await readFile(path.join(SITE, rel));
      const type = TYPES[path.extname(rel)] || "application/octet-stream";
      return new Response(request.method === "HEAD" ? null : body, { status, headers: { "Content-Type": type } });
    };
    const p = decodeURIComponent(url.pathname);
    if (!HIDDEN.has(p) && !p.includes("..")) {
      if (p.endsWith("/") && (await isFile(path.join(SITE, p, "index.html")))) return file(path.join(p, "index.html"));
      if (!p.endsWith("/") && (await isFile(path.join(SITE, p)))) return file(p);
      if (!p.endsWith("/") && (await isFile(path.join(SITE, p, "index.html")))) {
        return new Response(null, { status: 308, headers: { Location: `${p}/` } });
      }
    }
    return file("404.html", 404);
  },
};

const env = { ASSETS: FakeAssets };
const BROWSER = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8";

function get(pathname, accept, method = "GET") {
  const headers = accept === undefined ? {} : { Accept: accept };
  return worker.fetch(new Request(`https://slashbooks.org${pathname}`, { method, headers }), env);
}

const homeMarkdown = await readFile(path.join(SITE, "index.md"), "utf8");

test("Accept: text/markdown on / returns the Markdown homepage", async () => {
  const res = await get("/", "text/markdown");
  assert.equal(res.status, 200);
  assert.match(res.headers.get("Content-Type"), /^text\/markdown\b/);
  assert.match(res.headers.get("Vary"), /\bAccept\b/);
  const body = await res.text();
  assert.ok(body.trim().length > 200, "markdown body should not be empty");
  assert.equal(body, homeMarkdown);
  assert.ok(body.startsWith("# Slashbooks"));
  assert.ok(!/<html/i.test(body));
  assert.equal(res.headers.get("Content-Location"), "/index.md");
});

test("the HTML homepage advertises its Markdown twin", async () => {
  const res = await get("/", BROWSER);
  assert.equal(res.headers.get("Link"), '</index.md>; rel="alternate"; type="text/markdown"');
  const withQuery = await get("/?utm_source=x", "text/markdown");
  assert.match(withQuery.headers.get("Content-Type"), /^text\/markdown\b/);
});

test("HEAD on an unknown path is a 404 too", async () => {
  const res = await get("/nope", BROWSER, "HEAD");
  assert.equal(res.status, 404);
});

test("an agent Accept list that prefers Markdown gets Markdown", async () => {
  for (const accept of ["text/markdown, text/html;q=0.9", "text/markdown;q=1.0, */*;q=0.1", "text/html;q=0.5, text/markdown"]) {
    const res = await get("/", accept);
    assert.match(res.headers.get("Content-Type"), /^text\/markdown\b/, accept);
  }
});

test("Accept: text/html on / still returns the HTML homepage", async () => {
  for (const accept of ["text/html", BROWSER, "*/*", undefined, "text/html, text/markdown;q=0.5"]) {
    const res = await get("/", accept);
    assert.equal(res.status, 200, String(accept));
    assert.match(res.headers.get("Content-Type"), /^text\/html\b/, String(accept));
    assert.match(res.headers.get("Vary"), /\bAccept\b/, String(accept));
    const body = await res.text();
    assert.match(body, /<h1 id="hero-title">/);
  }
});

test("HEAD on / with Markdown Accept reports Markdown headers", async () => {
  const res = await get("/", "text/markdown", "HEAD");
  assert.equal(res.status, 200);
  assert.match(res.headers.get("Content-Type"), /^text\/markdown\b/);
  assert.match(res.headers.get("Vary"), /\bAccept\b/);
});

// Every public page has a Markdown twin after the multi-page redesign.
const PAGES = [
  "/setup/", "/contact/", "/how-it-works/", "/faq/", "/sample-report/",
  "/vs-quickbooks/", "/vs-bench/", "/vs-beancount/", "/vs-hledger/",
  "/switch-from-quickbooks/", "/can-an-ai-agent-do-bookkeeping/", "/accountant-tax-handoff/",
  "/privacy/", "/terms/",
];

test("every inner page negotiates Markdown too", async () => {
  for (const page of PAGES) {
    const md = await get(page, "text/markdown");
    assert.equal(md.status, 200);
    assert.match(md.headers.get("Content-Type"), /^text\/markdown\b/);
    assert.match(await md.text(), /^# /);
    const html = await get(page, BROWSER);
    assert.match(html.headers.get("Content-Type"), /^text\/html\b/);
    assert.match(await html.text(), /<!DOCTYPE html>/);
  }
});

test("a page path without a Markdown twin is served as HTML", async () => {
  const { MARKDOWN_PAGES } = await import(path.join(SITE, "_worker.js"));
  assert.equal(MARKDOWN_PAGES["/404.html"], undefined);
  for (const page of PAGES) assert.equal(MARKDOWN_PAGES[page], `${page}index.md`, page);
  const res = await get("/404.html", "text/markdown");
  assert.match(res.headers.get("Content-Type"), /^text\/html\b/);
});

test("an unknown path returns 404, never the homepage", async () => {
  for (const missing of ["/llms-full.txt", "/.well-known/mcp.json", "/no/such/page/", "/pricing", "/setup/missing.md"]) {
    const res = await get(missing, BROWSER);
    assert.equal(res.status, 404, missing);
    const body = await res.text();
    assert.ok(!body.includes('id="hero-title"'), `${missing} must not serve the homepage`);
    assert.match(body, /Page not found/);
    assert.match(res.headers.get("Vary"), /\bAccept\b/, missing);
    assert.match(body, /href="\/sitemap\.xml"/);
    assert.match(body, /href="\/llms\.txt"/);
    assert.match(body, /href="\/"/);
  }
});

test("an unknown path asked for in Markdown returns a Markdown 404", async () => {
  for (const missing of ["/index-full.md", "/llms-full.txt", "/.well-known/mcp.json"]) {
    const res = await get(missing, "text/markdown");
    assert.equal(res.status, 404, missing);
    assert.match(res.headers.get("Content-Type"), /^text\/markdown\b/);
    const body = await res.text();
    assert.ok(body.trim().length >= 20);
    assert.match(body, /^# Page not found/);
    for (const link of ["https://slashbooks.org/)", "sitemap.xml", "llms.txt"]) assert.ok(body.includes(link), link);
  }
});

test("static files pass through untouched", async () => {
  const cases = [
    ["/robots.txt", /^text\/plain/, "Sitemap: https://slashbooks.org/sitemap.xml"],
    ["/llms.txt", /^text\/plain/, "# Slashbooks"],
    ["/sitemap.xml", /xml/, "<urlset"],
    ["/css/style.css", /^text\/css/, ".narrow"],
    ["/js/site.js", /javascript/, "stargazers_count"],
  ];
  for (const [p, type, needle] of cases) {
    for (const accept of [BROWSER, "text/markdown"]) {
      const res = await get(p, accept);
      assert.equal(res.status, 200, p);
      assert.match(res.headers.get("Content-Type"), type, p);
      assert.ok((await res.text()).includes(needle), p);
    }
  }
  const font = await get("/fonts/atkinson-hyperlegible-next-latin.woff2", "text/markdown");
  assert.equal(font.status, 200);
  assert.equal(font.headers.get("Content-Type"), "font/woff2");
  const png = await get("/images/og.png", BROWSER);
  assert.equal(png.status, 200);
  assert.equal(png.headers.get("Content-Type"), "image/png");
});

test("Markdown files fetched directly carry a Markdown content type", async () => {
  for (const p of ["/index.md", "/setup/index.md", "/contact/index.md", "/sample-report/index.md"]) {
    const res = await get(p, BROWSER);
    assert.equal(res.status, 200, p);
    assert.match(res.headers.get("Content-Type"), /^text\/markdown\b/, p);
  }
});

test("the worker source is never served", async () => {
  for (const p of ["/_worker.js", "/_routes.json"]) assert.equal((await get(p, BROWSER)).status, 404, p);
});

test("a directory without its slash keeps the Pages redirect", async () => {
  const res = await get("/setup", BROWSER);
  assert.equal(res.status, 308);
  assert.equal(res.headers.get("Location"), "/setup/");
});

test("non-GET requests go straight to the assets", async () => {
  const res = await get("/", "text/markdown", "POST");
  assert.match(res.headers.get("Content-Type"), /^text\/html\b/);
});

test("prefersMarkdown reads q-values", () => {
  assert.equal(prefersMarkdown("text/markdown"), true);
  assert.equal(prefersMarkdown("text/markdown;q=0"), false);
  assert.equal(prefersMarkdown("text/markdown;q=0.4, text/html"), false);
  assert.equal(prefersMarkdown("text/plain, text/markdown"), true);
  assert.equal(prefersMarkdown(BROWSER), false);
  assert.equal(prefersMarkdown(""), false);
  assert.equal(prefersMarkdown(null), false);
});

// One setup guide per agent, each with a Markdown twin.
const AGENT_SLUGS = [
  "claude-cowork", "claude-code", "codex", "gemini-cli",
  "windsurf", "cline", "opencode", "amp", "goose", "openclaw", "hermes",
  "antigravity", "aider", "kilo-code", "qwen-code", "crush", "zed",
];
const TESTED_SLUGS = new Set(["opencode", "kilo-code"]);

test("every agent setup guide negotiates Markdown", async () => {
  const { MARKDOWN_PAGES } = await import(path.join(SITE, "_worker.js"));
  for (const slug of AGENT_SLUGS) {
    const page = `/setup/${slug}/`;
    const expectedStatus = TESTED_SLUGS.has(slug) ? /Tested end to end/ : /Not tested end to end yet/;
    const unexpectedStatus = TESTED_SLUGS.has(slug) ? /Not tested end to end yet/ : /Tested end to end/;
    assert.equal(MARKDOWN_PAGES[page], `${page}index.md`, page);
    const md = await get(page, "text/markdown");
    assert.equal(md.status, 200, page);
    assert.match(md.headers.get("Content-Type"), /^text\/markdown\b/, page);
    assert.match(md.headers.get("Vary"), /\bAccept\b/, page);
    assert.equal(md.headers.get("Content-Location"), `${page}index.md`, page);
    const body = await md.text();
    assert.equal(body, await readFile(path.join(SITE, "setup", slug, "index.md"), "utf8"), page);
    assert.match(body, /^# Set up Slashbooks in /, page);
    assert.match(body, expectedStatus, page);
    assert.doesNotMatch(body, unexpectedStatus, page);

    const html = await get(page, BROWSER);
    assert.equal(html.status, 200, page);
    assert.match(html.headers.get("Content-Type"), /^text\/html\b/, page);
    assert.equal(html.headers.get("Link"), `<${page}index.md>; rel="alternate"; type="text/markdown"`, page);
    const htmlBody = await html.text();
    assert.match(htmlBody, expectedStatus, page);
    assert.doesNotMatch(htmlBody, unexpectedStatus, page);

    const direct = await get(`${page}index.md`, BROWSER);
    assert.match(direct.headers.get("Content-Type"), /^text\/markdown\b/, page);
  }
});

test("agent guides keep the Pages slash redirect and unknown agents 404", async () => {
  const redirect = await get("/setup/windsurf", BROWSER);
  assert.equal(redirect.status, 308);
  assert.equal(redirect.headers.get("Location"), "/setup/windsurf/");
  for (const missing of [
    "/setup/not-an-agent/", "/setup/roo-code/", "/setup/windsurf/extra/", "/setup/windsurf/missing.md",
    "/setup/cursor/", "/setup/copilot-cli/",
  ]) {
    const html = await get(missing, BROWSER);
    assert.equal(html.status, 404, missing);
    const md = await get(missing, "text/markdown");
    assert.equal(md.status, 404, missing);
    assert.match(md.headers.get("Content-Type"), /^text\/markdown\b/, missing);
  }
});

test("setup screenshots are static files, untouched by negotiation", async () => {
  const res = await get("/images/setup/codex/01-plugin-install-cli.png", "text/markdown");
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("Content-Type"), "image/png");
});
