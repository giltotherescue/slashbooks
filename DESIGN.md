---
name: Slashbooks
description: Project site for a free, open-source bookkeeping engine that AI agents run, proven with its own printed output.
colors:
  ledger-green: "#24493b"
  ledger-green-light: "#2f6150"
  green-wash: "#e4eee8"
  green-rule: "#c3d6ca"
  held-amber: "#7a5a12"
  amber-wash: "#fbf3df"
  amber-rule: "#e2cf9d"
  paper: "#f7f8f6"
  paper-shade: "#eef1ed"
  white: "#ffffff"
  ink: "#17201b"
  ink-soft: "#47524b"
  ink-muted: "#5f6b63"
  rule: "#d5dcd5"
  rule-strong: "#b8c3ba"
typography:
  display:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(2rem, 4.6vw, 3rem)"
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.45rem"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.08rem"
    fontWeight: 700
    lineHeight: 1.3
  lead:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.15rem"
    fontWeight: 400
    lineHeight: 1.55
  body:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Atkinson Hyperlegible Next, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.78rem"
    fontWeight: 700
    letterSpacing: "0.02em"
  mono:
    fontFamily: "Atkinson Hyperlegible Mono, ui-monospace, Cascadia Code, Menlo, monospace"
    fontSize: "0.84rem"
    fontWeight: 400
    lineHeight: 1.6
    fontFeature: "tnum"
rounded:
  report: "2px"
  sm: "3px"
  label: "4px"
  md: "6px"
spacing:
  gutter: "clamp(1rem, 4vw, 2rem)"
  read: "44rem"
  page: "74rem"
  row: "0.6rem"
  block: "1.5rem"
  heading-gap: "3rem"
  section: "4.5rem"
components:
  button-primary:
    backgroundColor: "{colors.ledger-green}"
    textColor: "{colors.white}"
    rounded: "{rounded.md}"
    padding: "0.62rem 1.1rem"
    typography: "{typography.body}"
  button-primary-hover:
    backgroundColor: "{colors.ledger-green-light}"
    textColor: "{colors.white}"
  button-secondary:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.62rem 1.1rem"
  button-secondary-hover:
    textColor: "{colors.ledger-green}"
  nav-link:
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
    padding: "0.35rem 0.6rem"
  nav-link-current:
    backgroundColor: "{colors.green-wash}"
    textColor: "{colors.ledger-green}"
  status-label:
    backgroundColor: "{colors.green-wash}"
    textColor: "{colors.ledger-green}"
    rounded: "{rounded.label}"
    padding: "0.08rem 0.45rem"
    typography: "{typography.label}"
  status-panel:
    backgroundColor: "{colors.amber-wash}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.85rem 1.1rem"
  status-panel-recorded:
    backgroundColor: "{colors.paper-shade}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.85rem 1.1rem"
  report:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.report}"
    padding: "1rem 1.1rem"
    typography: "{typography.mono}"
  code-block:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.9rem 1rem"
    typography: "{typography.mono}"
---

# Design System: Slashbooks

## Overview

**Creative North Star: "The Printed Ledger"**

The site proves the engine with its own output. Where other project sites put a hero picture, this one prints a real report from the engine, with the owner's plain question on top (the "You ask your agent" band), a caption saying when it ran, and a link to the exact command in the "For agents and developers" section. Everything else follows the ledger book: ledger-green ink on cool paper white, greys tinted toward green, hairline rules between rows, and a heavy ink rule opening each group. Few boxes.

It is an open source docs site in shape: a sticky top bar with a GitHub star link, a reading column, a sticky sidebar on setup guides, an "On this page" list on long pages, and a footer of link columns. Density is calm and readable. One amber marks "held" and "not tested" states and nothing else.

Every page is a finished HTML file. There is no build step, and no content depends on JavaScript: `site/js/site.js` only fills in the GitHub star count, which stays hidden until a real number arrives.

**Key Characteristics:**
- Real engine output in monospace with tabular numbers, set as printed ledger paper.
- Hairline rules (1px) between rows; a 2px ink rule opens each list, table, or section group.
- One typeface family: Atkinson Hyperlegible Next for words, its Mono for commands and output only.
- Ledger green is the only action color; amber is reserved for status.
- Flat surfaces; depth comes from paper tones, not shadows.

## Colors

A quiet two-ink palette: green-black ink and ledger green on a cool, faintly green paper, with one amber for caution.

### Primary
- **Ledger Green**: primary buttons, current nav item, hover color for links, the top rule of status chips. The site's single voice for action and "you are here."
- **Ledger Green Light**: resting link color, list markers, focus outline, the `$` prompt before commands, primary button hover.
- **Green Wash**: background for the current nav item, status chips, blockquotes, and the Slashbooks column in comparison tables.
- **Green Rule** (`#c3d6ca`): the border around a status chip. Used nowhere else.

### Secondary
- **Held Amber**: text for "not tested" notes and the minus mark in "not a fit" lists.
- **Amber Wash** with **Amber Rule** border: the setup-status panel on untested guides and warning callouts.

### Neutral
- **Paper**: page background and report captions.
- **Paper Shade**: inline code, the report's command strip, nav hover, neutral callouts, the footer band.
- **White**: code blocks, reports, secondary buttons, the GitHub link. White reads as "printed sheet" against paper.
- **Ink**: body text and headings; also the heavy rules that open groups.
- **Ink Soft**: lead paragraphs, descriptions, secondary nav text.
- **Ink Muted**: captions, labels, sidebar headings, the trust line.
- **Rule** and **Rule Strong**: hairline row dividers, and borders on reports, buttons, and screenshot frames.

### Named Rules
**The One Amber Rule.** Amber means held, partial, or not tested. It never decorates and never marks an action.

**The Tinted Grey Rule.** Every grey leans green. Do not introduce neutral or blue greys.

## Typography

**Body Font:** Atkinson Hyperlegible Next (with ui-sans-serif, system-ui fallbacks), self-hosted variable woff2, weights 200 to 800.
**Label/Mono Font:** Atkinson Hyperlegible Mono (with ui-monospace, Cascadia Code, Menlo), self-hosted.

**Character:** A legibility-first family used in one voice. Headings are the same face at bold weight with slight negative tracking; the mono is the engine speaking.

Root size is 17px, dropping to 16px under 640px wide.

### Hierarchy
- **Display** (700, clamp 2rem to 3rem, 1.12): one h1 per page. The home hero runs slightly larger (clamp 2.1rem to 3.15rem). Balanced wrapping.
- **Headline** (700, 1.45rem, 1.25): section h2s, 3rem above.
- **Title** (700, 1.08rem, 1.3): h3s, and column heads above rule-opened lists.
- **Lead** (400, 1.15rem, 1.55, Ink Soft): the one paragraph under each page h1.
- **Body** (400, 1rem, 1.6): reading text held to the 44rem reading column.
- **Label** (700, 0.78rem): sidebar group heads, "On this page," status chips. Sentence case.
- **Mono** (0.84rem in code blocks, 0.8rem in reports, 0.88em inline): commands, file names, report output, review-item values.

### Named Rules
**The Mono Means Machine Rule.** Monospace is for things a person types or the engine prints. Prose, labels, and headings never use it. The one exception is the slash in the wordmark.

**The Tabular Numbers Rule.** Any figure that sits in a column (reports, the trace table, review items, star count) uses tabular numbers.

## Layout

A centered page of 74rem with a fluid gutter (clamp 1rem to 2rem). Reading text sits in a 44rem column. Setup guides use a two-column doc layout: a 13.5rem sticky sidebar left, the reading column right. Long pages add a 13rem sticky "On this page" list to the right of the reading column; it hides under 980px.

The home hero is two columns (text, then the printed report) that stack under 980px with the buttons before the report. Three-up and two-up grids (facts, capabilities, fit lists, agent directory) are open columns divided by hairlines, not cards, and collapse to one column under 640px. Under 860px the top bar wraps its links to a second row and the guide sidebar moves below the content as a two-column list under an ink rule.

Rhythm: sections 4.5rem apart, h2s 3rem above, blocks 1.5rem, list rows about 0.6rem tall padding. Anchors clear the sticky header with scroll padding (5rem, 7rem on narrow screens).

## Elevation & Depth

Flat. Depth comes from tone: white sheets (reports, code, buttons) on paper, paper-shade strips and bands, and the translucent blurred top bar. The only shadow is a soft lift on the primary button at hover (`0 4px 12px rgba(23, 49, 39, 0.18)`), and only when reduced motion is not requested.

### Named Rules
**The Rules Not Boxes Rule.** Group content with a 2px ink rule on top and 1px hairlines between rows. Reach for a bordered box only for code, printed output, status panels, and callouts.

## Shapes

Small, quiet corners: 6px for buttons, code blocks, callouts, and frames; 4px for status chips; 3px for inline code and focus rings. The printed report is nearly square (2px) with a 3px ink top edge, like a sheet torn from a pad. Totals in tables close with a 3px double ink rule, the accountant's double underline.

## Components

### Buttons
Plain and confident.
- **Shape:** gently rounded (6px), 1px border, 600 weight at 0.95rem.
- **Primary:** Ledger Green fill, white text. Hover lightens to Ledger Green Light with the soft lift shadow.
- **Secondary:** white fill, Rule Strong border, Ink text. Hover turns the border and text green.
- **Focus:** 2px Ledger Green Light outline, 2px offset, on every interactive element.
- Transitions are 0.16s ease-out on color, border, background, and shadow, gated behind `prefers-reduced-motion: no-preference`.

### Status chips and panels
- **Chip:** Green Wash fill, a Green Rule border, Ledger Green 0.78rem bold text, 4px corners. Used for evidence-based setup guide states ("Tested end to end", "Install checked", "Partly checked", "From docs only").
- **Panel:** Amber Wash with an Amber Rule border at the top of untested setup guides; switches to Paper Shade with a Rule border (`.setup-status-recorded`, with White inline code chips) once a guide has a recorded clean-home end-to-end run, keeping Amber reserved for untested states.

### Code blocks
White sheet, hairline border, 6px corners, Mono at 0.84rem, horizontal scroll rather than wrap. Inline code sits on Paper Shade with 3px corners.

### Navigation
- **Top bar:** sticky, translucent paper with blur, hairline bottom rule. Wordmark is "/Slashbooks" with the slash in green Mono. Links are Ink Soft at 0.9rem; hover adds Paper Shade, the current page gets Green Wash and green bold text. The GitHub link sits right as a white bordered pill with a live star count split off by a hairline.
- **Guide sidebar:** grouped lists with a 2px left rule per link; the current guide turns its rule and text Ledger Green.
- **Footer:** Paper Shade band, a brand column plus four link columns, legal line under a hairline.

### Printed Report (signature)
The engine's real output, framed as ledger paper: a white sheet with a 3px ink top edge, a Paper Shade command strip with a green `$` prompt, the output in Mono with tabular numbers, and a Paper caption naming the demo company, version, and run date. Never mock or retouch the numbers.

### Ledger lists and tables
Agent directories, fit lists, FAQ entries, the setup list, and comparison and trace tables all open with a 2px ink rule and divide rows with hairlines. FAQ uses native `details` with a green chevron drawn from borders. Comparison tables tint the Slashbooks column Green Wash and become labelled stacked cards under 480px.

### Screenshots
Agent screenshots sit in a near-black frame with a Rule Strong border and 6px corners, shown at native size with horizontal scroll, captioned in Ink Muted.

## Do's and Don'ts

### Do:
- **Do** put real engine output where an illustration would go, with its command above and its provenance below.
- **Do** open every list, table, or grouped section with a 2px Ink rule and separate rows with 1px hairlines.
- **Do** keep Ledger Green as the only action color and Amber only for held or not-tested status.
- **Do** use tabular numbers for any column of figures, and close totals with a 3px double rule.
- **Do** edit the shared top bar, footer, head links, and guide sidebar only through `scripts/site-chrome`, then run `scripts/site-chrome --check`.
- **Do** keep every page a finished static file: no build step, no dependencies, and no content that needs JavaScript to appear.
- **Do** keep page copy free of em dashes, and give every page its Markdown twin.

### Don't:
- **Don't** build a hero illustration with three feature cards; the facts row is three ruled columns, not cards.
- **Don't** set prose, headings, or labels in the Mono face.
- **Don't** add drop shadows to cards or panels; the primary-button hover lift is the only shadow.
- **Don't** introduce a second typeface, a neutral or blue grey, or a second accent color.
- **Don't** add uppercase eyebrow labels above headings; labels are sentence case at 0.78rem bold.
