# Set up Slashbooks in Qwen Code

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked that Qwen Code finds all 13 skills and that the `books` command starts. No Qwen Code session has run the books from start to finish yet.

Once Slashbooks is set up, you open your books folder in Qwen Code and ask in plain words, such as "what needs my review?" or "get my books ready for my accountant." Qwen Code follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- Node.js 22 or newer, for Qwen Code.
- A model API key, such as a DashScope key.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Qwen Code reads project skills from `.agents/skills/`. Setup builds that folder in your books folder. Then you can start the main skill by typing `/books`.

Setup is a few terminal commands, run once. They are in [For agents and developers](#for-agents-and-developers) at the end of this page, along with the command that installs Qwen Code.

## Check that Qwen sees the skills

1. Run `qwen` in `~/Documents/books`.
2. Type `/skills` to open the skills panel. The books skills should be there.
3. Type `/books` to start the main books skill.

![Terminal in ~/Documents/books showing a Qwen Code debug log that loads project skills, finds 13 entries in .agents/skills and parses each books skill, then the books skill launcher printing its usage line.](https://slashbooks.org/images/setup/qwen-code/01-debug-skills-loaded.png)

*The Qwen Code debug log on our test computer, trimmed to the skill lines.*

## Things to know

- Qwen OAuth sign-in has ended. Use an API key, such as one from DashScope.
- A skill with the same name in `.qwen/skills/` wins over `.agents/skills/`. Do not copy the books skills there.

## Try the demo company

Open `~/Documents/books` in Qwen Code and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. We have not watched Qwen Code do this step yet. If Qwen Code cannot make the folder, make it with the [demo command](#make-the-demo-folder-by-hand) at the end of this page. Then say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"What needs my review?"** Qwen Code shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"Show me last year's profit."** Qwen Code runs the profit and loss and gives you the totals in plain words.
- **"Get my books ready for my accountant."** Qwen Code runs the checks first. If they pass, it makes CSV files and, when the Excel add-on is installed, the Excel workbook.

## Official docs

- [Qwen Code docs: Skills](https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup commands. Run them once in a terminal.

### Install Qwen Code

```
npm install -g @qwen-code/qwen-code@latest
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

### Make the demo folder by hand

Use this if Qwen Code cannot make the demo folder itself. It uses the skills folder layout above and creates a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Then open `~/Documents/books` in Qwen Code. Ask "Open the demo company in slashbooks-northstar-demo and show me what needs my review." If you used a different folder name, use it in the prompt.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
