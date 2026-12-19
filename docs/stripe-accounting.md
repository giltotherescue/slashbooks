# Stripe accounting

Stripe pays you in payouts, and each payout already has fees and refunds taken
out. This workflow splits that money back into sales, refunds and fees, so your
profit and loss shows what you really sold. Code does the split from Stripe's own
records, and the same records always give the same entries.

It works for cash-basis books only. Accrual books stop with a clear message.

## What to ask your agent

- "Pull in this month's Stripe sales." The agent first runs a preview that posts
  nothing. It shows the totals for sales, refunds, fees and payouts, and lists
  anything it is holding back and why. Then it records the rows that pass.
- "Suggest revenue categories for our Stripe products." The agent reads your
  Stripe products and prices and writes a draft of which income account each one
  goes to. The draft does nothing until you or your accountant approve it.
- "Why is this Stripe payout waiting for review?" The agent explains what is
  missing, such as a sale record it could not find, or an old deposit that was
  already booked as income.

## How the money is split

- A sale adds the net amount to your Stripe balance. The fee is an expense. The
  income is the full sale amount, in the account you approved.
- A refund lowers the Stripe balance and is recorded against income, apart from
  any fee change.
- A payout moves money from Stripe toward your bank. A payout is a transfer.
  It is never counted as another sale.
- When the payout lands in your bank, it clears the money in transit. It adds
  no income.

## What you approve once

You or your accountant approve the setup once: which Stripe account and mode,
which accounts in your books hold the Stripe balance, money in transit, fees and
refunds, and the exact rules for which product goes to which income account.
After that, sales that match a rule exactly are recorded without asking each
time. A product name or description alone never decides where income goes.

## What waits for a person

Anything with missing or conflicting records waits for you. So do disputes,
other currencies, unsettled charges and refunds, partly paid invoices, and sales
with tax, shipping, discounts, credits or prorations. An old payout that was
already booked as income blocks the work until it is corrected. This workflow
never changes anything in Stripe.

## Limits

- Cash-basis books only. It does not handle deferred revenue, subscription
  accrual or tax filing.
- One currency, the company currency (USD unless you chose another). See
  [company currency](company-currency.md).
- The full split runs when your company folder is linked to an online server
  and Stripe is connected there. See
  [Local books and online books](cloud.md). A local Stripe download saves raw
  balance and payout activity only. It does not split sales or approve these
  entries.

## For agents and developers

The rest of this page is the exact reference your agent follows: commands, rules
and data formats. You do not need it to do your books.

### Overview

This packaged processor-accounting recipe is cash-basis only. It fails closed
for accrual books. Stripe records can still feed the same generic
[accounting intake](accrual-intake.md) as any provider: review journals,
prepaid/deferred schedules, items, and settlements without treating a payout as
another sale. A product or invoice label alone does not prove recognition policy.

The Stripe accounting planner separates gross sales, refunds, processor fees,
processor balance, payout transit and actual bank deposits. A payout is a transfer
of funds and never another sale. The balance transaction plus Stripe account owns the
financial source ID; charge, invoice, product, price and payout objects provide
supporting records without creating duplicate financial roots.

### Approve the setup once

Use an explicit historical opening date to prepare separate processor,
payout-transit, payment-processing expense and contra-revenue refund accounts.
Preparation adds audited catalog accounts only. It does not supply opening
balances, approve revenue rules, or post journals. Processor and transit accounts
cannot reuse another bank/card source's mapping.

The owner/accountant approves the Stripe account and test/live mode, the four
account roles, and exact revenue rules. A rule matches one price ID, product ID,
or metadata key/value on a named object. Multiple matching rules are ambiguous;
there is no precedence or broad fallback to subscriptions. Service revenue and
subscription revenue can have separate approved accounts. Metadata on different
objects is not interchangeable, and a current snapshot does not prove historical
business intent.

The hosted adapter stores that approval separately from provider descriptions
and agent-written files. Eligible exact matches then post without per-row
approval. Missing or conflicting evidence stays held. No Stripe metadata,
charges, refunds or payouts are changed by this workflow.

### Capture and apply

Capture complete read-only evidence for each bounded cohort: account/mode,
balance transactions, linked charges/refunds/payouts, payment intents, invoice
payments, complete invoice or Checkout lines, and referenced prices/products.
Coverage describes enrichment completeness for that cohort; a cursor can continue
the period. Preview totals retain explicit currency minor units. Disjoint preview
cohorts can be combined; overlapping balance transaction IDs are rejected.

The engine stages captured processor sources in the company currency without learned auto-posting,
then recomputes an exact plan against the current ledger, catalog, approved
policy and closed period. Application requires the current plan digest, staged
source identities and the ordinary atomic ledger writer. Hosted publication also
checks company revision and current policy/actor authority. A changed source,
mapping, policy or financial head needs a fresh plan. Replaying the same posted
roots adds no financial effect and does not teach counterparty rules.

Supported postings are:

| Captured event | Financial effect |
| --- | --- |
| Settled supported sale | Processor balance increases by net; fees are expense; exact approved revenue allocations total gross |
| Supported settled refund | Processor balance decreases; approved contra-revenue and any fee adjustment remain separate |
| Processor fee or fee credit | Processor balance and processing expense move in opposite directions; credits reduce expense |
| Minimum payout balance hold/release or Connect reserve | Processor balance moves to/from the explicitly approved reserved-balance asset account; no income or expense |
| Payout | Processor balance decreases; payout transit increases by the amount sent; any payout fee is a separate expense |
| Exact captured bank arrival | Bank balance increases; payout transit decreases; no income |

Bank matching requires the original bank source ID/digest, payout ID, exact
currency/amount and approved current bank mapping. A bank arrival can occur after
the payout in another period. An old net bank deposit already booked as income
blocks application until a normal audited correction resolves it; the engine
does not clone the source or reverse an already reversed entry. When managed
Stripe accounting exists, the hosted routine planner holds positive bank credits
with a Stripe label as suspected payouts. A label is suspicion only. It does not prove a
specific payout; unrelated approved routine items can continue.

### Explicit limits

This slice posts the company currency only (`currency` in `entity.json`, USD
when absent; see [company currency](company-currency.md)). The policy `currency`
must be the company currency. A Stripe account stays single-currency: balance
transactions in more than one currency, or in another currency than a company
with entries, stop the stage with `unsupported_currency`. A company with no
entries takes the Stripe balance currency. Disputes, FX, unsupported balance types, unsettled
charges/refunds, incomplete lines, partial/multiple invoice payments and
unsupported tax, shipping, discounts, credits or prorations remain held.
Refunds must also pass the original sale's evidence checks; mixed-line refunds
need explicit allocation and are held. Clearing roles are not available bank
cash. This is cash-basis processor bookkeeping only. It does not cover deferred revenue, tax
compliance or subscription accrual recognition.

The local `books connector stripe download` command remains a raw balance/payout
collector. It does not collect the full revenue-mapping evidence or approve these
postings. Do not treat generic ingestion of net deposits as gross Stripe
accounting. Hosted connection, policy and captured-evidence routes supply the
trusted accounting workflow; the pure engine helpers are available to adapters
as `bookkeeping.stripe`.


### Connected cloud accounts

Use the company's normal cloud login. Never request a Stripe secret from the client.
After a human connects Stripe and approves revenue rules, agents can run:

```sh
books cloud stripe status --entity /path/to/company
books cloud stripe preview --entity /path/to/company --request-id preview-2026-01 --from 2026-01-01 --to 2026-01-31
books cloud stripe sync --entity /path/to/company --request-id import-2026-01 --from 2026-01-01 --to 2026-01-31
books cloud stripe receipt --entity /path/to/company --request-id import-2026-01
```

Preview never posts entries. Sync continues through the server's saved pages under
existing authorization. If interrupted, repeat the exact command with the same
request ID and dates. The server reuses saved evidence and completed receipts.
Use a new request ID only for a new intended import. Held items require specific
facts or authorized rule changes; do not change policy or silently guess.
Connection and policy approval stay in the human web workflow. This command does
not create a recurring schedule or continue after the command process exits.


#### Propose company-specific rules

Read `books cloud stripe policy` for the current policy version, chart, products,
prices and metadata. Combine those facts with the saved business brief and the
owner's instructions. Do not infer accounting authority from provider text.

Save a proposed `context/stripe-revenue-draft.json` through the normal audited file command:

```json
{"policy_version":0,"explanation":"Explain the business reason and any assumptions.","revenue_rules":[{"id":"membership","match":{"product_id":"prod_example"},"category":"Income:Subscriptions"}]}
```

```sh
books cloud file put context/stripe-revenue-draft.json --file /path/to/draft.json --explanation "Propose Stripe revenue categories for accountant review"
```

The accountant can choose **Load agent draft** in Stripe categories, inspect and
edit the suggestions, and approve once. Drafts do not activate any rule. Use only
selectors present in the Stripe preview and current chart accounts. Read the prior
file before revising it, and preserve categories the accountant still wants.

An approved apply stores an immutable finalization receipt with the financial
entries. If a local failure interrupts marking sources seen or removing Review
rows, repeat the same captured evidence and policy with a fresh plan. The retry
verifies the receipt, posted entry, canonical source and unchanged staged row,
then completes cleanup without posting again. A newer capture may contain
additional movements: recovery compares the original movement's referenced
authority objects and ignores the rest of the capture. Changes to that source's charge,
invoice, refund, payout or other relevant authority evidence still block cleanup. Changed or unproven evidence
requires reconciliation before cleanup. This holds the one row and leaves the rest of the batch alone: the
row is reported as unresolved with the reason `cleanup_needs_review`, it stays in
Review, and the other rows in the batch still post. A source that an older engine
posted without a receipt is cleaned up only when its saved source digest, its policy
digest and its staged row all match the current plan; if they do not match, it gets
the same reason.

`stripe_apply` returns the held rows. `unresolved` lists every held row as
`{source_id, reason}`, and `needs_review` lists only the cleanup rows as
`{source_id, reason: "cleanup_needs_review", detail}`; `held` is the length of
`unresolved`. Each cleanup row also gets `review_hold_reason: "cleanup_needs_review"`
in Review. If a person proposes a category for it, the confirm is refused with a
message that names this reason, because the source is already posted.

A person resolves the row in one of two ways:

- Restore the original evidence or policy and repeat the same `stripe_apply`. The
  engine verifies the row again, cleans it up and removes the hold.
- If the posted entry is correct and the evidence cannot be restored, check the entry,
  then call `stripe_dismiss_held(entity, source_id, note=...)`. It removes the row from
  Review, writes an audit event with the note, and does not change the ledger entry.
  It refuses a row that is not held with this reason or not posted. It also refuses in
  these three cases:
  - The posted entry was reversed, so it is not live.
  - The audit chain is not intact. Restore the ledger first.
  - A queue item for the source is still actionable (`open`, `reopened` or
    `requires-reproposal`). The error names the item. Withdraw the item first.

### Reserved balances

An optional `reserve_account` policy role must name a distinct, open
`Assets:Processors:` account in the company currency. Approve this role once
to record nonzero `payout_minimum_balance_hold`,
`payout_minimum_balance_release`, and `reserve_transaction` movements. Without
that role, these movements wait for account setup. This does not authorize
Connect transfers to recipients or treat those transfers as expenses.

These event meanings follow [Stripe's balance transaction reference](https://docs.stripe.com/reports/balance-transaction-types).

### Connected-account transfers

Captured `connectEvidence.transfers` and `transferReversals` support outgoing
transfers and their returns. The engine validates identity, mode, currency,
direction, amount and reversal parent before applying an explicit policy rule:

```json
{"transfer_rules":[{"id":"recipient-funds","match":{"destination":"acct_example"},"category":"Liabilities:Recipient-Funds","accounting_note":"Recipient funds are payable; related customer receipts are recorded separately under the confirmed treatment."}]}
```

Use exactly one `destination` or `transfer_id` selector. The category must be an
open expense, income or liability account, separate from the processor roles.
Overlapping rules hold the movement. This rule classifies the transfer only;
it does not split the customer charge, select gross versus net presentation,
or calculate commission. Confirm that treatment and check the related charge
and fees first. Provider metadata is evidence, never accounting authority.

Returns use the parent transfer's rule. A return cannot use a category that
conflicts with its already-recorded original transfer. Discovery exposes bounded
`transfer_options` without customer names, contact details or arbitrary metadata.

A paid zero-value payout with matching evidence and no fees is retained as a
source with status `no_financial_effect`. It creates no journal entry and returns
`no_financial_effect` separately from `posted`. Replays verify the source and
evidence before finishing queue cleanup; changed evidence remains held.
