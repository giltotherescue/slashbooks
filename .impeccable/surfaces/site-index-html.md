---
version: 1
slug: "site-index-html"
primary_target: "site/index.html"
related_targets: ["site/setup/index.html", "site/vs-beancount/index.html", "site/vs-hledger/index.html", "site/switch-from-quickbooks/index.html", "site/can-an-ai-agent-do-bookkeeping/index.html", "site/accountant-tax-handoff/index.html"]
---

Scope: every page in site/ (home is Persuade; setup guides, how it works, FAQ, sample report are Read). Audience: small-business owners and developers who use an AI agent, plus agents that read HTML or Markdown. Job: learn what Slashbooks is, see real output, pick their agent's guide, install. Constraints: static, no build step, no JS-only content, copy rules in AGENTS.md and the task brief (no "replace QuickBooks", no internals, no em dashes, 7th grade).

## Direction contract

THESIS: A project site that proves the engine with its own printed output. Real report text sits where other sites put a hero picture. It refuses the hero-illustration plus three-feature-cards template.

OWN-WORLD: Ledger-green ink (#24493b) on cool paper white, greys tinted green, one amber for "held / not tested" states. Atkinson Hyperlegible Next for all words, Atkinson Hyperlegible Mono only for commands and report output. Hairline ledger rules separate rows; few boxes. Report blocks look like printed ledger paper with tabular numbers and the owner's plain question on top; the exact command is linked from the caption to the "For agents and developers" section.

STORY: The visitor reads one sentence, sees a real profit and loss made by the engine, learns the three facts (code does the math, files you own, you review what is new), finds their agent in the guide list, and installs or opens the sample report.

FIRST VIEWPORT: Desktop: left column h1, one subline, primary button "Set up in your agent", secondary "See a sample report", a small link row; right column the January 2025 P&L block with its question band and caption. Mobile: same order stacked, report block after the buttons.

FORM: OSS docs-style site, shared top bar with GitHub star link, footer columns, sidebar on guide pages. seed: none (pinned) "Make slashbooks.org look and feel like the site of a popular open source project" ... "Keep the current copy voice and visual style where they work" ... "Lead with the deterministic accounting engine and local-file ownership".

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
