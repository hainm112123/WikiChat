---
name: digest
description: Write the weekly recap for the vault. Reads this week's log.md entries and the pages they touched, then writes a synthesis page in wiki/ that surfaces themes, new pages, open questions, and patterns. Use whenever the user runs /digest, asks for a "weekly recap", "weekly review", "what did I learn this week", or when triggered by a scheduled routine.
---

# Digest: weekly synthesis

The goal is synthesis, not a changelog. Connect what came in this week to what the wiki already knows.

## Step 1: Define the period
Default to the last 7 days ending today. If the user names a different range ("last two weeks", "April"), use that. Determine the ISO week number for the file name.

## Step 2: Gather
1. Read every `log.md` entry in the period (capture, sync, and lint).
2. Collect the sources ingested and the wiki pages created or updated.
3. Read those pages (at least their summaries and the sections that changed). Read the full page for anything that appears in more than one log entry.
4. Read the previous recap, if any, so you can connect to last week.

If there are no log entries in the period, tell the user and stop without writing a page.

## Step 3: Write the recap
Save to `wiki/YYYY-wWW-recap.md`:

```markdown
---
title: Week WW recap (YYYY-MM-DD to YYYY-MM-DD)
summary: <one or two sentences capturing the week>
sources: [<every source ingested this week>]
last_updated: <ISO date>
---

# Week WW recap

<2 to 3 sentence summary of the week's direction>

## What came in
<Sources ingested, grouped by theme, one line each with [[source: ...]] citations>

## What changed in the wiki
<New and significantly updated pages as [[links]], with one line on why each matters>

## Themes and patterns
<3 to 5 insights that connect multiple sources or pages, including links not noticed in the moment. Cite every claim.>

## Contradictions and tensions
<Open contradictions from this week and whether they were resolved>

## Open questions
<Gaps the week exposed, and what to read or capture next>

## Compared with last week
<How this week builds on or departs from [[previous-recap]]>
```

## Step 4: Link it in
- Add the recap to `index.md` under a "Recaps" section.
- Link to the previous week's recap, and add a forward link to this one from that page.

## Step 5: Log it
Prepend to `log.md`:
```markdown
## <ISO timestamp> · digest
- Period: <start> to <end>
- Recap: [[YYYY-wWW-recap]]
- Top theme: <one sentence>
```

## Step 6: Report
In chat, give the user the 2 to 3 sentence summary plus the top open question, and link the recap page.

## Rules
- Every insight must trace back to a cited source or wiki page; don't invent patterns.
- Don't edit the pages you're summarizing. If you spot an error, note it under "Open questions" and suggest /lint.
