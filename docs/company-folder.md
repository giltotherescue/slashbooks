# Your company folder

Each company gets its own folder on your computer, such as
`~/Documents/books/acme-co/`. The folder holds your books and what Slashbooks
learns about the company. You own these files. You can back them up, read them,
and keep them if you stop using Slashbooks.

## What to ask your agent

- "Set up books for this company here." The agent asks about your business, then
  creates the company folder and shows you what it made.
- "What is in my company folder?" The agent lists the main files and says what
  each one is for.
- "Make a Beancount copy of my books." The agent saves a plain text file of your
  books in the folder and tells you where it is.

## What is in the folder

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

- `business-profile.md` is plain background about your business, written for
  people, including notes for your accountant.
- `entity.json` holds settings such as legal structure, business type, dates,
  account mappings, and where you are located.
- `trust-policy.json` sets how careful Slashbooks is before it records a repeat
  transaction on its own.
- `learned-context/` records what Slashbooks learns from your review answers,
  such as the usual category for a vendor.
- `review-queue/` holds transactions waiting for your answer.
- For local books, the books themselves are kept in a file in this folder too.

By default, your books stay in this folder on your computer. The plugin does not
host your books. If you want, you can link a folder to an online server during
setup, so you and your accountant share the same books. The plugin, commands and
accounting rules are the same either way. See
[Local books and online books](cloud.md).

## Keep it private

Keep API keys in a `.env` file in the company folder, in your computer's
password store, or in another private file that is never shared. Do not put API
keys, bank exports, QuickBooks exports, your books, generated reports, or company
folders in a public code repository.

A Beancount copy is for reading only. Changes you make to it do not flow back
into your books.

## For agents and developers

The rest of this page is the exact reference your agent follows. You do not
need it to do your books.

Credentials should live in `.env`, your OS credential store, or another local
ignored secrets file. The `books` command reads `./.env` from the current company
directory.

When you need a Beancount file to inspect the books or to use with another tool,
make one from your books:

```sh
books ledger snapshot --entity ~/Documents/books/acme-co \
  --output ~/Documents/books/acme-co/books.beancount
```

The file is a snapshot for reading. Changes you make to it do not flow back into
your books. See [imports](imports.md) for more.
