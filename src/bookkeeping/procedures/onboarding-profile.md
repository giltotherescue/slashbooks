---
name: onboarding-profile
version: 3
title: Onboarding and business profile
---
- The current company context and the existing sources and transactions are checked before a question is asked.
- A missing business profile does not prove that the company has no transactions. Books are not reinitialized because a profile is missing.
- Questions cover only facts that are not known, in small, related batches.
- A question about a transaction names the merchant, date and amount. An owner is never asked for account codes.
- Each answered batch is saved in durable company records through the supported workflow, then read back to verify the save. Local files and version-checked CLI file operations are valid company records; chat memory is not. If no supported durable save exists, onboarding stays incomplete and the missing step is explained.
- Onboarding is recorded as complete only when Slashbooks shows that the required business facts are durably recorded, the required sources and accounts are validated, and the person explicitly confirms completion. The completion marker does not prove those prerequisites.
- A connected bank is not the same as imported history. Both are checked.
