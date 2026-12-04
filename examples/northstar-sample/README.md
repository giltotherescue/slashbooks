# Northstar Metrics sample books

Real Slashbooks output for Northstar Metrics LLC, the fictional demo company
that `books demo init` creates. Every name and number here is made up. The web
version is at <https://slashbooks.org/sample-report/>.

| Folder | What it holds |
|---|---|
| `input/demo-transactions.csv` | Every bank and card line the demo feeds in (2025 plus 2026 through December 4) |
| `reports/` | The 2025 profit and loss, balance sheet and trial balance, as `books report ... --format text` prints them |
| `review-queue/` | The three lines the demo leaves for a person, and `books queue list` output |
| `export/export-refused.txt` | What `books export` says before review and reconciliation are done |
| `export/accountant-export-2025-01-01_2025-12-31.xlsx` | The accountant workbook, made with `--override` |
| `export/csv/` | The same workbook as 12 CSV files |

## How the workbook was made

`books export` refuses the final workbook while review items are open and no
account has been reconciled. The sample keeps that refusal in
`export/export-refused.txt`, then runs the export again with `--override` so
there is a full workbook to look at. The override is recorded on the Cover
sheet and in `Summary.csv` (`Package status,OVERRIDE`). This is a draft for
looking at, not a finished year-end package.

The Cover sheet's `Generated` time changes on every run. Everything else is the
same each time.

## Rebuild

From a checkout, with a Python 3.11 or newer that has XlsxWriter (see
`books xlsx-status`):

```sh
python3 scripts/build-northstar-sample
```

The script runs `books demo init --as-of 2026-12-04` in a temporary folder,
runs the reports and the export, copies the results here and into
`site/sample-report/files/`, and refills the tables in
`site/sample-report/index.html` and `index.md`. It writes nothing into the
temporary company after that, and it deletes the company when it is done.

`python3 scripts/build-northstar-sample --check` rebuilds in a temporary folder
and fails if anything here or on the page no longer matches. The unit tests run
it.
