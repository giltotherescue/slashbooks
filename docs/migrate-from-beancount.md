# Move your Beancount books into Slashbooks

This guide is for people who keep their books in a Beancount file and want to
try Slashbooks. Slashbooks keeps your books in a folder on your computer. Code
does the math, so the same file always gives the same books, and it refuses
entries that do not balance.

Slashbooks reads a plain subset of Beancount. If your file uses something it
cannot read, it stops, imports nothing, and names each line. Lines are never
skipped quietly. Your Beancount file is never changed.

## What to ask your agent

There is no Slashbooks skill for this move yet. An agent that can run terminal
commands can follow this page for you. Open your agent in your books folder and
say:

> Move my Beancount file at ~/main.beancount into a new Slashbooks company
> folder called maple-lane. Follow docs/migrate-from-beancount.md in the
> Slashbooks repo. Stop and show me the result of each check.

Use your own file path and company name. The agent should show you:

- Whether Beancount accepts your file as it is.
- A dry run that writes nothing. It lists the counts of accounts, entries,
  postings, and balance lines, or the exact lines Slashbooks cannot read.
- For refused lines, the fix from the table below. Often that is a flat copy of
  your file that Beancount writes out.
- The real import, with the same counts as the dry run.
- A check that the account totals match your original file.

You can also ask "What lines in my Beancount file can Slashbooks not read?" to
run only the dry run.

## Before you start

- Slashbooks added to your agent. See the [setup guides](https://slashbooks.org/setup/)
  or the [project README](../README.md).
- Beancount's own tools, `bean-check` and `bean-query`. Slashbooks does not
  need them, but they check your file and the result. If you do not have
  them, your agent can install them in their own folder. The command is under
  [For agents and developers](#for-agents-and-developers).
- Books in one currency with two decimal places, such as USD or EUR.
  A new company starts in USD. For another currency, tell your agent right
  after it makes the company folder. See
  [Company currency](company-currency.md#set-the-currency).

## What the agent checks and shows you

1. **Beancount checks your file.** Fix any errors it shows first.
2. **A new company folder is made.** It must be outside the Slashbooks source
   folder. Your file is copied in as `books.beancount`.
3. **A dry run checks the copy and writes nothing.** You see the counts, and a
   note that a real run needs `--force`. The note is expected. The new folder
   has a starter set of accounts, and the real run replaces them with yours.
4. **Refused lines get fixed.** The dry run names each line it cannot read.
   Many go away with a flat copy that Beancount writes out. The flat copy drops
   `option` lines, so your books get the title "Books".
5. **The real import runs on the new folder only.** It replaces that folder's
   books with the entries from your file. If the old books in the folder cannot
   be read, the import stops without replacing them.

## What to expect

- Each transaction, account, tag, link and quoted metadata value comes over.
- Balance lines come over, and Slashbooks checks them. A balance that does not
  match stops the import.
- Comments and `commodity` lines are not kept.
- Reports now work on these books. Ask your agent, for example, "Show me the
  profit and loss for January 2025."

## Limits and when another tool fits

Slashbooks refuses these, and names the line. "Step 5" means the flat copy
step under [For agents and developers](#for-agents-and-developers); your agent
can make that copy for you.

| In your file | What to do |
|---|---|
| `pad` | Write the opening amount as a normal transaction. |
| `include` | Use the flat copy from step 5. |
| `plugin` | Use the flat copy from step 5, or write the entries out. |
| `txn` as the flag | Use the flat copy from step 5, or use `*`. |
| A blank amount on the last posting | Use the flat copy from step 5. |
| Postings indented four spaces or a tab | Use the flat copy from step 5. |
| `1,200.00` style amounts | Use the flat copy from step 5. |
| Whole amounts like `1200 USD` | Add the cents by hand: `1200.00 USD`. |
| More than two decimals | Round by hand, then check the balances. |
| `close`, `price`, `note`, `event`, `document`, `custom` | Delete the line, or put `;` in front of it. |
| A flag on a posting, like `! Expenses:Rent` | Remove the flag. |
| Costs `{...}` or prices `@` | Not supported. |
| A second currency | Not supported. Each company keeps one currency. |
| Metadata without quotes, like `invoice: 1024` | Put the value in quotes. |
| A balance line with a tolerance (`~`) | Remove the tolerance. |

Beancount is a better fit if you track investments, lots, prices or several
currencies. Slashbooks keeps one currency and has no cost basis.

The engine checks that each entry balances. It does not check that a category
is right. A person still needs to review that.

The Beancount file you can export later is a copy for reading. Changes you make
to it do not flow back into Slashbooks.

## Check your result

Ask your agent to export the books back to Beancount, check the copy, and
compare account totals with your original file. You should see `Same totals`.
If any accounts differ, stop and look at them before you use the new books.

## For agents and developers

These are the exact steps behind this guide, in order. They were run one by one
on made-up files. Keep the order, and stop at the first failure.

### Install the Beancount tools

The two Python packages from the Beancount project: `beancount` gives you
`bean-check`, and `beanquery` gives you `bean-query`. Installing `beancount`
alone does not give you `bean-query`. If you do not have both, this installs
them in their own folder and checks them. It stops if `~/beancount-tools`
already exists.

```sh
test ! -e ~/beancount-tools && python3 -m venv ~/beancount-tools && ~/beancount-tools/bin/python -m pip install beancount beanquery && export PATH="$HOME/beancount-tools/bin:$PATH" && bean-check --version && bean-query --version
```

Run the guide in the same terminal, so `bean-check` and `bean-query` stay
on your path. For a currency other than USD, set it with
`books entity set-currency` right after you make the company folder.

In the commands below, change `~/main.beancount` to the path of your file and
`~/Documents/books/maple-lane` to the folder you want for this company. The
company folder must be outside the Slashbooks source folder.

### Steps

1. Check that Beancount accepts your file.

   ```sh
   bean-check ~/main.beancount
   ```

   It prints nothing when the file is fine. Fix any errors it shows first.

2. Make a new company folder.

   ```sh
   books entity init ~/Documents/books/maple-lane --name "Maple Lane Design"
   ```

3. Copy your file into the folder. The name must be `books.beancount`.

   ```sh
   cp ~/main.beancount ~/Documents/books/maple-lane/books.beancount
   ```

4. Do a dry run. This checks the file and writes nothing.

   ```sh
   books ledger migrate --entity ~/Documents/books/maple-lane --dry-run
   ```

   When every line is readable, the first line starts with `Checked:`. Then
   you see counts and a note:

   ```text
     accounts: 7
     entries:  6
     postings: 12
     balances: 2
     note: books already exist here. A real run needs --force and a readable existing store.
   ```

   The note is expected. Step 2 made a starter set of accounts, and the real
   run replaces them with yours.

5. If the dry run refuses lines, fix them and run step 4 again. A refusal looks
   like this:

   ```text
   Nothing was imported: 1 line(s) in books.beancount are in a form Slashbooks cannot read. Fix or remove them, then run this again.
     Line 15: Slashbooks does not read 'pad' lines. Write the amount as a normal transaction instead.
   ```

   Many refusals go away if you let Beancount write out a flat copy of your
   file first. The copy fills in amounts you left blank, brings in included
   files, and lines up postings the way Slashbooks reads them.

   ```sh
   bean-query ~/main.beancount PRINT > ~/Documents/books/maple-lane/books.beancount
   ```

   The flat copy drops `option` lines, so your books get the title "Books".
   See the table under "Limits" for lines you still need to fix by hand.

6. Import for real. Use `--force` only on a new company folder like this one.
   It replaces the ledger with the entries from the file. It preserves source
   records such as transfer matches, but drops and counts posted source records
   that have no corresponding entry in the rebuild. It does not reset review
   or staging history. If the old ledger cannot be read, the import stops without
   replacing it. Follow the backup instructions in the error before retrying.

   ```sh
   books ledger migrate --entity ~/Documents/books/maple-lane --force
   ```

   You see `Migrated:` and the same counts as the dry run.

### Report example

```sh
books report pnl --entity ~/Documents/books/maple-lane --from 2025-01-01 --to 2025-01-31
```

### Check the result from a terminal

Export the books back to Beancount, check the copy, and compare account totals
with your original file.

```sh
books ledger snapshot --entity ~/Documents/books/maple-lane --output ~/maple-lane-check.beancount
bean-check ~/maple-lane-check.beancount
bean-query ~/main.beancount "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > ~/before.txt
bean-query ~/maple-lane-check.beancount "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > ~/after.txt
diff ~/before.txt ~/after.txt && echo "Same totals"
```

You should see `Same totals`. If `diff` prints lines, those accounts differ.
Stop and look at them before you use the new books.
