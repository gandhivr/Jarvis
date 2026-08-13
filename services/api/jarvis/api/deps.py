"""FastAPI dependencies."""

import hmac

from fastapi import Header, HTTPException
from starlette.requests import HTTPConnection

from jarvis.core.security import ensure_api_key, hash_api_key


def _extract_api_key(conn: HTTPConnection, header_key: str | None) -> str | None:
    if header_key:
        return header_key.strip()
    query_key = conn.query_params.get("key")
    if query_key:
        return query_key.strip()
    return None


async def verify_api_key(
    conn: HTTPConnection,
    x_jarvis_key: str | None = Header(default=None, alias="X-Jarvis-Key"),
) -> None:
    path = conn.url.path
    method = getattr(conn, "method", "GET")
    if method == "GET" and ("/health" in path or path.endswith("/bootstrap")):
        return

    expected = ensure_api_key()
    provided = _extract_api_key(conn, x_jarvis_key)
    if not provided or not hmac.compare_digest(hash_api_key(provided), hash_api_key(expected)):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


