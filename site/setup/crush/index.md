# Set up Slashbooks in Crush

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked that Crush loads all 13 skills and that the `books` command starts. No Crush session has run the books from start to finish yet.

Once Slashbooks is set up, you open your books folder in Crush and ask in plain words, such as "how much did we spend on software this year?" or "close last month." Crush follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Crush.
- An account with a model provider.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Crush loads skills from `.agents/skills/` in your project. Setup builds that folder in your books folder, with a hidden copy of Slashbooks and a link to the `books` engine next to the skills.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page, along with the command that installs Crush.

## Open your books folder in Crush

Start Crush in `~/Documents/books`. The first time, Crush asks you to pick a model provider. Skills marked for the menu show in the command palette (Ctrl+P). You can also ask: "What skills do you have?"

## Things to know

- Crush also reads `.crush/skills/`, `.claude/skills/`, and `.cursor/skills/`. Keep one copy of the books skills to avoid doubles.
- To add another skills folder, list it in `options.skills_paths` in your Crush config.
- If you set `$CRUSH_SKILLS_DIR`, it replaces the global skill folders.

## Try the demo company

Open `~/Documents/books` in Crush and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Crush do this step yet. If Crush cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"How much did we spend on software this year?"** Crush looks it up in your books and answers with the total and the lines behind it.
- **"Close last month."** Crush brings in new bank and card activity, checks each account against its statement, and tells you what still needs you.
- **"What needs my review?"** Crush shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.

## Official docs

- [Crush docs: Skills](https://crush.charm.land/integrations/skills/)
- [Crush docs: Installation](https://crush.charm.land/installation/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Install Crush

Use npm, or get a Linux package or binary from Crush's GitHub releases. The [installation page](https://crush.charm.land/installation/) lists every option.

```
npm install -g @charmland/crush
```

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

### Start Crush

```
cd ~/Documents/books
crush
```

The first time, Crush asks you to pick a model provider. Skills marked for the menu show in the command palette (Ctrl+P). You can also ask: "What skills do you have?" To check from the terminal, start Crush once with debug logging (`crush -d`) in your books folder. Plain `crush` does not write skill-loading lines to the log. Then `crush logs` shows a line like `Successfully loaded skill name=books` for each books skill.

![Terminal in ~/Documents/books showing Crush log lines that say Successfully loaded skill for books and the other 12 books skills in .agents/skills, then the books skill launcher printing its usage line.](https://slashbooks.org/images/setup/crush/01-logs-skills-loaded.png)

*The Crush log on our test computer, trimmed to the skill lines.*

### Make the demo folder by hand

Use this if Crush cannot make the demo folder itself. It uses the skills folder layout above and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Crush. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
