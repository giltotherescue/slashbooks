# How do I switch from QuickBooks to a coding agent?

Keep QuickBooks open until the numbers match. Export your QuickBooks Online reports in your current accounting basis, lock your company currency, verify opening balances or staged history in Slashbooks, and run a historical comparison before closing new months.

There is no blind one-click migration, and Slashbooks never syncs back to QuickBooks. Instead, your AI agent uses deterministic `books qb` and `books backtest` commands to check that your opening balance sheet ties to the cent and to hold overlapping post-history bank rows inside a bounded automatic window: 3 calendar days after history ends for any amount, and up to 45 days for an exact-amount unmatched QuickBooks leg. Reconcile bank statements to catch late settlements clearing past 45 days, split or fee-adjusted payments after day 3, and pre-cutover checks clearing after an opening-balance start date.

## Pick your cutover route

|  | Opening-balance cutover | Staged history and backtest |
|---|---|---|
| Best when | You are starting a clean fiscal year (for example January 1) and keeping prior-year detail archived in QuickBooks exports. | You want prior QuickBooks journals in your Slashbooks company folder, or want to compare several past months side by side before cutting over. |
| Required exports (cash basis) | Chart of Accounts, cash-basis Trial Balance, and cash-basis Balance Sheet dated the day before your start date. | Collected via `/books-qbo-fetch`: complete Chart of Accounts, General Ledger reports with transaction IDs, opening and closing Trial Balance, Balance Sheet, and Profit and Loss. |
| Commands the agent runs | `books qb inventory`, then `books qb import-opening --dry-run` before importing one balanced opening entry. | `books qb sync-transactions` (preview first, then owner-approved apply) or `/books-backtest` (`books backtest run`). |
| Overlap protection | Refuses import if entries on or before cutover already exist; accounts open on the cutover date so earlier rows cannot auto-post, and statement `--boundary` or feed `--cutover-date` settings skip or hold pre-cutover rows for review. | Bank and card rows inside the history period, within 3 settlement days after it, or matching an exact-amount unmatched leg up to 45 days later wait in a buffer queue; reconcile statements for later or split settlements. |

## Route 1: Start from QuickBooks opening balances

For a single-currency cash-basis business starting on a clean boundary such as January 1, 2026, export three CSV or Excel reports from QuickBooks Online as of December 31, 2025: Chart of Accounts, Trial Balance (Cash basis), and Balance Sheet (Cash basis).

1. **Create the company folder and lock the home currency.** A bare `$` sign in a CSV does not distinguish USD from CAD or AUD. Confirm your three-letter currency code in QuickBooks first. An agent previews `books entity set-currency` and you approve the previewed change before previewing any balances.
2. **Check export readiness.** Drop the three files into `ingestion/quickbooks/` and run `books qb inventory ~/Documents/books/acme-co/ingestion/quickbooks --cutover 2026-01-01`. If a report was exported on the wrong date or wrong basis, the command marks it `[BLOCKED]` and tells you why.
3. **Preview, import, and tie out the balance sheet.** Run `books qb import-opening ... --dry-run` to confirm `"balanced": true` and verify every proposed posting shows your home currency. After importing, print the Slashbooks balance sheet on your start date and compare it directly with your QuickBooks export:

```
$ books report balance-sheet --entity ~/Documents/books/acme-co --as-of 2026-01-01 --format text
Balance Sheet  as of  2026-01-01
================================
Accounting basis: cash

Assets
----------------------------------------
  Assets › Bank › Checking-4512-1               20,000.00
  Assets › Bank › Savings-9873-1                 5,000.00
  Assets › Other › Prepaid-Expenses              1,200.00
  Total Assets                                  26,200.00

Liabilities
----------------------------------------
  Liabilities › CreditCard › Visa-Card-3301-2       2,000.00
  Total Liabilities                              2,000.00

Equity
----------------------------------------
  Equity › Opening-Balances                     24,200.00
  Net Income (current period)                        0.00
  Total Equity                                  24,200.00

--------------------------------------------------------
Total Assets                                    26,200.00
Total Liabilities And Equity                    26,200.00
```

Real output after running `books qb import-opening` on synthetic QuickBooks CSV fixtures for Acme Consulting LLC. Slashbooks 0.10.0, run on December 14, 2026.

If your existing books are on accrual basis, keep accrual at cutover. Accrual cutover requires a full trial balance, chart of accounts, matching balance sheet and fiscal profit and loss, plus open receivables, payables, and active recognition schedules; any unreconciled difference blocks activation. A midyear accrual opening preserves prior fiscal-year-to-date totals as one summary and labels that boundary rather than inventing earlier monthly lines.

## Route 2: Backtest history and guard against double-counted bank rows

Before cancelling QuickBooks, run `/books-backtest` over one or more closed months using your bank exports and QuickBooks reference reports. Slashbooks lists every account where totals match and separates real discrepancies from category judgment calls so you and your accountant can inspect the evidence first.

If you also import staged QuickBooks Online transaction history (`books qb sync-transactions`, currently USD), Slashbooks enforces strict tie-out controls before writing a single entry: opening trial balance plus general-ledger movement must equal the closing trial balance, income and expense movement must match the profit and loss, and fiscal year rollovers into Retained Earnings must match your `fiscal_year_start` setting.

Once QuickBooks history is recorded, live bank feeds often deliver transactions that QuickBooks already recorded days earlier (such as a check clearing weeks later or a card charge settling two days later). Slashbooks holds overlapping bank and card rows in a dedicated buffer (`books qb buffer-decisions`):

- **Inside the history window or 3 settlement days after it:** held automatically so split or combined settlements cannot slip through twice.
- **Up to 45 days after history end:** held whenever an unmatched QuickBooks bank or card leg on the same account has the exact same signed amount.
- **Outside the automatic window:** settlements clearing 46 or more days after history ends, and split, combined, or fee-adjusted payments clearing more than 3 days after history ends, follow normal intake; reconcile statements against your open QuickBooks items so late or split settlements are reviewed.
- **Reversible human decisions:** match a row to its QuickBooks leg (`history-match`), mark it already included in your starting balance (`in-opening`), mark a second feed or statement copy (`copy`), or release it as genuinely new (`release`).

## When to stay on QuickBooks

Keep QuickBooks if your company bills or holds balances in multiple currencies, tracks physical inventory or job costing, sends customer invoices or runs payroll directly inside QuickBooks screens every day, or works with an accounting firm that requires live QuickBooks Online login access rather than [Excel, CSV, and tax-line trial balance packages](https://slashbooks.org/accountant-tax-handoff/).

For a broader feature breakdown, read [Slashbooks vs QuickBooks](https://slashbooks.org/vs-quickbooks/), [Slashbooks vs outsourced bookkeeping](https://slashbooks.org/vs-bench/), or the [QuickBooks opening-balance guide on GitHub](https://github.com/giltotherescue/slashbooks/blob/main/docs/migrate-from-quickbooks.md).

Slashbooks is beta software. Keep your exported QuickBooks archives and have your accountant review your cutover balances before filing taxes.

- [Set up in your agent](https://slashbooks.org/setup/)
- [Compare with QuickBooks](https://slashbooks.org/vs-quickbooks/)
