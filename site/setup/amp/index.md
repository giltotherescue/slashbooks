# Set up Slashbooks in Amp

Status: Partly checked. **Not tested end to end yet.** On a test computer, we tried `amp skill add` and `amp skills list`, but Amp asked for a login, so we stopped there. The steps below follow Amp's own docs.

Once Slashbooks is set up, you open your books folder in Amp and ask in plain words, such as "what needs my review?" or "how much did we spend on software this year?" Amp follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Amp and an Amp login.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Amp reads project skills from `.agents/skills/`. Setup builds that folder in your books folder, with a hidden copy of Slashbooks and a link to the `books` engine next to the skills.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page. Then start Amp in your books folder.

## Check that Amp sees the skills

Start Amp in `~/Documents/books` and ask:

> List the skills available in this thread and where each one came from.

## Things to know

- `amp skill add` from GitHub copies skill folders, and copies lose track of the `books` command. Use the folder layout in [For agents and developers](#set-up-the-skills-folder).
- Amp reads skills from many folders, and the first match wins. Keep one copy of the books skills.
- For skills in every project, Amp uses `~/.config/agents/skills/`.

If the agent says `scripts/books` is missing, see [If the agent cannot find scripts/books](#if-the-agent-cannot-find-scriptsbooks) at the end of this page.

## Try the demo company

Open `~/Documents/books` in Amp and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Amp do this step yet. If Amp cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"What needs my review?"** Amp shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"How much did we spend on software this year?"** Amp looks it up in your books and answers with the total and the lines behind it.
- **"Get my books ready for my accountant."** Amp runs the checks first. If they pass, it makes CSV files and, when the Excel add-on is installed, the Excel workbook.

## Official docs

- [Amp docs: Skills](https://ampcode.com/docs/customize/skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Set up the skills folder

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/skills .agents/scripts
for d in .slashbooks/skills/*/; do
  ln -s ../../.slashbooks/skills/$(basename $d) .agents/skills/$(basename $d)
done
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
```

These commands put a copy of Slashbooks in a hidden `.slashbooks` folder and link each skill into `.agents/skills/`. A link to the `books` command sits next to them in `.agents/scripts/`, so every skill can find it. The links are relative, so you can move the books folder later. [Why this layout?](https://slashbooks.org/setup/#skill-layout)

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

### If the agent cannot find scripts/books

If the agent says `scripts/books` is missing, install the `books` command in its own Python environment. On Ubuntu or Debian, run `sudo apt install python3-venv` first. Then tell the agent to use `~/.slashbooks/venv/bin/books` instead. The lines stop at the first error. If you already have a copy in `~/slashbooks`, leave out the `git clone` line. If it says `~/.slashbooks/venv` already exists, see [how to reuse it](https://slashbooks.org/setup/#cli).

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

### Make the demo folder by hand

Use this if Amp cannot make the demo folder itself. It uses the skills folder layout above and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Amp. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
