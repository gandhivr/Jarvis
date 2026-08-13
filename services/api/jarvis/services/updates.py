"""Auto-update check."""

import logging

import httpx

from jarvis.core.config import get_settings

logger = logging.getLogger("jarvis.services.updates")


class UpdateService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def check_for_updates(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(
                    self.settings.update_check_url,
                    headers={"Accept": "application/vnd.github+json"},
                )
                if r.status_code != 200:
                    return {"available": False, "current": self.settings.version}
                data = r.json()
                latest = data.get("tag_name", "").lstrip("v")
                return {
                    "available": latest != self.settings.version,
                    "current": self.settings.version,
                    "latest": latest,
                    "url": data.get("html_url"),
                    "notes": data.get("body", "")[:500],
                }
        except Exception as e:
            logger.warning("Update check failed: %s", e)
            return {"available": False, "current": self.settings.version, "error": str(e)}
