"""Google and Outlook external calendar sync services."""

import logging
from datetime import datetime
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from jarvis.db.models import CalendarEvent, new_id
from jarvis.services.productivity import ProductivityService

logger = logging.getLogger("jarvis.services.external_calendar")

class ExternalCalendarService:
    def __init__(self) -> None:
        self.prod_service = ProductivityService()

    async def sync_google_calendar(self, session: AsyncSession, profile_id: str, token: str) -> int:
        """Sync calendar events from Google Calendar API."""
        headers = {"Authorization": f"Bearer {token}"}
        url = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
        
        async with httpx.AsyncClient() as client:
            try:
                r = await client.get(url, headers=headers, timeout=10.0)
                if r.status_code != 200:
                    logger.error("Google Calendar API error: %s", r.text)
                    return 0
                
                data = r.json()
                items = data.get("items", [])
                sync_count = 0
                
                for item in items:
                    # Skip cancelled events
                    if item.get("status") == "cancelled":
                        continue
                    
                    title = item.get("summary", "No Title")
                    desc = item.get("description")
                    loc = item.get("location")
                    
                    # Parse dates
                    start_data = item.get("start", {})
                    end_data = item.get("end", {})
                    
                    start_str = start_data.get("dateTime") or start_data.get("date")
                    end_str = end_data.get("dateTime") or end_data.get("date")
                    
                    if not start_str:
                        continue
                        
                    start_at = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                    end_at = datetime.fromisoformat(end_str.replace("Z", "+00:00")) if end_str else None
                    
                    # Save to local db via ProductivityService
                    await self.prod_service.create_event(
                        session=session,
                        profile_id=profile_id,
                        title=title,
                        start_at=start_at,
                        end_at=end_at,
                        description=desc,
                        location=loc
                    )
                    sync_count += 1
                
                return sync_count
            except Exception as e:
                logger.exception("Failed to sync Google Calendar: %s", e)
                return 0

    async def sync_outlook_calendar(self, session: AsyncSession, profile_id: str, token: str) -> int:
        """Sync calendar events from Microsoft Graph Outlook Calendar API."""
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        url = "https://graph.microsoft.com/v1.0/me/events"
        
        async with httpx.AsyncClient() as client:
            try:
                r = await client.get(url, headers=headers, timeout=10.0)
                if r.status_code != 200:
                    logger.error("Outlook API error: %s", r.text)
                    return 0
                
                data = r.json()
                items = data.get("value", [])
                sync_count = 0
                
                for item in items:
                    title = item.get("subject", "No Title")
                    desc = item.get("body", {}).get("content")
                    loc = item.get("location", {}).get("displayName")
                    
                    start_data = item.get("start", {})
                    end_data = item.get("end", {})
                    
                    start_str = start_data.get("dateTime")
                    end_str = end_data.get("dateTime")
                    
                    if not start_str:
                        continue
                        
                    # Graph returns dateTime in ISO format
                    start_at = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                    end_at = datetime.fromisoformat(end_str.replace("Z", "+00:00")) if end_str else None
                    
                    await self.prod_service.create_event(
                        session=session,
                        profile_id=profile_id,
                        title=title,
                        start_at=start_at,
                        end_at=end_at,
                        description=desc,
                        location=loc
                    )
                    sync_count += 1
                
                return sync_count
            except Exception as e:
                logger.exception("Failed to sync Outlook Calendar: %s", e)
                return 0
