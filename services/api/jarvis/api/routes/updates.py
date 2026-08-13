from fastapi import APIRouter

from jarvis.services.updates import UpdateService

router = APIRouter()
updates = UpdateService()


@router.get("/updates/check")
async def check_updates():
    return await updates.check_for_updates()
