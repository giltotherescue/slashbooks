# How Slashbooks works

Slashbooks has three parts. Your AI agent talks with you. The engine does the accounting. Your books folder holds the result.

## The three parts

- **The engine.** A program called `books` that runs on your computer. It imports activity, posts entries, checks balances, and builds reports. It does not call any AI model. The same input always gives the same numbers.
- **Your books folder.** One folder for each company, such as `~/Documents/books/acme-co/`. It holds the company's settings, books, source documents, review queue, and reports. You own it and choose how to back it up.
- **Your AI agent.** Claude Code, Codex, or another agent from the [setup guides](https://slashbooks.org/setup/). You talk to it in plain words. It reads the Slashbooks skills, runs the engine for you, and asks you about anything unclear. The skills tell it what to run. They never do the math themselves.

## A month in the books

A month can start with one sentence, such as "close last month" or "do my books here." You can also type `/books`. The agent checks the folder, picks the right step, and stops when it needs you.

1. **Bring in activity.** Bank and card lines come from a bank feed through BankSync, from Stripe or Mercury, or from statement files (CSV, OFX, QFX, and QBO).
2. **Sort and review.** Repeat transactions get sorted by rules the books have learned. New or unclear ones go to a review queue with the engine's best guess and its reason.
3. **Reconcile.** The engine compares each account with its statement or bank balance. A difference keeps the month from being marked ready.
4. **Check the month.** The agent tells you what still needs attention, such as missing statements or open questions.
5. **Close.** Closing a month is its own step. A scheduled run can prepare the month, and you decide when to close it.
6. **Hand off.** Export the Excel workbook and CSV files for your accountant. Export needs a saved reconciliation for each bank account.

## From bank lines to a report

Here is real output from the demo company, Northstar Metrics LLC. It is made up. In January 2025, the profit and loss shows Software at 558.99:

```
Expenses › Software                   558.99
```

Ask your agent "Which charges make up Software in January?" and it shows the account register, with the six card charges behind that line:

```
Register: Expenses:Software
2025-01-06  Google Workspace  144.00   144.00
2025-01-07  GitHub             96.00   240.00
2025-01-09  Figma             180.00   420.00
2025-01-10  Notion             48.00   468.00
2025-01-11  Zoom               54.99   522.99
2025-01-21  Coda               36.00   558.99
Closing balance USD: 558.99
```

The full register also names the card each charge came from. To see it yourself, [add Slashbooks to your agent](https://slashbooks.org/setup/), ask for the demo company, and ask the same question. The exact commands are in [For agents and developers](#for-agents-and-developers).

The demo covers last year in full and this year so far. These numbers came from Slashbooks 0.9.2 on December 4, 2026. If your year is not 2026, ask about January of last year instead.

## Same input, same numbers

We built two fresh demo companies and ran the 2025 profit and loss on each. The two reports matched byte for byte. That is the point of the engine. Your agent's wording can change from one chat to the next. The numbers do not.

## What the engine checks

- **Statement balances.** A statement's closing balance is compared with the books. If they differ, the month is not ready.
- **Card payments.** A payment from checking to a card shows up in both files. The engine finds the matching row so the payment is in the books one time.
- **Possible copies.** When a bank row might repeat one already in your QuickBooks history, it is held for you to decide. You can undo that decision.
- **A record of every change.** A log records each change to your books. A posted entry is undone with a reversal, so the history stays readable.
- **People decide settings.** An agent can preview the currency, the cash or accrual view, the fiscal year, and tax settings. A person applies them.

## Bringing over QuickBooks

The agent can help you collect the QuickBooks Online reports a move needs and check that they are complete. Slashbooks imports your history and opening balances. Then compare its reports with QuickBooks for the same months and the same basis before you rely on them. Slashbooks does not sync back to QuickBooks. The [QuickBooks page](https://slashbooks.org/vs-quickbooks/) has the steps.

## Cash or accrual

Cash books are the default. Accrual books are opt-in, for one company in one currency, for a services or SaaS business. They track unpaid bills and invoices, spread prepaid costs and customer prepayments over time, and record straight-line depreciation. A cash company can turn accrual on later from a date and keep its cash history. Have your accountant review accrual work.

## Where your books live

By default, your books are files on your computer. You can choose to link a company folder to an online server so you and your accountant share the same books. Then those books live on that server. See the [privacy page](https://slashbooks.org/privacy/).

## What Slashbooks does not do

It does not run payroll, file taxes, send invoices, or move money. It does not handle inventory, job costing, or more than one currency. It is beta software, and it is not tax, legal, or accounting advice. Your accountant still reviews the books.

## Read more on GitHub

- [How to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md): setup, the monthly close, questions, and tax time.
- [Accounting philosophy](https://github.com/giltotherescue/slashbooks/blob/main/docs/philosophy.md)
- [For accountants](https://github.com/giltotherescue/slashbooks/blob/main/docs/for-accountants.md)
- [Connectors](https://github.com/giltotherescue/slashbooks/blob/main/docs/connectors.md) and [file imports](https://github.com/giltotherescue/slashbooks/blob/main/docs/imports.md)
- [Accrual books](https://github.com/giltotherescue/slashbooks/blob/main/docs/accrual.md) and [a tested request for each accrual pattern](https://github.com/giltotherescue/slashbooks/blob/main/docs/accrual-recipes.md)
- [Tax handoff](https://github.com/giltotherescue/slashbooks/blob/main/docs/tax-handoff.md)
- [Local books and online books](https://github.com/giltotherescue/slashbooks/blob/main/docs/cloud.md)

## For agents and developers

To get the same output from a terminal, install the [books command](https://slashbooks.org/setup/#cli) and run:

```
books demo init ~/Documents/books/northstar-demo
cd ~/Documents/books/northstar-demo
books report pnl --entity . --from 2025-01-01 --to 2025-01-31 --format text
books report register --entity . --account Expenses:Software --from 2025-01-01 --to 2025-01-31 --format text
```

If your year is not 2026, use last year's dates. `books demo init` refuses a folder that already exists, so pick a new folder name if you have run it before.
