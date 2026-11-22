"""Check the citations in a chat answer against the vault.

Models slip when copying identifiers: a `[[page]]` that doesn't exist, a source file name with
one character changed, or a link written as `[[id: page]]`. Code can check every one of them
cheaply, so the answer can say which citations could not be verified.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.vault.store import Vault

PAGE_RE = re.compile(r"\[\[(?!source:)([^\]|#]+)(?:[|#][^\]]*)?\]\]")
SOURCE_RE = re.compile(r"\[\[source:\s*([^\]]+?)\s*\]\]")


_REPAIRS = [  # (pattern, replacement), in this order; frontend Markdown.tsx::repairLinks does the same
    (re.compile(r"\[\[\s*source:\s*\[\[([^\]]+)\]\]\s*(?:\|\s*([^\]]+?))?\s*\]\]", re.I),
     lambda m: f"[[{m.group(1)}]]" + (f" [[source: {m.group(2)}]]" if m.group(2) else "")),
    (re.compile(r"\[{3,}"), "[["), (re.compile(r"\]{3,}"), "]]"),
    # [[page, source: file.md]] -> [[page]] [[source: file.md]]
    (re.compile(r"\[\[\s*([a-z0-9][a-z0-9-]*)\s*[,;]\s*source:\s*([^\]]+?)\s*\]\]", re.I), r"[[\1]] [[source: \2]]"),
    # [[id: page]], [[page-name: page]], [[synth: page]]...: any one-word label except "source"
    (re.compile(r"\[\[\s*(?!source\s*:)[a-z][a-z-]*\s*:\s*([a-z0-9][a-z0-9-]*)\s*\]\]", re.I), r"[[\1]]"),
    (re.compile(r"\[\[-+([^\]]+)\]\]"), r"[[\1]]"),
]


def repair_links(text: str) -> tuple[str, int]:
    """(text with link slips repaired, how many were repaired), as the UI shows it."""
    total = 0
    for pattern, repl in _REPAIRS:
        text, n = pattern.subn(repl, text)
        total += n
    return text, total


@dataclass
class CitationCheck:
    pages: set[str] = field(default_factory=set)
    sources: set[str] = field(default_factory=set)
    invalid: list[str] = field(default_factory=list)   # as written in the answer
    format_slips: int = 0                              # malformed links the UI repairs

    def counts(self) -> dict:
        bad = set(self.invalid)
        return {"format_slips": self.format_slips, "pages": len(self.pages), "pages_valid": len(self.pages - bad),
                "sources": len(self.sources), "sources_valid": len(self.sources - bad), "invalid": sorted(bad)}


def check_citations(answer: str, vault: Vault) -> CitationCheck:
    answer, slips = repair_links(answer)
    c = CitationCheck(format_slips=slips, pages={p.strip().lower() for p in PAGE_RE.findall(answer)},
                      sources={s.strip() for s in SOURCE_RE.findall(answer)})
    known_pages = set(vault.page_names())
    known_sources = {p.name for p in vault.sources_dir.iterdir()} if vault.sources_dir.is_dir() else set()
    c.invalid = sorted({p for p in c.pages if p not in known_pages} | {s for s in c.sources if s not in known_sources})
    return c


def unverified_note(c: CitationCheck) -> str | None:
    """A line to append to the answer, or None when every citation checks out."""
    if not c.invalid:
        return None
    shown = ", ".join(f"`{x}`" for x in c.invalid[:8])
    return (f"\n\n> [!note] Unverified citations\n> WikiChat could not find {shown} in your wiki "
            "or sources. Treat the statements citing them with care.")
