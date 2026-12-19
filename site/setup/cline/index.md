# Set up Slashbooks in Cline

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Cline finds the skills, and that the `books` command starts. No Cline session has run the books from start to finish yet.

Once Slashbooks is set up, you open your books folder in Cline and ask in plain words, such as "set up my books" or "what needs my review?" Cline follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Cline (the VS Code extension or the CLI).
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Cline copies the Slashbooks skills into your books folder with one command. The copies need a link to the `books` engine next to them, so you add that link first.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page. Then check the skills in VS Code as shown below.

## Check in VS Code

1. Open `~/Documents/books` in VS Code.
2. In the Cline panel, click the scale icon at the bottom to open the menu, then the **Skills** tab.
3. Check that **books** is there.

## Things to know

- `cline skill add` makes copies. After you update Slashbooks with `git -C .slashbooks pull`, run it again. If your version opens an interactive skill picker, select the `books` skills (or pass `--skill '*' -a cline -y`).
- Cline's docs suggest `.cline/skills/`. The CLI put the skills in `.agents/skills/`. Cline reads both. Keep one set to avoid doubles.
- Without the `.agents/scripts/books` link, the copied skills cannot find the `books` command.
- On first CLI run in `~/Documents/books`, Cline asks you to trust the workspace folder (in non-interactive CLI runs, set `CLINE_TRUST_WORKSPACE=1`).

## Try the demo company

Open `~/Documents/books` in Cline and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Cline do this step yet. If Cline cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> What needs my review in slashbooks-northstar-demo (or the new folder I chose)?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"Set up my books."** Cline asks about your real business one question at a time and shows your answers back before it makes the company folder.
- **"What needs my review?"** Cline shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"How much did we spend on software this year?"** Cline looks it up in your books and answers with the total and the lines behind it.

## Official docs

- [Cline docs: Skills](https://docs.cline.bot/customization/skills)
- [Cline docs: CLI reference](https://docs.cline.bot/cli/cli-reference)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Get Slashbooks and add the link

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/scripts
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
```

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

### Add the skills

```
cline skill add ~/Documents/books/.slashbooks
```

Cline finds the 13 skills and copies them into `.agents/skills/`. Each copy then finds the `books` command through the link.

![Terminal showing cline skill add ~/Documents/books/.slashbooks finding 13 skills and copying them into .agents/skills, then the books skill launcher printing the books demo help.](https://slashbooks.org/images/setup/cline/01-skill-add-local-clone.png)

*The skill copy on our test computer. The last command shows a copied skill can run books.*

### Make the demo folder by hand

Use this if Cline cannot make the demo folder itself. It uses the skill copies and the link you made above, and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Cline. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
