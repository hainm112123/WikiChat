"""Chat prefetch: the wiki pages that match a question, given to the model for that turn."""

from __future__ import annotations

import json

import pytest
from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from app.agents.chat import chat_agent
from app.knowledge.prefetch import HEADER, WikiContext, build_wiki_context

PAGES = {
    "spaced-repetition": ("Spaced repetition", "Reviewing at growing intervals improves recall.",
                          "Spaced repetition schedules reviews at growing intervals, which improves recall."),
    "zettelkasten": ("Zettelkasten", "A note-taking method of small linked notes.",
                     "A zettelkasten is a set of small notes, each linked to related notes."),
    "ghi-nho": ("Ghi nhớ", "Cách ghi nhớ lâu dài.", "Ghi nhớ tốt hơn khi ôn tập cách quãng."),
}


def _write(vault, name, title, summary, body):
    src = vault.save_source(title=title, body=body, source_url="pasted", content_type="note")
    vault.write_page(name, f"---\ntitle: {title}\nsummary: {summary}\nsources:\n  - {src}\n---\n# {title}\n\n"
                           f"**Summary:** {summary} [[source: {src}]]\n\n{body} [[source: {src}]]\n")
    vault.upsert_index(name, summary, "Pages")


@pytest.fixture
def vault_with_pages(vault):
    for name, (title, summary, body) in PAGES.items():
        _write(vault, name, title, summary, body)
    return vault


def test_empty_vault_gives_no_context(vault):
    assert build_wiki_context(vault, "what is spaced repetition?", 6000) == WikiContext([], "")


def test_stopword_only_question(vault_with_pages):
    assert build_wiki_context(vault_with_pages, "hi, what is it?", 6000).pages == []
    assert build_wiki_context(vault_with_pages, "?", 6000).pages == []


def test_matching_page_comes_first(vault_with_pages):
    ctx = build_wiki_context(vault_with_pages, "How does spaced repetition work?", 6000)
    assert ctx.pages[0] == "spaced-repetition" and "[[spaced-repetition]]" in ctx.text
    assert "Reviewing at growing intervals improves recall." in ctx.text
    assert ctx.summary() == {"pages": ctx.pages}


def test_vietnamese_question_finds_page(vault_with_pages):
    assert "ghi-nho" in build_wiki_context(vault_with_pages, "ghi nhớ là gì", 6000).pages
    assert "ghi-nho" in build_wiki_context(vault_with_pages, "GHI NHỚ", 6000).pages


def test_cap_is_respected(vault_with_pages):
    assert len(build_wiki_context(vault_with_pages, "spaced repetition", 120).text) <= 120


def test_limit_caps_pages(vault_with_pages):
    assert len(build_wiki_context(vault_with_pages, "notes recall ghi nhớ spaced", 6000, limit=2).pages) == 2


# --------------------------------------------------------------------------- through the chat API

def _capture_instructions(seen):
    def fn(messages, info: AgentInfo):
        seen["instructions"] = info.instructions or ""
        return ModelResponse(parts=[TextPart("ok")])

    async def stream(messages, info: AgentInfo):
        seen["instructions"] = info.instructions or ""
        yield "ok"
    return FunctionModel(fn, stream_function=stream)


def _events(raw):
    out = []
    for b in raw.replace("\r\n", "\n").split("\n\n"):
        lines = dict(line.split(": ", 1) for line in b.splitlines() if ": " in line)
        if "event" in lines:
            out.append((lines["event"], json.loads(lines["data"])))
    return out


def _default_with_pages(make_client):
    from app.api.deps import registry
    c = make_client()  # starting the app creates the default vault
    v = registry().get("default")
    for name, (title, summary, body) in PAGES.items():
        _write(v, name, title, summary, body)
    return c


def _ask(c, message):
    with c.stream("POST", "/api/vaults/default/chat", json={"message": message}) as r:
        return _events(r.read().decode())


def test_chat_gets_wiki_context_for_this_turn_only(make_client, monkeypatch):
    c, seen = _default_with_pages(make_client), {}
    with chat_agent().override(model=_capture_instructions(seen)):
        events = _ask(c, "How does spaced repetition work?")
    assert HEADER in seen["instructions"] and "[[spaced-repetition]]" in seen["instructions"]
    ctx = [d for k, d in events if k == "context"]
    assert ctx and ctx[0]["pages"][0] == "spaced-repetition"
    from app.chat_store import chat_store
    store = chat_store()
    conv = store.get(store._q("SELECT id FROM conversations")[0]["id"], "default")
    assert HEADER not in json.dumps([str(m) for m in store.history(conv, 10)])

    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "chat_prefetch", False)
    with chat_agent().override(model=_capture_instructions(seen)):
        events = _ask(c, "How does spaced repetition work?")
    assert not [k for k, _ in events if k == "context"] and HEADER not in seen["instructions"]


def test_no_context_event_when_nothing_matches(make_client):
    c, seen = make_client(), {}
    with chat_agent().override(model=_capture_instructions(seen)):
        events = _ask(c, "hello")
    assert not [k for k, _ in events if k == "context"] and [k for k, _ in events][-1] == "done"


def test_chat_recovers_when_the_request_gets_too_large(make_client):
    from pydantic_ai import ModelHTTPError
    from app.agents.chat import chat_agent_without_tools
    calls = {"n": 0}

    def maybe_fail():
        calls["n"] += 1
        if calls["n"] == 1:
            raise ModelHTTPError(413, "m", {"error": {"message": "Request too large ... (ITPM)"}})

    def fn(messages, info: AgentInfo):
        maybe_fail()
        return ModelResponse(parts=[TextPart("Short answer.")])

    async def stream(messages, info: AgentInfo):
        maybe_fail()
        yield "Short answer."
    model = FunctionModel(fn, stream_function=stream)
    c = _default_with_pages(make_client)
    with chat_agent().override(model=model), chat_agent_without_tools().override(model=model):
        events = _ask(c, "How does spaced repetition work?")
    reset = [d for k, d in events if k == "reset"]
    assert reset and "token limit" in reset[0]["message"]
    assert [k for k, _ in events][-1] == "done"


def test_chat_waits_for_the_token_budget_when_the_fallback_is_refused(make_client, monkeypatch):
    from pydantic_ai import ModelHTTPError
    import app.api.chat as chat_api
    from app.agents.chat import chat_agent_without_tools
    monkeypatch.setattr(chat_api, "BUDGET_WAIT_SECONDS", 0)
    calls = {"n": 0}

    def maybe_fail():
        calls["n"] += 1
        if calls["n"] <= 2:   # the first attempt and the first fallback are both refused
            raise ModelHTTPError(413, "m", {"error": {"message": "Request too large (ITPM)"}})

    def fn(messages, info: AgentInfo):
        maybe_fail()
        return ModelResponse(parts=[TextPart("Later answer.")])

    async def stream(messages, info: AgentInfo):
        maybe_fail()
        yield "Later answer."
    model = FunctionModel(fn, stream_function=stream)
    c = _default_with_pages(make_client)
    with chat_agent().override(model=model), chat_agent_without_tools().override(model=model):
        events = _ask(c, "How does spaced repetition work?")
    resets = [d["message"] for k, d in events if k == "reset"]
    assert len(resets) == 2 and "Waiting" in resets[1]
    assert [k for k, _ in events][-1] == "done" and calls["n"] == 3
