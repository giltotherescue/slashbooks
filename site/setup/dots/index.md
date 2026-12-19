# Set up Slashbooks in Dots

Status: From docs only. **Not tested end to end yet.** We have not tried these steps yet. They follow the Dots docs.

Why partial: The Dots docs say a dot can start local Codex tasks. They do not say a dot loads Codex plugins itself. So the dot hands the work to Codex on your computer.

Once Slashbooks is set up, you ask your dot in plain words, such as "start a local Codex task in my books folder and close last month." A dot lives in the cloud. To work on books that stay on your computer, you connect that computer and let the dot start a local Codex task there. Codex runs the Slashbooks plugin, and code does the math. Setup happens once.

## Before you start

You need:

- The ChatGPT desktop app on the computer that holds your books.
- The Slashbooks Codex plugin on that computer. See the [Codex guide](https://slashbooks.org/setup/codex/).
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## Set it up

1. On the computer that holds your books, install the Slashbooks plugin for Codex with the [Codex guide](https://slashbooks.org/setup/codex/).
2. In the ChatGPT desktop app on that computer, open your dot's profile and go to **Computers**.
3. Select **Allow**, then **Allow access**.
4. Keep that computer online with the ChatGPT app open.
5. Ask your dot to start a local Codex task in `~/Documents/books` to set up the demo company.

## What to ask

Once your computer is connected, ask your dot to hand the work to Codex on that computer. To start with the demo company, say:

> Start a local Codex task in ~/Documents/books to set up the demo company.

Codex then follows the Slashbooks setup skill. It shows made-up answers for Northstar Metrics LLC, asks you to confirm them, and makes the demo books in a new folder with three transactions for you to review.

Later requests work the same way. Name the folder and say what you need:

- **"Start a local Codex task in ~/Documents/books/acme-co and show me what needs my review."** Codex lists each waiting transaction with the engine's best guess.
- **"Start a local Codex task in ~/Documents/books/acme-co and close last month."** Codex brings in new activity, checks each account against its statement, and reports what is left.

## Things to know

- Your dot has its own cloud computer. Books kept only there do not stay on your computer.
- Letting a dot use your computer is a separate permission from Codex and from Work Sync.
- The dot can only reach your computer while it is online and the app is open.

## Official docs

- [Dots docs](https://learn.chatgpt.com/docs/dots)
- [Dots docs: Computers and apps](https://learn.chatgpt.com/docs/dots/computers-and-apps)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
