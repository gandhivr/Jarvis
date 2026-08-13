from fastapi import APIRouter, Query

from jarvis.api.schemas import AppLaunch, BrowserNavigate, FileListRequest, FileWriteRequest
from jarvis.services.automation import AutomationService

router = APIRouter()
automation = AutomationService()


@router.post("/apps/launch")
async def launch_app(body: AppLaunch):
    ok = await automation.launch_application(body.name_or_path)
    return {"ok": ok}


@router.post("/files/list")
async def files_list(body: FileListRequest):
    return automation.list_directory(body.path)


@router.post("/files/read")
async def files_read(body: FileListRequest):
    return {"content": automation.read_file(body.path)}


@router.post("/files/write")
async def files_write(body: FileWriteRequest):
    automation.write_file(body.path, body.content)
    return {"ok": True}


@router.post("/browser/open")
async def browser_open(body: BrowserNavigate):
    await automation.open_url(body.url)
    return {"ok": True}


@router.post("/browser/navigate")
async def browser_navigate(body: BrowserNavigate):
    content = await automation.browser_navigate(body.url)
    return {"content": content}


@router.get("/search")
async def search(q: str = Query(...)):
    results = await automation.web_search(q)
    return {"results": results}
