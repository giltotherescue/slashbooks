# Set up Slashbooks in Crush

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked that Crush loads all 13 skills and that the `books` command starts. No Crush session has run the books from start to finish yet.

Crush loads skills from `.agents/skills/` in your project. Set up that folder in your books folder and start Crush there. Crush follows the steps, and code does the math.

## Before you start

You need:

- Crush.
- An account with a model provider.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install Crush

Use npm, or get a Linux package or binary from Crush's GitHub releases. The [installation page](https://crush.charm.land/installation/) lists every option.

```
npm install -g @charmland/crush
```

## Set up the skills folder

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

## Start Crush

```
cd ~/Documents/books
crush
```

The first time, Crush asks you to pick a model provider. Skills marked for the menu show in the command palette (Ctrl+P). You can also ask: "What skills do you have?" To check from the terminal, start Crush in your books folder once. Then `crush logs` shows a line like `Successfully loaded skill name=books` for each books skill.

![Terminal in ~/Documents/books showing Crush log lines that say Successfully loaded skill for books and the other 12 books skills in .agents/skills, then the books skill launcher printing its usage line.](https://slashbooks.org/images/setup/crush/01-logs-skills-loaded.png)

*The Crush log on our test computer, trimmed to the skill lines.*

## Things to know

- Crush also reads `.crush/skills/`, `.claude/skills/`, and `.cursor/skills/`. Keep one copy of the books skills to avoid doubles.
- To add another skills folder, list it in `options.skills_paths` in your Crush config.
- If you set `$CRUSH_SKILLS_DIR`, it replaces the global skill folders.

## Try the demo company

After setup, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Open `~/Documents/books` in Crush and say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Crush docs: Skills](https://crush.charm.land/integrations/skills/)
- [Crush docs: Installation](https://crush.charm.land/installation/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
