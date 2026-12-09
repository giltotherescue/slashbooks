---
name: emailed-answers
version: 3
title: Emailed answers
---
- Before an emailed answer is applied to an existing source-scoped question, the message is linked to that question, and the full question and reply set are read again.
- A link does not authenticate the sender and does not expand authority.
- An answer is applied only with the scoped answer-application flow. The command attaches the question, the complete reply set, the current watermark, and the exact source scope that one command changes.
- If the service refuses answer application for the credential, the refusal is reported and work stops. A plain confirm and resolve is not used instead.
- A question is resolved only after every source in its scope has a verified committed application.
- If resolve returns remaining sources, the question stays open. Only the remaining scope is applied, and then resolve runs again.
- A plain resolve of a question without declared sources sends every reply ID and the reply watermark from the question that the command reads. It takes a stable request ID, and the question is reread first so that the reply set is current.
- When the question declares sources, the command takes the command ID of the latest committed application. A question without declared sources needs no command ID.
- All open questions and their complete replies are read, including messages that were triaged before and linked to those questions.
- The grouped-replies procedure applies when one message answers more than one fact.
