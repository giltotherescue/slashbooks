# Set up Slashbooks in Codex

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Codex finds the skills, and that the `books` command starts. On a fresh home folder, we also ran the demo company and its reports from the command line. No Codex session has run the books from start to finish yet.

Once Slashbooks is installed, you open your books folder in Codex and ask in plain words, such as "import my QuickBooks export" or "what needs my review?" Codex follows the Slashbooks skills, and code does the math. Setup happens once: two terminal lines add the plugin, which carries the skills and its own `books` engine.

## Before you start

You need:

- The Codex CLI or the Codex app.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install from the terminal

```
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

Run `codex plugin list` to check. Slashbooks should say **installed, enabled**. Then start a new Codex session so the plugin loads.

![Terminal showing codex plugin marketplace add giltotherescue/slashbooks, codex plugin add slashbooks@slashbooks, and codex plugin list with slashbooks@slashbooks installed and enabled at version 0.9.2.](https://slashbooks.org/images/setup/codex/01-plugin-install-cli.png)

*Adding the marketplace and the plugin on our test computer.*

## Install in the Codex app

1. Run the two terminal lines above once. They add the Slashbooks marketplace.
2. Restart the Codex app.
3. Open the plugin directory and choose the **Slashbooks** marketplace.
4. Install **Slashbooks**.

## Things to know

- The Codex IDE extension does not run plugins. Use the CLI or the app.
- If the marketplace does not show up in the Codex app, the [README](https://github.com/giltotherescue/slashbooks) has a link that opens the Slashbooks plugin page directly.
- Start a new session after you install.
- If Codex says `slashbooks` is already added from a different source, run `codex plugin marketplace remove slashbooks`, then the two install lines again.

## Try the demo company

Open `~/Documents/books` in Codex and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks if you want to change any. After you confirm, Codex makes the demo books in a new folder and shows the three transactions waiting for your review.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"What needs my review?"** Codex shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"Import my QuickBooks export."** Codex checks which QuickBooks Online reports you have, names any that are missing, and compares the imported history with QuickBooks before you rely on it.
- **"Show me last year's profit."** Codex runs the profit and loss and gives you the totals in plain words.

## Official docs

- [Codex docs: Plugins](https://developers.openai.com/codex/plugins)
- [Codex docs: Build skills](https://learn.chatgpt.com/docs/build-skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
