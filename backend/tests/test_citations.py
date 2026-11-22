"""Citations in chat answers are checked by code; slips get a note in the answer."""

from __future__ import annotations

from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import FunctionModel

from app.agents.chat import chat_agent
from app.config import get_settings
from app.knowledge.citations import check_citations, repair_links, unverified_note
from tests.test_chat_history import _chat


def _page(src, title="Spacing"):
    return (f"---\ntitle: {title}\nsummary: s\nsources:\n  - {src}\n---\n# {title}\n\n"
            f"**Summary:** Spaced repetition helps recall [[source: {src}]].\n")


def test_check_finds_slips_and_accepts_good_citations(vault):
    src = vault.save_source(title="Note", body="Spaced repetition helps recall.", source_url="pasted",
                            content_type="note")
    vault.write_page("spacing", _page(src))
    answer = (f"Spacing helps [[spacing]] [[source: {src}]]. "
              "Also [[missing-page]], [[id: spacing]] and [[source: nope.md]].")
    c = check_citations(answer, vault)
    assert c.invalid == ["missing-page", "nope.md"]  # [[id: spacing]] is repaired, not reported
    note = unverified_note(c)
    assert "missing-page" in note and "Unverified citations" in note
    assert unverified_note(check_citations("Nothing cited.", vault)) is None


def test_only_wiki_citations_are_checked(vault):
    src = vault.save_source(title="s", body="b", source_url="pasted", content_type="note")
    vault.write_page("a", _page(src, "A"))
    got = check_citations(f"x [[a]] [[source: {src}]] (Smith 2020; doi 10.1/x)", vault).counts()
    assert got == {"format_slips": 0, "pages": 1, "pages_valid": 1, "sources": 1, "sources_valid": 1, "invalid": []}


def test_chat_answer_gets_a_note_for_unverified_citations(make_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "chat_prefetch", False)
    client = make_client()

    def fn(messages, info):
        return ModelResponse(parts=[TextPart("Spacing helps recall [[no-such-page]].")])

    async def stream(messages, info):
        yield "Spacing helps recall [[no-such-page]]."
    with chat_agent().override(model=FunctionModel(fn, stream_function=stream)):
        _, text, events = _chat(client, "Does spacing help recall?")
    assert text.startswith("Spacing helps recall [[no-such-page]].") and "Unverified citations" in text
    assert "done" in events


def test_link_slips_seen_in_real_answers_are_repaired():
    cases = {
        "[[[[cold-ischemia|cold-ischemia]]]]": "[[cold-ischemia|cold-ischemia]]",
        "[[source: [[activity-inference]]]]": "[[activity-inference]]",
        "[[source: [[cold-ischemia]] | 2026-11-20-1495.md]]": "[[cold-ischemia]] [[source: 2026-11-20-1495.md]]",
        "[[id: activity-inference]]": "[[activity-inference]]",
        "[[page-name: activity-inference]]": "[[activity-inference]]",
        "[[-activity-inference]]": "[[activity-inference]]",
        "[[synth: activity-inference]]": "[[activity-inference]]",
        "[[activity-inference, source: 2026-11-20-s41467-025-59779-y.md]]":
            "[[activity-inference]] [[source: 2026-11-20-s41467-025-59779-y.md]]",
        "[[source: a.md]] and [[spacing]]": "[[source: a.md]] and [[spacing]]",   # correct links are left alone
    }
    for slip, fixed in cases.items():
        assert repair_links(slip)[0] == fixed, slip
    assert repair_links("[[source: a.md]] and [[spacing]]")[1] == 0


def test_repaired_links_are_not_reported_as_unverified(vault):
    src = vault.save_source(title="Note", body="x", source_url="pasted", content_type="note")
    vault.write_page("spacing", _page(src))
    c = check_citations("Spacing [[source: [[spacing]]]] and [[id: spacing]].", vault)
    assert c.invalid == [] and c.format_slips == 2
