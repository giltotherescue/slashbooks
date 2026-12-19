# Sample books for a made-up company

Northstar Metrics LLC is a fictional software company that comes with Slashbooks as a demo. This page shows its bank and card lines for 2025 and the reports Slashbooks made from them. You do not need to install anything to look.

Code does the math, so the same input always gives the same numbers. When you use Slashbooks for your own company, your books stay in files on your own computer by default.

- Company: Northstar Metrics LLC, fictional
- Period: January 1 to December 31, 2025
- Basis: Cash
<!-- sample:made-with -->
- Version: Slashbooks 0.9.2
- Demo dated: December 4, 2026
<!-- /sample:made-with -->

Web page: https://slashbooks.org/sample-report/

## From bank lines to reports

The input table is January 2025 as it came from the bank and the card, with the account each line was posted to. The profit and loss covers the whole year. Lines that need a person stay out of the reports until someone decides.

### Input: January 2025

<!-- sample:input -->
| Date | Line | Account | Posted to | Amount |
| --- | --- | --- | --- | ---: |
| 2025-01-01 | Owner Contribution | Operating Checking | Equity › Owner-Contributions | 25,000.00 |
| 2025-01-03 | Stripe Payout Jan | Operating Checking | Income › Subscriptions | 18,420.00 |
| 2025-01-03 | Stripe Fees Jan | Operating Checking | Expenses › Payment-Fees | -534.18 |
| 2025-01-05 | AWS | Operating Checking | Expenses › Hosting | -840.00 |
| 2025-01-06 | Google Workspace | Business Card | Expenses › Software | -144.00 |
| 2025-01-07 | GitHub | Business Card | Expenses › Software | -96.00 |
| 2025-01-09 | Figma | Business Card | Expenses › Software | -180.00 |
| 2025-01-10 | Notion | Business Card | Expenses › Software | -48.00 |
| 2025-01-11 | Zoom | Business Card | Expenses › Software | -54.99 |
| 2025-01-14 | Contractor - Maya Chen | Operating Checking | Expenses › Subcontractors | -2,240.00 |
| 2025-01-16 | Blue Bottle Coffee | Business Card | Expenses › Meals | -42.80 |
| 2025-01-18 | Office Depot | Business Card | Expenses › Office | -73.44 |
| 2025-01-20 | Brightlane Studios | Operating Checking | Income › Consulting | 4,200.00 |
| 2025-01-21 | Coda | Business Card | Expenses › Software | -36.00 |
| 2025-01-24 | Mercury Bank Fee | Operating Checking | Expenses › Fees | -15.00 |
| 2025-01-25 | Owner Draw | Operating Checking | Equity › Owner-Draws | -3,500.00 |
<!-- /sample:input -->

The other eleven months follow the same pattern. [Download every input line](https://slashbooks.org/sample-report/files/demo-transactions.csv) (CSV).

### Output: profit and loss, 2025

<!-- sample:pnl -->
| Account | Amount |
| --- | ---: |
| **Money In** |  |
| Income › Consulting | 46,900.00 |
| Income › Subscriptions | 321,390.00 |
| **Total Revenue** | **368,290.00** |
| **Money Out** |  |
| Expenses › Fees | 180.00 |
| Expenses › Hosting | 10,080.00 |
| Expenses › Meals | 513.60 |
| Expenses › Office | 881.28 |
| Expenses › Payment-Fees | 9,320.31 |
| Expenses › Software | 6,707.88 |
| Expenses › Subcontractors | 64,380.00 |
| Expenses › Taxes | 1,200.00 |
| Expenses › Travel | 2,681.10 |
| **Total Expenses** | **95,944.17** |
| **Net Income** | **272,345.83** |
<!-- /sample:pnl -->

<!-- sample:trace -->
Follow one number. In January, six lines were posted to Expenses › Software: Google Workspace 144.00, GitHub 96.00, Figma 180.00, Notion 48.00, Zoom 54.99 and Coda 36.00. Together they make 558.99, the January figure Slashbooks reports for that account. The same lines repeat every month, so the year comes to **6,707.88**, the number in the profit and loss above.
<!-- /sample:trace -->

### Balance sheet, December 31, 2025

<!-- sample:balance-sheet -->
| Account | Amount |
| --- | ---: |
| **Assets** |  |
| Assets › Bank › Operating-Checking | 266,129.69 |
| **Total Assets** | **266,129.69** |
| **Liabilities** |  |
| Liabilities › CreditCard › Business-Card | 10,783.86 |
| **Total Liabilities** | **10,783.86** |
| **Equity** |  |
| Equity › Owner-Contributions | 25,000.00 |
| Equity › Owner-Draws | -42,000.00 |
| Net Income (current period) | 272,345.83 |
| **Total Equity** | **255,345.83** |
| **Total Liabilities And Equity** | **266,129.69** |
<!-- /sample:balance-sheet -->

### Trial balance, December 31, 2025

<!-- sample:trial-balance -->
| Account | Debit | Credit |
| --- | ---: | ---: |
| Assets › Bank › Operating-Checking | 266,129.69 |  |
| Equity › Owner-Contributions |  | 25,000.00 |
| Equity › Owner-Draws | 42,000.00 |  |
| Expenses › Fees | 180.00 |  |
| Expenses › Hosting | 10,080.00 |  |
| Expenses › Meals | 513.60 |  |
| Expenses › Office | 881.28 |  |
| Expenses › Payment-Fees | 9,320.31 |  |
| Expenses › Software | 6,707.88 |  |
| Expenses › Subcontractors | 64,380.00 |  |
| Expenses › Taxes | 1,200.00 |  |
| Expenses › Travel | 2,681.10 |  |
| Income › Consulting |  | 46,900.00 |
| Income › Subscriptions |  | 321,390.00 |
| Liabilities › CreditCard › Business-Card |  | 10,783.86 |
| Totals | 404,073.86 | 404,073.86 |
<!-- /sample:trial-balance -->

Debit and credit totals match to the cent.

## The accountant workbook

The workbook is the file you give your accountant at year end. It has the reports above, the full general ledger, and a sheet of checks. The three statements above and the Checks sheet below come from it.

Slashbooks would not make the final workbook for Northstar at first. Three lines were still waiting for a person, and no account had been matched to a bank statement. This is what it said:

<!-- sample:refusal -->
```text
Error: Sanity checks have failures. Fix them before generating the export, or run with --override to proceed anyway.
  [FAIL] queue_empty: There are 3 item(s) waiting for review in the queue. Review and confirm all items before generating the final export, or use --override to proceed anyway.
  [FAIL] reconciliation_clean: No reconciliation records were found. Reconcile each source account before generating the final export.
```
<!-- /sample:refusal -->

We made this copy anyway with the `--override` option, so you can see a full workbook. Slashbooks writes that choice into the workbook, where your accountant will see it. The cover sheet lists what did not pass:

<!-- sample:cover -->
- `yoy_pnl_variance` [WARN] No prior-year P&L transaction history is available in Slashbooks for year-over-year comparison. QuickBooks reference exports or opening balance snapshots may still exist, but this check only compares Slashbooks ledger activity.
- `queue_empty` [FAIL] There are 3 item(s) waiting for review in the queue. Review and confirm all items before generating the final export, or use --override to proceed anyway.
- `reconciliation_clean` [FAIL] No reconciliation records were found. Reconcile each source account before generating the final export.
- `Note` This export was generated with --override. One or more sanity checks did not pass. Review the checks above before delivering.
<!-- /sample:cover -->

The Checks sheet tests that the books add up:

<!-- sample:checks -->
| Check | Difference or count | Result |
| --- | --- | --- |
| Trial balance debits equal credits | 0.00 | PASS |
| Balance sheet balances | 0.00 | PASS |
| P&L net income agrees to balance sheet net-income movement | 0.00 | PASS |
| Open question count | 0 | PASS |
| Open reconciliation item count | 1 | REVIEW |
| 1099 candidate count | 0 | PASS |
<!-- /sample:checks -->

Open questions are a separate list of notes for your accountant, and Northstar has none. The three review lines are counted on the cover sheet above, where that check failed. REVIEW on the reconciliation row means nobody has entered a bank statement balance to compare with. In real books you would enter the balance from your statement. The final workbook waits for that step and for the three open lines.

### Download the files

The same workbook and its sheets as CSV files. The time on the cover sheet changes each time the workbook is made. The numbers do not.

<!-- sample:downloads -->
- [Accountant workbook (Excel, 12 sheets)](https://slashbooks.org/sample-report/files/accountant-export-2025-01-01_2025-12-31.xlsx) (accountant-export-2025-01-01_2025-12-31.xlsx, 39 KB)
- [Profit and loss](https://slashbooks.org/sample-report/files/csv/P-and-L.csv) (P-and-L.csv, 499 bytes)
- [Balance sheet](https://slashbooks.org/sample-report/files/csv/Balance-Sheet.csv) (Balance-Sheet.csv, 453 bytes)
- [Trial balance](https://slashbooks.org/sample-report/files/csv/Trial-Balance.csv) (Trial-Balance.csv, 587 bytes)
- [General ledger, every posted line](https://slashbooks.org/sample-report/files/csv/General-Ledger.csv) (General-Ledger.csv, 46 KB)
- [Checks](https://slashbooks.org/sample-report/files/csv/Checks.csv) (Checks.csv, 270 bytes)
- [Cover, with the override note](https://slashbooks.org/sample-report/files/csv/Cover.csv) (Cover.csv, 2 KB)
- [Summary](https://slashbooks.org/sample-report/files/csv/Summary.csv) (Summary.csv, 717 bytes)
- [Reconciliations](https://slashbooks.org/sample-report/files/csv/Reconciliations.csv) (Reconciliations.csv, 160 bytes)
- [Source index](https://slashbooks.org/sample-report/files/csv/Source-Index.csv) (Source-Index.csv, 167 bytes)
- [Vendor 1099](https://slashbooks.org/sample-report/files/csv/Vendor-1099.csv) (Vendor-1099.csv, 146 bytes)
- [Adjustment log](https://slashbooks.org/sample-report/files/csv/Adjustment-Log.csv) (Adjustment-Log.csv, 223 bytes)
- [Open questions](https://slashbooks.org/sample-report/files/csv/Open-Questions.csv) (Open-Questions.csv, 146 bytes)
- [All input lines, 2025 and 2026 to date](https://slashbooks.org/sample-report/files/demo-transactions.csv) (demo-transactions.csv, 26 KB)
<!-- /sample:downloads -->

## What waits for a person

Slashbooks found three lines it could not place with confidence, two from 2025 and one from 2026. For each one it wrote down a best guess and the reason it was unsure, then stopped. These lines stay out of the reports until you confirm or change them.

<!-- sample:review -->
| Date | Line | Amount | Best guess | Why it waits |
| --- | --- | ---: | --- | --- |
| 2025-06-27 | North Pier Event Space | -1,180.00 | Expenses › Meals | Could be a customer event or travel-related venue cost; owner should confirm. |
| 2025-09-28 | Wire Transfer - Aster Labs | 2,800.00 | Income › Consulting | Incoming wire looks like project revenue, but the payer is new in the demo books. |
| 2026-03-19 | LumenForge AI | -249.00 | Expenses › Software | Unfamiliar AI tool subscription; owner should confirm whether it is software or a personal charge. |
<!-- /sample:review -->

When you confirm a line or pick a different account, Slashbooks posts it there, and the reports include it from then on.

## Same input, same numbers

Code does the math, so you can check this page yourself. Build the demo twice with the same date as this page, run the 2025 profit and loss in each, and compare. The two reports match line for line, and both match the profit and loss above. The exact commands are in [For agents and developers](#for-agents-and-developers).

This page is checked the same way. Each time the code changes, a test builds the demo from scratch and compares every report and CSV file with the files here. Only the time line on the cover sheet is allowed to differ.

## Try it on your computer

The demo company makes these same books on your own machine. In Claude Code, add the plugin with these two lines, one at a time:

```text
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

Start a new session, open a folder for your books, and say:

> Let's setup the books for the demo company.

The agent shows the setup answers for the made-up company and asks you to confirm them. Then it makes the books in a new folder. Ask "What needs my review?" and it shows the three lines from this page, each with its best guess and reason.

Steps for Claude Cowork, Codex, and other agents are in the [setup guides](https://slashbooks.org/setup/).

The demo covers last year in full plus this year so far, with the same amounts each year. Its full-year totals will match this page.

## What the checks can tell you

A PASS means the numbers balance. Debits equal credits, the balance sheet adds up, and the profit and loss agrees with it. A PASS does not tell you that every line is in the right category. A wrong category can still balance.

That is why Slashbooks stops and asks about unclear lines, and why your accountant should still review the books before anything is filed.

- [Install Slashbooks](https://slashbooks.org/#install)
- [Read the code on GitHub](https://github.com/giltotherescue/slashbooks)

## How this page was made

- The demo company comes from `books demo init`, dated December 4, 2026, with the Slashbooks version shown at the top.
- The reports come from `books report`, and the workbook and CSV files come from `books export`, run first without and then with `--override`.
- A script in the repository runs those commands and fills in the tables. You can read [the script](https://github.com/giltotherescue/slashbooks/blob/main/scripts/build-northstar-sample), [the demo company's source](https://github.com/giltotherescue/slashbooks/blob/main/src/bookkeeping/demo.py), and [every file it made](https://github.com/giltotherescue/slashbooks/tree/main/examples/northstar-sample).

## For agents and developers

### Check the numbers yourself

Build the demo in two new folders with the same date as this page, run the 2025 profit and loss in each, and compare. `diff` prints nothing because the two reports match line for line.

```sh
books demo init ~/Documents/books/northstar-a --as-of 2026-12-04
books demo init ~/Documents/books/northstar-b --as-of 2026-12-04
books report pnl --entity ~/Documents/books/northstar-a --from 2025-01-01 --to 2025-12-31 --format text > a.txt
books report pnl --entity ~/Documents/books/northstar-b --from 2025-01-01 --to 2025-12-31 --format text > b.txt
diff a.txt b.txt
```

The `--as-of` date fixes the demo to the same days as this page; without it, the demo follows today's date. The option is newer than version 0.9.2, so if `books demo init --help` does not list it, use the latest code from GitHub.

### Make the demo from a terminal

If you set up the [books command](https://slashbooks.org/setup/#cli) in a terminal, you can make the demo with:

```sh
books demo init ~/Documents/books/northstar-demo
cd ~/Documents/books/northstar-demo
books queue list --entity .
```

Slashbooks is beta software. Not tax, legal, or accounting advice. Northstar Metrics LLC and every name and number on this page are made up.
