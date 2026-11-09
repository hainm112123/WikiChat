"""WikiChat API.

    cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.api import chat, jobs, models, vaults, wiki  # noqa: E402
from app.api.deps import registry  # noqa: E402
from app.api.origin import SameOriginMiddleware  # noqa: E402
from app.chat_store import chat_store  # noqa: E402
from app.config import REPO_ROOT, get_settings  # noqa: E402
from app.llm import check_role_models, role_sources  # noqa: E402


log = logging.getLogger("wikichat")


@asynccontextmanager
async def lifespan(_: FastAPI):
    reg = registry()
    reg.migrate_all()  # drop per-vault AGENTS.md/CLAUDE.md/skills left by older versions
    reg.ensure(get_settings().default_vault)  # empty vault from the template on first run
    for name in reg.names():
        if reg.get(name).recover_interrupted_job():
            log.warning("Vault '%s': rolled back a job that was interrupted (e.g. the server stopped mid-capture).", name)
    s = get_settings()
    if s.chat_retention_days > 0:
        n = chat_store().delete_older_than(s.chat_retention_days)
        if n:
            log.warning("Deleted %d conversation(s) idle for over %d days (CHAT_RETENTION_DAYS).", n,
                        s.chat_retention_days)
    _startup_report()
    yield


def _startup_report() -> None:
    """One block in the logs showing what this deployment is configured with. Never prints
    secret values, only whether they are set."""
    lines = []
    sources = role_sources()
    for role, st in check_role_models().items():
        flag = "PROBLEM: " if st["status"] in ("missing", "invalid") else ""
        lines.append(f"  {role:<6} {st['model']}  [{st['provider']}] ({flag}{st['detail']}; "
                     f"from {sources[role]})")
    s = get_settings()
    lines += [f"  vaults {s.vaults_path}   database {s.db_path}"]
    print("WikiChat configuration:\n" + "\n".join(lines), flush=True)


app = FastAPI(title="WikiChat", lifespan=lifespan)
app.add_middleware(SameOriginMiddleware)
for r in (vaults.router, wiki.router, jobs.router, chat.router, chat.conversations,
          models.router):
    app.include_router(r)

# Serve the built frontend (npm run build) from the same origin when it exists;
# any non-API path falls back to index.html so client-side routes survive a reload.
_dist: Path = REPO_ROOT / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        f = (_dist / path).resolve()
        if path and f.is_file() and _dist.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(_dist / "index.html")
