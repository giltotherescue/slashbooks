# Set up Slashbooks in Goose

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Goose finds the skills, and that the `books` command starts. No Goose session has run the books from start to finish yet.

Goose reads skills from plugin folders in `~/.agents/plugins/`. Link your Slashbooks copy there, and Goose finds all 13 skills with the `books` command beside them. Goose follows the steps, and code does the math.

## Before you start

You need:

- Goose.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Link Slashbooks as a plugin

```
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
mkdir -p ~/.agents/plugins
ln -s ~/slashbooks ~/.agents/plugins/slashbooks
goose skills list
```

The list should name the 13 books skills. Then start Goose in your books folder.

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

## Or use the skills folder layout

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

## Things to know

- If you copy skill folders into `.agents/skills/` instead of linking them, also add the `.agents/scripts/books` link from the layout above.
- Goose now lives in the `aaif-goose/goose` repo on GitHub.

## Try the demo company

After setup, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Open `~/Documents/books` in Goose and say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Goose docs: Using skills](https://goose-docs.ai/docs/guides/context-engineering/using-skills/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
