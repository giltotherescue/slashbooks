// Cloudflare Pages advanced-mode worker for slashbooks.org.
//
// Pages picks this file up from the uploaded `site/` folder, so the existing
// `wrangler pages deploy site` upload ships it with the static files. It does
// two small things on top of normal static serving:
//
// 1. Markdown content negotiation. A request whose Accept header prefers
//    text/markdown gets the page's Markdown twin (for example `/` -> `/index.md`)
//    with `Content-Type: text/markdown` and `Vary: Accept`. Everyone else gets
//    the normal HTML page, also marked `Vary: Accept` when a twin exists.
// 2. Agent-friendly 404s. Unknown paths keep the real 404 status from Pages
//    (served from `404.html`), and a Markdown 404 body when Markdown is preferred.
//
// It never rewrites unknown paths to the homepage.

const MARKDOWN_TYPE = "text/markdown; charset=utf-8";

// HTML page path -> Markdown twin. Paths without a twin are served as HTML.
export const MARKDOWN_PAGES = {
  "/": "/index.md",
  "/setup/": "/setup/index.md",
  "/contact/": "/contact/index.md",
  "/how-it-works/": "/how-it-works/index.md",
  "/faq/": "/faq/index.md",
  "/sample-report/": "/sample-report/index.md",
  "/vs-quickbooks/": "/vs-quickbooks/index.md",
  "/vs-bench/": "/vs-bench/index.md",
  "/vs-beancount/": "/vs-beancount/index.md",
  "/vs-hledger/": "/vs-hledger/index.md",
  "/switch-from-quickbooks/": "/switch-from-quickbooks/index.md",
  "/can-an-ai-agent-do-bookkeeping/": "/can-an-ai-agent-do-bookkeeping/index.md",
  "/accountant-tax-handoff/": "/accountant-tax-handoff/index.md",
  "/privacy/": "/privacy/index.md",
  "/terms/": "/terms/index.md",
  // One setup guide per agent.
  "/setup/claude-cowork/": "/setup/claude-cowork/index.md",
  "/setup/claude-code/": "/setup/claude-code/index.md",
  "/setup/codex/": "/setup/codex/index.md",
  "/setup/antigravity/": "/setup/antigravity/index.md",
  "/setup/windsurf/": "/setup/windsurf/index.md",
  "/setup/cline/": "/setup/cline/index.md",
  "/setup/opencode/": "/setup/opencode/index.md",
  "/setup/amp/": "/setup/amp/index.md",
  "/setup/goose/": "/setup/goose/index.md",
  "/setup/openclaw/": "/setup/openclaw/index.md",
  "/setup/hermes/": "/setup/hermes/index.md",
  "/setup/kilo-code/": "/setup/kilo-code/index.md",
  "/setup/qwen-code/": "/setup/qwen-code/index.md",
  "/setup/crush/": "/setup/crush/index.md",
  "/setup/zed/": "/setup/zed/index.md",
  "/setup/gemini-cli/": "/setup/gemini-cli/index.md",
  "/setup/grok-bot/": "/setup/grok-bot/index.md",
  "/setup/dots/": "/setup/dots/index.md",
  "/setup/aider/": "/setup/aider/index.md",
};

const NOT_FOUND_MARKDOWN = "/404.md";
const PRIVATE_FILES = new Set(["/_worker.js", "/_routes.json"]);

function wantsMarkdownFor(request) {
  return prefersMarkdown(request.headers.get("Accept"));
}

// Parse an Accept header into the best quality for markdown and html.
function acceptQuality(accept, type) {
  let best = 0;
  let specificity = -1;
  const [major] = type.split("/");
  for (const part of String(accept || "").split(",")) {
    const [rawRange, ...params] = part.trim().split(";");
    const range = rawRange.trim().toLowerCase();
    if (!range) continue;
    let rank;
    if (range === type) rank = 2;
    else if (range === `${major}/*`) rank = 1;
    else if (range === "*/*") rank = 0;
    else continue;
    let q = 1;
    for (const param of params) {
      const [key, value] = param.trim().split("=");
      if (key && key.trim().toLowerCase() === "q") {
        const parsed = Number.parseFloat(value);
        q = Number.isFinite(parsed) ? Math.min(Math.max(parsed, 0), 1) : 0;
      }
    }
    // The most specific matching range decides the quality (RFC 9110).
    if (rank > specificity) {
      specificity = rank;
      best = q;
    }
  }
  return best;
}

// True when the client explicitly asks for Markdown at least as much as HTML.
export function prefersMarkdown(accept) {
  const header = String(accept || "").toLowerCase();
  if (!header.includes("text/markdown")) return false;
  const markdown = acceptQuality(header, "text/markdown");
  if (markdown <= 0) return false;
  return markdown >= acceptQuality(header, "text/html");
}

function addVaryAccept(headers) {
  const current = headers.get("Vary");
  if (!current) {
    headers.set("Vary", "Accept");
  } else if (!current.split(",").some((v) => v.trim().toLowerCase() === "accept")) {
    headers.set("Vary", `${current}, Accept`);
  }
}

function withHeaders(response, changes, status = response.status) {
  const headers = new Headers(response.headers);
  for (const [key, value] of Object.entries(changes)) headers.set(key, value);
  addVaryAccept(headers);
  return new Response(response.body, { status, statusText: status === response.status ? response.statusText : "", headers });
}

async function fetchAsset(env, request, pathname) {
  const url = new URL(request.url);
  url.pathname = pathname;
  url.search = "";
  return env.ASSETS.fetch(new Request(url.toString(), { method: request.method, headers: request.headers }));
}

async function markdownNotFound(env, request) {
  const body = await fetchAsset(env, request, NOT_FOUND_MARKDOWN);
  if (!body.ok) {
    return new Response("# Page not found\n\nTry https://slashbooks.org/ or https://slashbooks.org/llms.txt\n", {
      status: 404,
      headers: { "Content-Type": MARKDOWN_TYPE, Vary: "Accept" },
    });
  }
  return withHeaders(body, { "Content-Type": MARKDOWN_TYPE }, 404);
}

export async function handle(request, env) {
  if (request.method !== "GET" && request.method !== "HEAD") {
    return env.ASSETS.fetch(request);
  }
  const url = new URL(request.url);
  if (PRIVATE_FILES.has(url.pathname)) {
    // Ask Pages for a path that never exists so it answers with its own 404 page.
    if (wantsMarkdownFor(request)) return markdownNotFound(env, request);
    return withHeaders(await fetchAsset(env, request, "/.slashbooks-not-found"), {});
  }
  const wantsMarkdown = prefersMarkdown(request.headers.get("Accept"));
  const twin = MARKDOWN_PAGES[url.pathname];

  if (twin && wantsMarkdown) {
    const md = await fetchAsset(env, request, twin);
    if (md.ok || md.status === 304) return withHeaders(md, { "Content-Type": MARKDOWN_TYPE, "Content-Location": twin });
  }

  // Markdown files requested directly always carry a Markdown content type.
  if (url.pathname.endsWith(".md")) {
    const md = await env.ASSETS.fetch(request);
    if (md.status === 404) return wantsMarkdown ? markdownNotFound(env, request) : withHeaders(md, {});
    if (md.ok) {
      const headers = new Headers(md.headers);
      headers.set("Content-Type", MARKDOWN_TYPE);
      return new Response(md.body, { status: md.status, statusText: md.statusText, headers });
    }
    return md;
  }

  const response = await env.ASSETS.fetch(request);
  if (response.status === 404) return wantsMarkdown ? markdownNotFound(env, request) : withHeaders(response, {});
  if (twin && (response.ok || response.status === 304)) {
    return withHeaders(response, { Link: `<${twin}>; rel="alternate"; type="text/markdown"` });
  }
  return response;
}

export default {
  fetch(request, env) {
    return handle(request, env);
  },
};
