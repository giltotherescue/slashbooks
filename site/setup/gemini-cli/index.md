# Set up Slashbooks in Gemini CLI

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Gemini CLI finds the skills, and that the `books` command starts. No Gemini CLI session has run the books from start to finish yet.

Why partial: The install copies each skill on its own. Without the extra link in step 2, the skills cannot start the `books` command.

Once Slashbooks is set up, you open your books folder in Gemini CLI and ask in plain words, such as "show me last year's profit" or "what needs my review?" Gemini follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Gemini CLI.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Gemini CLI installs the Slashbooks skills from GitHub. It copies each skill into `~/.gemini/skills/`, so the copies need one extra link to find the `books` engine.

Setup is a few terminal commands, run once: install the skills, get a copy of Slashbooks, and add the link. They are in [For agents and developers](#for-agents-and-developers) at the end of this page, with a simpler option that skips the link.

When setup is done, `gemini skills list` shows **books** as **Enabled**.

## Things to know

- Gemini skips skills in a project's `.gemini/skills/` folder until you trust that folder. In an untrusted folder, `gemini skills list` said "No skills discovered." Install for your user as the setup commands do, or trust the folder.
- `gemini skills link` links one skill at a time and asks for confirmation.
- `gemini extensions install` does not work for Slashbooks. Slashbooks is not a Gemini extension.

## Try the demo company

Open `~/Documents/books` in Gemini CLI and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then Gemini makes the demo books in a new folder and points out three transactions for you to review.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Show me last year's profit."** Gemini runs the profit and loss and sums it up in plain words.
- **"What needs my review?"** Gemini lists each waiting transaction with the engine's best guess and the reason it asked. You confirm it or choose another account.
- **"Close last month."** Gemini brings in new activity, checks each account against its statement, and says what is left for you.

## Official docs

- [Gemini CLI docs: Skills](https://geminicli.com/docs/cli/skills/)
- [Gemini CLI docs: Extensions](https://geminicli.com/docs/extensions/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Install the skills

1. Install the skills. This puts them in your user folder, which is the default:

   ```
   gemini skills install https://github.com/giltotherescue/slashbooks --path skills
   ```

2. Get a copy of Slashbooks and link its `books` command where the copied skills look for it:

   ```
   git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
   mkdir -p ~/.gemini/scripts
   ln -s ~/slashbooks/scripts/books ~/.gemini/scripts/books
   ```

3. Check that **books** shows as **Enabled**:

   ```
   gemini skills list
   ```

![Terminal showing gemini skills install with --path skills installing 13 books skills into ~/.gemini/skills, then gemini skills list showing books as Enabled.](https://slashbooks.org/images/setup/gemini-cli/01-skills-install-user.png)

*The user install on our test computer. With the link from step 2 in place, the skills could start books.*

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

Simpler option: skip the link. Install the `books` command in its own Python environment, and tell Gemini to use `~/.slashbooks/venv/bin/books`. On Ubuntu or Debian, run `sudo apt install python3-venv` first. You already have the copy from step 2, so leave out the `git clone` line. If it says `~/.slashbooks/venv` already exists, see [how to reuse it](https://slashbooks.org/setup/#cli):

```
python3 -c 'import os, sys
if sys.version_info < (3, 11):
    sys.exit("Python 3.11 or newer is needed")
if os.path.lexists(os.path.expanduser("~/.slashbooks/venv")):
    sys.exit("~/.slashbooks/venv already exists; reuse it or move it to a backup")' &&
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks &&
python3 -m venv ~/.slashbooks/venv &&
~/.slashbooks/venv/bin/python -m pip install -e ~/slashbooks'[xlsx]' &&
~/.slashbooks/venv/bin/books --help
```

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
