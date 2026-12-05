# Set up Slashbooks in Windsurf (now Devin Desktop)

Status: Works (skills). **Not tested end to end yet.** We have not tried these steps on a test computer yet. They follow the Devin docs, where the Windsurf (now Devin Desktop) docs moved.

Windsurf (now Devin Desktop) reads skills from your workspace, including `.agents/skills/`. You set up that folder once in your books folder. The agent follows the steps, and code does the math.

## Before you start

You need:

- Windsurf (now Devin Desktop).
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up the skills folder

Run these lines in a terminal:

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

## Where it looks for skills

- In the workspace: `.devin/skills/`, `.agents/skills/`, and the older `.windsurf/skills/`.
- For every workspace: `~/.config/devin/skills/`, plus `~/.agents/skills/`.
- The layout above uses `.agents/skills/`, one of the folders the docs list.

## Check that the agent sees the skills

1. Open `~/Documents/books` in Windsurf (now Devin Desktop).
2. Open **Customize** in the agent sidebar, then **Skills**.
3. Check that **books** is in the list.

## Things to know

- The Windsurf (now Devin Desktop) docs moved to the Devin docs site. There the local agent is called Devin Local, and Cascade is listed as the older name.
- The main skills folder is now `.devin/skills/`. The app still reads `.agents/skills/` and the older `.windsurf/skills/`.
- Devin can also install plugins from a GitHub repo. Nobody has tried that with Slashbooks yet, so use the skills folder.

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

## Try the demo company

After setup, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Open `~/Documents/books` in Windsurf (now Devin Desktop) and say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Devin docs: Devin Local customizations](https://docs.devin.ai/desktop/devin-local/customizations)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
