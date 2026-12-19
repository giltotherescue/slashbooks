# Set up Slashbooks in Goose

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Goose finds the skills, and that the `books` command starts. No Goose session has run the books from start to finish yet.

Once Slashbooks is set up, you open your books folder in Goose and ask in plain words, such as "close last month" or "what needs my review?" Goose follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Goose.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Goose reads skills from plugin folders in `~/.agents/plugins/`. Setup puts a copy of Slashbooks on your computer and links it there. Then Goose finds all 13 skills with the `books` engine beside them.

Setup is four terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page. A second layout there keeps everything inside your books folder instead.

When setup is done, `goose skills list` names the 13 books skills. Then start Goose in your books folder.

## Things to know

- If you copy skill folders into `.agents/skills/` instead of linking them, also add the `.agents/scripts/books` link from the [skills folder layout](#or-use-the-skills-folder-layout).
- Goose now lives in the `aaif-goose/goose` repo on GitHub.

## Try the demo company

Open `~/Documents/books` in Goose and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Goose do this step yet. If Goose cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"What needs my review?"** Goose shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"Close last month."** Goose brings in new bank and card activity, checks each account against its statement, and tells you what still needs you.
- **"Show me last year's profit."** Goose runs the profit and loss and gives you the totals in plain words.

## Official docs

- [Goose docs: Using skills](https://goose-docs.ai/docs/guides/context-engineering/using-skills/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Link Slashbooks as a plugin

```
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
mkdir -p ~/.agents/plugins
ln -s ~/slashbooks ~/.agents/plugins/slashbooks
goose skills list
```

The list should name the 13 books skills. Then start Goose in your books folder.

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

### Or use the skills folder layout

Goose also reads `.agents/skills/` in your project. This layout keeps everything in your books folder:

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/skills .agents/scripts
for d in .slashbooks/skills/*/; do
  ln -s ../../.slashbooks/skills/$(basename $d) .agents/skills/$(basename $d)
done
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
```

![Terminal showing Slashbooks cloned into ~/Documents/books/.slashbooks, the .agents skill and script links being made, books demo init northstar-demo running, and goose skills list naming all 13 books skills.](https://slashbooks.org/images/setup/goose/01-layout-and-skills-list.png)

*The skills folder layout on our test computer, with Goose listing the skills.*

### Make the demo folder by hand

Use this if Goose cannot make the demo folder itself. It creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name. If you linked Slashbooks as a plugin:

```
mkdir -p ~/Documents/books && ~/slashbooks/scripts/books demo init ~/Documents/books/slashbooks-northstar-demo
```

If you used the skills folder layout instead:

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Goose. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
