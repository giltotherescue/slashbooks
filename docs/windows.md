# Slashbooks on Windows

The `books` command needs Python 3.11 or newer on Windows, macOS, or Linux.
Windows uses native file permissions and locks; WSL and administrator access are not required.
Install Python, restart the agent, and use the plugin normally. The agent uses
`scripts/books.cmd` from PowerShell or Command Prompt, or `scripts/books` from
Git Bash. Both launchers find an installed Python interpreter.

Keep credentials and company folders on a local drive that supports Windows
access-control lists, such as NTFS. Slashbooks checks private storage before
browser sign-in. It refuses files with permissions that allow other users,
and refuses junctions and symbolic links in protected transfer/migration paths.
