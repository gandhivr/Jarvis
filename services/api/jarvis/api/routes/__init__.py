from fastapi import APIRouter

from jarvis.api.routes import (
    automation,
    chat,
    health,
    memory,
    plugins,
    productivity,
    profiles,
    system,
    updates,
    vision,
    voice,
    websocket,
    self_improvement,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router, tags=["health"])
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(voice.router, tags=["voice"])
api_router.include_router(memory.router, tags=["memory"])
api_router.include_router(profiles.router, tags=["profiles"])
api_router.include_router(automation.router, tags=["automation"])
api_router.include_router(productivity.router, tags=["productivity"])
api_router.include_router(vision.router, tags=["vision"])
api_router.include_router(system.router, tags=["system"])
api_router.include_router(plugins.router, tags=["plugins"])
api_router.include_router(updates.router, tags=["updates"])
api_router.include_router(websocket.router, tags=["websocket"])
api_router.include_router(self_improvement.router, tags=["self-improvement"])
