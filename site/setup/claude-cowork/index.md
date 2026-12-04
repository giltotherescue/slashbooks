# Set up Slashbooks in Claude Cowork

Status: Works (plugin). **Not tested end to end yet.** We have not tried these steps on a test computer yet. Cowork runs in the Claude desktop app on a paid plan. The steps follow Claude's own docs and the Slashbooks README.

In Cowork, you add Slashbooks by clicking through a few menus in the Claude desktop app. You do not need a terminal. Cowork follows the Slashbooks steps, and code does the math.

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

> Screenshot needed: The Plugins screen in Cowork, with the Add menu open and Add marketplace showing.

> Screenshot needed: The Add from a repository field with giltotherescue/slashbooks typed in.

> Screenshot needed: Slashbooks in the plugin list with its Install button.

Claude may offer to sync updates and ask for access to GitHub. You can skip that. To get a new version later, open the Slashbooks marketplace and click **Check for updates**.

## Things to know

- Cowork adds plugins from GitHub. It does not add them from a folder on your computer.
- If you see "URL not found," you picked the wrong Add option. Pick **Add marketplace**, then **Add from a repository**, then type `giltotherescue/slashbooks` with nothing before or after it.
- Cowork needs a paid Claude plan.

## Try the demo company

Open `~/Documents/books` in Cowork and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Claude docs: Use a Git repository as a marketplace](https://claude.com/docs/cowork/guide/plugins)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
