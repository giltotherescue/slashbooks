# Slashbooks demo transcript: the engine refuses a bad entry

This is the full terminal text shown in `demo.gif`. It comes from a real run
against the fictional Northstar Metrics LLC demo company. The output is
copied as printed. Lines that start with `#` are captions typed as shell
comments. To rebuild it, follow `README.md` in this folder.

**The agent proposes. The engine checks the math.** Real commands and real output from the fictional Northstar Metrics demo. By default, your books are files in a folder on your computer.

## 1. Make a demo company in a local folder

One review item is a $1,180 charge from North Pier Event Space.

```console
$ books demo init northstar-demo | grep -E "Posted|Queued"
  Posted demo entries: 373
  Queued for review:   3
$ cd northstar-demo
$ books queue show --entity . --item demo-review-001 \
    | grep -E '"(description|amount)"'
  "amount": "-1180.00",
  "description": "North Pier Event Space",
```

## 2. The agent splits the charge. The parts add up to $1,080.

The engine refuses the entry and nothing is saved.

```console
# Agent: split this charge into meals and travel
$ books queue propose-split --entity . \
    --source-id demo-review-001 \
    --posting "Expenses:Meals=900.00" \
    --posting "Expenses:Travel=180.00" \
    --reasoning "Split venue charge"
Error: Split allocations must total the inverse of the source amount (1180.00); received 1080.00.
$ echo "exit code $?"
exit code 1
```

The command exits with code 1 and the engine saves nothing. The parts add up to $1,080, and the charge was $1,180.

## 3. The agent fixes the split so it adds up to $1,180.

The engine accepts it as a proposal. A person still confirms it.

```console
# Agent: try again with parts that add up
$ books queue propose-split --entity . \
    --source-id demo-review-001 \
    --posting "Expenses:Meals=1000.00" \
    --posting "Expenses:Travel=180.00" \
    --reasoning "Split venue charge"
Proposed split: demo-review-001
```

The command exits with code 0. The split waits in the review queue until a person confirms it.

## 4. Run the same report twice. Get the same totals.

Code does the math, so the answer does not change between runs.

```console
# Profit and loss for 2025, two times
$ books report pnl --entity . --from 2025-01-01 --to 2025-12-31 \
    --format text > run1.txt
$ books report pnl --entity . --from 2025-01-01 --to 2025-12-31 \
    --format text > run2.txt
$ grep -E "Total|Net Income" run1.txt run2.txt
run1.txt:  Total Revenue                                368,290.00
run1.txt:  Total Expenses                                95,944.17
run1.txt:Net Income                                     272,345.83
run2.txt:  Total Revenue                                368,290.00
run2.txt:  Total Expenses                                95,944.17
run2.txt:Net Income                                     272,345.83
$ diff run1.txt run2.txt && echo "No differences"
No differences
```

Both runs print the same totals, and `diff` finds no differences between the two files.

## 5. What it can't catch: a wrong category that adds up.

You confirm each item in the review queue. Your accountant reviews the books.

```console
# Agent: file the whole $1,180 under Software
$ books queue propose-split --entity . \
    --source-id demo-review-001 \
    --posting "Expenses:Software=1180.00" \
    --reasoning "Venue charge"
Proposed split: demo-review-001
$ books queue list --entity .
  [open] demo-review-001  2025-06-27  Split transaction
  [open] demo-review-002  2025-09-28  Income:Consulting
  [open] demo-review-003  2026-03-19  Expenses:Software
```

The engine accepts this split because its one part adds up to $1,180. It cannot tell a venue from a software bill. The item stays open in the review queue: you confirm or fix each one there, and your accountant reviews the books. This step replaced the split proposed in step 3. Nothing from this review item was posted.

In step 1 the output of `books demo init` goes through `grep` so the frame shows only the entry and review counts. `books queue show` prints the whole review item as JSON; `grep` keeps the two lines that matter here.
