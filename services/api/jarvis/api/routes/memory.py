from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.api.schemas import MemoryCreate
from jarvis.db.session import get_db
from jarvis.services.memory import MemoryService
from jarvis.services.orchestrator import ConversationOrchestrator

router = APIRouter()
memory_svc = MemoryService()
orchestrator = ConversationOrchestrator()


@router.get("/memory")
async def list_memory(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str | None = Query(default=None),
):
    profile = await orchestrator.get_active_profile(db)
    items = await memory_svc.search(db, profile.id, query=q)
    return [{"id": m.id, "content": m.content, "importance": m.importance} for m in items]


@router.post("/memory")
async def create_memory(
    body: MemoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    profile = await orchestrator.get_active_profile(db)
    m = await memory_svc.store(db, profile.id, body.content, body.importance, body.tags)
    return {"id": m.id}


@router.delete("/memory/{memory_id}")
async def delete_memory(
    memory_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    ok = await memory_svc.delete(db, memory_id)
    return {"ok": ok}
