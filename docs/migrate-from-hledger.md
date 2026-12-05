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

## Steps

1. Check that hledger accepts your journal.

   ```sh
   hledger -f ~/main.journal check
   ```

2. Check for virtual postings, then export the journal as Beancount. Virtual
   postings are the ones in `( )` or `[ ]`. hledger's Beancount export leaves
   them out without a warning, so this command stops before the export if it
   finds any. `--export` adds the `open` lines Beancount needs. `-x` writes
   out every amount.

   ```sh
   hledger -f ~/main.journal reg real:0 > ~/virtual-postings.txt && test ! -s ~/virtual-postings.txt && hledger -f ~/main.journal print --export -x -O beancount > ~/main-export.beancount
   ```

   If it stops, `~/virtual-postings.txt` lists the virtual postings. They
   will not come over. Do not go on unless you are sure you can leave them
   out. If you are, export with the second half only:
   `hledger -f ~/main.journal print --export -x -O beancount > ~/main-export.beancount`.

3. Check the export with Beancount.

   ```sh
   bean-check ~/main-export.beancount
   ```

4. Make a new company folder.

   ```sh
   books entity init ~/Documents/books/maple-lane --name "Maple Lane Design"
   ```

5. Let Beancount write a flat copy into the folder. Slashbooks refuses hledger's
   export as it is, because hledger indents postings four spaces and writes
   amounts like `1,200.00`. The flat copy fixes both. It does not add cents to
   whole amounts like `10 USD`. Slashbooks refuses those, so change them to
   `10.00 USD` by hand if the dry run names them.

   ```sh
   bean-query ~/main-export.beancount PRINT > ~/Documents/books/maple-lane/books.beancount
   ```

6. Do a dry run. This checks the file and writes nothing.

   ```sh
   books ledger migrate --entity ~/Documents/books/maple-lane --dry-run
   ```

   The first line starts with `Checked:`. Then you see counts and a note that
   a real run needs `--force`. The note is expected: step 4 made starter
   accounts, and the real run replaces them with yours. If lines are refused,
   see the Beancount guide's table of
   [refused lines](migrate-from-beancount.md#limits-and-when-another-tool-fits).

7. Import for real. Use `--force` only on a new company folder like this one.
   It replaces everything in the folder's books.

   ```sh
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
books ledger snapshot --entity ~/Documents/books/maple-lane --output ~/maple-lane-check.beancount
bean-query ~/main-export.beancount "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > ~/before.txt
bean-query ~/maple-lane-check.beancount "SELECT account, sum(position) AS total GROUP BY account ORDER BY account" > ~/after.txt
diff ~/before.txt ~/after.txt && echo "Same totals"
hledger -f ~/main.journal bal -N
books report trial-balance --entity ~/Documents/books/maple-lane --as-of 2025-12-31
```

Change `2025-12-31` to the last date in your journal. You should see
`Same totals`. The hledger and Slashbooks numbers should match account by
account. Slashbooks leaves out accounts with a zero total.
