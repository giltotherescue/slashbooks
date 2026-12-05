# Set up Slashbooks in Qwen Code

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked that Qwen Code finds all 13 skills and that the `books` command starts. No Qwen Code session has run the books from start to finish yet.

Qwen Code reads project skills from `.agents/skills/`. Set up that folder in your books folder, and you can start the main skill by typing `/books`. Qwen follows the steps, and code does the math.

## Before you start

You need:

- Node.js 22 or newer, for Qwen Code.
- A model API key, such as a DashScope key.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Install Qwen Code

```
npm install -g @qwen-code/qwen-code@latest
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

After setup, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```

Open `~/Documents/books` in Qwen Code and say:

> Use the books in slashbooks-northstar-demo (or the new folder I chose). What should I review first?

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [Qwen Code docs: Skills](https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
