---
name: mail-triage
version: 3
title: Mail triage
---
- Released incoming messages are fetched through the service mail interface. If the environment has no mail interface, that is stated, and none is invented.
- Each message and every listed attachment is read with the ordinary file commands.
- Each message is related to the books: receipts and invoices are matched to transactions, and duplicates and irrelevant messages are found.
- A factual answer is used within standing authority. A scoped question is asked when facts conflict or are not enough.
- After each message, exactly one disposition is recorded: `recorded` with a committed command ID, `needs_answer` with an open question ID, or `no_action`.
- Each disposition carries a short plain-language summary that states what was applied, what remains, and the missing fact or blocker for each remaining part.
- Command IDs and implementation terms stay out of the summary, so a customer can read it.
- A disposition is recorded only after the matching accounting command or question succeeds. An uncertain or unprocessed message is not marked complete.
- At the start of the run, the held-email summary is read with the held-mail command. If the held count is above zero, the person is told plainly, for example "3 emails are waiting for your review in Inbox", and given the review link that the command returns.
- Held email is never read, released, forwarded or acted on. The summary has no sender, subject or content, and a person reviews it in Inbox.
- The mail is fetched again after the batch, and the run continues until no actionable mail remains or the run budget needs a checkpoint.
