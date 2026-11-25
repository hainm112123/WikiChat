"""App configuration and health. WikiChat has one vault (DEFAULT_VAULT); there is no API to
create or delete vaults."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.llm import check_role_models, role_models

router = APIRouter(prefix="/api")


@router.get("/config")
def config() -> dict:
    s = get_settings()
    models = role_models()
    return {"model": models["chat"], "models": models, "default_vault": s.default_vault,
            "verify_captures": s.verify_captures}


@router.get("/health")
def health() -> dict:
    return {"ok": True, "models": role_models(), "models_status": check_role_models()}
