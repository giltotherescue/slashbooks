# Set up Slashbooks in OpenCode

Status: Tested end to end. On a clean home folder (December 2026, OpenCode CLI 1.19.6), we followed this guide from scratch, checked all 13 skills, built the Northstar demo company, and ran an OpenCode session that read the review queue and summarized the three waiting transactions. Both the `.agents/skills/` links and `opencode.json` worked on macOS and Linux. Windows links and the OpenCode desktop app have not been tried yet.

Once Slashbooks is set up, you open your books folder in OpenCode and ask in plain words, such as "close last month" or "what needs my review?" OpenCode follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- OpenCode and a model. `opencode models` lists the models you can use now. On our run, some were free and needed no sign-in.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

OpenCode looks for skills in the folder you start it in and every folder above it. Setup builds a skills folder inside your books folder, and OpenCode finds all 13 books skills there.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page, with a way to check that OpenCode sees the skills and an `opencode.json` option.

## Things to know

- Do not copy the skill folders into `.opencode/skills/`. Copies lose track of the `books` command.
- Start OpenCode in your books folder or a company folder inside it, so it finds the skills above you.
- If a skill permission is set to deny, OpenCode hides that skill.

## Try the demo company

Open `~/Documents/books` in OpenCode and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched OpenCode do this step yet. If OpenCode cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Close last month."** OpenCode brings in new bank and card activity, checks each account against its statement, and tells you what still needs you.
- **"What needs my review?"** OpenCode shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"Show me last year's profit."** OpenCode runs the profit and loss and gives you the totals in plain words.

## Official docs

- [OpenCode docs: Skills](https://opencode.ai/docs/skills)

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

#### Or point opencode.json at the skills

If you prefer not to create `.agents/` links, clone `.slashbooks` into your books folder and point OpenCode directly at its skills:

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
```

Then make `opencode.json` in your books folder with the full path to `.slashbooks/skills` (on Linux it starts with `/home/` instead of `/Users/`):

```
{ "skills": ["/Users/you/Documents/books/.slashbooks/skills"] }
```

### Check that OpenCode sees the skills

```
cd ~/Documents/books
opencode debug skill
```

![Terminal showing opencode debug skill finding 13 books skills in ~/Documents/books/.agents/skills.](https://slashbooks.org/images/setup/opencode/01-debug-skill-discovers-books.png)

*OpenCode finding the skills on our test computer.*

### Make the demo folder by hand

Use this if OpenCode cannot make the demo folder itself. It uses the skills folder layout above and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

If you used `opencode.json` and skipped the `.agents/` links, run the launcher inside `.slashbooks` instead:

```
cd ~/Documents/books && .slashbooks/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in OpenCode. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
