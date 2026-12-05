# Set up Slashbooks in Zed

Status: Install checked. **Not tested end to end yet.** On a test computer, we opened a Slashbooks folder with the `.agents` layout in Zed, and the books skills showed up in the agent's slash menu. No Zed session has run the books from start to finish yet.

The agent in the Zed editor loads skills from `.agents/skills/` in your project, or from `~/.agents/skills/`. Set up that folder in your books folder and open it in Zed. Zed follows the steps, and code does the math.

## Before you start

You need:

- Zed, and a model for its agent. Signing in to Zed is optional.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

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

## Open the books folder in Zed

1. Open `~/Documents/books` in Zed.
2. When Zed asks whether to trust the folder, say yes. Zed loads project skills only in a trusted folder.
3. Open a new agent thread and type `/`. The books skills show under **Skills**.

![Zed agent thread with a slash typed. The menu lists the compact command, the built-in create-skill skill, and books-ask, books-backtest, books-checkup, books-close, books-cloud, books-dashboard and books-export, each labeled slashbooks.](https://slashbooks.org/images/setup/zed/01-agent-slash-menu.png)

*The slash menu in a new Zed agent thread on our test computer. The list goes on past books-export.*

![Zed project panel for a Slashbooks folder, with the .agents folder near the top next to skills, scripts and the other source folders.](https://slashbooks.org/images/setup/zed/02-project-tree.png)

*The project panel. We opened a Slashbooks copy, which carries the same `.agents` layout.*

## Things to know

- Zed reads skills only from `.agents/skills/` folders. It does not use the Claude plugin marketplace, so the skills folder is the way in.
- If the books skills do not show, check that you trusted the folder.
- Zed follows links in skill folders, so the linked layout above works as is.

## Try the demo company

After setup, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Open `~/Documents/books` in Zed and say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Zed docs: Skills](https://zed.dev/docs/ai/skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
