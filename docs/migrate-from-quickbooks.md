# Start Slashbooks from your QuickBooks balances

This guide is for small business owners on QuickBooks Online who want to try
Slashbooks with their real starting balances. Slashbooks keeps your books in a
folder on your computer. Code does the math, so the same reports always give the
same opening entry, and it refuses entries that do not balance.

This route brings over your balances on one start date. Your past transactions
stay in QuickBooks. You keep QuickBooks as it is, so you can compare the two
before you rely on Slashbooks.

## What to ask your agent

Open your agent in your books folder and say:

> Set up my books from my QuickBooks balances. Start on January 1, 2026. The
> home currency in QuickBooks is USD.

The agent sets up the new company with you. Then it asks for your QuickBooks
reports, checks them, and brings over your opening balances. Use your own start
date and currency. Ask it to show you a preview before it records anything:

> Show me the opening entry before you record it.

Other things you can ask:

- **"Help me get my QuickBooks reports."** The agent walks you through the
  exports it needs, or uses the browser with you if you ask. It checks the
  company, dates, and basis of each file. Shortcut: `/books-qbo-fetch`.
- **"Are my QuickBooks files ready?"** The agent checks the reports and tells
  you which are ready, which are missing, and why.
- **"Compare my books with QuickBooks."** After you have some months in
  Slashbooks, the agent compares its reports with your QuickBooks reports and
  lists each account where they differ. Shortcut: `/books-backtest`.

## Before you start

- Slashbooks added to your agent. See the [setup guides](https://slashbooks.org/setup/)
  or the [project README](../README.md).
- A start date for Slashbooks. This guide uses January 1, 2026. Your reports
  are as of the day before: December 31, 2025.
- Your QuickBooks company's home currency. Look up the three-letter code in
  QuickBooks before you start, and tell your agent. A `$` sign or a bare amount
  in an export does not tell Slashbooks whether the amount is in USD, CAD or
  another currency.
- Three reports exported from QuickBooks Online, as CSV or Excel files. Pick
  "Cash basis" where QuickBooks offers it.
  - Chart of Accounts
  - Trial Balance, cash basis, as of the day before your start date
  - Balance Sheet, cash basis, as of the day before your start date

## What the agent checks and shows you

1. **The company currency comes first.** Tell the agent your QuickBooks home
   currency, even when it is USD. The agent shows you a preview that sets the
   new company to that currency, and you apply it. Do this before any balances
   are previewed. Setting the currency does not convert amounts. If Slashbooks
   refuses the currency, stop. See
   [Company currency](company-currency.md#set-the-currency).
2. **The reports are checked.** The agent tells you if a report is missing,
   has the wrong date, or is not cash basis. Export it again when asked.
3. **You see a preview.** When you ask for it, the agent shows each account
   and amount, and the totals. Nothing is written yet. Check that it balances, that the account
   names look right, and that every amount shows your home currency. A balanced
   entry can still be in the wrong currency.
4. **Then it records the opening entry.** Let the agent import the balances
   only after the preview balances and every line shows your home currency.

## What to expect

- One opening entry, dated on your start date.
- Assets and liabilities come over one account at a time.
- Equity comes over as one line, `Equity:Opening-Balances`. Lines such as
  Owner's Draw, Retained Earnings and Net Income are added into it.
- Income and expense accounts start at zero on your start date.

## Limits and when another tool fits

- Past transactions, invoices, bills, customers and vendors stay in
  QuickBooks on this route.
- This guide covers cash basis books. For accrual books, follow
  [accrual intake](accrual-intake.md#quickbooks-opening) instead.
- Slashbooks can also compare its books with QuickBooks reports for a period
  you choose. It lists each account where the two differ. See
  [QuickBooks exports](imports.md#quickbooks-exports) for the reports it
  needs and the `books backtest run` command.
- To add transactions from your start date on, see
  [Doing your books](doing-your-books.md).
- QuickBooks may fit better if your accountant works inside QuickBooks and
  wants to keep it that way, or if you run payroll or send invoices from
  QuickBooks screens every day.
- The engine checks that each entry balances. It does not check that a
  category is right. A person still needs to review that.

## Check your result

Ask your agent:

> Show me the balance sheet on January 1, 2026.

Put it next to the QuickBooks Balance Sheet you exported. Total Assets, Total
Liabilities and Total Equity should match the QuickBooks totals. In our test
with made-up QuickBooks reports, both showed total assets of 26,200.00, total
liabilities of 2,000.00 and total equity of 24,200.00. If a total is off, do not
add transactions yet. Find the account that differs first.

## For agents and developers

These are the exact steps behind this guide, in order. They were run one by one
on made-up QuickBooks reports. You do not need them if your agent does the work.

In the commands below, change `~/Documents/books/acme-co` to the folder you want
for this company, and `2026-01-01` to your start date. The company folder must be
outside the Slashbooks source folder.

### Steps

1. Make a new company folder.

   ```sh
   books entity init ~/Documents/books/acme-co --name "Acme Consulting LLC"
   ```

2. Set the new company's currency to the QuickBooks home currency before
   previewing any opening balances, even if it is USD. Use that code in both
   commands in place of `CAD`, and copy the `plan_hash` from the first
   command in place of `PLAN_HASH` in the second.

   ```sh
   books entity set-currency ~/Documents/books/acme-co --currency CAD
   books entity set-currency ~/Documents/books/acme-co --currency CAD --apply --plan-hash PLAN_HASH
   ```

   Continue only if the apply result says `applied` or `already_applied` and
   its `currency` matches the QuickBooks home currency. If Slashbooks refuses
   the currency, stop. Setting it does not convert amounts. See
   [Company currency](company-currency.md#set-the-currency).

3. Put the three exports in the folder's `ingestion/quickbooks` folder. For
   example, if they are in your Downloads folder:

   ```sh
   cp ~/Downloads/chart_of_accounts.csv ~/Downloads/trial_balance_cash_basis.csv ~/Downloads/balance_sheet_2025_12_31.csv ~/Documents/books/acme-co/ingestion/quickbooks/
   ```

4. Check that Slashbooks has what it needs.

   ```sh
   books qb inventory ~/Documents/books/acme-co/ingestion/quickbooks --cutover 2026-01-01
   ```

   You want the last line to say `Status: READY for opening-balance import.`
   If a report is marked `[BLOCKED]` or `[MISSING]`, the line under it says
   why. A common reason is a report that is not cash basis, or a report with
   the wrong date. Export it again and rerun this step.

5. Preview the opening entry. This writes nothing.

   ```sh
   books qb import-opening ~/Documents/books/acme-co/ingestion/quickbooks --entity ~/Documents/books/acme-co --cutover 2026-01-01 --source balance-sheet --dry-run
   ```

   You see each account and amount, then totals. Look for
   `"balanced": true`. Check the account names. Slashbooks makes them from
   your QuickBooks names, for example `Checking (4512) - 1` becomes
   `Assets:Bank:Checking-4512-1`. Check the `currency` of every row in
   `proposed_postings` against the QuickBooks home currency. If any currency
   differs, stop and fix the company currency, then run the preview again.
   A balanced entry can still be in the wrong currency.

6. Import the opening entry only after the preview balances and every posting
   shows the QuickBooks home currency.

   ```sh
   books qb import-opening ~/Documents/books/acme-co/ingestion/quickbooks --entity ~/Documents/books/acme-co --cutover 2026-01-01 --source balance-sheet
   ```

   You see `Opening balances imported successfully.`

### Check the result from a terminal

Print the Slashbooks balance sheet on your start date.

```sh
books report balance-sheet --entity ~/Documents/books/acme-co --as-of 2026-01-01
```

Compare the totals with the QuickBooks Balance Sheet, as described in
"Check your result" above.
