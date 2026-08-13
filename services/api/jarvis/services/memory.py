"""Long-term memory storage and retrieval."""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.db.models import Memory, new_id

logger = logging.getLogger("jarvis.services.memory")


class MemoryService:
    async def store(
        self,
        session: AsyncSession,
        profile_id: str,
        content: str,
        importance: float = 0.5,
        tags: list[str] | None = None,
        source_conversation_id: str | None = None,
    ) -> Memory:
        mem = Memory(
            id=new_id(),
            profile_id=profile_id,
            content=content,
            importance=importance,
            tags_json=json.dumps(tags or []),
            source_conversation_id=source_conversation_id,
        )
        session.add(mem)
        await session.flush()
        return mem

    async def search(
        self,
        session: AsyncSession,
        profile_id: str,
        query: str | None = None,
        limit: int = 20,
    ) -> list[Memory]:
        stmt = (
            select(Memory)
            .where(Memory.profile_id == profile_id)
            .order_by(Memory.importance.desc(), Memory.accessed_at.desc())
            .limit(limit)
        )
        result = await session.execute(stmt)
        memories = list(result.scalars().all())

        if query:
            q = query.lower()
            memories = [m for m in memories if q in m.content.lower()]

        # Only update accessed_at for memories that actually matched
        for m in memories:
            await session.execute(
                update(Memory).where(Memory.id == m.id).values(accessed_at=datetime.now(timezone.utc))
            )
        return memories

    async def delete(self, session: AsyncSession, memory_id: str) -> bool:
        mem = await session.get(Memory, memory_id)
        if not mem:
            return False
        await session.delete(mem)
        return True

    def format_for_context(self, memories: list[Memory]) -> str:
        if not memories:
            return ""
        lines = ["Relevant memories:"]
        for m in memories:
            lines.append(f"- {m.content}")
        return "\n".join(lines)
