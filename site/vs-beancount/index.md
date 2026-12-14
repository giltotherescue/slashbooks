# Slashbooks vs Beancount

Both are free, open-source double-entry systems where deterministic Python code checks every balance. Beancount treats plain-text files you edit as the ledger; Slashbooks gives an AI coding agent a business bookkeeping engine with bank intake, a review queue, and accountant exports.

If you track investment lots, market prices, or multiple currencies in text files under version control, stay with Beancount. If you run a single-company SaaS or service business in one two-decimal currency and want an AI agent to pull bank activity, hold unfamiliar rows for your review, reconcile statements, and export files for your CPA, Slashbooks is built for that workflow and can still write out a Beancount v2 snapshot anytime.

## At a glance

|  | Beancount | Slashbooks |
|---|---|---|
| Source of truth | One or more `.beancount` text files that you edit directly or generate with scripts. | A local company folder (or optional shared online server) holding the books, review queue, learned rules, source records, and hash-chained audit log. |
| Day-to-day workflow | Edit directives in an editor, run your own importers, and check with `bean-check` and `bean-query`. | Ask your coding agent in plain English (`/books-close`, `/books-review`, `/books-ask`, `/books-export`). The `books` engine does all arithmetic. |
| Bank and card intake | Bring your own Python importer scripts or community tools to convert CSV and OFX downloads into text entries. | Built-in connectors for BankSync feeds, Stripe, Mercury, and CSV, OFX, QFX, or QBO statements, with built-in checking-to-card transfer matching. |
| Review and audit trail | Diffs live in your version-control history alongside your text edits. | Unfamiliar payees wait in a review queue before posting. Posted entries change through linked reversals, recorded in a tamper-evident audit log. |
| Currencies and investments | Multiple currencies and commodities in one file, cost basis `{...}`, market prices `@`, lots, and custom plugins. | One two-decimal currency per company (USD by default, with zero conversion). No investment lots, cost basis, or market-price directives. |
| Business accrual and tax handoff | General double-entry primitives; you model schedules, aging, and tax mappings yourself. | Opt-in SaaS and service accrual (AR/AP aging, prepaid, deferred, and straight-line depreciation schedules) plus CPA workbooks and US federal tax-line trial balances. |

## Text file as source vs company folder with text export

In Beancount, the text file is the database. Every account opening, transaction, balance assertion, and metadata line lives in text you maintain, and tools parse that file fresh on each run.

Slashbooks keeps a structured company folder on your computer by default. Alongside the ledger entries, the folder tracks which bank feed or statement file delivered each row, which unfamiliar transactions are waiting in `review-queue/`, which counterparty rules you have confirmed, and which bank months have a saved statement reconciliation. When you want plain text for inspection, backup, or `bean-query`, run `books ledger snapshot` to render a deterministic Beancount v2 file:

```
$ books ledger snapshot --entity ~/Documents/books/maple-lane --output maple-lane.beancount
option "title" "Maple Lane Design"
option "operating_currency" "USD"
option "inferred_tolerance_default" "USD:0.005"

2025-01-01 open Assets:Bank:Checking USD
2025-01-01 open Equity:Opening-Balances USD
2025-01-01 open Expenses:Meals USD
2025-01-01 open Expenses:Rent USD
2025-01-01 open Expenses:Software USD
2025-01-01 open Income:Design USD
2025-01-01 open Liabilities:CreditCard USD

2025-01-03 * "Figma" "Design software, January"
  Liabilities:CreditCard  -15.00 USD
  Expenses:Software  15.00 USD

2025-01-12 * "Riverside Bakery" "Logo project, final invoice" #client
  Assets:Bank:Checking  2400.00 USD
  Income:Design  -2400.00 USD
```

Excerpt from the synthetic Maple Lane Design fixture rendered by Slashbooks 0.10.0, verified December 14, 2026. The exported file is a read-only copy; edits to it do not flow back into Slashbooks.

## Writing importer scripts vs running an agent workflow

Plain-text accounting shines when you enjoy owning your pipeline in code, writing custom rules for each bank CSV, and reviewing git diffs. For many technical founders, the friction starts six months later when a bank changes its CSV columns or three months of business card downloads pile up uncategorized.

Slashbooks ships the business bookkeeping pipeline around the ledger:

- **Built-in intake and deduplication.** Read bank feeds via BankSync, pull Stripe and Mercury activity, or import CSV, OFX, QFX, and QBO statement files. When a credit card bill is paid from checking, the engine matches the transfer candidates for confirmation so the payment is never counted twice.
- **Conservative review queue.** Known repeat vendors can post under rules you approved in cash books. Ambiguous or new payees wait in the queue with a proposed category and reason until you confirm or correct them.
- **Month-end readiness and CPA handoff.** `books coverage check` and `books readiness` verify every day of every bank and card account is covered and reconciled before `/books-export` produces the Excel workbook, CSV schedules, and [mapped federal tax trial balance](https://slashbooks.org/accountant-tax-handoff/).

## Which tool fits your books

### Choose Beancount if

- You want a plain-text file you hand-edit in your editor to remain the single source of truth.
- You track stock or crypto lots, cost basis (`{...}`), market prices (`@`), or multiple currencies.
- You keep personal or household finances across brokerage, retirement, and foreign accounts.
- You rely on Beancount plugins or custom directive pipelines.

### Choose Slashbooks if

- You run one SaaS or service company in one two-decimal currency (such as USD, EUR, GBP, or CAD).
- You want Claude Code, Codex, Claude Cowork, or another coding agent to run monthly closes while code checks the math.
- You need business accrual schedules (unpaid invoices and bills, prepaid expenses, deferred revenue, straight-line depreciation) tied to control accounts.
- You want a CPA Excel workbook and Schedule C, 1065, 1120-S, or 1120 trial balance at tax time.

## Moving a Beancount ledger into Slashbooks

Slashbooks includes a built-in importer (`books ledger migrate`) for a plain subset of Beancount v2. Your original Beancount file is never modified.

First check your file with `bean-check`, reserve a new company folder outside the Slashbooks repo (if `~/Documents/books/maple-lane` already exists, pick a different unused path so you never overwrite existing books), and initialize the company in the same terminal:

```
unset new_books dry_run_ok &&
  target_dir=~/Documents/books/maple-lane &&
  bean-check ~/main.beancount &&
  test -s ~/main.beancount &&
  mkdir -p "$(dirname "$target_dir")" &&
  mkdir "$target_dir" &&
  : > "$target_dir/books.beancount" &&
  books entity init "$target_dir" --name "Maple Lane Design" &&
  new_books="$target_dir"
```

New companies start in `USD`. If your Beancount file uses another supported two-decimal currency (such as `EUR`, `GBP`, or `CAD`), set and confirm that currency right after initialization, before copying your file or running the preview. Preview the change first (replace `EUR` with your three-letter code):

```
: "${new_books:?Reserve a new company folder first}" &&
  books entity set-currency "$new_books" --currency EUR
```

Review the JSON preview, then copy its `plan_hash` value in place of `PLAN_HASH` (and keep the same currency code) to confirm and apply the company currency:

```
: "${new_books:?Reserve a new company folder first}" &&
  books entity set-currency "$new_books" --currency EUR --apply --plan-hash PLAN_HASH
```

Next, copy your file to `books.beancount` inside the company folder and run the dry-run preview:

```
unset dry_run_ok &&
  : "${new_books:?Reserve a new company folder first}" &&
  cp ~/main.beancount "$new_books/books.beancount" &&
  test -s "$new_books/books.beancount" &&
  books ledger migrate --entity "$new_books" --dry-run &&
  dry_run_ok=1
```

Slashbooks never drops an unsupported line silently. If a file contains a directive or format it cannot read, the dry run exits without importing anything and names each line number:

- **Fixed automatically by flattening first:** `include` files, `plugin` output, the `txn` keyword flag, omitted last-posting amounts, four-space or tab posting indents, and comma-formatted numbers like `1,200.00`.
- **Requires a small manual edit:** `pad` directives (write as an explicit transaction), whole numbers without cents like `1200 USD` (write `1200.00 USD`), unquoted metadata values, posting flags like `! Expenses:Rent`, balance tolerances (`~`), and `close`, `price`, `note`, `event`, `document`, or `custom` lines.
- **Outside Slashbooks scope:** cost basis `{...}`, price conversions `@`, amounts with more than two decimal places, or a second currency in the same company.

If the dry run flags one of the flattenable forms above, stage and validate a nonempty flattened copy in a temporary folder before installing it at `"$new_books/books.beancount"` and rerunning the dry run:

```
unset dry_run_ok &&
  : "${new_books:?Reserve a new company folder first}" &&
  stage_dir=$(mktemp -d "$HOME/beancount-migration.XXXXXX") &&
  bean-query ~/main.beancount PRINT > "$stage_dir/flat.beancount" &&
  test -s "$stage_dir/flat.beancount" &&
  bean-check "$stage_dir/flat.beancount" &&
  mv "$stage_dir/flat.beancount" "$new_books/books.beancount" &&
  rmdir "$stage_dir" &&
  books ledger migrate --entity "$new_books" --dry-run &&
  dry_run_ok=1
```

Once the checked dry run succeeds and its printed account, entry, and posting counts match your ledger, run the final block in the same terminal. It can run only once per setup. Keep the folder unused until the import finishes. If the import stops, start again with a new folder.

```
test "${dry_run_ok:-}" = 1 &&
  import_dir="${new_books:?Reserve a new company folder first}" &&
  unset new_books dry_run_ok &&
  test -s "$import_dir/books.beancount" &&
  books ledger migrate --entity "$import_dir" --dry-run &&
  books ledger migrate --entity "$import_dir"
```

After importing, you can export a snapshot back out with `books ledger snapshot` and diff `bean-query` account totals against your original file to confirm every account matches to the cent. See the [step-by-step Beancount migration guide](https://github.com/giltotherescue/slashbooks/blob/main/docs/migrate-from-beancount.md) on GitHub, or compare with [hledger](https://slashbooks.org/vs-hledger/) and [QuickBooks](https://slashbooks.org/vs-quickbooks/).

Slashbooks is beta software under Apache-2.0. Review its output and keep an accountant in the loop before filing taxes.

- [Set up in your agent](https://slashbooks.org/setup/)
- [See a sample report](https://slashbooks.org/sample-report/)
