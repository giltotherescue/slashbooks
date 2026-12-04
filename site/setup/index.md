# Set up Slashbooks

Slashbooks keeps your books with a deterministic engine. The same records always give the same totals. Your books stay in files on your computer by default.

Install the plugin once. Then keep your books in their own folder, such as `~/Documents/books/`, with one folder for each company. Keep that folder outside the Slashbooks source code.

You need Python 3.11 or newer on your computer.

## Claude Cowork

1. Open the Claude desktop app and go to Cowork.
2. Open Customize, then Plugins.
3. Click + and choose Add marketplace. If Claude asks, choose Add from a repository.
4. Add the GitHub marketplace `giltotherescue/slashbooks`, then click Sync.
5. Install or enable `/books` from the Slashbooks marketplace.

## Claude Code

Type these two lines in Claude Code, one at a time:

```
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

Then start a new session so the plugin loads.

## Codex

Run these two lines in your terminal:

```
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

You can also restart Codex, open the plugin directory, choose the Slashbooks marketplace, and install the plugin there. Start a new Codex session after you install.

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
