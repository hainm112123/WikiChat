"""The prompts keep the grounding and citation rules."""

from __future__ import annotations

from app.agents.chat import CHAT_RULES
from app.prompts import PROMPTS_DIR


def test_chat_rules_keep_grounding_and_citations():
    assert "WikiChat" in CHAT_RULES
    assert "[[page-name]]" in CHAT_RULES and "[[source: file.md]]" in CHAT_RULES
    assert "say so" in CHAT_RULES and "search_pages" in CHAT_RULES


def test_wiki_rules_keep_grounding_first():
    rules = (PROMPTS_DIR / "AGENTS.md").read_text("utf-8")
    assert "## Grounding (most important)" in rules and "[[source: file.md]]" in rules
    assert "> [!warning] Contradiction" in rules and "Never write code or scripts" in rules
