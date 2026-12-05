# Set up Slashbooks in Aider

Status: From docs only. **Not tested end to end yet.** We could not start Aider on our test computer because it needs a model key. The steps follow Aider's own docs.

Why partial: Aider will not find skills on its own. You load the skill text and run the commands yourself.

Aider has no skills or plugins. It can still read the main Slashbooks skill and run the `books` command for you. The `books` command does the math.

## Before you start

You need:

- Aider and a model key.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set it up

1. Get Slashbooks and install the `books` command in its own Python environment. On Ubuntu or Debian, run `sudo apt install python3-venv` first. The lines stop at the first error. If it says `~/.slashbooks/venv` already exists, see [how to reuse it](https://slashbooks.org/setup/#cli). Then add `~/.slashbooks/venv/bin` to your `PATH`, so you can type `books` alone:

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

2. Start Aider in your books folder with the main skill loaded as read-only:

   ```
   cd ~/Documents/books
   aider --read ~/slashbooks/skills/books/SKILL.md
   ```

3. After setup, use `/run` in Aider to create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

   ```
   /run books demo init ~/Documents/books/slashbooks-northstar-demo
   ```

## Things to know

- Load the skill with `--read` (or `/read` in the chat). Aider then treats it as reference and does not edit it.
- The other skills cover the monthly close, questions, and exports. Load one with `/read ~/slashbooks/skills/books-close/SKILL.md` when you need it.
- Aider edits files from its chat. Keep each company in its own folder and check its changes.

## Official docs

- [Aider docs: Specifying coding conventions (--read)](https://aider.chat/docs/usage/conventions.html)
- [Aider docs: Linting and testing (/run)](https://aider.chat/docs/usage/lint-test.html)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
