"""Editing .env takes effect without a restart."""

from __future__ import annotations

import os
import time

from app import config


def test_secret_files(tmp_path, monkeypatch):
    secret = tmp_path / "groq_key"
    secret.write_text("gsk_from_file\n", encoding="utf-8")
    monkeypatch.setenv("WIKICHAT_SECRET_FILE", str(secret))
    monkeypatch.delenv("WIKICHAT_SECRET", raising=False)
    config._load_secret_files()
    assert os.environ["WIKICHAT_SECRET"] == "gsk_from_file"       # read and stripped

    monkeypatch.setenv("WIKICHAT_SECRET", "explicit")
    config._load_secret_files()
    assert os.environ["WIKICHAT_SECRET"] == "explicit"            # NAME set: the file is ignored

    monkeypatch.delenv("WIKICHAT_SECRET")
    monkeypatch.setenv("WIKICHAT_SECRET_FILE", str(tmp_path / "missing"))
    import pytest
    with pytest.raises(RuntimeError, match="WIKICHAT_SECRET_FILE"):
        config._load_secret_files()


def test_env_changes_are_picked_up(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("MODEL=groq:first\nWIKICHAT_TEST_KEY=1\n", encoding="utf-8")
    monkeypatch.setattr(config, "ENV_FILE", env)
    monkeypatch.setattr(config, "_settings", None)
    # A stale copy in the environment (what VS Code's useEnvFile leaves in a terminal) must not win.
    monkeypatch.setenv("MODEL", "groq:stale-from-terminal")
    try:
        assert config.get_settings().model == "groq:first"
        assert os.environ["WIKICHAT_TEST_KEY"] == "1"

        time.sleep(0.01)
        env.write_text("MODEL=groq:second\n", encoding="utf-8")
        os.utime(env, (time.time() + 5, time.time() + 5))  # make sure the mtime differs
        assert config.get_settings().model == "groq:second"
        assert "WIKICHAT_TEST_KEY" not in os.environ          # removed from .env -> unset
    finally:
        os.environ.pop("WIKICHAT_TEST_KEY", None)
        config._env_keys.discard("WIKICHAT_TEST_KEY")
        monkeypatch.setattr(config, "_settings", None)  # next caller reloads the real .env
