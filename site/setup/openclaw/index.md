# Set up Slashbooks in OpenClaw

Status: Install checked. **Not tested end to end yet.** On a test computer, we checked the install, that OpenClaw finds the skills, and that the `books` command starts. On a fresh home folder, we also ran the demo company and its reports from the command line. No OpenClaw session has run the books from start to finish yet.

OpenClaw can load skills from an extra folder. Point it at the skills inside your Slashbooks copy, and they keep the `books` command next to them. OpenClaw follows the steps, and code does the math.

## Before you start

You need:

- OpenClaw.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Point OpenClaw at the skills

```
mkdir -p ~/Documents/books && cd ~/Documents/books &&
  git clone https://github.com/giltotherescue/slashbooks .slashbooks
```

Check which extra skill folders OpenClaw already loads:

```
openclaw config get skills.load.extraDirs
```

If the Slashbooks folder is already listed, skip the next command. Otherwise, replace `0` in the command with the number of folders listed. Use `0` only if the list is empty or the setting is not found. For example, if two folders are listed, use `[2]` to add Slashbooks after them without replacing either one.

```
openclaw config set 'skills.load.extraDirs[0]' '~/Documents/books/.slashbooks/skills'
```

If you changed the setting and your gateway is running as a service, run `openclaw gateway restart`. If you started the gateway in a terminal, stop it there and rerun the command you used to start it.

```
openclaw skills list
```

The list should show the books skills with the source **openclaw-extra**. Then ask OpenClaw to set up the demo company in `~/Documents/books`.

## Things to know

- Skip `openclaw skills install` for Slashbooks. It copies one skill at a time into `~/.openclaw/workspace/skills/`, and the copy loses track of the `books` command.
- `openclaw skills install git:giltotherescue/slashbooks` fails with "SKILL.md is missing," because the skills live in a subfolder.
- OpenClaw refuses relative paths here. Start the path with `~/` or `/`.

## Try the demo company

Open `~/Documents/books` in OpenClaw and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can learn the steps before you connect real accounts.

## Official docs

- [OpenClaw docs: Skills](https://docs.openclaw.ai/tools/skills/)
- [OpenClaw docs: skills command](https://docs.openclaw.ai/cli/skills)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
