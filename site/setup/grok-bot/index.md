# Set up Slashbooks in Grok Bot

Status: From docs only. **Not tested end to end yet.** We have not tried these steps yet. They follow the Grok Bot docs.

Why partial: Grok Bot works from a cloud computer. It reaches your own computer only through the desktop app. Its skills are saved inside the app, and its docs do not show a way to load Slashbooks skill folders.

Grok Bot can run commands on your own Mac or Windows computer through its desktop app. That lets it run the `books` command where your books live. The `books` command does the math.

## Before you start

You need:

- The Grok Bot desktop app on a Mac or Windows computer.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set it up

1. On your computer, get Slashbooks and install the `books` command in its own Python environment. On Windows, use the [Windows Command Prompt steps](https://slashbooks.org/setup/#cli) instead. On a Mac, run the lines below. They stop at the first error. If it says `~/.slashbooks/venv` already exists, see [how to reuse it](https://slashbooks.org/setup/#cli).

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

2. In the Grok Bot desktop app, open **Settings**, then **Computer**, then **Your computer**.
3. Keep **Execution on this computer** set to **Ask every time** (the default). Do not pick **Always allow**: it lets every one of your Bots run any command on this computer without asking.
4. Optional: paste the text of [the main books skill](https://github.com/giltotherescue/slashbooks/blob/main/skills/books/SKILL.md) into a chat, and ask the Bot to save it as a private skill named "books".
## Try the demo company

After setup, ask the Bot to run the command below on your computer. It creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name. When Grok asks, approve only that command.

On a Mac:

```
~/.slashbooks/venv/bin/books demo init ~/Documents/books/slashbooks-northstar-demo
```

On Windows (Command Prompt):

```
"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" demo init "%USERPROFILE%\Documents\books\slashbooks-northstar-demo"
```

For later work, tell the Bot to use that same `books` path, since the command is not on your `PATH`.

## Things to know

- The Bot asks before each command it runs on your computer while **Ask every time** is on. Read each command before you approve it.
- All your Bots share one cloud computer. Keep your books on your own computer, and do not keep the only copy in the cloud.

## Official docs

- [Grok Bot docs: Approvals, security, and privacy](https://docs.grok.com/grok-bot/approvals-security-and-privacy)
- [Grok Bot docs: Skills, routines, and automations](https://docs.grok.com/grok-bot/skills-routines-and-automations)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
