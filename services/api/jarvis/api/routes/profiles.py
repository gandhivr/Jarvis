import json
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.api.schemas import ProfileCreate, ProfileUpdate, SettingsPatch
from jarvis.core.security import decrypt_secret, encrypt_secret
from jarvis.db.models import Profile, Setting
from jarvis.db.session import get_db

router = APIRouter()


@router.get("/profiles")
async def list_profiles(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Profile))
    profiles = result.scalars().all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "is_active": p.is_active,
            "preferences": json.loads(p.preferences_json),
        }
        for p in profiles
    ]


@router.post("/profiles")
async def create_profile(
    body: ProfileCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    profile = Profile(name=body.name, preferences_json=json.dumps(body.preferences))
    session_count = await db.execute(select(Profile))
    if not session_count.scalars().first():
        profile.is_active = True
    db.add(profile)
    await db.flush()
    return {"id": profile.id, "name": profile.name}


@router.patch("/profiles/{profile_id}")
async def update_profile(
    profile_id: str,
    body: ProfileUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    profile = await db.get(Profile, profile_id)
    if not profile:
        return {"error": "not found"}
    if body.name is not None:
        profile.name = body.name
    if body.preferences is not None:
        profile.preferences_json = json.dumps(body.preferences)
    if body.is_active is not None:
        if body.is_active:
            await db.execute(update(Profile).values(is_active=False))
            profile.is_active = True
        else:
            profile.is_active = False
    return {"id": profile.id, "ok": True}


@router.get("/settings")
async def get_settings_route(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Profile).where(Profile.is_active == True))  # noqa: E712
    profile = result.scalar_one_or_none()
    if not profile:
        return {}
    rows = await db.execute(select(Setting).where(Setting.profile_id == profile.id))
    out = {}
    for s in rows.scalars().all():
        if s.is_secret and s.value_encrypted:
            out[s.key] = decrypt_secret(s.value_encrypted)
        else:
            out[s.key] = s.value_plain
    return out


@router.patch("/settings")
async def patch_settings(
    body: SettingsPatch,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Profile).where(Profile.is_active == True))  # noqa: E712
    profile = result.scalar_one_or_none()
    if not profile:
        return {"ok": False}
    secret_keys = {"openai_api_key", "api_key", "gemini_api_key", "google_calendar_token", "outlook_calendar_token"}
    for key, value in body.settings.items():
        is_secret = key in secret_keys
        row = await db.execute(
            select(Setting).where(Setting.profile_id == profile.id, Setting.key == key)
        )
        setting = row.scalar_one_or_none()
        if not setting:
            setting = Setting(profile_id=profile.id, key=key, is_secret=is_secret)
            db.add(setting)
        if is_secret and isinstance(value, str):
            setting.value_encrypted = encrypt_secret(value)
            setting.value_plain = None
        else:
            setting.value_plain = str(value) if value is not None else None
    return {"ok": True}
