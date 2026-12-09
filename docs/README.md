# Slashbooks documentation

## Start and run your books

- [Doing your books](doing-your-books.md): Follow the bookkeeping workflow from setup to close.
- [Your company folder](company-folder.md): Find the books, supporting files, and generated reports.
- [Company currency](company-currency.md): Choose a base currency and understand the single-currency rules.
- [Local and online books](cloud.md): Set up shared books on a server that supports the client.
- [Windows](windows.md): Run the plugin on Windows and choose a drive for private storage.
- [For accountants](for-accountants.md): Review the books and use the accountant handoff.
- [Philosophy](philosophy.md): Understand why the agent guides the work and the engine does the math.

## Bring in data

- [BankSync](banksync.md): Connect bank and card feeds.
- [Connectors](connectors.md): Choose a built-in source or write a company-specific connector.
- [File imports](imports.md): Import bank and card statements, Amex activity, and QuickBooks exports.
- [Stripe accounting](stripe-accounting.md): Review and post the cash-basis Stripe clearing workflow.
- [Stripe invoices](stripe-invoices.md): Bring invoice documents into the business commands for review.
- [QuickBooks sync](quickbooks-sync.md): Prepare initial and repeated provider snapshots.
- [QuickBooks transaction history](quickbooks-history.md): Preview and apply native ledger imports from collected evidence.

## Migrate books

- [From Beancount](migrate-from-beancount.md): Preview and import a supported subset of a Beancount file.
- [From hledger](migrate-from-hledger.md): Check a journal export before importing it through Beancount.
- [From QuickBooks](migrate-from-quickbooks.md): Check your home currency and bring over opening balances.
- [Hosted migration](hosted-migration.md): Move existing Slashbooks books to an empty hosted destination.
- [Chart adoption](chart-adoption.md): Preview and apply a reviewed account mapping.

## Account, report, and prepare tax handoff

- [Accrual bookkeeping](accrual.md): Understand recognition, settlement, and accrual setup.
- [Accrual intake](accrual-intake.md): Turn supporting documents into reviewable accounting requests.
- [Accrual recipes](accrual-recipes.md): Walk through common accrual entries using synthetic examples.
- [Business records](business.md): Maintain customers, vendors, invoices, bills, and payment records.
- [Financial statements](statements.md): Generate and read the engine's financial reports.
- [Cash schedules](cash-schedules.md): Build a 13-week schedule from cash and explicit assumptions.
- [Tax handoff](tax-handoff.md): Prepare a draft tax map and export for review.
- [1099 review](tax1099.md): Review payment facts and prepare a CPA handoff and recipient copies.
- [Accuracy report](accuracy-report.md): Measure categorization against reviewed ground truth.

## Automate and inspect work

- [Routines](routine.md): Plan recurring work with explicit approval and authority boundaries.
- [Routine conditions](routine-conditions.md): Set the checks that narrow approved rules.
- [Standing policy](standing-policy.md): Preflight automated preparation under an approved policy.
- [Agent controls](agent-controls.md): Apply trusted host controls to a command.
- [Provenance](provenance.md): Record whether values came from an agent or a person.
- [Change sets](change-sets.md): Read the rows and positions affected by a ledger write.
- [Work events](work-events.md): See what a command did in counts.

## Develop and test

- [Development notes](development.md): Use local demo books and test a checkout or plugin change.
- [Agent conformance](agent-conformance.md): Run a synthetic suite that checks how an agent follows the skills.
