import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.api.schemas import ChatRequest, ChatResponse
from jarvis.core.exceptions import JarvisError, ProviderError
from jarvis.db.models import Conversation, Message
from jarvis.db.session import get_db
from jarvis.services.llm import LLMService
from jarvis.services.orchestrator import ConversationOrchestrator

logger = logging.getLogger("jarvis.api.chat")

router = APIRouter()
orchestrator = ConversationOrchestrator()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    try:
        result = await orchestrator.chat(
            db,
            body.message,
            conversation_id=body.conversation_id,
            profile_id=body.profile_id,
            use_tools=body.use_tools,
        )
        return ChatResponse(**result)
    except JarvisError as e:
        return JSONResponse(
            status_code=400,
            content={"error": {"code": e.code, "message": e.message, "details": e.details}},
        )
    except ProviderError as e:
        return JSONResponse(
            status_code=503,
            content={"error": {"code": e.code, "message": e.message, "details": e.details}},
        )
    except Exception as e:
        logger.exception("Chat failed")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "CHAT_ERROR",
                    "message": str(e)[:300],
                    "details": {},
                }
            },
        )


@router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    profile = await orchestrator.get_active_profile(db)
    memories = await orchestrator.memory.search(db, profile.id, query=body.message, limit=5)
    ctx = orchestrator.memory.format_for_context(memories)
    messages = []
    if ctx:
        messages.append({"role": "system", "content": ctx})
    messages.append({"role": "user", "content": body.message})

    llm = LLMService()

    async def event_gen():
        async for token in llm.stream_chat(messages):
            yield f"data: {json.dumps({'token': token})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.get("/conversations")
async def list_conversations(db: Annotated[AsyncSession, Depends(get_db)]):
    profile = await orchestrator.get_active_profile(db)
    result = await db.execute(
        select(Conversation)
        .where(Conversation.profile_id == profile.id)
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    )
    convs = result.scalars().all()
    return [
        {"id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat()}
        for c in convs
    ]


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    conv = await db.get(Conversation, conversation_id)
    if not conv:
        return {"error": "not found"}
    result = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
    )
    msgs = result.scalars().all()
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {"id": m.id, "role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}
            for m in msgs
        ],
    }


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    conv = await db.get(Conversation, conversation_id)
    if conv:
        await db.delete(conv)
    return {"ok": True}
