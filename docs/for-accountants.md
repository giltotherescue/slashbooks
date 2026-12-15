# For accountants

This page is for your accountant. If you are the owner, you can send them a
link to it.

## For owners: what to ask your agent

When it is time to hand off, open your agent in the company folder and say:

> Get my books ready for my accountant.

The agent runs the export checks first. It tells you what still needs your
answer, such as open review items or an account with no reconciliation. When
the checks pass, it makes CSV files, and an Excel workbook when the Excel add-on is installed, in the company folder
for you to send. Shortcut: `/books-export`.

Other things you can ask:

- "Which months are missing a bank statement?"
- "Make a trial balance mapped to tax form lines."

The [tax handoff guide](tax-handoff.md) explains those two outputs.

## About Slashbooks, for accountants

Slashbooks is a local bookkeeping system for cash-basis businesses and
single-entity, single-currency services/SaaS accrual books. It runs an
automated workflow on top of fixed, auditable accounting logic. It is meant to
support professional review, and it leaves that review to you.

**The short version: the agent runs the process, and deterministic software
makes every figure.** The AI model does not make up the accounting numbers.

## What the agent does

The agent helps the owner:

- Set up the business profile and chart of accounts
- Pull bank and card activity from a connected bank-feed provider
- Parse supported CSV exports
- Propose categories for unfamiliar transactions
- Ask the owner to confirm or correct judgment calls
- Run the monthly close, reconciliation, reports, and accountant export

The agent guides the process and explains it in plain language. It doesn't
calculate the numbers itself.

## What the software does

The underlying software produces the accounting output:

- Normalizes imported transactions
- Writes double-entry ledger entries
- Validates that the ledger balances
- Maintains a full audit log
- Tracks review decisions and what it learns from them
- Reconciles account balances
- Generates financial reports and accountant-ready exports

The owner can share accountant-facing exports with you as Excel or CSV files,
including the transaction ledger, financial statements, reconciliation support,
open questions, and audit history.

## Review and trust model

Slashbooks starts conservative. Unknown counterparties and ambiguous transactions
go to the review queue. The owner confirms or corrects them.

In cash books, repeated confirmations build trust for similar future transactions.
Accrual bank movements require explicit linkage or new-event treatment even when
the counterparty was previously trusted. Corrections
reset trust for that pattern. The system becomes less interruptive only
where the owner has already confirmed the treatment.

A monthly close is not final while material review items are still open.

## Migration and backtesting

For companies migrating from QuickBooks, Slashbooks can compare its generated
books against QuickBooks exports over a historical period. The backtest is
meant to surface material differences before the owner relies on Slashbooks for
ongoing closes.

Backtesting is evidence. It is no guarantee. Material differences still need
owner or professional judgment.

## Accrual review

Recognition and payment are separate. Item allocations and schedule installments
support control balances; a balanced journal alone cannot clear missing detail.
Review due recognition/reversals, settlement links, supporting documents, and exact
control reconciliation where an account has items or schedules. An asset or liability
account without them is shown as ledger-only. Corrections preserve originals and lineage. There is no new
mandatory accountant approval role; authority comes from the operator or trusted
delegation, and final publication/locking remains separately controlled.

Receivables/payables aging uses recorded due dates: current, 1–30, 31–60, 61–90,
and over 90 days past due. Missing due dates are identified separately, and
unapplied credits (deposits, overpayments, credit memos) are not netted automatically.
Apply one to an invoice or bill with an explicit offset. The accounting
date is not a substitute for the due date. Generic accrual estimates are outside
the customer/supplier aging report.

A reconciled midyear opening carries fiscal YTD income/expense once, alongside
source retained equity. Post-cutover P&L excludes the opening summary; a full
fiscal-prefix report includes it once. Partial historical overlap is unavailable.
A verified fiscal closed position carries prior earnings only in retained equity.
Midmonth readiness explicitly identifies only the supported post-cutover
interval, with source opening tied to the verified opening ledger; it does not
certify unavailable earlier monthly detail.

## Accountant Export

The export flow runs sanity checks before generating outputs. It checks for
open review items, reconciliation issues, uncategorized transactions, suspicious
personal/business treatment, missing jurisdiction context, indirect-tax
applicability such as VAT/GST/HST/sales tax, mixed currencies, and other handoff
problems such as missing payroll provider reports.

When checks pass, it generates local exports the owner can send to the
accountant, including CSV files and an optional Excel workbook. The workbook
adds review-oriented tabs for summary metrics, formula tie-outs, and a simple
reconciliation/source index, plus native filtering on the ledger and review
sheets. The CSV exports remain plain values for portability. If the Excel
workbook is not available, the same data is provided as CSV files.

Accrual exports also carry receivables/payables aging, recognition schedules, outstanding balances, external
support, control reconciliation, accrual adjustments, and accounting coverage.
Read the reported basis and coverage before comparing periods.

For larger books, the owner can provide only the schedules you request. For
example, they can send just the P&L, balance sheet, and trial balance, or omit
the General Ledger from an initial package. They can also limit the General
Ledger to a narrower date range when you only need transaction detail for a
specific month or quarter.

The audit history can be included as an optional export sheet. It shows when
entries were imported, corrected, or otherwise written, along with identifiers
that let the owner and reviewer trace a reported transaction back to the
underlying activity. The audit history is tamper-evident: each event is linked
to the prior event, so manual edits or corruption can be detected.

## Tax Handoff

Before you prepare a return from Slashbooks books, ask for two outputs. See
[Tax handoff](tax-handoff.md) for the details.

- **Source coverage.** The coverage check reports each bank and card
  account by month as complete, partial or missing, with the gap dates. It uses
  statement dates and balances when the importer recorded them, then feed
  windows and declared coverage, then transaction dates. It also reports
  balance breaks between consecutive statements. Monthly readiness uses the
  same check.
- **Mapped trial balance.** The tax export writes a trial balance with each
  account mapped to a Schedule C, Form 1065, Form 1120-S or Form 1120 line. It
  also writes a line summary for manual entry, an unmapped-accounts report, and
  layouts for the Lacerte Trial Balance Utility and the UltraTax CS Trial
  Balance Excel Import. You can override any line. Slashbooks stores the
  override with the company books.

The mapping uses book amounts. It does not compute tax, depreciation, cost of
goods sold or deduction limits. When the owner records a cash tax method, the tax
outputs use the cash view of the books and flag what you must check. The tax export
adds a Tax Assumptions sheet that states how each item is handled and what you decide. The owner can also record the prior return method, the entity
type, the fiscal year and whether each deposit is refundable.

## Month-end proof from the bank connection

For a checking or savings account, a month can close without a bank statement.
The month-end balance is then checked against the bank connection: a balance
that the bank reported after the month end, less the transactions after the
month end. Each reconciliation says what it was checked against:

- `statement`: a bank or card statement, from an archived original file.
- `feed_reading`: a balance that the bank connection reported for the month end
  itself. Its opening came from a statement, from such a balance, or from a zero
  opening (the first month of the connection, with nothing in the books before
  it and only rows that the connection delivered).
- `feed_computed`: a month end computed back from a later balance, or a month
  whose opening was computed that way. The first months after a connection are
  usually `feed_computed`: their opening is the books' opening entry.

Each `feed_computed` month also says whether a statement backs its opening
(`opening_evidence`). The engine works this out from the books and the
statements; nobody can set it:

- `statement`: a printed statement balance backs the opening (an opening entry
  taken from a statement, or a statement balance that equals the books).
- `derived`: anything else. A typed opening is not independent evidence,
  whoever typed it: a person, an agent or software.

Readiness adds the note `opening_not_independent` for such a month, so that you
see it. It does not block the month.

What this proves: the books equal what the bank connection delivered and
reported. The connection covers every day of the month through the balance,
nothing waits in review, every balance reading in that span equals the books,
and every dated statement balance in that span equals the books. When the
opening was computed, every row from the first day of the connection was
written by the bank feed import, the books hold one opening entry at most, and
the newest balance also equals the books.

What it does not prove:

- It is not third-party evidence. With a `derived` opening, a transaction that
  the connection never delivered is not found, whether it is dated before or
  after the first day of the connection. Example: the bank account held 40.00
  before the connection, and the bank paid out 30.00 on September 3 that the
  connection never delivered. Someone types the opening entry as 10.00, so the
  books equal today's balance. Every check passes, and August closes at 510.00,
  but the bank held 540.00. The month says `feed_computed` with
  `opening_evidence` `derived`. This is the same when a person typed the 10.00.
- Only a statement opening is independent. With a printed 40.00 opening, the
  same missing transaction is found: the books then differ from the balance that
  the bank reported.
- Two errors that cancel each other (a missing deposit and a duplicated deposit
  of the same amount) are not found. A month end between them is wrong by that
  amount, unless a statement or a balance for that month end falls between them.
- A transaction that the bank and the books date on different sides of a month
  end is not found when they agree again by the balance day.
- It proves balances. It says nothing about categories.
- Cards and loans always need a statement (pending charges, sign and billing
  cycles).

A statement outranks the bank connection. When a statement from an archived
original arrives later and its closing agrees, it counts as the evidence. When a
statement disagrees, on its closing, its opening, or any month end or mid-month
balance date, the month shows the difference (`statement_feed_differs`, and the
statement tie-out when the activity also differs) and is not ready.

An owner can ask the agent to require statements. Every account whose month end
is not proven by a statement from an archived original then has the blocker
`statement_required`. This includes a month checked against the bank connection
and a reconciliation that does not say what it was checked against. The command
is in [For agents and developers](#for-agents-and-developers).

## Limits

The supported accrual scope is one company, in one currency (USD unless the
company sets another; no conversion), for services and SaaS. It
includes journals backed by a supporting document or an estimate, prepaid, deferred
and straight-line depreciation schedules, outstanding balances and settlement,
deposits and credits applied to invoices, accrued estimates that reverse or are
trued up, write-offs, corrections, external support, opening balances, and
coverage-aware reporting. Accrual books can show a cash-basis profit and loss derived from the accrual records
(the cash basis option of the profit and loss report), with a tie-out to the accrual result. A cash
company can turn accrual on from a tracking start date; earlier periods stay cash.
See [accrual books](accrual.md) for limits, [accrual recipes](accrual-recipes.md) for
worked requests, and [source-neutral intake](accrual-intake.md) for contracts. It does
not calculate payroll, tax, tax depreciation methods, inventory costing, or complex
revenue contracts, and does not provide audit certification or accounting advice.

A month-end balance checked against the bank connection shows that the books
equal what the connection delivered and reported. It is not a bank statement and not evidence from a
third party. See [month-end proof from the bank connection](#month-end-proof-from-the-bank-connection)
for what it finds and what it does not.

When an entity is marked as VAT/GST/HST/sales-tax applicable, Slashbooks preserves
that context and warns during sanity checks. It doesn't calculate indirect tax,
determine recoverability, apply reverse-charge rules, prepare filings, or advise
on invoice requirements.

When payroll is enabled, Slashbooks expects the payroll provider's reports and
warns if they are missing for an accountant handoff.
Any payroll journal entries should be draft entries derived from provider
reports and reviewed by an authorized operator or explicitly delegated agent;
Slashbooks doesn't calculate payroll. Generic journals and dated external support
retain those provider calculations without adding a payroll engine.

Treat Slashbooks output like any client-provided books: useful, structured, and
reviewable, but still subject to professional judgment.

## For agents and developers

These are the exact commands behind the sections above.

- Source coverage: `books coverage check`
- Mapped trial balance and tax layouts: `books tax export`
- Cash-basis profit and loss from accrual records: `books report pnl --basis cash`
- Require statements in readiness: `books readiness --require-statements`. The basis and the opening evidence are in the readiness document and in `books coverage check`.
