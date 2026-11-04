---
name: lint
description: Health-check the wiki for broken links, orphan pages, stale pages, contradictions, duplicates, and thin coverage, then write a report and fix only the safe mechanical issues. Use whenever the user runs /lint, asks for a "health check", "audit", or "cleanup" of the vault, or after any large /capture or /sync.
---

# Lint: wiki health check

Report first, then fix only what's mechanical. Anything that changes meaning goes to the user for a decision.

## Checks to run

### 1. Broken links
Find every `[[link]]` and `[[source: file]]` in wiki/ that points to a page or source that doesn't exist.

### 2. Orphan pages
Wiki pages with no incoming links from any other wiki page or from `index.md`. Suggest a parent to link from, or merging/deleting.

### 3. Index drift
Pages that exist in wiki/ but are missing from `index.md`, and `index.md` entries pointing to pages that no longer exist.

### 4. Stale pages
A page is stale if a source newer than its `last_updated` mentions the page's topic but isn't listed in its `sources` frontmatter.

### 5. Contradictions
Compare claims across pages about the same entity or concept (numbers, dates, definitions, conclusions). List each pair with both citations. Also list any `> [!warning] Contradiction` callouts that are still unresolved.

### 6. Duplicates
Pages covering the same thing under different names (e.g. `stripe.md` and `stripe-payments.md`).

### 7. Schema violations
Pages missing required frontmatter (`title`, `summary`, `sources`, `last_updated`), missing a summary at the top, or containing claims with no source citation.

### 8. Coverage gaps
Concepts that are linked often but have a thin page or no page at all, and topics backed by only one source. These are research suggestions for the user.

## Safe auto-fixes (do these)
- Add missing pages to `index.md`, and remove index entries for deleted pages.
- Fill in missing frontmatter fields where the value is obvious from the page.
- Fix broken links when the intended target is unambiguous (e.g. a typo or renamed page).

## Needs user approval (don't do these alone)
- Merging or deleting pages.
- Resolving contradictions.
- Rewriting content or removing claims.

## Output
1. Write the report to `wiki/lint-report.md` (overwrite the previous one), grouped by check, with counts at the top and `[[links]]` to each affected page.
2. Prepend to `log.md`:
   ```markdown
   ## <ISO timestamp> · lint
   - Issues found: <total> (broken links X, orphans X, stale X, contradictions X, duplicates X, schema X)
   - Auto-fixed: <list>
   - Needs decision: <list>
   ```
3. In chat, give the user a short summary: the counts, what you fixed, and the top 3 decisions they should make, with a proposed action for each.

## Rules
- Never modify files in `sources/`.
- If the wiki is small (under ~10 pages), say so and keep the report brief.
