# Connectors

A connector is how Slashbooks gets your bank, card and payment activity in. It
only reads. It pulls transactions from a source and hands them to Slashbooks.
Nothing is ever sent back to the source. Code then sorts and records the rows the
same way every time.

A connector is the Slashbooks side. A provider is the outside service it talks to,
such as Stripe, Mercury, or BankSync.

## What to ask your agent

- "Which of my accounts can you connect?" The agent asks which banks, cards and
  payment apps you use. It explains each choice: a bank feed through BankSync,
  Stripe or Mercury directly, or CSV files you download.
- "Pull in this month's bank transactions." The agent downloads new activity from
  your connected sources, records the ones it knows, and lists what waits for
  your review.
- "Import this CSV from my old card account." The agent reads the file. If a
  column is unclear, it asks you once and saves the answer. Then it brings the
  rows in.
- "Build a connector for our billing system's API." The agent writes a small
  script for your company only and keeps it in your company folder. Its rows go
  through the same review steps as any other source.

## What ships today

- **BankSync** for live bank and card feeds across many banks. See
  [BankSync setup](banksync.md).
- **Stripe** for balance transactions and payouts, pulled with your API key. See
  [imports](imports.md).
- **Mercury** for operating, credit, and treasury account activity. See
  [imports](imports.md).
- **CSV** for Amex activity exports, and as a fallback for any account you cannot
  connect live. See [imports](imports.md).
- **Bank and card statements** for older activity the live feed cannot reach.
  Use CSV, OFX, QFX, or QBO (Web Connect) files. See
  [statement file imports](imports.md#statement-files-csv-ofx-qfx-and-qbo).

This list grows over time. You can also add your own (see Custom connectors
below).

## Feeds vs direct connectors: breadth vs fidelity

A bank feed sees a Stripe payout as one deposit. Sales, fees and refunds are
already netted into a single number. A direct connector reads Stripe itself, so
it keeps the detail the feed throws away.

So feeds cover many accounts at once, and direct connectors keep the full detail
for the platforms that matter most.

For accrual books, bank activity alone does not tell Slashbooks when you earned
revenue or which bill a payment covers. The agent asks you for the invoice,
contract or bill that shows it.

## Custom connectors: connect to anything

You do not have to wait for an official connector. Your agent can build a small
connector for any source with an API. It is written for your company only and
kept in your company folder under `ingestion/custom/`. Plugin upgrades leave it
alone, and it is never added to the Slashbooks code.

A custom connector only fetches data. The same engine then checks and records
it, so the rules are the same as for a built-in source:

- In cash books, vendors you have already confirmed can be recorded on their own.
  New ones go to review.
- In accrual books, rows wait until they are linked to a bill, an invoice or a
  schedule, or you say how to treat them. Learned categories cannot decide that.
- Running it again does not create copies.
- Every change is written to the change log.

## For agents and developers

The rest of this page is the exact reference your agent follows: commands, flags
and file formats. You do not need it to do your books.

Bank-movement intake and supporting-document intake serve different purposes.
For accrual books, use [the provider-neutral supporting document contract](accrual-intake.md)
for any connector, MCP response, export, or email attachment. Bank activity alone
does not determine revenue, service periods, or settlement. Generic journals and
external support cover documented accounting work beyond packaged recipes; the
engine validates the effects and authority.

For statement files, import CSV with a saved column profile, or use OFX, QFX, or
QBO (Web Connect) with a profile for each account.

### Stripe detail

Stripe balance transactions retain gross, fees and net amounts. The raw local
download preserves this evidence; it does not itself post separate revenue and
fee journals. The cash-only [Stripe accounting workflow](stripe-accounting.md) uses complete
linked evidence and explicitly approved revenue rules to post those components
through processor clearing. Bank payout arrivals clear transit and do not count
as additional revenue. For accrual books, retain the same source documents and
use generic accounting intake with explicit recognition/schedule and settlement
treatment; the packaged cash recipe does not run on accrual books.

### Custom connector rules

A connector only fetches data and writes it in the normalized format below. The
same deterministic importer normalizes, deduplicates, and routes it for review,
so a custom connector follows the same basis-specific rules as a built-in one:

- In cash books, trusted counterparties can auto-post; unknown ones go to review.
- In accrual books, rows are staged for linking to items/schedules or explicitly
  established `new_cash_event` treatment; trusted cash categories cannot choose
  recognition or settlement.
- Re-running is idempotent; duplicates are skipped by `id`.
- Every change is recorded in the audit log.

Bring the data in with:

```sh
books ingest <file.json> --entity <company-dir> --source <name>
```

### Normalized transaction format

The input is a JSON array of transactions, or an object with a `transactions`
array. Each transaction has:

- `id` (required) is a stable unique id, used to skip duplicates on re-ingest.
- `date` (required) is an ISO-8601 date, such as `2026-01-15`.
- `description` is the counterparty or memo text.
- `amount` is a signed decimal string; negative means money out. You can instead
  supply `creditAmount` and `debitAmount`.
- `accountId` is matched against the entity's `bank_account_mappings`.
  A connected bank feed (`--source banksync`, `--source plaid` or
  `--feed-provider NAME`) must map every `accountId`; the name fallback below
  applies only to a generic ingest. New feed rows get the source ID
  `<provider>:<id>`. See [Switching bank data providers](banksync.md#switching-bank-data-providers).
- `accountName` and `accountType` (`checking`, `savings`, `credit_card`) are
  optional fallbacks used when `accountId` is not mapped.
- `pending` is optional; pending transactions are staged and never posted.

A copyable starting point is in
`examples/connectors/custom_connector_template.py`.

### Coverage windows

A connector can also say which dates it returned in full for an account. Add a
`coverage_windows` list to the object form of the input:

```json
{
  "transactions": [],
  "coverage_windows": [
    {"account": "Assets:Bank:Operating-Checking", "from": "2026-01-01", "to": "2026-01-31", "source": "Acme Bank API"}
  ]
}
```

Each window needs `from` and `to` dates and either a ledger `account` under
`Assets:` or `Liabilities:`, or an `accountId` that is in
`bank_account_mappings`. `books ingest` checks the windows before it imports,
and records each one as a `feed_sync` record for `books coverage check` after
the import succeeds. Add a window only for dates the provider returned in
full: no paging limit, no history limit and no pending items.

`books ingest` makes these windows itself for a BankSync download. Each window
starts on the later of the requested start and the first posted transaction,
and ends on the earlier of the requested end and the import date. If the
account has pending items, the window ends the day before the first one.

For an Amex activity CSV, pass the date range that was chosen for the download
to `books connector csv parse --period-start YYYY-MM-DD --period-end
YYYY-MM-DD --output <file>`. The output then carries the window for
`books ingest`.

If BankSync marks an account read as incomplete (`meta.partial`), the download
carries `"partial": true` for that account, and `books ingest` writes no window
for it.

To turn off every window that `books ingest` would write from its input, pass
`--no-feed-window` (the API parameter is `record_feed_window=False` on
`bookkeeping.ingest.coverage_windows`). The flag also ignores `coverage_windows`
in the input. A host that reads a provider in chunks uses it on every chunk,
because a chunk that stops during paging has not read the days that its date
range names. Local use is unchanged: without the flag, the engine writes the
windows as above.

A hosted import does not record windows from the input file. The host writes
the `feed_sync` records itself, in the format in
[tax-handoff.md](tax-handoff.md#statement-record-contract-schema-version-1).
