# Set up Slashbooks in Codex

Status: Works (plugin). **Not tested end to end yet.** On a test computer, we checked the install, that Codex finds the skills, and that the `books` command starts. No Codex session has run the books from start to finish yet.

Codex installs Slashbooks as a plugin. The plugin carries the skills and its own `books` command. Codex follows the steps, and code does the math.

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

> Screenshot needed: The plugin directory in the Codex app with the Slashbooks marketplace selected.

## Things to know

- The Codex IDE extension does not run plugins. Use the CLI or the app.
- If the marketplace does not show up in the Codex app, the [README](https://github.com/giltotherescue/slashbooks#for-developers) has a link that opens the Slashbooks plugin page directly.
- Start a new session after you install.
- If Codex says `slashbooks` is already added from a different source, run `codex plugin marketplace remove slashbooks`, then the two install lines again.

## Try the demo company

Open `~/Documents/books` in Codex and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Codex docs: Plugins](https://developers.openai.com/codex/plugins)
- [Codex docs: Build skills](https://learn.chatgpt.com/docs/build-skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
