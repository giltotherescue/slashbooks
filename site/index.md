# Slashbooks

Slashbooks is free, open-source bookkeeping that your AI agent runs and you control.

- **A deterministic engine does the math.** It imports transactions, posts entries, checks balances, and builds reports. The same records always give the same totals. The AI agent runs the steps and explains the results.
- **Your books are files you own.** By default, each company has its own folder on your computer. You can choose to link a folder to an optional online server. See the [privacy page](https://slashbooks.org/privacy/).
- **You review what is new.** Unfamiliar transactions wait for your decision, and a log records every change to your books.

Slashbooks is beta software under the Apache-2.0 license. It is not tax, legal, or accounting advice.

## Who it is for

Slashbooks keeps cash books, or opt-in accrual books, for a straightforward SaaS or service business with one company in one currency (USD by default).

It does not cover retail, ecommerce, inventory, job costing, multi-currency, payroll, filing taxes, sending invoices, or moving money. Your accountant still reviews the books.

## What you can do

- Start books for a company in an empty folder.
- Bring in activity from Stripe, Mercury, bank feeds, CSV files, or other documents your agent can read.
- Review unfamiliar transactions before they become trusted rules.
- Reconcile accounts, review each month, and close it when you are ready.
- Ask questions about your books and get reports.
- Compare with QuickBooks exports when you move your books.
- Export the Excel workbook and CSV files your accountant asks for.

## Install

The `/books` plugin works in Claude Cowork, Claude Code, and Codex. Other agents can use the `books` command line. Full steps are in the [setup guide](https://slashbooks.org/setup/).

You need Python 3.11 or newer on your computer and one of these apps: Claude Cowork (in the Claude desktop app, on a paid Claude plan), Claude Code, or Codex.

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

## Try the demo company

Open your books folder in your agent app and say "Let's setup the books for the demo company." It uses a made-up company, so you can try it before you connect real accounts.

## Links

- [Setup guide](https://slashbooks.org/setup/)
  - [Claude Cowork](https://slashbooks.org/setup/claude-cowork/)
  - [Claude Code](https://slashbooks.org/setup/claude-code/)
  - [Codex](https://slashbooks.org/setup/codex/)
  - [GitHub Copilot CLI](https://slashbooks.org/setup/copilot-cli/)
  - [Antigravity](https://slashbooks.org/setup/antigravity/)
  - [Cursor](https://slashbooks.org/setup/cursor/)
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
- [How to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md)
- [Sample books and reports for a demo company](https://slashbooks.org/sample-report/)
- [Slashbooks vs QuickBooks](https://slashbooks.org/vs-quickbooks/)
- [Slashbooks vs outsourced bookkeeping](https://slashbooks.org/vs-bench/)
- [Source code on GitHub](https://github.com/giltotherescue/slashbooks)
- [Contact](https://slashbooks.org/contact/)
- [Privacy](https://slashbooks.org/privacy/)
