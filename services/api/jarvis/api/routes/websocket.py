import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from jarvis.services.system_monitor import SystemMonitorService

logger = logging.getLogger("jarvis.api.websocket")
router = APIRouter()
monitor = SystemMonitorService()


class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, event: dict) -> None:
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            if msg.get("type") == "ping":
                await ws.send_json({"type": "pong"})
            elif msg.get("type") == "wake_word_detected":
                await manager.broadcast({"type": "wake_word", "payload": {"detected": True}})
    except WebSocketDisconnect:
        manager.disconnect(ws)


async def metrics_broadcaster() -> None:
    while True:
        if manager.active:
            await manager.broadcast(
                {"type": "system_metric", "payload": monitor.get_metrics()}
            )
        await asyncio.sleep(5)
