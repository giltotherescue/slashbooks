# Set up Slashbooks in Claude Code

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Claude Code finds the skills, and that the `books` command starts. No Claude Code session has run the books from start to finish yet.

In Claude Code, Slashbooks is a plugin you add with two commands. The plugin brings its own `books` command, so you do not need a separate install. Claude Code follows the steps, and code does the math.

## Before you start

You need:

- Claude Code.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install the plugin

Type these two lines in Claude Code, one at a time:

```
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

Then start a new session so the plugin loads.

### From your terminal

You can run the same steps from your terminal, outside a session:

```
claude plugin marketplace add giltotherescue/slashbooks
claude plugin install slashbooks@slashbooks
```

![Terminal showing claude plugin marketplace add giltotherescue/slashbooks adding the slashbooks marketplace, then claude plugin install slashbooks@slashbooks reporting a successful install for the user scope.](https://slashbooks.org/images/setup/claude-code/01-plugin-install-cli.png)

*The terminal install on our test computer.*

## Things to know

- In a session, `/plugin install` opens the plugin details so you can pick where it applies. Pick **Install for you** to use it in all your projects.
- Start a new session after you install. The plugin does not load in the session you installed it from.
- You can also install from a copy on your computer. See [Install from a copy on your computer](https://slashbooks.org/setup/#local-copy).

## Try the demo company

Open `~/Documents/books` in Claude Code and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

Claude first lists the made-up answers for Northstar Metrics and asks if you want to change any. Say it looks good. It then creates a `slashbooks-northstar-demo` folder inside your books folder and shows the profit and loss, the balance sheet, and three transactions waiting for your review.

## Official docs

- [Claude Code docs: Discover and install plugins](https://code.claude.com/docs/en/plugins/install)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
