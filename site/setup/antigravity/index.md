# Set up Slashbooks in Antigravity

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Antigravity finds the skills, and that the `books` command starts. No Antigravity session has run the books from start to finish yet.

Once Slashbooks is installed, you open your books folder in Antigravity and ask in plain words, such as "close last month" or "get my books ready for my accountant." Antigravity follows the Slashbooks skills, and code does the math. Setup is one install command, run once. The Antigravity CLI installs Slashbooks straight from GitHub and turns the Claude Code plugin into its own format as it installs.

## Before you start

You need:

- The Antigravity CLI (`agy`).
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install from the terminal

```
agy plugin install https://github.com/giltotherescue/slashbooks
agy plugin list
```

The list should show **slashbooks (enabled)** with 13 skills. Then start `agy` in your books folder.

![Terminal showing agy plugin install with the Slashbooks GitHub address installing 13 skills, then agy plugin list showing slashbooks enabled at version 0.9.2 with source claude-code.](https://slashbooks.org/images/setup/antigravity/01-plugin-install-cli.png)

*The plugin install on our test computer, with Antigravity CLI 1.5.24.*

## The Antigravity app

The app and the CLI share the same plugins, so a CLI install should show up in the app too. Nobody has checked this in the app yet. Look under **Customizations**, then **Installed**.

## Things to know

- `agy plugin validate` says the repo looks like a Claude Code plugin and will not load as is. You can ignore that. `agy plugin install` converts it, and the install worked.
- Antigravity reads workspace skills from `.agents/skills/` and your own skills from `~/.gemini/config/skills/`.
- The Antigravity installer may add a line to your shell profile to put `agy` on your PATH.

## Try the demo company

Open `~/Documents/books` in Antigravity and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks whether you want to change any. Once you confirm, Antigravity makes the demo books in a new folder and lists three transactions that wait for you.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Close last month."** Antigravity brings in new bank and card activity, checks each account against its statement, and lists what still needs you.
- **"Get my books ready for my accountant."** Antigravity runs the checks first. If they pass, it makes CSV files and, when the Excel add-on is installed, the Excel workbook. If not, it says what to fix.
- **"Which transactions are waiting on me?"** Antigravity shows each one with the engine's best guess and the reason it stopped.

## Official docs

- [Antigravity docs: Plugins](https://antigravity.google/docs/plugins/)
- [Antigravity docs: Skills](https://antigravity.google/docs/skills/)
- [Antigravity docs: How customizations are found](https://antigravity.google/docs/customization-discovery/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
