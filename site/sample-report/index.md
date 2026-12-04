# Sample report: the Northstar demo company

This is what the Slashbooks engine makes. Northstar Metrics LLC is a made-up company with a year of sample activity. You do not need to install anything to read it.

**Short preview.** This page shows one report: the 2025 profit and loss. Make the demo company yourself to see the balance sheet, the trial balance, every input line, and the accountant workbook.

## Profit and loss, 2025

Command: `books report pnl --entity . --from 2025-01-01 --to 2025-12-31 --format text`

```
Profit and Loss  2025-01-01  through  2025-12-31
================================================
Accounting basis: cash

Money In
----------------------------------------
  Income › Consulting                 46,900.00
  Income › Subscriptions             321,390.00
  Total Revenue                      368,290.00

Money Out
----------------------------------------
  Expenses › Fees                        180.00
  Expenses › Hosting                  10,080.00
  Expenses › Meals                       513.60
  Expenses › Office                      881.28
  Expenses › Payment-Fees              9,320.31
  Expenses › Software                  6,707.88
  Expenses › Subcontractors           64,380.00
  Expenses › Taxes                     1,200.00
  Expenses › Travel                    2,681.10
  Total Expenses                      95,944.17

----------------------------------------------
Net Income                           272,345.83
```

Made up. Slashbooks 0.9.2, run on December 4, 2026, from a fresh `books demo init`. Columns narrowed to fit.

## How this was made

We made a fresh demo company and ran one report. Nothing was edited by hand. Three demo transactions still wait for the owner's answer, so they are not in these totals. Run it again on another fresh copy and you get the same numbers.

```
books demo init ~/Documents/books/northstar-demo
cd ~/Documents/books/northstar-demo
books report pnl --entity . --from 2025-01-01 --to 2025-12-31 --format text
```

The demo covers last year in full and this year so far. If your year is not 2026, use last year's dates. See [how one line traces back to its card charges](https://slashbooks.org/how-it-works/#trace).

## Try it yourself

Install Slashbooks in your agent with a [setup guide](https://slashbooks.org/setup/). Then open a books folder and say "Let's setup the books for the demo company."
