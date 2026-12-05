# The LLM Wiki method

The LLM Wiki is a way to build a personal knowledge base, a "second brain", with a language
model doing the bookkeeping. Instead of asking a model to search a pile of raw documents every
time a question comes up, the model reads each new document once and folds what it says into a
set of linked wiki pages.

## Three layers

The method keeps three layers apart:

1. **Sources** are the raw documents: articles, papers, notes, transcripts. They are saved once
   and never edited, so every claim in the wiki can be traced back to them.
2. **The wiki** is a folder of Markdown pages written and updated by the model. Each page covers
   one concept, person, method or event, links to related pages, and cites the source behind
   every statement.
3. **The schema** is a short set of rules that tells the model how to write pages: how to name
   them, what goes in the frontmatter, and how to cite.

## Operations

Four operations keep the wiki healthy:

- **Capture** saves one new source and updates every page it affects.
- **Sync** processes sources that were dropped into the folder without being captured.
- **Lint** checks the wiki for broken links, orphan pages, missing citations and contradictions.
- **Digest** writes a weekly recap of what came in and which themes keep coming up.

## Why it works

Because the knowledge is compiled into pages ahead of time, answering a question means reading
a few relevant pages instead of re-reading every source. The wiki also grows more useful over
time: new sources update existing pages, and contradictions between sources are recorded on the
page instead of being lost.

The main risk is that the model adds things the sources never said. The method guards against
this by requiring a citation on every paragraph and, optionally, by having a second model check
new pages against their sources.
