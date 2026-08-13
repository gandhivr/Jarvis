from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.api.schemas import EventCreate, NoteCreate, NoteUpdate, ReminderCreate
from jarvis.db.session import get_db
from jarvis.services.orchestrator import ConversationOrchestrator
from jarvis.services.productivity import ProductivityService

router = APIRouter()
prod = ProductivityService()
orchestrator = ConversationOrchestrator()


@router.get("/notes")
async def notes_list(db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    notes = await prod.list_notes(db, profile.id)
    return [{"id": n.id, "title": n.title, "body": n.body, "pinned": n.pinned} for n in notes]


@router.post("/notes")
async def notes_create(body: NoteCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    note = await prod.create_note(db, profile.id, body.title, body.body, body.tags)
    return {"id": note.id}


@router.patch("/notes/{note_id}")
async def notes_update(note_id: str, body: NoteUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    note = await prod.update_note(db, note_id, **body.model_dump(exclude_unset=True))
    return {"id": note.id}


@router.delete("/notes/{note_id}")
async def notes_delete(note_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    return {"ok": await prod.delete_note(db, note_id)}


@router.get("/calendar/events")
async def events_list(db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    events = await prod.list_events(db, profile.id)
    return [
        {
            "id": e.id,
            "title": e.title,
            "start_at": e.start_at.isoformat(),
            "end_at": e.end_at.isoformat() if e.end_at else None,
        }
        for e in events
    ]


@router.post("/calendar/events")
async def events_create(body: EventCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    event = await prod.create_event(
        db,
        profile.id,
        body.title,
        body.start_at,
        body.end_at,
        body.description,
        body.location,
        body.reminder_minutes,
    )
    return {"id": event.id}


@router.get("/reminders")
async def reminders_list(db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    rems = await prod.list_reminders(db, profile.id)
    return [{"id": r.id, "title": r.title, "due_at": r.due_at.isoformat()} for r in rems]


@router.post("/reminders")
async def reminders_create(body: ReminderCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    rem = await prod.create_reminder(db, profile.id, body.title, body.due_at)
    return {"id": rem.id}
