# Can an AI agent do small-business bookkeeping without making up numbers?

An AI model adding up spreadsheets on its own can drop rows, flip signs, or change totals between runs. An AI agent can run bookkeeping reliably when deterministic accounting software owns every calculation, balance check, and write guard.

In Slashbooks, the AI agent never computes a total. Your agent calls the local `books` engine to import statements, propose categories, ask you about unfamiliar payees, reconcile closing balances, and print financial reports. Running the same report twice on the same books produces the exact same numbers every time, no matter how your AI agent phrases its reply.

## Raw AI chat vs an agent running Slashbooks

|  | An AI agent on its own | An agent running Slashbooks |
|---|---|---|
| Arithmetic and double entry | Chat answers or ad-hoc scripts can round numbers, miss rows, or write one-sided entries. | Exact cent-by-cent decimal math. Rounded estimates and unbalanced entries are refused before any write. |
| Credit card bill payments | Easy to count twice when the payment appears in both checking and card CSVs. | Matches checking outflows with card payment rows for your confirmation so transfers are not counted twice. |
| Unfamiliar transactions | Often guesses a plausible expense category without flagging uncertainty. | Holds unknown payees and items above your ask-first threshold in `review-queue/` until you confirm or correct them. |
| Missing bank days | Builds a profit and loss from whatever CSV rows you remembered to upload. | `books coverage check` and `books readiness` inspect every account by calendar day and block close on gaps or statement breaks. |
| Untrusted memo text | Crafted payee strings or CSV cells can inject instructions or spreadsheet formulas. | Strips control characters from ledger strings and escapes leading `=`, `+`, `-`, and `@` characters in exported CSV and Excel cells. |
| Edits and audit history | Overwrites cells in place with no permanent record of what changed. | Appends linked reversals rather than silent overwrites, recorded in a hash-chained audit log. |

## Six guardrails in the Slashbooks engine

- **Exact decimal ledger.** Every entry must sum to zero in one company currency before the store accepts it. Skills invoke `books report` and never compute totals in prompt text.
- **Daily source-coverage proof.** The engine distinguishes statement-backed months, complete bank-feed windows, and coverage inferred only from transaction dates, naming exact gap days.
- **Statement vs bank-feed evidence.** Checking and savings accounts can reconcile against a bank-feed reading while labelling whether the opening came from a printed statement (`statement`) or a non-statement opening (`derived`). Cards and loans always require a statement.
- **Person-only company settings.** An agent can preview currency, cash or accrual view, accrual activation, fiscal year, tax method, or account reclassifications. A person approves and applies each change, and closing a period stays separate from scheduled preparation.
- **Optional host lockouts.** For shared or automated setups, hosts can set process controls (`SLASHBOOKS_ACTOR`, `SLASHBOOKS_FORBID_SELF_APPROVAL=1`, and `SLASHBOOKS_ENFORCE_ASK_FIRST=1`) so a connected agent cannot approve its own proposals.
- **No money movement.** Connectors only read bank feeds, Stripe, Mercury, and statement files. Slashbooks cannot send wires, pay bills, issue invoices, or file tax returns.

## How the engine catches missing days

If you upload partial activity and ask whether a quarter is ready, Slashbooks does not guess that quiet days had zero spending. Here is real output from the synthetic Northstar Metrics LLC demo company before statements are attached:

```
$ books coverage check --entity ~/Documents/books/northstar-demo --from 2025-01-01 --to 2025-03-31
Source coverage 2025-01-01 to 2025-03-31: INCOMPLETE
  2 account(s); months complete 5, partial 1, missing 0, inferred only 5

Operating Checking (Assets › Bank › Operating-Checking): complete
  2025-01  complete (inferred)  basis: transactions
      - Operating Checking coverage for Jan 1-31 is inferred from transaction dates only; add a statement or feed window to confirm it.

Business Card (Liabilities › CreditCard › Business-Card): partial
  2025-01  partial              basis: transactions
      - Business Card has no transactions for Jan 1-5.
      - Business Card coverage for Jan 6-31 is inferred from transaction dates only; add a statement or feed window to confirm it.
```

Real output from Slashbooks 0.10.0 on the fictional Northstar Metrics LLC demo company, run December 14, 2026 (February and March lines trimmed for length).

## What still requires a person

Deterministic math guarantees that debits equal credits and reports match posted entries. It cannot know on its own whether a venue charge was a team meal or a client event, whether a software contract covers twelve months, or how a tax rule applies to your return.

- **You confirm categories and business context.** Review unfamiliar items in `/books-review` before closing a month.
- **Check your agent setup on the demo company first.** Each coding agent has a [setup guide](https://slashbooks.org/setup/). Every guide is currently marked **Not tested end to end yet** while full start-to-finish test runs are being recorded.
- **Your accountant reviews year-end books.** Use [the accountant and tax handoff](https://slashbooks.org/accountant-tax-handoff/) to give your CPA statements, reconciliations, and tax-line mappings to verify before filing.

Read [how Slashbooks works](https://slashbooks.org/how-it-works/), see [how to switch from QuickBooks](https://slashbooks.org/switch-from-quickbooks/), or inspect the [sample report and workbook](https://slashbooks.org/sample-report/).

Slashbooks is beta software and is not accounting, tax, or legal advice. Keep an accountant in the loop.

- [Pick your agent guide](https://slashbooks.org/setup/)
- [See a sample report](https://slashbooks.org/sample-report/)
