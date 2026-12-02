"""Deployment defaults for a no-login app: reachable from this machine only."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_docker_publishes_on_localhost_only():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    ports = compose["services"]["app"]["ports"]
    assert ports and all(str(p).startswith("127.0.0.1:") for p in ports), ports
