from fastapi import APIRouter, Request

from jarvis.api.schemas import PluginInvoke
from jarvis.plugins.base import PluginManager

router = APIRouter()


def get_plugin_manager(request: Request) -> PluginManager:
    return request.app.state.plugin_manager


@router.get("/plugins")
async def list_plugins(request: Request):
    mgr = get_plugin_manager(request)
    return mgr.list_plugins()


@router.post("/plugins/reload")
async def reload_plugins(request: Request):
    mgr = get_plugin_manager(request)
    await mgr.reload()
    return {"ok": True, "plugins": mgr.list_plugins()}


@router.post("/plugins/{name}/invoke")
async def invoke_plugin(name: str, body: PluginInvoke, request: Request):
    mgr = get_plugin_manager(request)
    result = await mgr.invoke(name, body.action, body.params)
    return {"result": result}
