# Set up Slashbooks

Add Slashbooks to your AI agent once. Then you ask for what you need in plain words, and the agent does the steps. Code does the math, so the same records always give the same totals. Your books stay in files on your computer by default.

Slashbooks is a free plugin for your AI app. It is not listed in an app store, so you add it from GitHub. It takes a couple of minutes.

Install the plugin once. Then keep your books in their own folder, such as `~/Documents/books/`, with one folder for each company. Keep that folder outside the Slashbooks source code.

You need [Python 3.11 or newer](https://www.python.org/downloads/) on your computer and an AI agent. Pick yours below. Each guide follows that agent's own docs. The steps for Claude Cowork, Claude Code, and Codex are also on this page.

**Most guides: Not tested end to end yet.** Two guides ([OpenCode](https://slashbooks.org/setup/opencode/) and [Kilo Code](https://slashbooks.org/setup/kilo-code/)) are **Tested end to end** in the CLI from a clean home folder through the demo review step. For the other 17 agents, we checked the install, skill discovery, or docs only. Each guide says what was checked, and no agent has run a full monthly close from start to finish in a recorded test yet.

## Pick your agent

### Install as a plugin

These apps install Slashbooks as a plugin. The plugin brings the skills and the engine in one step.

- [Claude Cowork](https://slashbooks.org/setup/claude-cowork/): From docs only. Add Slashbooks from GitHub in the Cowork plugin settings. No terminal needed.
- [Claude Code](https://slashbooks.org/setup/claude-code/): Install checked. Two commands in Claude Code add the plugin. Start a new session after.
- [Codex](https://slashbooks.org/setup/codex/): Install checked. Two terminal commands add the plugin to the Codex CLI and app.
- [Antigravity](https://slashbooks.org/setup/antigravity/): Install checked. One command installs the plugin from its GitHub address.

### Add the skills folder

These apps read skill folders. Setup is a few terminal commands, run once. Each guide lists them. After that, you talk to the agent in plain words like everyone else.

- [Windsurf (now Devin Desktop)](https://slashbooks.org/setup/windsurf/): From docs only. Reads skills from `.agents/skills/`. Set up the shared layout in your books folder.
- [Cline](https://slashbooks.org/setup/cline/): Install checked. `cline skill add` copies the skills in. Add one link so they find the books command.
- [OpenCode](https://slashbooks.org/setup/opencode/): Tested end to end. OpenCode finds the skills in `.agents/skills/`, or wherever `opencode.json` points.
- [Amp](https://slashbooks.org/setup/amp/): Partly checked. Amp reads `.agents/skills/` in your project. Set up the shared layout.
- [Goose](https://slashbooks.org/setup/goose/): Install checked. Link the Slashbooks copy as a Goose plugin, or use the shared layout.
- [OpenClaw](https://slashbooks.org/setup/openclaw/): Install checked. Point `skills.load.extraDirs` at the Slashbooks skills folder.
- [Hermes](https://slashbooks.org/setup/hermes/): Install checked. Add the Slashbooks skills folder to `skills.external_dirs`.
- [Kilo Code](https://slashbooks.org/setup/kilo-code/): Tested end to end. Kilo reads `.agents/skills/` by default. Set up the shared layout and check with `kilo debug skill`.
- [Qwen Code](https://slashbooks.org/setup/qwen-code/): Install checked. Qwen Code reads `.agents/skills/`. Set up the shared layout, then type `/books`.
- [Crush](https://slashbooks.org/setup/crush/): Install checked. Crush loads skills from `.agents/skills/` in your project. Set up the shared layout.
- [Zed](https://slashbooks.org/setup/zed/): Install checked. Zed's agent reads `.agents/skills/`. Set up the shared layout and trust the folder.

### Partial

These work with extra steps or have limits. Each page says why.

- [Gemini CLI](https://slashbooks.org/setup/gemini-cli/): Install checked. Installs the skills as copies. Add one link so they find the books command.
- [Grok Bot](https://slashbooks.org/setup/grok-bot/): From docs only. Runs commands on your Mac or Windows computer through the desktop app.
- [Dots](https://slashbooks.org/setup/dots/): From docs only. A dot can start a local Codex task on a computer you connect.
- [Aider](https://slashbooks.org/setup/aider/): From docs only. No skills system. Load the main skill with `/read` and run books with `/run`.

## Claude Cowork

1. Open the Claude desktop app and click the Cowork tab.
2. Open Customize, then Plugins.
3. Click Add (it may look like +), then Add marketplace.
4. Choose Add from a repository. Type `giltotherescue/slashbooks` and add it.
5. Find Slashbooks in the list and click Install.

Claude may offer to sync updates and ask for access to GitHub. You can skip that. You do not need it to install. To get a new version later, open the Slashbooks marketplace and click Check for updates.

If you see "URL not found," check that you picked Add marketplace and Add from a repository. Then type `giltotherescue/slashbooks` with nothing before or after it.

[Full Claude Cowork guide](https://slashbooks.org/setup/claude-cowork/), with more tips.

## Claude Code

Type these two lines in Claude Code, one at a time. Then start a new session so the plugin loads.

```
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

[Full Claude Code guide](https://slashbooks.org/setup/claude-code/), with more tips.

## Codex

Run these two lines in your terminal. Then start a new Codex session so the plugin loads.

```
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

[Full Codex guide](https://slashbooks.org/setup/codex/), with more tips.

## Try the demo company

Open your books folder in Claude Cowork, Claude Code, Codex, or another agent and say:

> Let's setup the books for the demo company.

The agent shows the setup answers for Northstar Metrics LLC, a made-up company, and asks you to confirm them. Then it makes the demo books in a new folder and leaves three transactions for you to review. Nothing touches your real accounts.

Agents that use a skills folder have a hand-run command for the demo in their own guide, in case the agent cannot make the demo folder itself.

## What to say next

Once Slashbooks is installed, you ask for what you need. Some examples:

- **"What needs my review?"** The agent shows each waiting transaction with the engine's best guess and why it asked. You confirm it or pick another account.
- **"Set up my books."** The agent asks about your real business one question at a time and shows your answers back before it makes the company folder.
- **"Close last month."** The agent brings in new activity, checks each account against its statement, and tells you what still needs you.
- **"Show me last year's profit."** The agent runs the report and gives you the totals in plain words.

## Next steps

- Read [how to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md). It covers setup, the monthly close, questions, and tax time.
- Stuck? See [contact](https://slashbooks.org/contact/) to open an issue on GitHub.

## For agents and developers

You do not need this part to install the plugin in Claude Cowork, Claude Code, or Codex. It covers installing from a copy of the code, running the `books` engine on its own, and the folder layout that skills-folder agents use.

### Install from a copy on your computer

Use this if you want to read the code first, or if the plugin steps above do not work for you. It works in Claude Code and Codex. First, download a copy:

```
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
```

Then, in Claude Code:

```
/plugin marketplace add ~/slashbooks
/plugin install slashbooks@slashbooks
```

Or in Codex:

```
codex plugin marketplace add ~/slashbooks
codex plugin add slashbooks@slashbooks
```

If Codex says `slashbooks` is already added from a different source, remove that entry, then run the two Codex lines again:

```
codex plugin marketplace remove slashbooks
```

Still stuck? [Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues) with a screenshot of the error.

### The books command line

Any agent that can run terminal commands can use the engine directly through the `books` command line. It is the same engine the plugin uses. You need Python 3.11 or newer and git. Install it from a copy of the source code. It uses its own Python environment, because Homebrew and some Linux Pythons refuse a plain `pip install`. On macOS or Linux, run:

```
python3 -c 'import os, sys
if sys.version_info < (3, 11):
    sys.exit("Python 3.11 or newer is needed")
if os.path.lexists(os.path.expanduser("~/.slashbooks/venv")):
    sys.exit("~/.slashbooks/venv already exists; reuse it or move it to a backup")' &&
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks &&
python3 -m venv ~/.slashbooks/venv &&
~/.slashbooks/venv/bin/python -m pip install -e ~/slashbooks'[xlsx]' &&
~/.slashbooks/venv/bin/books --help
```

The lines stop at the first error. If you already have a copy in `~/slashbooks`, leave out the `git clone` line. The command is `books`. It is not on PyPI, so install it from the source code as shown. The `[xlsx]` part adds Excel export.

On Ubuntu or Debian, run `sudo apt install python3-venv` before these lines. Without it, the `python3 -m venv` line stops with an `ensurepip` error and leaves a half-made `~/.slashbooks/venv` folder. Move that folder to a backup, for example with `mv ~/.slashbooks/venv ~/.slashbooks/venv-backup`, and run the lines again without the `git clone` line.

If `~/.slashbooks/venv` already exists, reuse it if it works and runs Python 3.11 or newer. Use its `bin/python` for the install line, then run the `books --help` line. If the environment is broken or uses an older Python, move it to a backup location before retrying the full block.

After installing, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name. On macOS or Linux:

```
~/.slashbooks/venv/bin/books demo init ~/Documents/books/slashbooks-northstar-demo
```

#### Windows (Command Prompt)

Clone the source unless you already have a copy in `%USERPROFILE%\slashbooks`:

```
git clone https://github.com/giltotherescue/slashbooks "%USERPROFILE%\slashbooks"
```

Create the environment only if `%USERPROFILE%\.slashbooks\venv` does not exist. If it already exists, skip this command and reuse it. If the existing environment is broken or uses a Python older than 3.11, move it to a backup location before creating a new one.

```
py -3 -m venv "%USERPROFILE%\.slashbooks\venv"
```

Once the source and environment are ready, copy both lines together to install `books` and check that it runs. The commands stop at the first error.

```
"%USERPROFILE%\.slashbooks\venv\Scripts\python.exe" -m pip install -e "%USERPROFILE%\slashbooks[xlsx]" && ^
"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" --help
```

After installing, create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" demo init "%USERPROFILE%\Documents\books\slashbooks-northstar-demo"
```

To type `books` alone, add `~/.slashbooks/venv/bin` (Windows: the `Scripts` folder) to your `PATH`. The plugin uses this same environment when it exists.

### How the skills find the books command

Each Slashbooks skill starts the `books` command through a small script in its own folder. That script looks for the Slashbooks `scripts/books` file three folders up. Plugin installs keep the whole Slashbooks folder together, so they just work. Some agents copy or link one skill folder at a time. Then the script cannot find `books`, and the agent sees an error.

The fix is a small layout in your books folder. It puts the skills and a link to the `books` command side by side under `.agents/`:

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/skills .agents/scripts
for d in .slashbooks/skills/*/; do
  ln -s ../../.slashbooks/skills/$(basename $d) .agents/skills/$(basename $d)
done
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
```

The links are relative, so you can move the books folder later. The Slashbooks copy sits in a hidden `.slashbooks` folder. It is not a company folder. These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

If an agent still cannot find `scripts/books`, install the `books` command as shown in [The books command line](#the-books-command-line) and tell the agent to use `books`.

After setup, you can create a separate folder for the fictional company. If the demo folder already exists, choose a different unused name.

```
cd ~/Documents/books && .agents/skills/books/scripts/books demo init slashbooks-northstar-demo
```
