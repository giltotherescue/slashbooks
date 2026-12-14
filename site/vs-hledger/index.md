# Slashbooks vs hledger

hledger is a mature plain-text accounting tool for multi-currency journals, CSV rules, and command-line reporting. Slashbooks is a business bookkeeping engine that an AI coding agent operates for one SaaS or service company in one currency.

Pick hledger when you want human-edited `.journal` files, multiple currencies or commodities, virtual envelope postings, or time tracking. Pick Slashbooks when you want your coding agent to pull business bank and card activity, queue unfamiliar vendors for your approval, check statement coverage, track SaaS accrual schedules, and build an accountant Excel package and US federal tax trial balance.

## At a glance

|  | hledger | Slashbooks |
|---|---|---|
| Primary interface | Command-line reports, terminal UI, web register, and direct edits to `.journal` and `.rules` files. | Plain-English workflows inside Claude Code, Codex, Claude Cowork, or another agent, backed by the deterministic `books` CLI. |
| Bank import workflow | Declarative CSV `.rules` files that match fields and emit journal entries during `hledger import`. | BankSync feeds, Stripe, Mercury, and CSV, OFX, QFX, or QBO imports with learned counterparty rules and an interactive review queue. |
| Currencies, envelopes, and time | Multi-currency and commodity tracking, virtual postings in `( )` or `[ ]`, budgets, and `timeclock` / `timedot` logs. | Single two-decimal currency per company, strict balanced double-entry postings only, no virtual postings, budgets, or time logs. |
| Business accrual | Write your own accrual, amortization, and aging conventions in journal entries. | Built-in SaaS and service accrual: customer invoices and vendor bills, aging by due date, prepaid, deferred, and straight-line depreciation schedules. |
| CPA and tax handoff | Text, CSV, HTML, and JSON reports from `hledger bal`, `is`, and `bs`. | Pre-export coverage and reconciliation checks, multi-tab Excel workbook, CSV schedules, and Schedule C / 1065 / 1120-S / 1120 mapped trial balances. |
| Moving between them | Exports to Beancount text via `hledger print --export -x -O beancount` (omits virtual postings and balance assertions). | Imports checked hledger-to-Beancount exports; exports Beancount v2 snapshots, Excel, and CSV (no direct `.journal` round-trip today). |

## CSV rules files vs an agent review queue

In hledger, automation lives in CSV rules files: you write `if` match blocks that map bank descriptions to expense accounts, and refine those rules in your editor whenever a new vendor appears.

Slashbooks turns that loop into an explicit review queue that an AI coding agent walks through with you. In cash books, confirmed repeat payees become learned rules stored in the company folder. Unfamiliar counterparties, unusual amounts above your ask-first threshold, and accrual bank movements stay in `review-queue/` until you confirm or correct them. Every decision and reversal writes to a hash-chained audit log.

## When each tool is the stronger choice

### Stay with hledger if

- You bill or spend in more than one currency, or track investments and commodities.
- You use virtual postings (`( )` or `[ ]`) for envelope budgeting or fund tracking.
- You track billable hours in timeclock or timedot files alongside your ledger.
- You prefer maintaining declarative `.rules` and `.journal` files directly in git.

### Move to Slashbooks if

- You run a single-entity SaaS or service business in one two-decimal currency.
- You want an AI coding agent to fetch activity, match checking-to-card payments, and flag only exceptions.
- You want month-end readiness gated on daily statement or bank-feed coverage.
- Your CPA asks for an Excel close package or Lacerte and UltraTax trial-balance files.

## How the hledger-to-Slashbooks import works today

Slashbooks does not parse `.journal` files directly. Instead, the [checked hledger migration guide on GitHub](https://github.com/giltotherescue/slashbooks/blob/main/docs/migrate-from-hledger.md) verifies that your journal has zero virtual postings first, exports and validates a fresh Beancount copy in a temporary folder, flattens and rechecks it with Beancount, and loads it into a newly reserved company folder with `books ledger migrate`. We ran this command chain with hledger 2.0 and Beancount 3.2.3 on a synthetic business journal; it has not been run on a large real journal yet:

```
migration_dir=$(mktemp -d "$HOME/hledger-migration.XXXXXX") &&
  hledger -f ~/main.journal check &&
  hledger -f ~/main.journal reg real:0 > "$migration_dir/virtual-postings.txt" &&
  test ! -s "$migration_dir/virtual-postings.txt" &&
  hledger -f ~/main.journal print --export -x -O beancount > "$migration_dir/export.beancount" &&
  test -s "$migration_dir/export.beancount" &&
  bean-check "$migration_dir/export.beancount" &&
  bean-query "$migration_dir/export.beancount" PRINT > "$migration_dir/flat.beancount" &&
  test -s "$migration_dir/flat.beancount" &&
  bean-check "$migration_dir/flat.beancount" &&
  mv "$migration_dir/flat.beancount" "$migration_dir/import.beancount"
```

If the check finds virtual postings, open `"$migration_dir/virtual-postings.txt"` to see which postings to fix.

```
$ sed -n '1,13p' "$migration_dir/import.beancount"
2025-01-01 open Assets:Bank:Checking
2025-01-01 open Equity:Opening-balances

2025-01-01 * "Opening balance"
  Assets:Bank:Checking      5000.00 USD
  Equity:Opening-balances  -5000.00 USD

2025-01-03 open Expenses:Software
2025-01-03 open Liabilities:Creditcard

2025-01-03 * "Figma" "Design software, January"
  Liabilities:Creditcard  -15.00 USD
  Expenses:Software        15.00 USD
```

Synthetic fixture output from hledger 2.0 and Beancount 3.2.3, imported by Slashbooks 0.10.0 and checked December 14, 2026.

Keep four tested behaviors in mind when using that conversion chain:

1. **Virtual postings are refused before export.** hledger 2.0's Beancount export drops virtual postings in `( )` and `[ ]` without printing a warning. Running `hledger -f ~/main.journal reg real:0` inside the same stop-on-error chain halts before export whenever `virtual-postings.txt` is non-empty.
2. **Account names normalize to Beancount rules.** Each segment starts with a capital letter and spaces turn into hyphens: `liabilities:creditcard` becomes `Liabilities:Creditcard`, and `equity:opening balances` becomes `Equity:Opening-balances`. Accounts open on the date of first use, and tags become transaction metadata.
3. **Balance assertions and whole-dollar amounts.** hledger balance assertions such as `= $6,142.50` are not emitted in hledger's Beancount export. Whole-number amounts like `10 USD` must have cents added (`10.00 USD`) if `books ledger migrate --dry-run` flags them.
4. **One-way plain-text path today.** Slashbooks exports Beancount v2 snapshots via `books ledger snapshot` (plus Excel and CSV), and hledger 2.0 could not read that Beancount snapshot directly in our test. Always keep your original `.journal` file and compare `hledger -f ~/main.journal bal -N` against `books report trial-balance --entity ~/Documents/books/maple-lane --as-of 2025-12-31` (using the last date in your journal for `--as-of`) before relying on the imported books.

Read the full [hledger migration guide on GitHub](https://github.com/giltotherescue/slashbooks/blob/main/docs/migrate-from-hledger.md), or see [Slashbooks vs Beancount](https://slashbooks.org/vs-beancount/) and [how the engine keeps AI math exact](https://slashbooks.org/can-an-ai-agent-do-bookkeeping/).

Slashbooks is beta software under Apache-2.0. Review its output and keep an accountant in the loop before filing taxes.

- [Set up in your agent](https://slashbooks.org/setup/)
- [See a sample report](https://slashbooks.org/sample-report/)
