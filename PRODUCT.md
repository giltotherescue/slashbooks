# Slashbooks

Slashbooks is a free, open-source bookkeeping engine (Apache-2.0, beta) that an AI coding agent operates for a single-company SaaS or service business in one two-decimal currency.

## Users

- **Founders and solo operators** of straightforward SaaS, consulting, and service businesses (including freelancers and single-member LLCs) who already use an AI agent such as Claude Cowork, Claude Code, or Codex and want current books in files they own.
- **Technical evaluators and plain-text accounting users** comparing Slashbooks against QuickBooks, outsourced bookkeeping services, Beancount, or hledger.
- **Accountants and tax preparers** reviewing year-end financial statements, reconciliations, source-coverage reports, Excel close workbooks, and draft US federal tax-line trial balances (`schc`, `1065`, `1120s`, `1120`).
- **AI search and coding agents** reading `slashbooks.org` via HTML, Markdown content negotiation (`Accept: text/markdown` or `index.md`), and `/llms.txt`.

## Core Product Truth

- **Code does the math.** The `books` Python engine normalizes imports, enforces balanced two-decimal double-entry postings, checks daily statement or bank-feed coverage, and computes every report. The AI agent runs workflows and asks questions; it never calculates financial totals.
- **Local company files by default.** Each company lives in its own folder outside the plugin repository, with optional shared access on a compatible online server and read-only Beancount v2, CSV, and Excel exports.
- **Human judgment on exceptions and settings.** Unfamiliar transactions wait in a review queue. Company settings (currency, cash or accrual view, accrual activation, fiscal year, tax method) preview first and require a person to apply.
- **Honest scope.** Covers cash books and opt-in SaaS/service accrual in one two-decimal currency. Does not run payroll, calculate taxes, track inventory or multi-currency lots, send invoices, or move money. Every per-agent setup guide states `Not tested end to end yet` until a recorded end-to-end run exists.
