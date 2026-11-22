"""Chat and jobs recover from models that slip (invented tools) instead of failing."""

from __future__ import annotations

import json

from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from app.agents.chat import chat_agent


# --------------------------------------------------------------------------- invented tool names

def _rejects_then_answers(text="Answer from context."):
    """First request: the provider rejects an invented tool (as Groq does); later: a plain answer."""
    from pydantic_ai import ModelAPIError
    calls = {"n": 0}

    def boom_or_answer(info):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ModelAPIError(model_name="qwen/qwen3.8-27b", message=(
                "tool call validation failed: attempted to call tool 'search_page_search' "
                "which was not in request.tools"))

    def fn(messages, info: AgentInfo):
        boom_or_answer(info)
        return ModelResponse(parts=[TextPart(text)])

    async def stream(messages, info: AgentInfo):
        boom_or_answer(info)
        yield text
    return FunctionModel(fn, stream_function=stream), calls


def _events(raw):
    out = []
    for b in raw.replace("\r\n", "\n").split("\n\n"):
        lines = dict(l.split(": ", 1) for l in b.splitlines() if ": " in l)
        if "event" in lines:
            out.append((lines["event"], json.loads(lines["data"])))
    return out


def test_chat_recovers_from_an_invented_tool(make_client, monkeypatch):
    from app.agents.chat import chat_agent_without_tools
    model, calls = _rejects_then_answers()
    c = make_client()
    with chat_agent().override(model=model), chat_agent_without_tools().override(model=model):
        with c.stream("POST", "/api/vaults/default/chat", json={"message": "How does spacing help recall?"}) as r:
            events = _events(r.read().decode())
    kinds = [k for k, _ in events]
    assert "reset" in kinds and "error" not in kinds and kinds[-1] == "done"
    assert "".join(d["delta"] for k, d in events if k == "text") == "Answer from context."
    assert calls["n"] == 2


def test_invented_tool_error_is_explained():
    from pydantic_ai import ModelAPIError
    from app.agents.runtime import explain_error, is_bad_tool_call
    e = ModelAPIError(model_name="m", message="tool call validation failed: attempted to call tool "
                      "'search_page_search' which was not in request.tools")
    assert is_bad_tool_call(e) and "search_page_search" in explain_error(e)
    assert not is_bad_tool_call(ModelAPIError(model_name="m", message="connection reset"))


async def test_job_step_retries_after_an_invented_tool(vault):
    from pydantic_ai import ModelAPIError
    from pydantic_ai.messages import ToolCallPart
    from pydantic_ai.models.function import DeltaToolCall
    from app.agents.jobs import job_agent, run_job
    from app.vault.store import StagedSource
    from datetime import date
    staged = StagedSource(title="Note", body="Some text.", source_url="pasted", content_type="note")
    src = f"{date.today().isoformat()}-note.md"
    page = ("---\ntitle: Note\nsummary: s\nsources:\n  - " + src + "\n---\n# Note\n\n"
            "**Summary:** text [[source: " + src + "]].\n")
    state = {"failed": False}

    def plan(messages, info):
        if not state["failed"]:
            state["failed"] = True
            raise ModelAPIError(model_name="m", message="tool call validation failed: attempted to call "
                                "tool 'write_pages' which was not in request.tools")
        done = sum(isinstance(m, ModelResponse) for m in messages)
        return ([("write_page", {"name": "note", "content": page})] if done == 0
                else [(info.output_tools[0].name, {"report": "ok"})])

    def fn(messages, info: AgentInfo):
        return ModelResponse(parts=[ToolCallPart(n, a) for n, a in plan(messages, info)])

    async def stream(messages, info: AgentInfo):
        yield {i: DeltaToolCall(name=n, json_args=json.dumps(a)) for i, (n, a) in enumerate(plan(messages, info))}
    events = []

    async def emit(ev):
        events.append(ev)
    with job_agent().override(model=FunctionModel(fn, stream_function=stream)):
        result = await run_job(vault, "capture", {}, emit, staged=staged)
    assert result["pages_created"] == ["note"]
    assert any("retrying this step" in str(e.get("message", "")) for e in events)
