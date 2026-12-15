# Slashbooks documentation

Slashbooks keeps your books with your AI agent. You ask in plain words, and the
agent runs the Slashbooks engine. Code does the math, so the same input always
gives the same numbers. Your books are files on your own computer.

The guides in the first part are for owners. Each one starts with what to ask
your agent. The references at the end are for agents and developers.

## Start and run your books

- [Doing your books](doing-your-books.md): What to say to your agent, from setup to the monthly close and tax time.
- [Your company folder](company-folder.md): What is in each company's folder, and what not to edit by hand.
- [Company currency](company-currency.md): Pick the one currency your books use.
- [Windows](windows.md): Use Slashbooks on a Windows computer.
- [For accountants](for-accountants.md): Get your books ready for your accountant, and a page to send them.
- [Philosophy](philosophy.md): Why the agent guides the work and the engine does the math.

## Bring in bank and card activity

- [BankSync](banksync.md): Connect bank and card feeds.
- [Connectors](connectors.md): The data sources Slashbooks can read.
- [File imports](imports.md): Bring in bank and card statements and QuickBooks exports.
- [Stripe accounting](stripe-accounting.md): Record Stripe payouts, fees, and refunds in cash books.

<a id="migrate-books"></a>

## Move from another tool

- [From QuickBooks](migrate-from-quickbooks.md): Start from your QuickBooks balances on one date.
- [QuickBooks transaction history](quickbooks-history.md): Bank rows that wait after a full QuickBooks history import.
- [From Beancount](migrate-from-beancount.md): Move a Beancount file into Slashbooks.
- [From hledger](migrate-from-hledger.md): Move an hledger journal into Slashbooks.

<a id="account-report-and-prepare-tax-handoff"></a>

## Reports and tax time

- [Financial statements](statements.md): Ask for and read your reports.
- [Accrual bookkeeping](accrual.md): What to ask when your books track unpaid bills, invoices, and prepaid costs.
- [Tax handoff](tax-handoff.md): Get a draft tax map and export for your accountant.
- [Accuracy report](accuracy-report.md): See how often Slashbooks picked the right category.

## For agents and developers

Exact commands, file formats, and engine rules. You do not need these to do
your books; your agent reads them when it needs to.

### Bring in data

- [Stripe invoices](stripe-invoices.md): Bring invoice documents into the business commands for review.
- [QuickBooks sync](quickbooks-sync.md): Prepare initial and repeated provider snapshots.
- [Hosted migration](hosted-migration.md): Move existing Slashbooks books to an empty hosted destination.
- [Chart adoption](chart-adoption.md): Preview and apply a reviewed account mapping.
- [Local and online books](cloud.md): Set up shared books on a server that supports the client.

### Accounting records and schedules

- [Accrual intake](accrual-intake.md): Turn supporting documents into reviewable accounting requests.
- [Accrual recipes](accrual-recipes.md): Walk through common accrual entries using synthetic examples.
- [Business records](business.md): Maintain customers, vendors, invoices, bills, and payment records.
- [Cash schedules](cash-schedules.md): Build a 13-week schedule from cash and explicit assumptions.
- [1099 review](tax1099.md): Review payment facts and prepare a CPA handoff and recipient copies.

### Automate and inspect work

- [Routines](routine.md): Plan recurring work with explicit approval and authority boundaries.
- [Routine conditions](routine-conditions.md): Set the checks that narrow approved rules.
- [Standing policy](standing-policy.md): Preflight automated preparation under an approved policy.
- [Agent controls](agent-controls.md): Apply trusted host controls to a command.
- [Provenance](provenance.md): Record whether values came from an agent or a person.
- [Change sets](change-sets.md): Read the rows and positions affected by a ledger write.
- [Work events](work-events.md): See what a command did in counts.

### Develop and test

- [Development notes](development.md): Use local demo books and test a checkout or plugin change.
- [Agent conformance](agent-conformance.md): Run a synthetic suite that checks how an agent follows the skills.
