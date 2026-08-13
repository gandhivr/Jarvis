"""Notes, calendar, reminders."""

import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.core.exceptions import NotFoundError, ValidationError
from jarvis.db.models import CalendarEvent, Note, Reminder, new_id


class ProductivityService:
    async def list_notes(self, session: AsyncSession, profile_id: str) -> list[Note]:
        result = await session.execute(
            select(Note).where(Note.profile_id == profile_id).order_by(Note.pinned.desc(), Note.updated_at.desc())
        )
        return list(result.scalars().all())

    async def create_note(
        self,
        session: AsyncSession,
        profile_id: str,
        title: str,
        body: str = "",
        tags: list[str] | None = None,
    ) -> Note:
        note = Note(
            id=new_id(),
            profile_id=profile_id,
            title=title,
            body=body,
            tags_json=json.dumps(tags or []),
        )
        session.add(note)
        await session.flush()
        return note

    async def update_note(self, session: AsyncSession, note_id: str, **fields) -> Note:
        note = await session.get(Note, note_id)
        if not note:
            raise NotFoundError("Note not found")
        for k, v in fields.items():
            if v is not None and hasattr(note, k):
                setattr(note, k, v)
        return note

    async def delete_note(self, session: AsyncSession, note_id: str) -> bool:
        note = await session.get(Note, note_id)
        if not note:
            return False
        await session.delete(note)
        return True

    async def list_events(self, session: AsyncSession, profile_id: str) -> list[CalendarEvent]:
        result = await session.execute(
            select(CalendarEvent).where(CalendarEvent.profile_id == profile_id).order_by(CalendarEvent.start_at)
        )
        return list(result.scalars().all())

    async def create_event(
        self,
        session: AsyncSession,
        profile_id: str,
        title: str,
        start_at: datetime,
        end_at: datetime | None = None,
        description: str | None = None,
        location: str | None = None,
        reminder_minutes: int | None = None,
    ) -> CalendarEvent:
        event = CalendarEvent(
            id=new_id(),
            profile_id=profile_id,
            title=title,
            start_at=start_at,
            end_at=end_at,
            description=description,
            location=location,
            reminder_minutes=reminder_minutes,
        )
        session.add(event)
        await session.flush()
        return event

    async def list_reminders(self, session: AsyncSession, profile_id: str, include_completed: bool = False) -> list[Reminder]:
        stmt = select(Reminder).where(Reminder.profile_id == profile_id)
        if not include_completed:
            stmt = stmt.where(Reminder.completed == False)  # noqa: E712
        result = await session.execute(stmt.order_by(Reminder.due_at))
        return list(result.scalars().all())

    async def create_reminder(
        self,
        session: AsyncSession,
        profile_id: str,
        title: str,
        due_at: str | datetime,
    ) -> Reminder:
        if isinstance(due_at, str):
            due_at = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
        rem = Reminder(id=new_id(), profile_id=profile_id, title=title, due_at=due_at)
        session.add(rem)
        await session.flush()
        return rem
