# Slashbooks

A bookkeeping engine your AI agent runs, with your books in files you own.

Slashbooks keeps the books for a small SaaS or service business. Your agent does the steps. Code does the math, so the same input always gives the same numbers. It is free and open source under Apache-2.0, and it is beta software.

[Setup guides](https://slashbooks.org/setup/) · [Sample report](https://slashbooks.org/sample-report/) · [How it works](https://slashbooks.org/how-it-works/) · [FAQ](https://slashbooks.org/faq/) · [Source on GitHub](https://github.com/giltotherescue/slashbooks)

## Three things to know

- **Code does the math.** The engine posts entries, checks balances, and builds reports. The AI agent runs the steps and explains the results. It never adds up your numbers.
- **Your books are files you own.** By default, each company gets its own folder on your computer. You can choose to link a folder to an optional online server. See the [privacy page](https://slashbooks.org/privacy/).
- **You review what is new.** Unfamiliar transactions wait for your answer. A log records every change to your books, and a change can be undone.

## Real output

This is the January 2025 profit and loss for Northstar Metrics LLC, a made-up demo company. Slashbooks 0.9.2 made it on December 4, 2026. Columns are narrowed to fit.

Command: `books report pnl --entity . --from 2025-01-01 --to 2025-01-31 --format text`

```
Profit and Loss  2025-01-01  through  2025-01-31
================================================
Accounting basis: cash

Money In
----------------------------------------
  Income › Consulting                 4,200.00
  Income › Subscriptions             18,420.00
  Total Revenue                      22,620.00

Money Out
----------------------------------------
  Expenses › Fees                        15.00
  Expenses › Hosting                    840.00
  Expenses › Meals                       42.80
  Expenses › Office                      73.44
  Expenses › Payment-Fees               534.18
  Expenses › Software                   558.99
  Expenses › Subcontractors           2,240.00
  Total Expenses                      4,304.41

----------------------------------------------
Net Income                           18,315.59
```

Software at 558.99 is six card charges: 144.00 + 96.00 + 180.00 + 48.00 + 54.99 + 36.00. Run the same report on a fresh copy of the demo company and you get the same numbers.

## Find your agent's setup guide

Each agent has its own setup guide. Not tested end to end yet. We checked install steps on a test computer. No agent has run the books from start to finish in a recorded test.

- Install as a plugin: [Claude Cowork](https://slashbooks.org/setup/claude-cowork/), [Claude Code](https://slashbooks.org/setup/claude-code/), [Codex](https://slashbooks.org/setup/codex/), [Antigravity](https://slashbooks.org/setup/antigravity/)
- Add the skills folder: [Windsurf (now Devin Desktop)](https://slashbooks.org/setup/windsurf/), [Cline](https://slashbooks.org/setup/cline/), [OpenCode](https://slashbooks.org/setup/opencode/), [Amp](https://slashbooks.org/setup/amp/), [Goose](https://slashbooks.org/setup/goose/), [OpenClaw](https://slashbooks.org/setup/openclaw/), [Hermes](https://slashbooks.org/setup/hermes/), [Kilo Code](https://slashbooks.org/setup/kilo-code/), [Qwen Code](https://slashbooks.org/setup/qwen-code/), [Crush](https://slashbooks.org/setup/crush/), [Zed](https://slashbooks.org/setup/zed/)
- Partial: [Gemini CLI](https://slashbooks.org/setup/gemini-cli/), [Grok Bot](https://slashbooks.org/setup/grok-bot/), [Dots](https://slashbooks.org/setup/dots/), [Aider](https://slashbooks.org/setup/aider/)
- Any other agent that can run commands can use the [books command line](https://slashbooks.org/setup/#cli).

## What it does

- **Bring in bank and card activity** from bank feeds through BankSync, Stripe, Mercury, or statement files (CSV, OFX, QFX, and QBO).
- **Sort and review transactions.** Repeat transactions get sorted for you. New or unclear ones wait in a review queue with the engine's best guess.
- **Check against your statements.** If a statement's closing balance differs from the books, the month is not marked ready.
- **Count a card payment once** when it shows up in both the bank file and the card file.
- **Bring over QuickBooks history.** Collect your QuickBooks Online reports, import the history, and compare the numbers before you rely on them. Bank rows that might be copies are held for you to decide.
- **Reports and answers:** profit and loss, balance sheet, cash flow, trial balance, general ledger, and account registers. Ask questions in plain English.
- **Hand off to your accountant** with the Excel workbook and CSV files, plus a trial balance grouped by tax form line.
- **Cash or accrual.** Cash is the default. Accrual tracks unpaid bills and invoices, prepaid costs, and depreciation.

## Is it for you?

It fits a straightforward SaaS or service business in one currency (USD by default). It also fits if you freelance, run a side business, or own a single-member LLC. Your accountant should review the books before tax filing.

It does not cover retail, ecommerce, inventory, job costing, more than one currency, payroll, filing taxes, sending invoices, moving money, or household budgets.

## Install

You need Python 3.11 or newer on your computer and one of these apps: Claude Cowork (in the Claude desktop app, on a paid Claude plan), Claude Code, or Codex.

Install the plugin once. Keep your books in a separate folder, such as `~/Documents/books/`, with one subfolder for each company. Other agents: see the [setup guides](https://slashbooks.org/setup/).

Claude Code:

```
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

Codex:

```
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

Claude Cowork: in the Claude desktop app, open the Cowork tab, then Customize, then Plugins. Click Add, then Add marketplace. Choose Add from a repository, type `giltotherescue/slashbooks`, and add it. Then find Slashbooks in the list and click Install.

To install from a copy on your computer (Claude Code or Codex), download it first:

```
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
```

Then add that folder as the marketplace. In Claude Code:

```
/plugin marketplace add ~/slashbooks
/plugin install slashbooks@slashbooks
```

Or in Codex:

```
codex plugin marketplace add ~/slashbooks
codex plugin add slashbooks@slashbooks
```

If Codex says `slashbooks` is already added from a different source, remove that entry, then run the two Codex lines again:

```
codex plugin marketplace remove slashbooks
```

The `books` command line installs from a copy of the source code into its own Python environment. Homebrew and some Linux Pythons refuse a plain `pip install`. On macOS or Linux:

```
python3 -c 'import os, sys
if sys.version_info < (3, 11):
    sys.exit("Python 3.11 or newer is needed")
if os.path.lexists(os.path.expanduser("~/.slashbooks/venv")):
    sys.exit("~/.slashbooks/venv already exists; reuse it or move it to a backup")' &&
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks &&
python3 -m venv ~/.slashbooks/venv &&
~/.slashbooks/venv/bin/python -m pip install -e ~/slashbooks'[xlsx]' &&
~/.slashbooks/venv/bin/books --help
```

The lines stop at the first error. If you already have a copy in `~/slashbooks`, leave out the `git clone` line. If `~/.slashbooks/venv` already exists, follow the [setup guide](https://slashbooks.org/setup/#cli) to reuse it or move it to a backup before retrying.

On Ubuntu or Debian, run `sudo apt install python3-venv` before these lines. Without it, the `python3 -m venv` line stops with an `ensurepip` error and leaves a half-made `~/.slashbooks/venv` folder. Move that folder to a backup, for example with `mv ~/.slashbooks/venv ~/.slashbooks/venv-backup`, and run the lines again without the `git clone` line.

## Try the demo company

Open your books folder in your agent and say "Let's setup the books for the demo company." It uses a made-up company and leaves three transactions for you to review, so you can try it before you connect real accounts.

One of them, from `books queue show --entity . --item demo-review-001`:

- Date: 2025-06-27
- Payee: North Pier Event Space
- Amount: 1,180.00
- Best guess: Meals
- Why it asks: "Could be a customer event or travel-related venue cost; owner should confirm."

The engine posts nothing for it until you answer.

[Watch the 73-second demo video](/video/slashbooks-demo.mp4) (MP4, no sound). It shows real terminal output for Northstar Metrics LLC, a made-up company: install, the demo books, three items waiting for review, and last year's profit and loss. The step where you ask your agent is a title card, not a recording of an agent.

## Common questions

### Does the AI do the math?

No. Code does the math. The Slashbooks engine posts entries, checks balances, and builds reports. The same entries always give the same totals. The AI agent runs the steps, suggests categories, and asks you about anything unclear.

New or unclear transactions wait for your answer. A log records every change to your books.

### What does it cost?

Slashbooks is free and open source under Apache-2.0. Your AI app and any data services you connect, such as a bank feed, have their own costs.

### Where do my books live?

By default, each company's books are files in a folder on your computer. You can choose to link a folder to an online server, and then the shared books live on that server. Your AI app and the connections you turn on see the data they need for their work. Read the [privacy page](https://slashbooks.org/privacy/).

### Which AI agents can use it?

Claude Cowork, Claude Code, Codex, and Antigravity install it as a plugin. Zed, Goose, and other agents read its skills folder. Any agent that can run commands can use the `books` command line. Each agent has its own [setup guide](https://slashbooks.org/setup/). No agent has run the books from start to finish in a recorded test yet.

### Can I hand my books to my accountant at year end?

Yes. Slashbooks exports the Excel workbook and CSV files accountants usually ask for. It can also export a trial balance grouped by tax form line. Your accountant still reviews the books, and we cannot promise they will sign off. Slashbooks is not tax advice.

### I already use QuickBooks. Can I bring my history over?

Yes, with some care. There is no one-click move. Bring over your QuickBooks history first and keep the same basis, cash or accrual. Match your opening balances. Then compare Slashbooks with your QuickBooks reports for the same months before you rely on it. The [QuickBooks page](https://slashbooks.org/vs-quickbooks/) explains the steps.

More answers: [FAQ](https://slashbooks.org/faq/)

## Links

- [How it works](https://slashbooks.org/how-it-works/)
- [Setup guides](https://slashbooks.org/setup/)
  - [Claude Cowork](https://slashbooks.org/setup/claude-cowork/)
  - [Claude Code](https://slashbooks.org/setup/claude-code/)
  - [Codex](https://slashbooks.org/setup/codex/)
  - [Antigravity](https://slashbooks.org/setup/antigravity/)
  - [Windsurf (now Devin Desktop)](https://slashbooks.org/setup/windsurf/)
  - [Cline](https://slashbooks.org/setup/cline/)
  - [OpenCode](https://slashbooks.org/setup/opencode/)
  - [Amp](https://slashbooks.org/setup/amp/)
  - [Goose](https://slashbooks.org/setup/goose/)
  - [OpenClaw](https://slashbooks.org/setup/openclaw/)
  - [Hermes](https://slashbooks.org/setup/hermes/)
  - [Kilo Code](https://slashbooks.org/setup/kilo-code/)
  - [Qwen Code](https://slashbooks.org/setup/qwen-code/)
  - [Crush](https://slashbooks.org/setup/crush/)
  - [Zed](https://slashbooks.org/setup/zed/)
  - [Gemini CLI](https://slashbooks.org/setup/gemini-cli/)
  - [Grok Bot](https://slashbooks.org/setup/grok-bot/)
  - [Dots](https://slashbooks.org/setup/dots/)
  - [Aider](https://slashbooks.org/setup/aider/)
- [Sample report](https://slashbooks.org/sample-report/)
- [FAQ](https://slashbooks.org/faq/)
- [How to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md)
- [Slashbooks vs QuickBooks](https://slashbooks.org/vs-quickbooks/)
- [Slashbooks vs outsourced bookkeeping](https://slashbooks.org/vs-bench/)
- [Source code on GitHub](https://github.com/giltotherescue/slashbooks)
- [Contact](https://slashbooks.org/contact/)
- [Privacy](https://slashbooks.org/privacy/)
- [Terms](https://slashbooks.org/terms/)
