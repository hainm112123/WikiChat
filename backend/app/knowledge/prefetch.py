"""Chat prefetch: before the model answers, find the wiki pages that match the question.

A plain keyword lookup over `Vault.search`: the question's words (minus short and common
ones) are searched one by one, pages are scored by how often they match, and the best few go to
the model as titles and summaries. The model can still call `read_page` for the full text.
Small models answer far more reliably when the right pages are already in front of them.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from app.vault.store import Vault

HEADER = "Retrieved context (pages from your wiki that match the question; read_page for more):"

STOPWORDS = frozenset("""
a about above after again all also am an and any are as at be because been before being below
between both but by can could did do does doing done down during each few for from further had
has have having he her here hers him his how i if in into is it its itself just me more most my
no nor not now of off on once only or other our ours out over own same she should so some such
than that the their theirs them then there these they this those through to too under until up
very was we were what when where which while who whom why will with would you your yours
tell explain describe give show know want please wiki page pages say says said
""".split())


@dataclass
class WikiContext:
    pages: list[str] = field(default_factory=list)
    text: str = ""

    def summary(self) -> dict:
        return {"pages": self.pages}


def _terms(question: str) -> list[str]:
    """Searchable words: 3+ characters and not a stopword; 2-character words are kept when they
    have a non-ASCII letter (Vietnamese and similar: "lá", "gì"...)."""
    words = re.findall(r"\w+", unicodedata.normalize("NFC", question).lower())
    out = []
    for w in words:
        if w in STOPWORDS or w.isdigit() and len(w) < 3:
            continue
        if len(w) >= 3 or (len(w) == 2 and not w.isascii()):
            if w not in out:
                out.append(w)
    return out


def build_wiki_context(vault: Vault, question: str, cap: int, limit: int = 4) -> WikiContext:
    terms = _terms(question)
    if not terms:
        return WikiContext()
    scores: dict[str, int] = {}
    for term in terms:
        for hit in vault.search(term, scope="wiki", limit=1000):
            name = hit["name"]
            scores[name] = scores.get(name, 0) + hit["matches"] + (2 if term in name.lower() else 0)
    best = sorted(scores, key=lambda n: (-scores[n], n))[:limit]
    if not best:
        return WikiContext()
    lines = [HEADER]
    for name in best:
        meta = vault.page_meta(name)
        lines.append(f"- [[{name}]] {meta.get('title', name)}: {meta.get('summary', '')}".rstrip(": "))
    return WikiContext(pages=best, text="\n".join(lines)[:cap])
