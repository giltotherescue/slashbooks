# Set up Slashbooks in Kilo Code

Status: Tested end to end. On a clean home folder (December 2026, Kilo CLI 7.8.44 and 7.9.0), we followed this guide from scratch, checked all 13 skills with `kilo debug skill`, built the Northstar demo company, and ran a Kilo CLI session (7.8.44) that read the review queue and summarized the three waiting transactions. On a free model, earlier CLI runs stalled before finishing. Windows links and the Kilo Code VS Code extension have not been tried yet.

Once Slashbooks is set up, you open your books folder in Kilo Code and ask in plain words, such as "check my setup before I rely on it" or "close last month." Kilo follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- The Kilo CLI or the Kilo Code extension for VS Code, and a model. After you connect a provider with `/connect` inside `kilo`, `kilo models` lists the models you can use.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Kilo Code loads skills from `.agents/skills/` without any extra settings. Setup builds that folder once in your books folder, and Kilo finds all 13 books skills.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page, along with the Kilo CLI install and a check that Kilo sees the skills. Then run `kilo` in your books folder, or open the folder in VS Code with the Kilo Code extension.

## Things to know

- Leave the skill folders inside the Slashbooks copy. If you copy them into `.kilo/skills/`, they lose track of the `books` command.
- Kilo asks before it runs the `books` command. Approve it when asked. Without a screen, `kilo run` stops at that question and fails. Add `--auto` only for the made-up demo company, because it approves everything that is not denied.
- Free models can stop partway. On our run, one free model quit before it ran `books`. Start again or pick another model from `kilo models`.
- Kilo's own **kilo-config** skill also shows up in the list. That is normal.
- Coming from Roo Code? Kilo has a [migration guide](https://kilo.ai/articles/roo-to-kilo-migration-guide).

## Try the demo company

Open `~/Documents/books` in Kilo Code and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Kilo do this step yet. If Kilo cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Check my setup before I rely on it."** Kilo looks over the company setup, the account mappings, and whether the month is ready to close, and lists anything that needs attention.
- **"Close last month."** Kilo brings in new bank and card activity, checks each account against its statement, and tells you what still needs you.
- **"Show me last year's profit."** Kilo runs the profit and loss and gives you the totals in plain words.

## Official docs

- [Kilo docs: Skills](https://kilo.ai/docs/customize/skills)
- [Kilo docs: CLI](https://kilo.ai/docs/code-with-ai/platforms/cli)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Install the Kilo CLI

```
npm install -g @kilocode/cli
```

If you use the Kilo Code extension in VS Code, you can skip this. The extension and the CLI read the same skill folders.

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

### Check that Kilo sees the skills

```
cd ~/Documents/books
kilo debug skill
```

The list should show the 13 books skills. Then run `kilo` in the same folder. On a fresh Kilo CLI install, run `/connect` once inside `kilo` to sign in or add a model provider before your first prompt.

![Terminal in ~/Documents/books showing kilo debug skill listing Kilo's built-in kilo-config skill and the 13 books skills from .agents/skills, then the books skill launcher printing its usage line.](https://slashbooks.org/images/setup/kilo-code/01-debug-skill-discovers-books.png)

*Kilo finding the skills on our test computer. The output was trimmed to each skill's name and location.*

### Make the demo folder by hand

Use this if Kilo cannot make the demo folder itself. It uses the skills folder layout above and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Kilo Code. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
