# Set up Slashbooks in Claude Cowork

Status: From docs only. **Not tested end to end yet.** We have not tried these steps on a test computer yet. Cowork runs in the Claude desktop app on a paid plan. The steps follow Claude's own docs and the Slashbooks README.

Once Slashbooks is installed, you open your books folder in Cowork and ask in plain words, such as "set up my books" or "show me last year's profit." Cowork follows the Slashbooks skills, and code does the math. You add Slashbooks once by clicking through a few menus in the Claude desktop app. You do not need a terminal.

## Before you start

You need:

- The Claude desktop app on a paid Claude plan.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install the plugin

1. Open the Claude desktop app and click the **Cowork** tab.
2. Open **Customize**, then **Plugins**.
3. Click **Add** (it may look like **+**), then **Add marketplace**.
4. Choose **Add from a repository**. Type `giltotherescue/slashbooks` and add it.
5. Find **Slashbooks** in the list and click **Install**.
6. Open your books folder in Cowork.

Claude may offer to sync updates and ask for access to GitHub. You can skip that. To get a new version later, open the Slashbooks marketplace and click **Check for updates**.

## Things to know

- Cowork adds plugins from GitHub. It does not add them from a folder on your computer.
- If you see "URL not found," you picked the wrong Add option. Pick **Add marketplace**, then **Add from a repository**, then type `giltotherescue/slashbooks` with nothing before or after it.
- Cowork needs a paid Claude plan.

## Try the demo company

Open `~/Documents/books` in Cowork and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm or change them. Then Cowork makes the demo books in a new folder and shows you the three transactions waiting for review.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Set up my books."** Cowork asks about your real business one question at a time and shows your answers back before it makes the company folder.
- **"Show me last year's profit."** Cowork runs the profit and loss and tells you the totals in plain words.
- **"What is waiting for me?"** Cowork lists each held transaction with the engine's best guess and why it asked. Nothing posts until you answer.

## Official docs

- [Claude docs: Use a Git repository as a marketplace](https://claude.com/docs/cowork/guide/plugins)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
