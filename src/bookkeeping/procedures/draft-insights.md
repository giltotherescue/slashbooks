---
name: draft-insights
version: 2
title: Draft insights
---
- A draft insight is made only when current engine reports contain the exact totals.
- A draft insight is for review only. A human reviews it before anyone sees it.
- Each draft has a durable request ID, so a retry does not make a second draft.
- Each claim has the shape of a report kind, a metric, and an exact string value copied from the engine report.
- Prose, uncited values and derived arithmetic are not submitted. The service writes the label and checks every claim against the report.
- If the service has no insight interface for the credential, none is made up, and the report says the draft is not possible.
