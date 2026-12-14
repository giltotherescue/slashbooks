# How do I switch from QuickBooks to a coding agent?

Keep QuickBooks open until the numbers match. Export your QuickBooks Online reports on the same basis you use now, cash or accrual. Confirm your currency, check your starting balances or past transactions in Slashbooks, and compare past months before closing new ones.

Slashbooks checks report dates and basis and makes sure your opening entry balances, then you or your agent must tie each account to your QuickBooks Balance Sheet and resolve any differences before relying on the new books. The switch takes several steps, and Slashbooks never sends changes back to QuickBooks. If you import past transactions, Slashbooks holds bank and card activity for review during the imported dates and for 3 calendar days after the last date, for any amount. It also holds activity for up to 45 days after that date if it exactly matches an unmatched QuickBooks entry on the same account. Reconcile your statements to catch payments that clear after 45 days, split or fee-adjusted payments after day 3, and checks you wrote before your start date that clear later.

## Choose how to switch

|  | Start with opening balances | Bring over past transactions |
|---|---|---|
| Best when | You are starting a new fiscal year, such as January 1, and keeping details from past years in your QuickBooks exports. | You want past QuickBooks transactions in your Slashbooks company folder, or want to compare several past months side by side before you switch. |
| Required exports (cash basis) | Chart of Accounts, cash-basis Trial Balance, and cash-basis Balance Sheet dated the day before your start date. | Collected via `/books-qbo-fetch`: complete Chart of Accounts, General Ledger reports with transaction IDs, opening and closing Trial Balance, Balance Sheet, and Profit and Loss. |
| Commands the agent runs | `books qb inventory`, then `books qb import-opening --dry-run` before importing one balanced opening entry. | `books qb sync-transactions` (preview first, then import with your approval) or `/books-backtest` (`books backtest run`). |
| How it avoids counting activity twice | The import stops if the books already have entries on or before your start date. Accounts open on that date, so earlier activity cannot post automatically. For a January 1, 2026 start, map statements with `--boundary 2025-12-31 --side after` to skip earlier rows, or set `--cutover-date 2025-12-31` on a bank feed mapping to hold rows on or before December 31 for review. | Bank and card activity waits for review during the imported dates and for 3 calendar days after the last date. An exact match to an unmatched QuickBooks entry on the same account can be held for up to 45 days. Reconcile your statements for late or split payments. |

## Route 1: Start from QuickBooks opening balances

If you use cash accounting and one currency, export three CSV or Excel reports from QuickBooks Online dated the day before your start date. For example, use December 31, 2025, if you start on January 1, 2026. Get the Chart of Accounts, the cash-basis Trial Balance, and the cash-basis Balance Sheet.

1. **Create the company folder and set your home currency.** A plain `$` sign in a CSV could mean US, Canadian, or Australian dollars. Confirm your three-letter currency code in QuickBooks first. Have your agent preview `books entity set-currency`. Approve the currency change before your agent previews any balances.
2. **Check your exports.** Drop the three files into `ingestion/quickbooks/` and run `books qb inventory ~/Documents/books/acme-co/ingestion/quickbooks --cutover 2026-01-01`. If a report was exported on the wrong date or wrong basis, the command marks it `[BLOCKED]` and tells you why.
3. **Preview, import, and tie out the balance sheets.** Run `books qb import-opening ... --dry-run` to confirm `"balanced": true` and check that every entry in the preview uses your home currency. After importing, print the Slashbooks balance sheet on your start date, tie each account and total to your QuickBooks Balance Sheet, and resolve any differences before relying on the new books:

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

If you use accrual accounting, keep it when you switch. You need a full trial balance, chart of accounts, matching balance sheet and profit and loss for the fiscal year, plus unpaid invoices, unpaid bills, and any active schedules for recording income or expenses over time. Fix any differences before you switch. If you start midyear, the opening balances include one labeled summary for the part of the fiscal year before your start date.

## Route 2: Compare past months and check for double counting

Before cancelling QuickBooks, use `/books-backtest` to compare one or more closed months. Use your bank exports and QuickBooks reports. Slashbooks shows which accounts match and separates differences in the numbers from choices about which category to use.

You can also import past QuickBooks Online transactions with `books qb sync-transactions` if your books use USD. Before adding any entries, Slashbooks adds the transactions to the starting trial balance and checks that the result matches the ending trial balance. It checks income and expenses against the profit and loss report. It also checks that amounts move into Retained Earnings at the right time based on your `fiscal_year_start` setting.

After the import, your bank feed may send activity you already recorded in QuickBooks, such as a check that took weeks to clear. Use `books qb buffer-decisions` to review the activity Slashbooks holds.

- **During the imported dates and the next 3 calendar days.** Slashbooks holds all bank and card activity, even if a payment was split or several payments were combined.
- **Up to 45 days after the last imported date.** Slashbooks holds a bank or card item if a QuickBooks entry on the same account is still unmatched and has the same amount and direction (money in or money out).
- **What to check on your statements.** Payments that clear 46 days or more after the last imported date go through the usual checks. After day 3, so do split payments, combined payments, and payments whose amounts changed because of fees, unless they meet the exact match rule. Reconcile your bank and card statements against QuickBooks items that had yet to clear. If you started with opening balances, check for older checks that clear after your start date.
- **Decide what happened to each held item.** Use `history-match` for an item that matches an entry in your QuickBooks history, `in-opening` for one already counted in your starting balance, `copy` for a second copy from a bank feed or statement, or `release` to let a new item go through the usual checks. You can undo these decisions.

## When to stay on QuickBooks

Keep QuickBooks if your company bills or holds balances in multiple currencies, tracks physical inventory or job costing, sends customer invoices or runs payroll directly inside QuickBooks screens every day, or works with an accounting firm that requires live QuickBooks Online access. Ask your firm if it can use the [reports you can send from Slashbooks](https://slashbooks.org/accountant-tax-handoff/).

For a broader feature breakdown, read [Slashbooks vs QuickBooks](https://slashbooks.org/vs-quickbooks/), [Slashbooks vs outsourced bookkeeping](https://slashbooks.org/vs-bench/), or the [QuickBooks opening-balance guide on GitHub](https://github.com/giltotherescue/slashbooks/blob/main/docs/migrate-from-quickbooks.md).

Slashbooks is beta software. Keep your QuickBooks exports and have your accountant review your balances from the switch before filing taxes.

- [Set up in your agent](https://slashbooks.org/setup/)
- [Compare with QuickBooks](https://slashbooks.org/vs-quickbooks/)
