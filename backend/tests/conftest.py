from __future__ import annotations

import os

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

import pytest  # noqa: E402

from app.vault.store import VaultRegistry  # noqa: E402


@pytest.fixture
def vault(tmp_path):
    return VaultRegistry(tmp_path).create("test")


@pytest.fixture(autouse=True)
def app_db(tmp_path):
    """Each test gets its own empty app database (never the real data/ one)."""
    from app.db import AppDB, set_db
    db = AppDB(tmp_path / "wikichat.db")
    set_db(db)
    yield db
    set_db(None)
    db.close()


@pytest.fixture
def make_client(tmp_path, monkeypatch, app_db):
    """make_client() -> a TestClient on the app, with vaults in a temporary folder."""
    from fastapi.testclient import TestClient
    from app.config import get_settings
    # TestClient sends Host: testserver.
    monkeypatch.setattr(get_settings(), "allowed_hosts", get_settings().allowed_hosts + ",testserver")

    from app.api import deps as api_deps
    from app.vault.store import VaultRegistry
    monkeypatch.setattr(api_deps, "_registry", VaultRegistry(tmp_path / "vaults"))
    from app.main import app
    clients = []

    def make():
        c = TestClient(app)
        c.__enter__()
        clients.append(c)
        return c
    yield make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture(autouse=True)
def no_verify_by_default(monkeypatch):
    """Job tests script the writer only; tests of the fact-check turn it back on."""
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "verify_captures", False)


@pytest.fixture(autouse=True)
def fresh_reading_cache(monkeypatch):
    """Readings are cached per source text and model; tests reuse the same text. The disk
    cache (READING_CACHE_DIR, set by the evaluation) is off unless a test turns it on."""
    from app.agents import reader
    monkeypatch.delenv("READING_CACHE_DIR", raising=False)
    reader._cache.clear()
    yield
    reader._cache.clear()


def reader_model(findings=()):
    """A scripted reader: every part gets these findings (dicts)."""
    from pydantic_ai.messages import ModelResponse, ToolCallPart
    from pydantic_ai.models.function import FunctionModel

    def fn(messages, info):
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name,
                                                 {"findings": list(findings)})])
    return FunctionModel(fn)


@pytest.fixture(autouse=True)
def offline_reader():
    """Capture and sync always read their sources through the reader agent first: by default
    it finds nothing, so no test reaches a real provider. Tests override it to script notes."""
    from app.agents.reader import reader_agent
    with reader_agent().override(model=reader_model()):
        yield
