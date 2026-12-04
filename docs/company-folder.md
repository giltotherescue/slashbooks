# Your company folder

Each company folder holds the books files and what Slashbooks keeps about that
company. The main items are:

```text
acme-co/
├── entity.json
├── business-profile.md
├── trust-policy.json
├── staging/
├── review-queue/
├── learned-context/
├── ingestion/
└── reports/
```

By default, Slashbooks stores company data locally in the company directory you
choose, and the plugin does not host your books. Optionally, during onboarding you can
connect a folder to an online server that supports the Slashbooks client, where you and your
accountant share the same books. The plugin, commands and accounting rules are the
same in both cases. See [Local books and online books](cloud.md).

Context and preferences live there too:

- `business-profile.md` keeps human-readable business background and accountant
  context.
- `entity.json` stores structured settings such as legal structure, business
  type, dates, mappings, and jurisdiction context.
- `trust-policy.json` controls how conservative Slashbooks is before auto-posting
  repeat transactions.
- `learned-context/` records what Slashbooks learns from owner review decisions,
  such as usual categories for counterparties.
- `review-queue/` holds transactions waiting for owner judgment.
- The books themselves are kept in a file in this folder too. Back up the whole
  folder.

Credentials should live in `.env`, your OS credential store, or another local
ignored secrets file. The `books` command reads `./.env` from the current company
directory. Do not commit API keys, bank exports, QuickBooks exports, company
ledgers, generated reports, or entity directories.

When you need a Beancount file to inspect the books or to use with another tool,
make one from your books:

```sh
books ledger snapshot --entity ~/Documents/books/acme-co \
  --output ~/Documents/books/acme-co/books.beancount
```

The file is a snapshot for reading. Changes you make to it do not flow back into
your books. See [imports](imports.md) for more.
