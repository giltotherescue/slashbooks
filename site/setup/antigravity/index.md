# Set up Slashbooks in Antigravity

Status: Works (plugin). **Not tested end to end yet.** On a test computer, we checked the install, that Antigravity finds the skills, and that the `books` command starts. No Antigravity session has run the books from start to finish yet.

The Antigravity CLI can install Slashbooks straight from GitHub. It turns the Claude Code plugin into its own format as it installs. Antigravity follows the steps, and code does the math.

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

> Screenshot needed: The Customizations screen in the Antigravity app, on the Installed view, listing Slashbooks.

## Things to know

- `agy plugin validate` says the repo looks like a Claude Code plugin and will not load as is. You can ignore that. `agy plugin install` converts it, and the install worked.
- Antigravity reads workspace skills from `.agents/skills/` and your own skills from `~/.gemini/config/skills/`.
- The Antigravity installer may add a line to your shell profile to put `agy` on your PATH.

## Try the demo company

Open `~/Documents/books` in Antigravity and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Antigravity docs: Plugins](https://antigravity.google/docs/plugins/)
- [Antigravity docs: Skills](https://antigravity.google/docs/skills/)
- [Antigravity docs: How customizations are found](https://antigravity.google/docs/customization-discovery/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
