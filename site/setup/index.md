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

Other agents can use the `books` command line. It is the same engine the plugin uses. Install it from a copy of the source code:

```
git clone https://github.com/giltotherescue/slashbooks slashbooks
cd slashbooks
pip install -e '.[xlsx]'
books --help
```

The command is `books`. It is not on PyPI, so install it from the source code as shown. The `[xlsx]` part adds Excel export.

Make a demo company to practice on:

```
books demo init ~/Documents/books/northstar-demo
```

## Next steps

- Read [how to do your books with Slashbooks](https://github.com/giltotherescue/slashbooks/blob/main/docs/doing-your-books.md). It covers setup, the monthly close, questions, and tax time.
- Stuck? See [contact](https://slashbooks.org/contact/) to open an issue on GitHub.
