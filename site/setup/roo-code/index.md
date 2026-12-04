# Set up Slashbooks in Roo Code

Status: Partial (archived). **Not tested end to end yet.** We have not tried these steps, and we will not, because Roo Code has shut down.

Why partial: Roo Code is archived. Nobody fixes it anymore.

Roo Code shut down on May 15, 2026, and its GitHub repo is archived. It gets no more updates or fixes. If you still have it installed, the skills folder below may still work. For a kept-up option, try [Cline](https://slashbooks.org/setup/cline/) or [OpenCode](https://slashbooks.org/setup/opencode/).

## Before you start

You need:

- An installed copy of Roo Code.
- git.
- [Python 3.11 or newer](https://www.python.org/downloads/).
- A books folder such as `~/Documents/books/`, outside the Slashbooks source. Each company gets its own folder inside it, such as `~/Documents/books/acme-co/`.

## If you still use Roo Code

Roo Code read skills from `.roo/skills/` and `.agents/skills/`. The shared skills folder layout puts the books skills in `.agents/skills/`:

```
mkdir -p ~/Documents/books && cd ~/Documents/books
git clone https://github.com/giltotherescue/slashbooks .slashbooks
mkdir -p .agents/skills .agents/scripts
for d in .slashbooks/skills/*/; do
  ln -s ../../.slashbooks/skills/$(basename $d) .agents/skills/$(basename $d)
done
ln -s ../../.slashbooks/scripts/books .agents/scripts/books
.agents/skills/books/scripts/books demo init northstar-demo
```

These commands put a copy of Slashbooks in a hidden `.slashbooks` folder and link each skill into `.agents/skills/`. A link to the `books` command sits next to them in `.agents/scripts/`, so every skill can find it. The links are relative, so you can move the books folder later. The last line makes a demo company to practice on. [Why this layout?](https://slashbooks.org/setup/#skill-layout)

These commands are for macOS and Linux. The links need Developer Mode on Windows, and nobody has tried this layout on Windows yet. Slashbooks itself runs on Windows.

## Things to know

- Roo Code is archived. Problems in Roo itself will not get fixed.
- [Cline](https://slashbooks.org/setup/cline/) and [OpenCode](https://slashbooks.org/setup/opencode/) read the same kind of skills folder.

## Official docs

- [Roo Code sunset notice](https://github.com/RooCodeInc/Roo-Code-Docs/blob/main/docs/sunset.md)
- [Roo Code repo (archived)](https://github.com/RooCodeInc/Roo-Code)
- [Roo Code skills doc (archived)](https://github.com/RooCodeInc/Roo-Code/blob/main/apps/docs/docs/features/skills.mdx)

## If it does not work

[Open an issue on GitHub](https://github.com/giltotherescue/slashbooks/issues). Say which agent you use and what happened. A screenshot of the error helps. Do not post bank data or account numbers.

See all setup guides: https://slashbooks.org/setup/

Slashbooks is an independent open-source project, not affiliated with or endorsed by Anthropic or OpenAI, or by the makers of the other apps named on this site. Claude is a trademark of Anthropic, PBC. Other product names are trademarks of their owners.
