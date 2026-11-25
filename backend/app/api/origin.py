"""Refuse requests that don't come from this app itself.

WikiChat has no login, so this is what stops another website from using a WikiChat running on
localhost:
- **Host check (every request):** only hosts in ALLOWED_HOSTS are served. This blocks DNS
  rebinding, where a hostile domain is re-pointed to 127.0.0.1 so the browser treats it as
  same-origin and sends its own Host and Origin.
- **Origin check (state-changing requests):** a POST/PUT/PATCH/DELETE whose Origin isn't this
  host is refused (capture, model changes, deletions).
"""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import get_settings


def host_name(host_header: str) -> str:
    """'localhost:8000' -> 'localhost', '[::1]:8000' -> '[::1]', lowercased."""
    h = host_header.strip().lower()
    if h.startswith("["):
        return h[: h.find("]") + 1] if "]" in h else h
    return h.rsplit(":", 1)[0] if h.count(":") == 1 else h


def allowed_hosts() -> set[str]:
    return {h.strip().lower() for h in get_settings().allowed_hosts.split(",") if h.strip()}


class SameOriginMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        host = request.headers.get("host", "")
        allowed = allowed_hosts()
        if "*" not in allowed and host_name(host) not in allowed:
            return JSONResponse({"detail": f"Host '{host_name(host)}' is not allowed (ALLOWED_HOSTS)."},
                                status_code=400)
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc != host:
                return JSONResponse({"detail": "Cross-site request refused."}, status_code=403)
        return await call_next(request)
