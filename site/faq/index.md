# Common questions

Short answers about Slashbooks. If yours is not here, ask on GitHub: https://github.com/giltotherescue/slashbooks/issues

## The basics

### Does the AI do the math?

No. Code does the math. The Slashbooks engine posts entries, checks balances, and builds reports. The same entries always give the same totals. The AI agent runs the steps, suggests categories, and asks you about anything unclear. The model's temperature does not touch the math, so you do not need to lower it to get steady numbers.

New or unclear transactions wait for your answer. A log records every change to your books.

### What does it cost?

Slashbooks is free and open source under Apache-2.0. Your AI app and any data services you connect, such as a bank feed, have their own costs.

### Is it ready to use?

Slashbooks is beta software. Start with the demo company, review what it makes, and check that your business fits what it covers. Have your accountant review the books before you file taxes.

### Can I use it for personal finances?

Slashbooks is built for a small business. Its accounts, reports, and accountant files assume a business. It fits well if you freelance, run a side business, or own a single-member LLC. It has no budgets, and we have not designed or tested it for household money.

## Agents and setup

### Which AI agents can use it?

Claude Cowork, Claude Code, Codex, and Antigravity install it as a plugin. Windsurf (now Devin Desktop), Cline, OpenCode, Amp, Goose, OpenClaw, Hermes, Kilo Code, Qwen Code, Crush, and Zed read its skills folder. Gemini CLI and Aider need extra steps.

Each agent has its own setup guide. No agent has run the books from start to finish in a recorded test yet, and each guide says what we checked.

### Do I need to be technical?

No. Once Slashbooks is installed, you talk to your agent in plain words, such as "close last month" or "what needs my review?" The agent runs the engine and shows you the results. Installing takes a few clicks in Claude Cowork, or two typed lines in Claude Code or Codex. Agents that read a skills folder need a few terminal commands once, and each setup guide lists them. Start with the demo company to check your setup.

### Does it work with local models?

The Slashbooks engine runs on your computer and does not call any AI model. Any agent that can run commands on your computer can use it, including one that runs a local model. We have not tried local models, so start with the demo company and check the results.

### Can an always-on assistant do my books on a schedule?

It can prepare the books on a schedule if it can run the `books` command and you give it access to the company. Tell it which steps it may do. A schedule does not give it the right to close a month. Slashbooks records accounting. It does not move money.

## Your data

### Where do my books live?

By default, each company's books are files in a folder on your computer. You can choose to link a folder to an online server, and then the shared books live on that server. Your AI app and the connections you turn on see the data they need for their work, so choose their access with care.

### What if I stop using it?

Your books are files on your computer, and they stay yours. You can also export them as Excel, CSV, or Beancount-style plain text. Books kept on an online server can be exported too. Keep your receipts and backups with them.

## Accounting

### Can I hand my books to my accountant at year end?

Yes. Slashbooks exports the Excel workbook and CSV files accountants usually ask for. It can also export a trial balance grouped by tax form line. Your accountant still reviews the books, and we cannot promise they will sign off. Slashbooks is not tax advice.

### Does it handle accruals?

Cash books are the default. You can turn on accrual books for one company, in one currency, for a services or SaaS business. They track unpaid bills and invoices, spread prepaid costs and customer prepayments over time, and record straight-line depreciation.

Slashbooks does not calculate payroll, taxes, tax depreciation, inventory costs, or complex revenue contracts. Accruals are easy to get wrong, so have your accountant review them.

### I already use QuickBooks. Can I bring my history over?

Yes, with some care. There is no one-click move. Bring over your QuickBooks history first and keep the same basis, cash or accrual. Match your opening balances. Then compare Slashbooks with your QuickBooks reports for the same months before you rely on it. Slashbooks does not sync back to QuickBooks.

### How does my bank activity get in?

Use a bank feed through BankSync, connect Stripe or Mercury, or give the agent statement files (CSV, OFX, QFX, or QBO). Connectors only read. Nothing is sent back to your bank or other source.

## Still have a question?

- [How Slashbooks works](https://slashbooks.org/how-it-works/) and [can an AI agent do small-business bookkeeping?](https://slashbooks.org/can-an-ai-agent-do-bookkeeping/)
- [How to switch from QuickBooks to a coding agent](https://slashbooks.org/switch-from-quickbooks/) and [accountant and tax-time handoff](https://slashbooks.org/accountant-tax-handoff/)
- [Setup guides](https://slashbooks.org/setup/)
- [Slashbooks vs QuickBooks](https://slashbooks.org/vs-quickbooks/), [vs outsourced bookkeeping](https://slashbooks.org/vs-bench/), [vs Beancount](https://slashbooks.org/vs-beancount/), and [vs hledger](https://slashbooks.org/vs-hledger/)
- [Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Do not post bank data or account numbers.
