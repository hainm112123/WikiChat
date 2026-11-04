---
name: sync
description: Reconcile the wiki with every source added since the last sync. Finds unprocessed files in sources/, updates or creates the wiki/ pages they affect, and logs the run. Use whenever the user runs /sync, says they dropped a batch of files into sources/, asks to "update the wiki", "catch up", or "process new sources".
---

# Sync: reconcile wiki/ with new sources

Use this after sources were added in bulk or outside of /capture. It does the same editorial work as /capture, but across a batch.

## Step 1: Find what's new
1. Read `log.md` and collect every source filename that appears in a `capture` or `sync` entry.
2. List every file in `sources/`. A source is **unprocessed** if it never appears in a log entry.
3. A source is **changed** if it was processed before but its file was modified after that log entry. This should be rare since sources are immutable, so flag it to the user.
4. If nothing is new, tell the user and stop.
5. Show the user the list and its size. If there are more than 15 files, propose processing them in batches of 10 and confirm before starting.

## Step 2: Prepare sources
For any unprocessed source missing frontmatter, add only the metadata block (`title`, `source_url`, `content_type`, `ingested_at`). Don't change the body. For PDFs, CSVs, or images, create a sibling `.md` with the extracted text.

## Step 3: Plan before writing
1. Read `index.md`.
2. Read each unprocessed source and note its entities, concepts, and claims.
3. Build a plan of which wiki pages each source touches. Group changes by **page**, not by source, so every page is edited once with all its new information together.

## Step 4: Write to wiki/
Apply the same rules as /capture for each page:
- Update `summary`, `sources`, and `last_updated` in the frontmatter.
- Write only what the sources state. **Every paragraph, list item and table row ends with `[[source: filename.md]]`** (see CLAUDE.md).
- Mark conflicts with a `> [!warning] Contradiction` callout citing both sides, and don't silently overwrite.
- Create new pages only for significant entities/concepts; link each from a parent page and add it to `index.md`.

## Step 5: Independent fact-check
Run the fact-check from Step 5 of /capture: dispatch a subagent (a different model if you can choose) with the batch's source paths and the pages you wrote or changed, and fix every claim it reports as unsupported or uncited.

## Step 6: Log it
Prepend one entry to `log.md`:
```markdown
## <ISO timestamp> · sync
- Sources processed: <filename>, <filename>, ...
- Pages created: [[a]], [[b]]
- Pages updated: [[c]], [[d]]
- Contradictions flagged: <count and page names, or "none">
- Fact-check: <N unsupported claims fixed, or "all supported">
- Key takeaway: <one or two sentences on what changed in the big picture>
```

## Step 7: Report
Summarize for the user: sources processed, pages created/updated, contradictions found. Recommend running /lint next, since batch writes are where broken links and duplicates creep in.

## Rules
- Never edit source bodies.
- Merge rather than duplicate: if two sources describe the same entity under different names, use one page and note the alias.
