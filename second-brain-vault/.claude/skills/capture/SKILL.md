---
name: capture
description: Ingest one new source into the vault. Saves a URL, file path, or pasted text into sources/ unchanged, then updates every wiki/ page it affects, fact-checks them, and logs the session. Use whenever the user runs /capture, shares a link or document to "add to the vault", "save this", "clip this", or "ingest this", even if they don't say "capture".
---

# Capture: ingest one source

Process exactly one source per run. The source is immutable once saved; all interpretation goes
into wiki/. Follow the rules in CLAUDE.md (grounding, citations, page format).

## Step 1: Save the source
1. Fetch the URL, read the file path, or take the pasted text the user provided.
2. Strip navigation, ads and boilerplate, but do not rewrite, summarize or "fix" the content itself.
3. Save it to `sources/YYYY-MM-DD-<slug>.md` (lowercase, hyphenated slug from the title). For
   binary files (PDF, CSV, images), copy the original into `sources/` and create a sibling `.md`
   note with the extracted text.
4. Add frontmatter:
   ```yaml
   ---
   title: <original title>
   source_url: <url, original path, or "pasted">
   content_type: article | paper | transcript | data | note | other
   ingested_at: <ISO timestamp>
   ---
   ```
5. If a source with the same URL (or the same text) already exists, stop and tell the user
   instead of creating a duplicate.

## Step 2: Read and extract
Read the full source and list for yourself the key claims, entities (people, organizations,
products), concepts, and numbers or dates worth keeping, each with the sentence that states it.
Share 3 to 5 key takeaways with the user in chat.

## Step 3: Find affected wiki pages
1. Read `index.md` to see every existing wiki page.
2. Mark pages where this source adds information, contradicts an existing claim, or fills a gap.
3. Decide which new pages are needed: one per significant entity or concept that has no page
   yet (2 to 4 for a typical article). Don't create pages for passing mentions.

## Step 4: Write to wiki/
For every affected or new page, write the whole page once:
- Frontmatter current: `title`, `summary`, `sources` (filenames), `last_updated`.
- `**Summary:**` of 1 to 3 sentences at the top.
- Only what the source states. **Every paragraph, list item and table row ends with
  `[[source: YYYY-MM-DD-slug.md]]`.**
- If the source contradicts an existing claim, keep both, cite both, and add a
  `> [!warning] Contradiction` callout instead of overwriting.
- Link related concepts with `[[page-name]]`, and link every new page from at least one
  existing page.
- Add new pages to `index.md` under `## Pages` with a one-line description.

## Step 5: Independent fact-check
Dispatch a subagent with the Agent tool (if you can choose its model, pick one different from
yours) and give it: the path of the source, the paths of the pages you wrote or changed, and
this instruction:

> You are a strict fact-checker. Read the SOURCE and the PAGES. List every claim on the pages
> that the source does not support: added details (causes, names, dates, numbers, examples)
> count as unsupported, and your own knowledge doesn't count. Also list paragraphs with no
> `[[source: …]]` citation. Quote each claim exactly, with its page. Return an empty list if
> everything is supported. Don't edit any file.

Then fix every reported claim: remove it, or rewrite it to say only what the source says. Don't
argue with the checker unless the source quote clearly supports the claim.

## Step 6: Log it
Prepend an entry to `log.md` under `# Log` (newest first):
```markdown
## <ISO timestamp> · capture
- Source: sources/<filename>
- Pages created: [[a]], [[b]]
- Pages updated: [[c]], [[d]]
- Fact-check: <N unsupported claims fixed, or "all supported">
- Key takeaway: <one sentence>
```

## Step 7: Report
Confirm every `[[link]]` you wrote points to a page that exists. Then tell the user: the file
saved, pages created, pages updated, contradictions found, and what the fact-check changed.
Suggest /lint if you touched more than 10 pages.

## Rules
- Never edit anything in `sources/` after saving it.
- Never delete wiki content to make room for new content; merge it.
- If the source is low quality, ask before ingesting.
