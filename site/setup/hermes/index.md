# Set up Slashbooks in Hermes

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that Hermes finds the skills, and that the `books` command starts. No Hermes session has run the books from start to finish yet.

Once Slashbooks is set up, you open your books folder in Hermes and ask in plain words, such as "what needs my review?" or "show me the balance sheet." Hermes follows the Slashbooks skills, and code does the math. Setup happens once.

## Before you start

You need:

- The Hermes agent.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set up once

Hermes reads skills from folders you list in its config file. Setup puts a copy of Slashbooks in a hidden `.slashbooks` folder inside your books folder. Then you add three lines to `~/.hermes/config.yaml` so Hermes finds all 13 skills.

Setup is one terminal command and one small edit, done once. Both are in [For agents and developers](#for-agents-and-developers) at the end of this page.

When setup is done, `hermes skills list` shows the 13 books skills. Start Hermes in your books folder.

## Things to know

- `hermes skills install` takes a registry name or a link to one SKILL.md file. It does not take a folder.
- If you copy skills into `~/.hermes/skills/`, they cannot find the `books` command unless you also link it at `~/.hermes/scripts/books`.

## Try the demo company

Open `~/Documents/books` in Hermes and say:

> Let's setup the books for the demo company.

The Slashbooks setup skill shows made-up answers for Northstar Metrics LLC and asks you to confirm them. Then Hermes makes the demo books in a new folder and leaves three transactions for you to decide.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## What to ask next

- **"What needs my review?"** Hermes shows the held transactions one at a time, each with the engine's guess and its reason. Nothing posts until you answer.
- **"Show me the balance sheet."** Hermes runs the report from your books and walks you through the main lines.
- **"Close last month."** Hermes brings in new activity, checks the statements, and reports what still needs you.

## Official docs

- [Hermes docs: Work with skills](https://hermes-agent.nousresearch.com/docs/guides/work-with-skills)
- [Hermes docs: Skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

## For agents and developers

These are the exact setup steps. Do them once.

### Get Slashbooks

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
```

### Point Hermes at the skills

Edit `~/.hermes/config.yaml`. If the file already has a `skills:` section (a fresh Hermes config does), add `external_dirs:` inside that existing section instead of pasting a second `skills:` heading. Hermes rejects duplicate keys and ignores the file until fixed. If the file does not have a `skills:` section yet, add:

```
skills:
  external_dirs:
    - ~/Documents/books/.slashbooks/skills
```

Then run `hermes skills list`. It should show the 13 books skills. Start Hermes in your books folder.

![Terminal showing ~/.hermes/config.yaml with external_dirs set to ~/Documents/books/.slashbooks/skills, then hermes skills list showing 13 books skills, all enabled.](https://slashbooks.org/images/setup/hermes/01-external-dirs-skills-list.png)

*The config and skill list on our test computer.*

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
