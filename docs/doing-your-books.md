# How to do your books with Slashbooks

This guide is for a founder, owner, or operator who keeps the books for one
small company. You talk to your AI agent in plain words. The agent runs the
Slashbooks engine, and code does the math, so the same input always gives the
same numbers. Your books are files in a folder on your own computer.

Cash books are the default. Accrual books are also available for a single
services or SaaS company. They separate income and expenses from the payments,
and they track what customers owe, unpaid costs, and amounts paid in advance. A
cash company can turn accrual on later from a date and keep its cash history.
Each company keeps its books in one currency, USD by default; see
[company currency](company-currency.md).
The [accrual task guide](accrual.md) explains what to ask your agent and what the
result should show. Developers can use the [supporting document reference](accrual-intake.md), and
[accrual recipes](accrual-recipes.md) has a tested request for each pattern.

Slashbooks works best when each company has its own folder, bank and card data
comes from BankSync or known CSV exports, and you review unfamiliar transactions
before they become trusted rules.

## What to ask your agent

Open your agent in your books folder and say what you want. Here are the
requests you will use most.

- **"Set up my books."** The agent asks about your business one question at a
  time. Then it shows your answers and creates a new company folder. Shortcut:
  `/books-onboard`.
- **"Check my setup."** The agent looks over your settings, account mappings,
  and close readiness. It lists anything that needs attention before you rely
  on the numbers. Shortcut: `/books-checkup`.
- **"Close last month."** The agent pulls in new transactions, sorts the ones it
  knows, and asks you about the rest. Then it checks balances and gives you a
  short summary. Shortcut: `/books-close`.
- **"What needs my review?"** The agent shows each waiting transaction with the
  engine's best guess and why it asks. You confirm it or pick another account.
  Shortcut: `/books-review`.
- **"Show me last year's profit."** The agent asks the engine for the report
  and answers in plain words. Shortcut: `/books-ask`.
- **"Get my books ready for my accountant."** The agent runs the export checks.
  If they pass, it makes CSV files and, when the Excel add-on is installed, the Excel workbook.
  Shortcut: `/books-export`.

**Your routine, in short:** set up once, close each month, ask questions
anytime, and export at tax time. The rest of this guide explains each step.

## One-time setup

Make a parent folder for your company books, such as `~/Documents/books`. Each
company gets its own folder inside it, such as `~/Documents/books/acme-co`. Do
not use the Slashbooks plugin source folder as a company books folder.

Open Claude Code, Claude Cowork, or Codex in the parent folder, turn on the
Slashbooks plugin, and say:

> I want to set up books for this company here.

If you just want to try Slashbooks, say:

> I want to try the Northstar demo books.

For the demo, the agent shows the setup questions with answers for Northstar
Metrics LLC, a made-up company. Then it creates sample books with income,
expenses, owner draws, learned payee rules, and three transactions waiting for
review. They go in a new `slashbooks-northstar-demo` company folder.
If the folder already exists, use the existing demo as it is or choose a new name.

For a real company, the agent asks for:

- Legal business name
- Legal structure, such as sole proprietor/sole trader, LLC, corporation,
  limited company/Ltd, partnership, LLP, nonprofit/charity, trust, or whatever
  you know
- Business type starter catalog, currently `consulting`, `saas`, or
  `services_and_subscriptions`
- What the company does
- Main vendors and contractors
- How you take money out, in plain language. The agent explains draws and
  distributions, so you do not need to know the terms first.
- The date Slashbooks should start tracking from
- Fiscal year
- Whether your existing books use cash or accrual accounting. For new books,
  the agent explains the choice before setup.
- The currency the books are kept in, if it is not USD. The agent can usually
  read it from the first bank or QuickBooks file.
- Bank accounts and cards
- CSV fallbacks for canceled, unsupported, disconnected, or intentionally
  unconnected accounts
- How to handle personal and business spending that got mixed together

Setup creates a company folder on your computer. It holds:

- `business-profile.md`: the background on your business, written for people,
  including notes for your accountant.
- `entity.json`: settings and account mappings.
- `trust-policy.json`: when repeat transactions can be trusted.
- The books file: your entries, account list, and the history of every change.
- `learned-context/`: usual categories learned from your review answers.
- `review-queue/`: transactions waiting for your answer. Decided items move
  into one archive file for each month, `review-queue/archive/YYYY-MM.json`. Do
  not edit those files by hand.
- `staging/`, `ingestion/` (with `ingestion/quickbooks/`), and `reports/`:
  working files, the files you bring in, and the reports Slashbooks makes.

When you want a plain ledger file to read or to use in another tool, ask the
agent for a Beancount snapshot. That file is a copy for reading. Account
definitions live in the books file.

If you're starting fresh, setup can stop there. If you're moving from
QuickBooks, collect your QuickBooks reports and ask the agent to compare them
with Slashbooks (`/books-backtest`) before you trust Slashbooks for closes.

## Connect transaction sources

For live bank and card data, set up BankSync and link the business accounts.
You do not need to set up a BankSync feed or destination. Slashbooks reads from
the BankSync API. See [BankSync setup](banksync.md).

If you use Stripe or Mercury, Slashbooks can also pull data directly with your
API key. It keeps the Stripe source records and the Mercury bank activity.
The packaged Stripe revenue recipe is for cash books only. Accrual books use the
general supporting document steps instead. See the provider download steps in
[CSV, QuickBooks, and file imports](imports.md).

For old, unsupported, disconnected, or intentionally unconnected accounts, keep
the original CSV exports in a local folder and map each file once. See
[CSV, QuickBooks, and file imports](imports.md).

## Check your setup

Before your first close, say "Check my setup" (or `/books-checkup`). The agent
confirms your setup, account mappings, and close readiness. It points out
anything that needs attention, such as unmapped accounts, before you rely on
the numbers. You can ask anytime you want to make sure things are still in order.

## During the week

You don't need to work with Slashbooks every day.

Useful light-touch habits:

- Keep receipts and supporting documents wherever you normally store them.
- Avoid mixing personal and business spending when you can.
- Download CSVs before access disappears for canceled accounts, unsupported
  accounts, or accounts you do not want to connect through BankSync.
- Ask simple questions when you want a quick read on spending or revenue.

For example:

> How much did we spend on software this month?

## Monthly close

At the end of each month, open the company folder and say:

> Close last month.

You can also type `/books-close`. The close gets the month current:

- Pull new BankSync transactions
- Read any CSVs you provide
- In cash books, record eligible transactions from trusted payees
- In accrual books, match payments to existing bills or customer balances,
  record the month's share of prepaid costs and customer prepayments, and
  review other adjustments that documents back up
- Pause for review when unfamiliar transactions need your judgment
- Reconcile account balances
- Save a session summary

For accrual books, you can hand over an unpaid contractor bill, an annual
software agreement, or the payroll provider's report and ask the agent to
include it in the right month. The agent should explain what changes and whether
the related payment is already recorded. It should ask you for missing facts,
such as service dates or which bill a payment covers. It should never ask you
for internal IDs or accounting input files.

A useful close update is specific: "July is prepared except for the payroll
provider's supporting report. The software allocation and customer receipts are
recorded." Preparing the month is a separate step from locking or publishing
it. Those actions use your company's own permissions.

You usually don't need review as a separate step after the close. The close
tells you when review is needed and walks you through it before the books are
fully closed.

When you want to work through the queue outside a close, say:

> What needs my review?

You can also type `/books-review`. Review is where you confirm or correct
transactions that need judgment. In cash books, repeated confirmations can mean
fewer questions about similar transactions. In accrual books, the agent still
checks whether a payment belongs to an earlier bill, a customer balance, a
prepaid service, or a new expense.

If something looks wrong, correct it in review. Do not edit ledger files by
hand. The agent turns your plain-English corrections into exact Slashbooks
actions.

## Quarterly or occasional checks

Ask routine questions in plain words (or start with `/books-ask`):

- "What was Q1 revenue?"
- "How much did we pay contractors this quarter?"
- "What were owner draws this year?"

For accrual books, also ask:

- "Which customers still owe us as of July 31?"
- "Which unpaid balances are overdue?"
- "How much software cost remains prepaid?"
- "What needs attention before July can close?"

The agent should tell apart expenses incurred and cash paid. Overdue amounts
need actual due dates. An unknown date stays unknown. Reports also explain
which past periods are available, especially after moving books from another
system.

If you're moving from QuickBooks, or want a confidence check over a past
period, say:

> Compare my books against QuickBooks.

You can also type `/books-backtest`. The agent compares Slashbooks with your
QuickBooks exports and points out category or balance differences before you
rely on the new books.

If you don't have the QuickBooks exports yet, say "Help me get my QuickBooks
reports" (or `/books-qbo-fetch`). The agent walks you through them. It keeps
them in `ingestion/quickbooks/` inside the company folder, collects the exact
periods needed for opening balances and the comparison, and checks the set
before the comparison continues.

## Tax time and accountant handoff

At year end, say:

> Get my books ready for my accountant.

You can also type `/books-export`. The export runs checks first. It stops or
warns if there are open review items, unreconciled balances, uncategorized
transactions, questionable personal or business categories, or other issues to
fix before handoff.

When the checks pass, it makes files for your accountant in the company folder.
These include CSV exports and an Excel workbook when Excel export is installed.

Give your accountant the export. Don't share the plugin source folder.

If your accountant wants to know how Slashbooks makes the numbers, send them
[For accountants](for-accountants.md).

## What not to do

- Do not keep company books inside the Slashbooks plugin source folder.
- Do not commit ledgers, bank exports, QuickBooks exports, generated reports, API
  keys, or company folders to a public repo.
- Do not treat Slashbooks as tax, legal, payroll-calculation, inventory-costing, or complex revenue-recognition
  advice.
- Do not skip the review queue for large or unfamiliar transactions.

## For agents and developers

You do not need this section to do your books. It is for agents and developers
who read the review queue directly.

For a large review history, read bounded JSON pages with
`books queue list --entity PATH --json --offset 0 --limit 25`. The response
includes `total_count` and `next_offset`; continue until `next_offset` is null.
The same options work with `books queue duplicates --json`. Keep the company
unchanged during a scan, or start again. These reads never post or change queue
status. Without page options, the existing full result is unchanged.
