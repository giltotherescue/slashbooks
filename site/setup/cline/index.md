# Set up Slashbooks in Cline

Status: Works (skills). **Not tested end to end yet.** On a test computer, we checked the install, that Cline finds the skills, and that the `books` command starts. No Cline session has run the books from start to finish yet.

Cline copies skills into your project with one command. The copies need a link to the `books` command next to them, so you add that first. Cline follows the steps, and code does the math.

## Before you start

You need:

- Cline (the VS Code extension or the CLI).
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Get Slashbooks and add the link

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/scripts
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
```

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

## Add the skills

```
cline skill add ~/Documents/books/.slashbooks
```

Cline finds the 13 skills and copies them into `.agents/skills/`. Each copy then finds the `books` command through the link.

![Terminal showing cline skill add ~/Documents/books/.slashbooks finding 13 skills and copying them into .agents/skills, then the books skill launcher printing the books demo help.](https://slashbooks.org/images/setup/cline/01-skill-add-local-clone.png)

*The skill copy on our test computer. The last command shows a copied skill can run books.*

## Check in VS Code

1. Open `~/Documents/books` in VS Code.
2. In the Cline panel, click the scale icon at the bottom to open the menu, then the **Skills** tab.
3. Check that **books** is there.

> Screenshot needed: The Skills tab in the Cline panel in VS Code, with the books skills listed.

## Things to know

- `cline skill add` makes copies. After you update Slashbooks with `git -C .slashbooks pull`, run it again.
- Cline's docs suggest `.cline/skills/`. The CLI put the skills in `.agents/skills/`. Cline reads both. Keep one set to avoid doubles.
- Without the `.agents/scripts/books` link, the copied skills cannot find the `books` command.

## Try the demo company

Open `~/Documents/books` in Cline and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Cline docs: Skills](https://docs.cline.bot/customization/skills)
- [Cline docs: CLI reference](https://docs.cline.bot/cli/cli-reference)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
