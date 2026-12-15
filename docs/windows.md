# Slashbooks on Windows

Slashbooks runs on Windows. You use it the same way as on a Mac: open your books
folder in your agent and ask in plain words. You need Python 3.11 or newer.
You do not need WSL or administrator access.

## What to ask your agent

- "Set up my books here." The agent asks about your business and creates a
  company folder on your computer.
- "Let's set up the books for the demo company." The agent makes a made-up
  company so you can try the steps first.

If Python is missing or too old, the agent passes on this message: "Slashbooks
needs Python 3.11 or newer. Install Python, then restart your agent." Install
Python 3.11 or newer from python.org and restart your agent.

## Keep your books on a local drive

Keep your company folders and any saved keys on a local drive, such as your
normal `C:` drive. Slashbooks checks that these files are private to you. It
stops if other users on the computer could read them.

## For agents and developers

The rest of this page is the exact reference your agent follows. You do not
need it to do your books.

On Windows, the `books` command needs Python 3.11 or newer. Windows uses
native file permissions and locks; WSL and administrator access are not required.
Install Python, restart the agent, and use the plugin normally. The agent uses
`scripts/books.cmd` from PowerShell or Command Prompt, or `scripts/books` from
Git Bash. Both launchers find an installed Python interpreter.

Keep credentials and company folders on a local drive that supports Windows
access-control lists, such as NTFS. Slashbooks checks private storage before
browser sign-in. It refuses files with permissions that allow other users,
and refuses junctions and symbolic links in protected transfer/migration paths.
