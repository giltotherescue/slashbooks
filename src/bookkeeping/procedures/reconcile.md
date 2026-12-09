---
name: reconcile
version: 2
title: Reconcile balances
---
- An account is reconciled only against a balance and a statement or provider record that the source supplied.
- The source balance, opening balance, activity total, snapshot time and evidence reference are passed to the engine command, and none of them is estimated.
- If the evidence is missing or does not match, the difference is reported. A balance is not adjusted to make it match.
- A missing statement for one account does not block unrelated categorization.
- A possible duplicate is decided with the engine duplicate commands, and marked duplicate or distinct only when the evidence shows which.
