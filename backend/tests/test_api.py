"""HTTP-level checks: job endpoints run on the event loop, and capture is all-or-nothing."""

from __future__ import annotations

import time

import pytest
from pydantic_ai.messages import ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel

from app.agents.jobs import job_agent


@pytest.fixture
def client(make_client):
    return make_client()


def _wait(client, job_id):
    for _ in range(200):
        j = client.get(f"/api/jobs/{job_id}").json()
        if j["status"] in ("succeeded", "failed"):
            return j
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def _broken_model():
    def fail(messages, info: AgentInfo) -> ModelResponse:
        raise RuntimeError("provider down")

    async def fail_stream(messages, info: AgentInfo):
        raise RuntimeError("provider down")
        yield {}  # pragma: no cover - makes this an async generator
    return FunctionModel(fail, stream_function=fail_stream)


def test_start_job_endpoint(client):
    r = client.post("/api/vaults/default/jobs/sync")
    assert r.status_code == 202
    job = _wait(client, r.json()["id"])
    assert job["status"] == "succeeded" and "Nothing to sync" in job["result"]["report"]


def test_capture_is_not_a_generic_job(client):
    assert client.post("/api/vaults/default/jobs/capture", json={}).status_code == 422


def test_failed_capture_saves_nothing_and_can_be_retried(client):
    with job_agent().override(model=_broken_model()):
        r = client.post("/api/vaults/default/capture", data={"text": "# Note\nReAct builds on CoT prompting."})
        assert r.status_code == 202
        job = _wait(client, r.json()["job"]["id"])
    assert job["status"] == "failed" and "provider down" in job["error"]
    assert job["retryable"] is True
    assert client.get("/api/vaults/default/sources").json() == []
    assert client.get("/api/vaults/default/history").json()[0]["message"] == "init vault"

    with job_agent().override(model=_broken_model()):
        r = client.post(f"/api/jobs/{job['id']}/retry")
        assert r.status_code == 202 and r.json()["params"]["retry_of"] == job["id"]
        _wait(client, r.json()["id"])
    # the payload moved to the new job, so the old one can't be retried twice
    assert client.post(f"/api/jobs/{job['id']}/retry").status_code == 410


def test_duplicate_capture_is_rejected_without_writing(client):
    from app.api.deps import registry
    v = registry().get("default")
    v.save_source(title="Note", body="ReAct builds on CoT prompting.", source_url="pasted",
                  content_type="note")
    r = client.post("/api/vaults/default/capture", data={"text": "ReAct builds on CoT prompting."})
    assert r.status_code == 409
    assert len(client.get("/api/vaults/default/sources").json()) == 1


def test_capture_fact_check_toggle_is_passed_to_the_job(client):
    cfg = client.get("/api/config").json()
    assert "verify_captures" in cfg and set(cfg["models"]) == {"chat", "job", "verify"}
    with job_agent().override(model=_broken_model()):
        off = client.post("/api/vaults/default/capture", data={"text": "a note", "verify": "false"})
        on = client.post("/api/vaults/default/capture", data={"text": "other note", "verify": "true"})
        default = client.post("/api/vaults/default/capture", data={"text": "third note"})
        for r in (off, on, default):
            _wait(client, r.json()["job"]["id"])
    assert off.json()["job"]["params"]["verify"] is False
    assert on.json()["job"]["params"]["verify"] is True
    assert "verify" not in default.json()["job"]["params"]  # falls back to VERIFY_CAPTURES


def test_retry_unknown_job(client):
    assert client.post("/api/jobs/nope/retry").status_code == 404


def test_default_vault_has_no_agent_files(client, tmp_path):
    assert sorted(p.name for p in (tmp_path / "vaults" / "default").iterdir()) == [".git", "index.md", "log.md",
                                                                      "sources", "wiki"]


def test_chat_tools_are_wiki_only():
    from app.tools.agent_tools import chat_tool_names
    assert chat_tool_names() == {"read_index", "read_page", "search_pages"}
