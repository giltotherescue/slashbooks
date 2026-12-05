# Beancount and hledger interop fixtures

All data is synthetic (a made-up studio, "Maple Lane Design").

- `ordinary.beancount`: a hand-written Beancount file in the usual style. It
  passes `bean-check` (Beancount 3.2.3).
- `ordinary.snapshot.beancount`: the exact `books ledger snapshot` output after
  `books ledger migrate` loads `ordinary.beancount`.
- `ordinary.journal`: the same books in hledger's usual style (passes
  `hledger check`, hledger 2.0).
- `hledger-export.beancount`: `hledger -f ordinary.journal print --export -x -O beancount`
  (hledger 2.0). Slashbooks refuses it: four-space postings and `1,200.00` amounts.
- `hledger-export-flattened.beancount`: `bean-query hledger-export.beancount PRINT`
  (beanquery 0.2.0). Slashbooks imports it.
- `unsupported-pad.beancount`: `ordinary.beancount` with its opening balance
  written as `pad` plus `balance`. Slashbooks refuses the `pad` line.
- `include-no-balance.beancount` (+ `included.beancount`),
  `txn-keyword-no-balance.beancount`, `four-space-no-balance.beancount`: files
  that once imported with a transaction silently missing, or crashed. They have
  no balance lines, so nothing else catches the loss.
- `two-currencies.beancount`: adds a EUR account to a USD company.
- `posting-comment.beancount`: a posting line that ends with `; comment`.
- `virtual-postings.journal`: an hledger journal with `( )` and `[ ]` virtual
  postings. hledger 2.0's Beancount export drops them without a warning; the
  hledger guide's step 2 stops on this file.

The evidence run that produced these is in the task report for the interop test
(Dec 5, 2026).
