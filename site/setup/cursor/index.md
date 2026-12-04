# Set up Slashbooks in Cursor

Status: Works (skills). **Not tested end to end yet.** We have not tried these steps on a test computer yet. They follow Cursor's own docs.

Cursor reads skills from a few folders, and `.agents/skills/` is one of them. You set up that folder once in your books folder. Cursor follows the steps, and code does the math.

## Before you start

You need:

- Cursor.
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
.agents/skills/books/scripts/books demo init northstar-demo
```

These commands put a copy of Slashbooks in a hidden `.slashbooks` folder and link each skill into `.agents/skills/`. A link to the `books` command sits next to them in `.agents/scripts/`, so every skill can find it. The links are relative, so you can move the books folder later. The last line makes a demo company to practice on. [Why this layout?](https://slashbooks.org/setup/#skill-layout)

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

## Where Cursor looks for skills

- In the open project: `.agents/skills/` and `.cursor/skills/`.
- In your home folder: `~/.agents/skills/` and `~/.cursor/skills/`.
- Local plugins go in `~/.cursor/plugins/local`, but they need a Cursor plugin file that Slashbooks does not have.

## Check that Cursor sees the skills

1. Open `~/Documents/books` in Cursor.
2. In Agent chat, type `/` and look for **books**.
3. You can also open **Customize**, then **Skills**.

> Screenshot needed: The / menu in Cursor Agent chat, listing the books skills.

> Screenshot needed: Cursor's Customize screen on the Skills tab, with books in the list.

## Things to know

- To use the skills in every project, link them into `~/.agents/skills/` instead. That is the one folder in your home that all Cursor surfaces read.
- Some Cursor docs pages now use the name Grok Build. The folder names still start with `.cursor`.
- Slashbooks has no one-click plugin in the Cursor marketplace. Use the skills folder.

If the agent says `scripts/books` is missing, install the `books` command and tell the agent to use `books` instead:

```
cd ~/Documents/books/.slashbooks
pip install -e '.[xlsx]'
```

## Try the demo company

Open `~/Documents/books` in Cursor and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Cursor docs: Skills](https://cursor.com/docs/skills)
- [Cursor docs: Plugins](https://cursor.com/docs/plugins)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/
