# Move your hledger books into Slashbooks

This guide is for people who keep their books in an hledger journal and want to
try Slashbooks. Slashbooks keeps your books in a folder on your computer. Code
does the math, and it refuses entries that do not balance.

Slashbooks does not read hledger journals directly. The route below turns your
journal into Beancount with hledger, cleans it up with Beancount, and then
imports it. We tested it with hledger 2.0 and Beancount 3.2.3 on a small
made-up journal. It has not been tried on a large real journal yet.

## Before you start

- Slashbooks and its `books` command. See [Install](../README.md#install).
- hledger, for the export.
- Two Python packages from the Beancount project: `beancount` gives you
  `bean-check`, and `beanquery` gives you `bean-query`. Installing `beancount`
  alone does not give you `bean-query`. If you do not have both, this installs
  them in their own folder and checks them. It stops if `~/beancount-tools`
  already exists.

  ```sh
  test ! -e ~/beancount-tools && python3 -m venv ~/beancount-tools && ~/beancount-tools/bin/python -m pip install beancount beanquery && export PATH="$HOME/beancount-tools/bin:$PATH" && bean-check --version && bean-query --version
  ```

  Run the guide in the same terminal, so `bean-check` and `bean-query` stay
  on your path.
- Books in one currency with two decimal places. hledger writes `$` as `USD`.
  A new company starts in USD. For another currency, set it with
  `books entity set-currency` right after you make the company folder. See
  [Company currency](company-currency.md#set-the-currency).

In the commands below, change `~/main.journal` to the path of your journal and
`~/Documents/books/maple-lane` to the folder you want for this company. The
company folder must be outside the Slashbooks source folder.
Run the steps in the same terminal. If a command fails, stop and fix the
problem before continuing.

## Steps

1. Check the journal and look for virtual postings, then export and check a
   fresh copy. Virtual postings are the ones in `( )` or `[ ]`. hledger's
   Beancount export leaves them out without a warning. `--export` adds the
   `open` lines Beancount needs. `-x` writes out every amount.

   ```sh
   migration_dir=$(mktemp -d "$HOME/hledger-migration.XXXXXX") &&
     hledger -f ~/main.journal check &&
     hledger -f ~/main.journal reg real:0 > "$migration_dir/virtual-postings.txt" &&
     test ! -s "$migration_dir/virtual-postings.txt" &&
     hledger -f ~/main.journal print --export -x -O beancount > "$migration_dir/export.beancount" &&
     test -s "$migration_dir/export.beancount" &&
     bean-check "$migration_dir/export.beancount" &&
     bean-query "$migration_dir/export.beancount" PRINT > "$migration_dir/flat.beancount" &&
     test -s "$migration_dir/flat.beancount" &&
     bean-check "$migration_dir/flat.beancount" &&
     mv "$migration_dir/flat.beancount" "$migration_dir/import.beancount"
   ```

   If `virtual-postings.txt` in the new folder lists any postings, stop.
   Do not bypass the check or reuse an old export. Stay with hledger if you
   need those postings. The command creates `import.beancount` only after
   Beancount has checked both the export and the nonempty flat copy.

2. Make a new company folder.

   ```sh
   test -s "${migration_dir:?Run step 1 first}/import.beancount" &&
     books entity init ~/Documents/books/maple-lane --name "Maple Lane Design"
   ```

3. Copy the checked file into the company folder. The conversion in step 1
   fixes hledger's four-space posting indents and amounts like `1,200.00`.
   It does not add cents to whole amounts like `10 USD`. Slashbooks refuses
   those, so change them to `10.00 USD` by hand if the dry run names them.

   ```sh
   test -s "${migration_dir:?Run step 1 first}/import.beancount" &&
     cp "$migration_dir/import.beancount" ~/Documents/books/maple-lane/books.beancount
   ```

4. Do a dry run. This checks the file and writes nothing.

   ```sh
   test -s "${migration_dir:?Run step 1 first}/import.beancount" &&
     test -s ~/Documents/books/maple-lane/books.beancount &&
     books ledger migrate --entity ~/Documents/books/maple-lane --dry-run
   ```

   The first line starts with `Checked:`. Then you see counts and a note that
   a real run needs `--force`. The note is expected: step 2 made starter
   accounts, and the real run replaces them with yours. Stop if there are
   zero entries or if the entry or posting counts do not match the journal
   you meant to import. If lines are refused, see the Beancount guide's table of
   [refused lines](migrate-from-beancount.md#limits-and-when-another-tool-fits).

5. Import for real only after the dry run succeeds and its counts match.
   Use `--force` only on a new company folder like this one. It replaces
   everything in the folder's books.

   ```sh
   test -s "${migration_dir:?Run step 1 first}/import.beancount" &&
     test -s ~/Documents/books/maple-lane/books.beancount &&
     books ledger migrate --entity ~/Documents/books/maple-lane --force
   ```

## What to expect

These changes come from hledger's export, and we saw each one in the test:

- Each part of an account name starts with a capital letter:
  `liabilities:creditcard` becomes `Liabilities:Creditcard`. Spaces become
  dashes: `equity:opening balances` becomes `Equity:Opening-balances`.
- Each account opens on the date of its first use.
- Balance assertions such as `= $6,142.50` are not in the export, so
  Slashbooks cannot check them.
- Tags become metadata. The books get the title "Books".

## Limits and when another tool fits

- Going back from Slashbooks to hledger was not tested. Slashbooks exports
  Beancount, and hledger 2.0 could not read that file in our test.
- Every limit in the [Beancount guide](migrate-from-beancount.md#limits-and-when-another-tool-fits)
  applies here too: one currency, two decimals, no costs or prices.
- hledger is a better fit if you track several currencies, investments, or
  time.
- The engine checks that each entry balances. It does not check that a
  category is right. A person still needs to review that.

## Check your result

Export the books from Slashbooks and compare account totals with the Beancount
copy you imported. Then look at hledger's totals next to the Slashbooks trial
balance.

```sh
test -s "${migration_dir:?Run step 1 first}/import.beancount" &&
  books ledger snapshot --entity ~/Documents/books/maple-lane --output "$migration_dir/snapshot.beancount" &&
  test -s "$migration_dir/export.beancount" && test -s "$migration_dir/snapshot.beancount" &&
  bean-check "$migration_dir/export.beancount" && bean-check "$migration_dir/snapshot.beancount" &&
  bean-query "$migration_dir/export.beancount" "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > "$migration_dir/before.txt" &&
  bean-query "$migration_dir/snapshot.beancount" "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > "$migration_dir/after.txt" &&
  test -s "$migration_dir/before.txt" && test -s "$migration_dir/after.txt" &&
  diff "$migration_dir/before.txt" "$migration_dir/after.txt" && echo "Same totals" &&
  hledger -f ~/main.journal bal -N &&
  books report trial-balance --entity ~/Documents/books/maple-lane --as-of 2025-12-31
```

Change `2025-12-31` to the last date in your journal. You should see
`Same totals`. The hledger and Slashbooks numbers should match account by
account. Slashbooks leaves out accounts with a zero total.
