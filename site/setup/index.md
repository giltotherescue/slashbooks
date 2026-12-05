# Set up Slashbooks

Slashbooks keeps your books with a deterministic engine. The same records always give the same totals. Your books stay in files on your computer by default.

Slashbooks is a free plugin for your AI app. It is not listed in an app store, so you add it from GitHub. It takes a couple of minutes.

Install the plugin once. Then keep your books in their own folder, such as `~/Documents/books/`, with one folder for each company. Keep that folder outside the Slashbooks source code.

You need [Python 3.11 or newer](https://www.python.org/downloads/) on your computer and one of these apps: Claude Cowork (in the Claude desktop app, on a paid Claude plan), Claude Code, or Codex.

## Claude Cowork

1. Open the Claude desktop app and click the Cowork tab.
2. Open Customize, then Plugins.
3. Click Add (it may look like +), then Add marketplace.
4. Choose Add from a repository. Type `giltotherescue/slashbooks` and add it.
5. Find Slashbooks in the list and click Install.

Claude may offer to sync updates and ask for access to GitHub. You can skip that. You do not need it to install. To get a new version later, open the Slashbooks marketplace and click Check for updates.

If you see "URL not found," check that you picked Add marketplace and Add from a repository. Then type `giltotherescue/slashbooks` with nothing before or after it.

## Claude Code

Type these two lines in Claude Code, one at a time. Then start a new session so the plugin loads.

```
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

## Codex

Run these two lines in your terminal. Then start a new Codex session so the plugin loads.

```
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

## Install from a copy on your computer

Use this if you want to read the code first, or if the steps above do not work for you. It works in Claude Code and Codex. First, download a copy:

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

## Try the demo company

Open your books folder in Claude Cowork, Claude Code, or Codex and say:

> Let's setup the books for the demo company.

The demo uses a made-up company, so you can try the steps before you connect real accounts.

## The books command line

Other agents can use the `books` command line. It is the same engine the plugin uses. You need Python 3.11 or newer and git. Install it from a copy of the source code. It uses its own Python environment, because Homebrew and some Linux Pythons refuse a plain `pip install`. On macOS or Linux, run:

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

If `~/.slashbooks/venv` already exists, reuse it if it works and runs Python 3.11 or newer. Use its `bin/python` for the install line, then run the `books --help` line. If the environment is broken or uses an older Python, move it to a backup location before retrying the full block.

On macOS or Linux, make a demo company to practice on:

```
~/.slashbooks/venv/bin/books demo init ~/Documents/books/northstar-demo
```

### Windows (Command Prompt)

Clone the source unless you already have a copy in `%USERPROFILE%\slashbooks`:

```
git clone https://github.com/giltotherescue/slashbooks "%USERPROFILE%\slashbooks"
```

Create the environment only if `%USERPROFILE%\.slashbooks\venv` does not exist. If it already exists, skip this command and reuse it. If the existing environment is broken or uses a Python older than 3.11, move it to a backup location before creating a new one.

```
py -3 -m venv "%USERPROFILE%\.slashbooks\venv"
```

Once the source and environment are ready, copy all three lines together to install `books`, check that it runs, and create the demo company. The commands stop at the first error.

```
"%USERPROFILE%\.slashbooks\venv\Scripts\python.exe" -m pip install -e "%USERPROFILE%\slashbooks[xlsx]" && ^
"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" --help && ^
"%USERPROFILE%\.slashbooks\venv\Scripts\books.exe" demo init "%USERPROFILE%\Documents\books\northstar-demo"
```

To type `books` alone, add `~/.slashbooks/venv/bin` (Windows: the `Scripts` folder) to your `PATH`. The plugin uses this same environment when it exists.

## Next steps

- Read [how to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md). It covers setup, the monthly close, questions, and tax time.
- Stuck? See [contact](https://slashbooks.org/contact/) to open an issue on GitHub.
