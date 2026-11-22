"""The app database (settings) and the no-login API surface."""

from __future__ import annotations


def test_settings_roundtrip(app_db):
    app_db.set_setting("model.chat", "groq:x")
    assert app_db.get_settings("model.") == {"model.chat": "groq:x"}
    app_db.delete_setting("model.chat")
    assert app_db.get_settings("model.") == {}


def test_settings_survive_reopen(tmp_path):
    from app.db import AppDB
    a = AppDB(tmp_path / "w.db")
    a.set_setting("model.job", "groq:y")
    a.close()
    b = AppDB(tmp_path / "w.db")
    assert b.get_settings() == {"model.job": "groq:y"}
    b.close()


def test_saved_model_choice_is_used(app_db):
    from app.llm import role_models
    app_db.set_setting("model.chat", "groq:saved-model")
    assert role_models()["chat"] == "groq:saved-model"


def test_no_login_needed(make_client):
    c = make_client()
    assert c.get("/api/vaults/default/pages").status_code == 200
    assert c.get("/api/models/settings").status_code == 200


def test_cross_site_post_refused(make_client):
    r = make_client().post("/api/vaults/default/capture", data={"text": "x"},
                           headers={"Origin": "http://evil.example"})
    assert r.status_code == 403


def test_foreign_host_refused(make_client):
    """DNS rebinding: a hostile page whose domain resolves to 127.0.0.1 sends its own Host (and a
    matching Origin). Only allowed hosts are served, for reads as well as writes."""
    c = make_client()
    assert c.get("/api/vaults/default/pages", headers={"Host": "evil.example:8000"}).status_code == 400
    r = c.post("/api/vaults/default/capture", data={"text": "x"},
               headers={"Host": "evil.example:8000", "Origin": "http://evil.example:8000"})
    assert r.status_code == 400


def test_local_hosts_allowed(make_client):
    c = make_client()
    for host in ("localhost:8000", "127.0.0.1:8020", "[::1]:8000"):
        assert c.get("/api/config", headers={"Host": host}).status_code == 200, host
