# What do I hand my accountant at tax time without QuickBooks?

You send a checked Excel workbook and matching CSV schedules containing your financial statements, general ledger, bank reconciliations, 1099 vendor totals, and tie-out checks, backed by a daily source-coverage check and a draft trial balance mapped to US federal tax return lines.

Some accounting firms can work from reports if your books match your bank statements, they can trace entries back to those statements, and the amounts are grouped by tax return line. Other firms still require direct access to QuickBooks Online. Ask your accountant what they need before you switch. Slashbooks runs pre-handoff sanity checks first so open review items, missing statement months, or unreconciled accounts are caught before you send the package. Optionally, you and your accountant can also share the same books on an online server that runs the Slashbooks client.

## Step 1: Pre-export sanity and coverage checks

Before writing handoff files, `books coverage check`, `books readiness`, and `/books-export` verify the books across the period:

- **Complete calendar coverage.** Every bank and card account is checked month by month for missing days, statement overlaps, or closing-to-opening balance breaks between consecutive statements.
- **Clean reconciliations and empty queue.** Readiness confirms every expected account month is reconciled, and export sanity checks require clean, integrity-checked reconciliation records, zero staged uncategorized rows, and zero open review-queue items (unless you explicitly request a draft with `--override`).
- **Scope warnings.** If the company profile flags payroll or indirect tax (VAT, GST, HST, or sales tax), sanity checks warn when provider reports or jurisdiction notes are missing.

## Step 2: The accountant workbook and CSV package

When checks pass, Slashbooks generates portable CSV files alongside an Excel workbook (when the optional `xlsx` extra is installed; see a live draft on the [sample report page](https://slashbooks.org/sample-report/)):

- **Core financial statements:** Profit and Loss, Balance Sheet, Trial Balance, and General Ledger (which can be scoped to a requested month or quarter for larger books; print Cash Flow separately with `books report cashflow` when requested).
- **Review and tie-out tabs:** Summary metrics, formula tie-outs, a reconciliation and source-file index, filterable ledger and review sheets, and an optional tamper-evident audit-history sheet linking every entry to its source activity.
- **Accrual schedules (when accrual is enabled):** Receivables and payables aging by recorded due date (current, 1-30, 31-60, 61-90, and over 90 days), prepaid, deferred, and straight-line depreciation schedules, control-account reconciliations, and accounting coverage notes.

## Step 3: Tax-line trial balance and tax software imports

For US federal business returns, `books tax export` maps book accounts to tax year 2025 federal form lines for **Schedule C** (`schc`), **Form 1065** (`1065`), **Form 1120-S** (`1120s`), and **Form 1120** (`1120`), and saves any firm line overrides in the company folder for next year.

```
$ books tax export --entity ~/Documents/books/northstar-demo --year 2025 --form schc
```

| Line | Schedule C description | Book amount |
|---|---|---:|
| schc/I/1 | Gross receipts or sales | 368,290.00 |
| schc/II/11 | Contract labor | 64,380.00 |
| schc/II/18 | Office expense | 881.28 |
| schc/II/23 | Taxes and licenses | 1,200.00 |
| schc/II/24a | Travel | 2,681.10 |
| schc/II/24b | Deductible meals (full book amount) | 513.60 |
| schc/II/27b | Other expenses: Hosting, Payment Fees, Software, Fees | 26,288.19 |
| **Total** | **Net Schedule C book income before preparer adjustments** | **272,345.83** |

Draft return-line rows from `tax-line-summary-schc-2025-01-01_2025-12-31.csv` on the fictional Northstar Metrics LLC demo company. Slashbooks 0.10.0, run December 14, 2026.

| Preparer software | What `books tax export` writes | How the preparer uses it |
|---|---|---|
| Lacerte | `lacerte-tbu-*.csv` | Import via Lacerte Trial Balance Utility (account number, name, type `A/L/R/E`, and signed balance); assign fields with SmartMap. |
| UltraTax CS | `ultratax-tb-import-*.csv` | Import via Trial Balance Excel Import; save firm UltraTax codes once with `books tax set --ultratax-code` to reuse annually. |
| Drake Tax and ProConnect | `tax-line-summary-*.csv` and `tax-handoff-*.xlsx` | Key amounts from the form-line summary or paste into Drake's macro-enabled trial balance template. |

If your company keeps accrual books for management reporting and files taxes on the cash method, a person can record `books entity set-tax-method PATH --method cash --apply`. The tax export then derives a cash-method trial balance tied to the cent against your accrual books and adds **Tax Assumptions**, **Fixed Assets**, and **Deposits** worksheets listing every flag the preparer must review.

## What your tax preparer still decides

Every tax export begins with an explicit draft disclaimer. Slashbooks exports engine-computed book amounts and recorded facts; it never computes tax or gives tax advice. Your CPA or tax preparer still decides:

- Meals deduction limits (for example the 50% limit on line 24b), deductibility, and book-to-tax adjustments.
- Tax depreciation, placed-in-service dates, Section 179, bonus depreciation, and the de minimis safe harbor.
- Cash-method eligibility, the 12-month prepaid rule, and any Form 3115 or Section 481(a) method-change filing.
- State and local returns, Schedule K-1 partner or shareholder allocations, Forms 1125-A and 4562, and Schedule M-1/M-2/M-3 computations.

Share the [guide for accountants](https://github.com/giltotherescue/slashbooks/blob/main/docs/for-accountants.md) and [tax handoff specification](https://github.com/giltotherescue/slashbooks/blob/main/docs/tax-handoff.md) on GitHub with your CPA, or see [how to switch from QuickBooks](https://slashbooks.org/switch-from-quickbooks/) and [Slashbooks vs outsourced bookkeeping](https://slashbooks.org/vs-bench/).

Slashbooks is beta software. It is not tax, legal, or accounting advice, and we cannot promise a particular firm will sign off without adjustments. Test software imports on a small sample first.

- [Inspect the sample workbook](https://slashbooks.org/sample-report/)
- [Set up in your agent](https://slashbooks.org/setup/)
