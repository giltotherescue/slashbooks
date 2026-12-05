# Set up Slashbooks in GitHub Copilot CLI

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Copilot CLI finds the skills, and that the `books` command starts. No Copilot CLI session has run the books from start to finish yet.

GitHub Copilot CLI can install Slashbooks from its marketplace, the same way Claude Code does. You get all 13 skills and the `books` command in one step. Copilot follows the steps, and code does the math.

## Before you start

You need:

- GitHub Copilot CLI and a Copilot sign-in.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install the plugin

```
copilot plugin marketplace add giltotherescue/slashbooks
copilot plugin install slashbooks@slashbooks
copilot plugin list
```

The list should show `slashbooks@slashbooks` with a version number. Then start Copilot in your books folder.

![Terminal showing copilot plugin marketplace add giltotherescue/slashbooks, copilot plugin install slashbooks@slashbooks installing 13 skills, and copilot plugin list showing slashbooks@slashbooks at version 0.9.2.](https://slashbooks.org/images/setup/copilot-cli/01-plugin-marketplace-install.png)

*The marketplace install on our test computer.*

## Things to know

- Use the marketplace form shown above. Copilot also took `copilot plugin install giltotherescue/slashbooks`, but it warned that direct installs from a repo will stop working in a future release.
- You can install the plugin without signing in. You need a Copilot sign-in to use it.
- This guide is for Copilot CLI on your computer. The Copilot cloud agent runs in a GitHub sandbox, away from your files, so it has no guide here.

## Try the demo company

Open `~/Documents/books` in Copilot CLI and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [GitHub docs: Find and install plugins](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing)
- [GitHub docs: CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)
- [GitHub docs: Add skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
