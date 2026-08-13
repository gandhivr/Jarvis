from fastapi import APIRouter, HTTPException, Request

from jarvis.core.config import get_settings
from jarvis.core.security import ensure_api_key
from jarvis.services.llm import LLMService

router = APIRouter()

_LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


@router.get("/health")
async def health():
    settings = get_settings()
    return {"status": "ok", "version": settings.version, "name": settings.app_name}


@router.get("/bootstrap")
async def bootstrap(request: Request):
    """Local-only: provides API key to the desktop UI (localhost dev)."""
    client = request.client
    if not client or client.host not in _LOCAL_HOSTS:
        raise HTTPException(status_code=403, detail="Local access only")
    return {"api_key": ensure_api_key()}


@router.get("/auth/verify")
async def verify_auth():
    """Called with X-Jarvis-Key by the desktop app to confirm the key matches."""
    ensure_api_key()
    return {"ok": True}


@router.get("/status")
async def status():
    settings = get_settings()
    llm = LLMService()
    return {
        "offline_mode": settings.offline_mode,
        "ollama": await llm.is_ollama_available(),
        "openai": await llm.is_openai_available(),
        "provider": settings.llm_provider,
    }
