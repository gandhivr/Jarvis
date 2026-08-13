"""Conversation orchestrator: memory, tools, LLM."""

import json
import logging
import os
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.db.models import Conversation, Message, Profile, Setting, new_id
from jarvis.services.automation import AutomationService
from jarvis.services.external_calendar import ExternalCalendarService
from jarvis.services.llm import LLMService
from jarvis.services.memory import MemoryService
from jarvis.services.coder import CoderService
from jarvis.services.multi_agent import MultiAgentService

logger = logging.getLogger("jarvis.services.orchestrator")

# ── TOOL PATTERNS (executed from LLM reply) ────────────────────────────────
TOOL_PATTERNS = [
    (r"\[CODER:([^|]+)\|([^|]*)\|([^\]]*)\]", "coder_write"),
    (r"\[AUTOPILOT:([^\]]+)\]", "run_autopilot"),
    (r"\[MKFILE:([^\]|]+)\|([^\]]*)\]", "mkfile_content"),  # with content — first
    (r"\[MKFILE:([^\]]+)\]", "mkfile"),
    (r"\[MKDIR:([^\]]+)\]", "mkdir"),
    (r"\[DELETE:([^\]]+)\]", "delete"),
    (r"\[MOVE:([^\]]+)\|([^\]]+)\]", "move"),
    (r"\[COPY:([^\]]+)\|([^\]]+)\]", "copy"),
    (r"\[READ:([^\]]+)\]", "read_file"),
    (r"\[LS:([^\]]+)\]", "list_dir"),
    (r"\[TOPFILES:([^|]+)\|(\d+)\]", "top_files"),
    (r"\[PROJECT:([^|]+)\|([^|]+)\|([^\]]+)\]", "create_project"),
    (r"\[EXISTS:([^\]]+)\]", "exists"),
    (r"\[REMINDER:([^|]+)\|([^\]]+)\]", "reminder"),
    (r"\[OPENPATH:([^\]]+)\]", "open_path"),
    (r"\[OPEN:(https?://[^\]]+)\]", "open_url"),
    (r"\[EDGESEARCH:([^\]]+)\]", "edge_search"),
    (r"\[CHROMESEARCH:([^\]]+)\]", "chrome_search"),
    (r"\[SEARCH:([^\]]+)\]", "web_search"),
    (r"\[LAUNCH:([^\]]+)\]", "launch_app"),
    (r"\[SPOTIFY:([^\]]+)\]", "spotify_play"),
    (r"\[RESEARCH:([^\]]+)\]", "research_web"),
    (r"\[WEBNAV:([^\]]+)\]", "research_web"),
    (r"\[VISION:([^\]]+)\]", "vision_analyze"),
    (r"\[WHATSAPP:([^|]+)\|([^\]]*)\]", "whatsapp_send"),
    (r"\[CALSYNC:([^\]]+)\]", "sync_calendar"),
    (r"\[CODERAG:([^\]]+)\]", "search_codebase_rag"),
]

# ── INTENT DETECTION — maps user keywords to actions ──────────────────────
# Format: (regex pattern, action, group_extractor_fn)
# group_extractor_fn receives the match and returns (arg1, arg2_or_None)
_DESKTOP = str(Path.home() / "Desktop")
_DOWNLOADS = str(Path.home() / "Downloads")
_DOCUMENTS = str(Path.home() / "Documents")

_LOCATION_MAP = {
    "desktop": _DESKTOP,
    "downloads": _DOWNLOADS,
    "documents": _DOCUMENTS,
    "d drive": "D:\\",
    "d:": "D:\\",
    "c drive": "C:\\",
    "temp": "C:\\Temp",
}

def _resolve_location(text: str) -> str:
    """Resolve common location names to actual paths."""
    t = text.lower()
    for key, path in _LOCATION_MAP.items():
        if key in t:
            return path
    return _DOWNLOADS  # default to downloads

def _extract_quoted_name(text: str) -> str | None:
    """Extract name from quotes or 'named X' / 'called X' patterns. Preserves original casing."""
    # quoted
    m = re.search(r'["\']([^"\']+)["\']', text)
    if m:
        return m.group(1).strip()
    # "named X" or "called X" — search on original text to preserve casing
    m = re.search(r'(?:named?|called?|titled?)\s+(\S+)', text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None

def _extract_path_from_message(text: str) -> str | None:
    """Extract an explicit Windows/Unix path from the message."""
    m = re.search(r'([A-Za-z]:\\[^\s\'"]+|/[^\s\'"]+)', text)
    if m:
        return m.group(1).strip().rstrip('.,')
    return None

def _extract_file_name(text: str) -> str | None:
    """Extract a filename from natural language, preserving casing."""
    patterns = [
        r'\b(?:name|named|save\s+as|called)\s+["\']?([^"\'\s]+\.\w{1,8})["\']?',
        r'\b(\w[\w.\- ]*\.\w{1,8})\b',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1).strip().rstrip(".,")
    return None

def _extract_write_content(text: str) -> str | None:
    """Extract content from commands such as 'write hello world in text file'."""
    quoted = re.search(r'["\']([^"\']+)["\']', text)
    if quoted:
        return quoted.group(1)

    m = re.search(
        r'\b(?:write|save)\s+(.+?)\s+(?:in|into|to)\s+(?:a\s+)?(?:text\s+)?file\b',
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    return None

def _extract_limit(text: str, default: int = 5) -> int:
    m = re.search(r'\btop\s+(\d{1,2})\b', text, re.IGNORECASE)
    if not m:
        return default
    return max(1, min(int(m.group(1)), 20))

def _extract_project_kind(text: str) -> str | None:
    lower = text.lower()
    if "task" in lower and ("manager" in lower or "management" in lower or "todo" in lower or "to-do" in lower):
        return "task_manager"
    if "chatbot" in lower or "chat bot" in lower:
        return "chatbot"
    if "calculator" in lower:
        if "c++" in lower or "cpp" in lower:
            return "cpp_calculator"
        if "java" in lower:
            return "java_calculator"
        return "python_calculator"
    if "python" in lower and ("script" in lower or "program" in lower or "code" in lower):
        return "python_script"
    if (
        "website" in lower
        or "web site" in lower
        or "webpage" in lower
        or "web page" in lower
        or "landing page" in lower
        or "portfolio" in lower
        or "static page" in lower
        or "html page" in lower
        or "page" in lower
    ):
        return "website"
    return None

def _default_project_title(kind: str) -> str:
    defaults = {
        "task_manager": "jarvis-task-manager",
        "chatbot": "jarvis-chatbot",
        "python_calculator": "jarvis-python-calculator",
        "python_script": "jarvis-python-script",
        "website": "jarvis-website",
    }
    return defaults.get(kind, "jarvis-project")

def _extract_project_name(text: str, kind: str) -> str:
    quoted_match = re.search(r'["\']([^"\']+)["\']', text)
    quoted = quoted_match.group(1).strip() if quoted_match else None
    if quoted:
        return quoted

    m = re.search(
        r'\b(?:name|named|called|title|titled)\s+([A-Za-z0-9._ -]{2,60})',
        text,
        re.IGNORECASE,
    )
    if m:
        name = re.split(r'\b(?:on|at|in|to|for)\b', m.group(1), maxsplit=1, flags=re.IGNORECASE)[0]
        return name.strip(" ._-") or _default_project_title(kind)

    if kind == "website" and "portfolio" in text.lower():
        return "Portfolio-WP"

    return _default_project_title(kind)

def _looks_like_project_request(text: str) -> bool:
    lower = text.lower()
    return bool(
        re.search(r'\b(make|create|build|generate|write|code)\b', lower)
        and re.search(r'\b(project|app|website|web site|webpage|web page|program|script|code|chatbot|chat bot|portfolio|page|site|web|calculator|calc)\b', lower)
    )

def _looks_like_coder_request(text: str) -> bool:
    """Detect if the request is a programming or script-writing request."""
    lower = text.lower()
    patterns = [
        r'\b(write|generate|code|create|make)\b.*\b(python|javascript|js|typescript|ts|html|css|c\+\+|cpp|java|go|rust|bash|powershell|sh|ruby|php)\b.*\b(code|script|program|file|scrape|app|bot)\b',
        r'\b(write|generate|code|create)\b.*\b(code|script|program)\b',
    ]
    return any(re.search(pat, lower) for pat in patterns)

def _extract_edge_search_query(text: str) -> str | None:
    patterns = [
        r'\bsearch(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+?)\s+(?:on|in|with)\s+(?:the\s+)?edge(?:\s+browser)?\b',
        r'\bedge(?:\s+browser)?\s+(?:and\s+)?search(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+)',
        r'\bopen\s+(?:the\s+)?edge(?:\s+browser)?\s+(?:and\s+)?search(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            query = match.group(1).strip(" .?")
            query = re.sub(r'\b(?:please|jarvis|sir)\b', "", query, flags=re.IGNORECASE).strip(" .?")
            return query or None
    return None

def _extract_chrome_search_query(text: str) -> str | None:
    patterns = [
        r'\bsearch(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+?)\s+(?:on|in|with)\s+(?:the\s+)?chrome(?:\s+browser)?\b',
        r'\bchrome(?:\s+browser)?\s+(?:and\s+)?search(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+)',
        r'\bopen\s+(?:the\s+)?chrome(?:\s+browser)?\s+(?:and\s+)?search(?:\s+(?:the\s+)?web)?(?:\s+for)?\s+(.+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            query = match.group(1).strip(" .?")
            query = re.sub(r'\b(?:please|jarvis|sir)\b', "", query, flags=re.IGNORECASE).strip(" .?")
            return query or None
    return None

def _detect_and_inject_tag(user_message: str) -> str | None:
    """
    Detect intent in plain-language user message and return a tool tag.
    Returns None if no action is detected.
    """
    msg = user_message.strip()
    lower = msg.lower()

    if lower.startswith("[coderag:") and lower.endswith("]"):
        return msg

    if (lower.startswith("[research:") or lower.startswith("[webnav:")) and lower.endswith("]"):
        return msg

    if lower.startswith("autopilot:") or lower.startswith("/autopilot"):
        task = msg.split(":", 1)[1].strip() if ":" in msg else msg[10:].strip()
        return f"[AUTOPILOT:{task}]"

    # VISION SCREEN RECOGNITION
    if re.search(r'\b(screen|monitor|desktop|screenshot|ocr)\b', lower) and re.search(r'\b(what|explain|describe|read|capture|analyze|see|show)\b', lower):
        q = msg.strip()
        q = re.sub(r'^(what\s+is\s+on\s+my|explain\s+my|describe\s+my|read\s+my|analyze\s+my|capture\s+my|see\s+my|show\s+my|what\'s\s+on\s+my|whats\s+on\s+my)\s*(screen|monitor|desktop|screenshot|ocr)\s*(please|jarvis|sir)?\s*(about)?', '', q, flags=re.IGNORECASE).strip(" ?.")
        if not q or q.lower() in ("right now", "now", "today", "me", "this", "please", "sir"):
            q = "Describe what you see on my screen."
        return f"[VISION:{q}]"

    # WHATSAPP MESSAGING
    if "whatsapp" in lower:
        q = msg.strip()
        recipient = None
        message_text = None
        
        m1 = re.search(r'\bsend\s+(?:a\s+)?whatsapp\s+(?:message\s+)?to\s+(.+?)\s+(?:saying|with|content)\s+(.+)', q, re.IGNORECASE)
        if m1:
            recipient = m1.group(1).strip()
            message_text = m1.group(2).strip()
            
        if not recipient:
            m2 = re.search(r'\bmessage\s+(.+?)\s+on\s+whatsapp\s*(?::|saying|with|content)?\s+(.+)', q, re.IGNORECASE)
            if m2:
                recipient = m2.group(1).strip()
                message_text = m2.group(2).strip()

        if not recipient:
            m3_col = re.search(r'\bwhatsapp\s+(.+?)\s*:\s*(.+)', q, re.IGNORECASE)
            if m3_col:
                recipient = m3_col.group(1).strip()
                message_text = m3_col.group(2).strip()
            else:
                m3_kw = re.search(r'\bwhatsapp\s+(.+?)\s+(?:saying|with|content|to\s+say)\s+(.+)', q, re.IGNORECASE)
                if m3_kw:
                    recipient = m3_kw.group(1).strip()
                    message_text = m3_kw.group(2).strip()

        if not recipient:
            m_alt = re.search(r'\bsend\s+(.+?)\s+(?:on|via|through)\s+whatsapp\s+to\s+(.+)', q, re.IGNORECASE)
            if m_alt:
                message_text = m_alt.group(1).strip()
                recipient = m_alt.group(2).strip()

        if not recipient:
            m_alt2 = re.search(r'\bsend\s+(.+?)\s+to\s+(.+?)\s+(?:on|via|through)\s+whatsapp', q, re.IGNORECASE)
            if m_alt2:
                message_text = m_alt2.group(1).strip()
                recipient = m_alt2.group(2).strip()

        if recipient and message_text:
            recipient = re.sub(r'^(contact|phone|number|my\s+contact|my\s+friend|my\s+husband|my\s+wife|friend)\s+', '', recipient, flags=re.IGNORECASE).strip()
            return f"[WHATSAPP:{recipient}|{message_text}]"

    # CALENDAR SYNCHRONIZATION
    if "sync" in lower and "calendar" in lower:
        m_cal = re.search(r'\bsync\s+(?:my\s+)?(?:(google|outlook|microsoft|primary)\s+)?calendar\b', lower)
        if m_cal:
            provider = m_cal.group(1) or "google"
            if provider == "microsoft":
                provider = "outlook"
            return f"[CALSYNC:{provider}]"

    if _looks_like_coder_request(msg):
        return None

    # ── EXPLICIT PATH given ────────────────────────────────────────────────
    explicit_path = _extract_path_from_message(msg)

    edge_query = _extract_edge_search_query(msg)
    if edge_query:
        return f"[EDGESEARCH:{edge_query}]"

    chrome_query = _extract_chrome_search_query(msg)
    if chrome_query:
        return f"[CHROMESEARCH:{chrome_query}]"

    project_kind = _extract_project_kind(msg)
    if project_kind and _looks_like_project_request(msg):
        loc = explicit_path or _resolve_location(lower)
        name = _extract_project_name(msg, project_kind)
        return f"[PROJECT:{project_kind}|{loc}|{name}]"

    # CREATE FOLDER
    if re.search(r'\b(create|make|mkdir|new)\b.*(folder|directory|dir)\b', lower):
        if explicit_path:
            return f"[MKDIR:{explicit_path}]"
        name = _extract_quoted_name(msg)
        if name:
            loc = _resolve_location(lower)
            return f"[MKDIR:{os.path.join(loc, name)}]"
        return None  # ask user for name

    # CREATE FILE
    if re.search(r'\b(write|save)\b.*\b(file|\.txt|\.py|\.js|\.md|\.csv|\.json)\b', lower):
        explicit_path = _extract_path_from_message(msg)
        content = _extract_write_content(msg) or ""
        if explicit_path:
            path = explicit_path
        else:
            name = _extract_file_name(msg)
            if not name:
                return None
            loc = _resolve_location(lower)
            path = os.path.join(loc, name)
        return f"[MKFILE:{path}|{content}]"

    if re.search(r'\b(create|make|touch|new)\b.*(file|\.txt|\.py|\.js|\.md|\.csv|\.json)\b', lower):
        if explicit_path:
            return f"[MKFILE:{explicit_path}]"
        name = _extract_quoted_name(msg)
        # infer extension from message
        if name and '.' not in name:
            for ext in ['.txt', '.py', '.js', '.md', '.csv', '.json', '.html']:
                if ext.lstrip('.') in lower:
                    name += ext
                    break
            else:
                name += '.txt'
        if name:
            loc = _resolve_location(lower)
            return f"[MKFILE:{os.path.join(loc, name)}]"
        return None

    # DELETE
    if re.search(r'\b(delete|remove|erase|rm)\b', lower):
        if explicit_path:
            return f"[DELETE:{explicit_path}]"
        name = _extract_quoted_name(msg)
        if not name:
            # Try to grab filename with extension FIRST e.g. "delete test.txt" / "remove the file test.txt"
            fn_m = re.search(r'(\w[\w.\-]+\.\w{1,5})\b', msg, re.IGNORECASE)
            if fn_m:
                name = fn_m.group(1).rstrip('.,')
        if not name:
            # "delete the JarvisTest folder" or "delete folder JarvisTest"
            for pat in [
                r'\b(?:delete|remove|erase)\b\s+(?:the\s+)?(\w+)\s+(?:folder|file|directory)',
                r'\b(?:delete|remove|erase)\b\s+(?:the\s+)?(?:folder|file|directory)\s+(?:named?\s+)?(\w+)',
                r'\b(?:delete|remove|erase)\b\s+(?:folder|file|directory)\s+(?:named?\s+)?(\w+)',
            ]:
                m = re.search(pat, lower)
                if m:
                    candidate = m.group(1).strip()
                    if candidate not in ("the", "a", "an", "my", "this", "that", "folder", "file"):
                        # Restore original casing from the user message
                        orig_m = re.search(re.escape(candidate), msg, re.IGNORECASE)
                        name = orig_m.group(0) if orig_m else candidate
                        break
        if name:
            loc = _resolve_location(lower)
            return f"[DELETE:{os.path.join(loc, name)}]"
        return None

    # LIST / LS
    if re.search(r'\btop\s+\d{1,2}\b.*\b(files?|largest|biggest)\b', lower):
        loc = explicit_path or _resolve_location(lower)
        limit = _extract_limit(lower)
        prefix = f"[OPENPATH:{loc}]\n" if re.search(r'\b(open|show)\b', lower) else ""
        return f"{prefix}[TOPFILES:{loc}|{limit}]"

    if re.search(r'\b(open|show)\b.*\b(d\s*drive|d:|c\s*drive|c:|desktop|downloads|documents)\b', lower):
        loc = explicit_path or _resolve_location(lower)
        return f"[OPENPATH:{loc}]"

    # READ / OPEN FILE
    if re.search(r'\b(read|open|show|cat|display)\b.*\b(file|content)\b', lower):
        if explicit_path:
            return f"[READ:{explicit_path}]"
        return None

    if re.search(r'\b(list|ls|dir|show)\b.*(folder|directory|files|contents)\b', lower):
        if explicit_path:
            return f"[LS:{explicit_path}]"
        loc = _resolve_location(lower)
        return f"[LS:{loc}]"

    # CHECK EXISTS
    if re.search(r'\b(check|exist|find|search for)\b.*(file|folder)\b', lower):
        if explicit_path:
            return f"[EXISTS:{explicit_path}]"
        name = _extract_quoted_name(msg)
        if name:
            loc = _resolve_location(lower)
            return f"[EXISTS:{os.path.join(loc, name)}]"
        return None

    # MOVE / RENAME
    if re.search(r'\b(move|rename|mv)\b', lower):
        paths = re.findall(r'[A-Za-z]:\\[^\s\'"]+', msg)
        if len(paths) >= 2:
            return f"[MOVE:{paths[0]}|{paths[1]}]"
        return None

    # COPY
    if re.search(r'\b(copy|cp|duplicate)\b', lower):
        paths = re.findall(r'[A-Za-z]:\\[^\s\'"]+', msg)
        if len(paths) >= 2:
            return f"[COPY:{paths[0]}|{paths[1]}]"
        return None

    # OPEN URL
    url_m = re.search(r'https?://\S+', msg)
    if url_m and re.search(r'\b(open|visit|go to|navigate|browse)\b', lower):
        return f"[OPEN:{url_m.group(0)}]"

    # RESEARCH / WEB SUMMARIZATION
    if re.search(r'\b(research|suggest|compare|what\s+is|what\s+are|recommend|tell\s+me\s+about)\b', lower):
        q = re.sub(r'\b(research|suggest|compare|recommend|tell\s+me\s+about|for|about|on|the)\b', '', lower, flags=re.IGNORECASE).strip()
        q = re.sub(r'\s+', ' ', q).strip()
        if q:
            return f"[RESEARCH:{q}]"

    # WEB SEARCH
    if re.search(r'\b(search|google|look up|find|web search)\b', lower):
        q = re.sub(r'\b(search|google|look up|find|web search|for|about|on|the)\b', '', lower, flags=re.IGNORECASE).strip()
        if q:
            return f"[SEARCH:{q}]"

    # SPOTIFY PLAY
    if lower.startswith("play ") or "play on spotify" in lower or "play music" in lower:
        q = re.sub(r'\b(play\s+on\s+spotify|play\s+music|play|on\s+spotify)\b', '', lower, flags=re.IGNORECASE).strip()
        return f"[SPOTIFY:{q if q else 'lo-fi music'}]"

    # LAUNCH APP
    if re.search(r'\b(open|launch|start|run)\b.*\b(chrome|firefox|notepad|calculator|word|excel|vlc|spotify|vscode|vs code|terminal|cmd|powershell|paint|photos)\b', lower):
        app_m = re.search(r'\b(chrome|firefox|notepad|calculator|word|excel|vlc|spotify|vscode|vs code|terminal|cmd|powershell|paint|photos)\b', lower)
        if app_m:
            return f"[LAUNCH:{app_m.group(1)}]"

    return None


TOOL_SYSTEM_PROMPT = """You are JARVIS, a concise AI desktop assistant.
Answer questions directly. Be brief and helpful.
When you perform an action, confirm it in one sentence.
If the user requests you to write code/scripts or generate a programming file, use the following syntax tool tag to execute the Coder Agent: [CODER:prompt description|file path or empty|programming language] (e.g. [CODER:Write a calculator app|C:\\temp\\calc.py|Python]). Output ONLY this tag.
If the user requests a complex, multi-file codebase or engineering task, use the syntax tool tag to run the Autopilot Agent: [AUTOPILOT:detailed task description] (e.g. [AUTOPILOT:Write a full chat application with auth]). Output ONLY this tag.
If the user asks you to play music, a song, or an artist, use the Spotify syntax tool tag: [SPOTIFY:song name or artist] (e.g. [SPOTIFY:Bohemian Rhapsody]). Output ONLY this tag.
If the user asks you to search, research, find, compare, or answer questions that require browsing the web (e.g. phone recommendations, documentation search, comparison of tools), use the research syntax tool tag: [RESEARCH:search query] (e.g. [RESEARCH:best phones under 15000]). Output ONLY this tag.
If the user asks about what is on their screen, monitor, or desktop (e.g. "What is on my screen?", "Read this text on screen", "Analyze this error visible on screen"), use the vision syntax tool tag: [VISION:prompt description] (e.g. [VISION:Read the error message on the screen]). Output ONLY this tag.
If the user asks you to send a message on WhatsApp or to text someone on WhatsApp, use the whatsapp syntax tool tag: [WHATSAPP:recipient|message_text] (e.g. [WHATSAPP:+1234567890|Hello, how are you?]). Output ONLY this tag."""

# Cache the active profile id in memory
_active_profile_id: str | None = None


class ConversationOrchestrator:
    def __init__(self) -> None:
        self.llm = LLMService()
        self.memory = MemoryService()
        self.automation = AutomationService()
        self.coder = CoderService()
        self.multi_agent = MultiAgentService()
        from jarvis.services.vision import VisionService
        self.vision = VisionService()

    async def get_active_profile(self, session: AsyncSession) -> Profile:
        global _active_profile_id

        # Fast path — use cached id
        if _active_profile_id:
            profile = await session.get(Profile, _active_profile_id)
            if profile:
                return profile

        result = await session.execute(select(Profile).where(Profile.is_active == True))  # noqa: E712
        profile = result.scalar_one_or_none()
        if profile:
            _active_profile_id = profile.id
            return profile

        # Create default profile
        profile = Profile(id=new_id(), name="Default", is_active=True)
        session.add(profile)
        await session.flush()
        _active_profile_id = profile.id
        return profile

    def _reply_for_tool_results(
        self,
        user_message: str,
        tool_results: list[dict],
        tag_reply: str,
    ) -> str:
        """Build a user-facing reply without calling the LLM (works offline / no quota)."""
        if not tool_results:
            return tag_reply.strip() or "I could not complete that action, sir."

        r = tool_results[0]
        action = r.get("action", "")
        if r.get("ok") is False or r.get("error"):
            return f"Sir, that action failed: {r.get('error', 'unknown error')}."

        if action == "launch_app":
            app = r.get("app", "the application")
            return f"Certainly, sir. I've launched {app}."
        if action == "spotify_play":
            if r.get("track_id"):
                return f"Playing \"{r.get('query', '')}\" directly on Spotify, sir."
            return f"Opening search for \"{r.get('query', '')}\" on Spotify, sir."
        if action == "open_url":
            return f"Opening {r.get('url', 'the link')} now, sir."
        if action == "chrome_search":
            return f"Searching Chrome for \"{r.get('query', '')}\", sir."
        if action == "web_search":
            return f"Searching the web for \"{r.get('query', '')}\", sir."
        if action == "research_web":
            return f"Research results for \"{r.get('query', '')}\", sir:\n\n{r.get('summary', '')}"
        if action == "vision_analyze":
            return f"Analysis of your screen, sir:\n\n{r.get('analysis', '')}"
        if action == "search_codebase_rag":
            return r.get("summary", "No codebase search results, sir.")
        if action == "whatsapp_send":
            return f"Certainly, sir. WhatsApp message sent to {r.get('recipient', '')} saying: \"{r.get('message_text', '')}\"."
        if action == "mkdir":
            return f"Folder created at {r.get('path', '')}, sir."
        if action in ("mkfile", "mkfile_content"):
            return f"File created at {r.get('path', '')}, sir."
        if action == "delete":
            return r.get("message", "Deleted, sir.")
        if action == "reminder":
            return f"Reminder set, sir."
        if action == "coder_write":
            path = r.get("path")
            lang = r.get("language", "code")
            if path:
                return f"Certainly, sir. I've generated the {lang} code and saved it to {path}."
            else:
                return f"Certainly, sir. Here is the requested {lang} code."

        if action == "run_autopilot":
            files_mod = r.get("files_modified", [])
            log_summary = "\n".join(r.get("log", []))
            return f"Autopilot loop completed successfully, sir!\n\n**Modified Files**:\n" + "\n".join(f"- {f}" for f in files_mod) + f"\n\n**Autopilot Logs**:\n```text\n{log_summary}\n```"

        if tag_reply.strip():
            return tag_reply.strip()
        return "Done, sir."

    async def chat(
        self,
        session: AsyncSession,
        user_message: str,
        conversation_id: str | None = None,
        profile_id: str | None = None,
        use_tools: bool = True,
    ) -> dict:
        profile = await self._resolve_profile(session, profile_id)

        # ── INTENT DETECTION — inject tag before hitting LLM ──────────────
        injected_tag: str | None = None
        if use_tools:
            injected_tag = _detect_and_inject_tag(user_message)
            if injected_tag:
                logger.info("Intent detected -> %s", injected_tag)

        # Keep DB operations sequential on this request session. AsyncSession is not
        # safe for concurrent use, and SQLite can only process one writer at a time.
        memories = await self.memory.search(session, profile.id, query=user_message, limit=3)
        conv = await self._get_or_create_conversation(
            session,
            profile.id,
            conversation_id,
            user_message,
        )
        memory_context = self.memory.format_for_context(memories)

        # Codebase RAG context injection
        rag_context = ""
        if self.llm.settings.enable_codebase_rag:
            try:
                from jarvis.services.indexer import CodebaseIndexerService
                indexer = CodebaseIndexerService()
                # Search codebase for top 4 chunks
                rag_results = await indexer.search_codebase(session, query=user_message, top_k=4)
                good_chunks = [r for r in rag_results if r.get("similarity", 0) >= 0.35]
                if good_chunks:
                    rag_lines = ["[Codebase RAG Context]"]
                    for chunk in good_chunks:
                        f_path = chunk["file_path"]
                        try:
                            rel_path = Path(f_path).relative_to(indexer.workspace)
                            path_str = f"workspace://{rel_path.as_posix()}"
                        except Exception:
                            path_str = f_path
                        rag_lines.append(f"--- File: {path_str} (Relevance: {chunk['similarity']:.2f}) ---")
                        rag_lines.append(chunk["content"])
                    rag_context = "\n".join(rag_lines)
                    logger.info("Codebase RAG: Injected %d relevant code chunks into context.", len(good_chunks))
            except Exception as e:
                logger.error("Codebase RAG: Error during contextual search: %s", e)

        # Save user message
        user_msg = Message(
            id=new_id(),
            conversation_id=conv.id,
            role="user",
            content=user_message,
        )
        session.add(user_msg)
        await session.flush()
        await session.commit()

        tool_results: list[dict] = []

        if injected_tag and use_tools:
            tag_reply = injected_tag
            tag_reply, tool_results = await self._execute_tool_tags(session, profile.id, tag_reply, user_message=user_message)
            reply = self._reply_for_tool_results(user_message, tool_results, tag_reply)
        else:
            # Normal LLM chat
            history = await self._load_history(session, conv.id, limit=6)
            import datetime
            now_str = datetime.datetime.now().strftime("%A, %B %d, %Y, %I:%M %p")
            messages: list[dict[str, str]] = [
                {"role": "system", "content": f"{TOOL_SYSTEM_PROMPT}\n\nCurrent system time: {now_str}"}
            ]
            if memory_context:
                messages.append({"role": "system", "content": memory_context})
            if rag_context:
                messages.append({"role": "system", "content": rag_context})
            for m in history:
                messages.append({"role": m.role, "content": m.content})

            reply = await self.llm.chat(messages)
            logger.info("RAW LLM REPLY: %r", reply)

            # Still scan LLM reply for any tags the model DID output
            if use_tools:
                reply, tool_results = await self._execute_tool_tags(session, profile.id, reply, user_message=user_message)

        assistant_msg = Message(
            id=new_id(),
            conversation_id=conv.id,
            role="assistant",
            content=reply,
            metadata_json=json.dumps({"tool_results": tool_results}),
        )
        session.add(assistant_msg)

        # Only store to memory when user explicitly says "remember"
        if len(user_message) > 20 and "remember" in user_message.lower():
            await self.memory.store(
                session,
                profile.id,
                user_message,
                importance=0.7,
                source_conversation_id=conv.id,
            )

        return {
            "conversation_id": conv.id,
            "message_id": assistant_msg.id,
            "content": reply,
            "tool_calls": tool_results,
            "memories_used": [{"id": m.id, "content": m.content} for m in memories],
        }

    async def _resolve_profile(self, session: AsyncSession, profile_id: str | None) -> Profile:
        if profile_id:
            p = await session.get(Profile, profile_id)
            if p:
                return p
        return await self.get_active_profile(session)

    async def _get_or_create_conversation(
        self,
        session: AsyncSession,
        profile_id: str,
        conversation_id: str | None,
        first_message: str,
    ) -> Conversation:
        if conversation_id:
            conv = await session.get(Conversation, conversation_id)
            if conv:
                return conv
        title = first_message[:60] + ("..." if len(first_message) > 60 else "")
        conv = Conversation(profile_id=profile_id, title=title, id=new_id())
        session.add(conv)
        await session.flush()
        return conv

    async def _load_history(self, session: AsyncSession, conversation_id: str, limit: int = 6) -> list[Message]:
        result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        msgs = list(result.scalars().all())
        msgs.reverse()
        return msgs

    async def _execute_tool_tags(
        self,
        session: AsyncSession,
        profile_id: str,
        text: str,
        user_message: str = "",
    ) -> tuple[str, list[dict]]:
        results = []
        clean = text

        # Process longest/most-specific patterns first to avoid partial matches
        for pattern, action in TOOL_PATTERNS:
            for match in re.finditer(pattern, text):
                tag = match.group(0)
                if tag not in clean:
                    continue  # already removed by a previous more-specific match
                try:
                    result: dict = {"action": action, "ok": True}

                    if action == "open_url":
                        url = match.group(1)
                        await self.automation.open_url(url)
                        result["url"] = url

                    elif action == "open_path":
                        path = self.automation.open_path(match.group(1))
                        result["path"] = path

                    elif action == "web_search":
                        q = match.group(1)
                        hits = await self.automation.web_search(q)
                        result.update({"query": q, "results": hits})

                    elif action == "edge_search":
                        q = match.group(1)
                        search = await self.automation.search_in_edge(q, max_results=5)
                        result.update(search)

                    elif action == "chrome_search":
                        q = match.group(1)
                        search = await self.automation.search_in_chrome(q, max_results=5)
                        result.update(search)

                    elif action == "launch_app":
                        app = match.group(1)
                        ok = await self.automation.launch_application(app)
                        result.update({"app": app, "ok": ok})

                    elif action == "reminder":
                        from jarvis.services.productivity import ProductivityService
                        title, due = match.group(1), match.group(2)
                        prod = ProductivityService()
                        rem = await prod.create_reminder(session, profile_id, title, due)
                        result["id"] = rem.id

                    elif action == "mkdir":
                        path = self.automation.create_folder(match.group(1))
                        result["path"] = path

                    elif action == "mkfile_content":
                        path = self.automation.create_file(match.group(1), match.group(2))
                        result["path"] = path

                    elif action == "mkfile":
                        path = self.automation.create_file(match.group(1))
                        result["path"] = path

                    elif action == "delete":
                        msg = self.automation.delete_path(match.group(1))
                        result["message"] = msg

                    elif action == "move":
                        path = self.automation.move_path(match.group(1), match.group(2))
                        result["path"] = path

                    elif action == "copy":
                        path = self.automation.copy_path(match.group(1), match.group(2))
                        result["path"] = path

                    elif action == "read_file":
                        content = self.automation.read_file(match.group(1))
                        result["content"] = content[:2000]  # cap for context

                    elif action == "list_dir":
                        items = self.automation.list_directory(match.group(1))
                        result["items"] = items

                    elif action == "top_files":
                        path = match.group(1)
                        limit = int(match.group(2))
                        files = self.automation.list_top_files(path, limit)
                        result.update({"path": path, "limit": limit, "files": files})

                    elif action == "create_project":
                        kind = match.group(1)
                        location = match.group(2)
                        name = match.group(3)
                        project = await self.automation.create_project(kind, location, name, user_message or text)
                        result.update(project)

                    elif action == "coder_write":
                        prompt = match.group(1)
                        file_path = match.group(2) if match.group(2) else None
                        language = match.group(3) if match.group(3) else "Python"
                        coder_res = await self.coder.write_code(prompt, language, file_path)
                        result.update(coder_res)

                    elif action == "run_autopilot":
                        task = match.group(1)
                        autopilot_res = await self.multi_agent.run_autopilot(task)
                        result.update(autopilot_res)

                    elif action == "exists":
                        info = self.automation.check_exists(match.group(1))
                        result.update(info)

                    elif action == "spotify_play":
                        query = match.group(1)
                        search_query = query
                        if search_query.lower().startswith("play "):
                            search_query = search_query[5:].strip()
                        if (search_query.startswith('"') and search_query.endswith('"')) or (search_query.startswith("'") and search_query.endswith("'")):
                            search_query = search_query[1:-1].strip()
                        
                        import urllib.parse
                        import sys
                        
                        # Resolve Spotify track ID via lightweight DDG HTML search to enable autoplay
                        track_id = None
                        try:
                            import httpx
                            headers = {
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                            }
                            encoded_q = urllib.parse.quote(f"{search_query} spotify track")
                            ddg_url = f"https://html.duckduckgo.com/html/?q={encoded_q}"
                            async with httpx.AsyncClient(timeout=4) as client:
                                res = await client.get(ddg_url, headers=headers)
                                if res.status_code == 200:
                                    decoded_html = urllib.parse.unquote(res.text)
                                    ids = re.findall(r"open\.spotify\.com/track/([a-zA-Z0-9]+)", decoded_html)
                                    if ids:
                                        track_id = ids[0]
                        except Exception as ex:
                            logger.warning("Failed to resolve Spotify track ID via DDG HTML: %s", ex)
                        
                        if track_id:
                            spotify_url = f"https://open.spotify.com/track/{track_id}"
                            try:
                                if sys.platform == "win32":
                                    os.system(f'start spotify:track:{track_id}')
                            except Exception as e:
                                logger.warning("Failed to open native Spotify track protocol: %s", e)
                            result.update({"query": search_query, "url": spotify_url, "track_id": track_id})
                        else:
                            encoded_query = urllib.parse.quote(search_query)
                            spotify_url = f"https://open.spotify.com/search/{encoded_query}"
                            try:
                                if sys.platform == "win32":
                                    os.system(f'start spotify:search:"{search_query}"')
                            except Exception as e:
                                logger.warning("Failed to open native Spotify search protocol: %s", e)
                            result.update({"query": search_query, "url": spotify_url})
                            
                        await self.automation.open_url(spotify_url)

                    elif action == "research_web":
                        query = match.group(1)
                        research_res = await self.process_research_query(query)
                        result.update(research_res)

                    elif action == "vision_analyze":
                        prompt = match.group(1)
                        vision_res = await self.process_vision_query(prompt)
                        result.update(vision_res)
                        
                    elif action == "whatsapp_send":
                        recipient = match.group(1)
                        message_text = match.group(2)
                        whatsapp_res = await self.process_whatsapp_query(recipient, message_text)
                        result.update(whatsapp_res)

                    elif action == "sync_calendar":
                        provider = match.group(1).lower().strip()
                        if provider == "microsoft":
                            provider = "outlook"
                        cal_res = await self.process_calendar_sync_query(session, profile_id, provider)
                        result.update(cal_res)

                    elif action == "search_codebase_rag":
                        query = match.group(1)
                        rag_res = await self.process_coderag_query(session, query)
                        result.update(rag_res)

                    results.append(result)
                    clean = clean.replace(tag, "")

                except Exception as e:
                    logger.exception("Tool execution failed: %s", action)
                    results.append({"action": action, "ok": False, "error": str(e)})
                    clean = clean.replace(tag, "")

        # Append real tool results to the reply so user sees what actually happened
        if results:
            summary_lines = []
            for r in results:
                action = r.get("action", "")
                ok = r.get("ok", False)
                if not ok:
                    summary_lines.append(f"⚠️ {action} failed: {r.get('error', 'unknown error')}")
                elif action == "mkdir":
                    summary_lines.append(f"✅ Created folder: `{r['path']}`")
                elif action in ("mkfile", "mkfile_content"):
                    summary_lines.append(f"✅ Created file: `{r['path']}`")
                elif action == "delete":
                    summary_lines.append(f"✅ {r['message']}")
                elif action == "move":
                    summary_lines.append(f"✅ Moved to: `{r['path']}`")
                elif action == "copy":
                    summary_lines.append(f"✅ Copied to: `{r['path']}`")
                elif action == "read_file":
                    summary_lines.append(f"📄 File contents:\n```\n{r.get('content', '')}\n```")
                elif action == "list_dir":
                    items = r.get("items", [])
                    names = [f"{'📁' if i['is_dir'] else '📄'} {i['name']}" for i in items[:20]]
                    summary_lines.append("📂 Contents:\n" + "\n".join(names))
                elif action == "top_files":
                    files = r.get("files", [])
                    if files:
                        lines = [
                            f"{idx}. {f['path']} ({f['size']} bytes)"
                            for idx, f in enumerate(files, start=1)
                        ]
                        summary_lines.append("Top files by size:\n" + "\n".join(lines))
                    else:
                        summary_lines.append(f"No files found in: `{r.get('path', '')}`")
                elif action == "create_project":
                    files = r.get("files", [])
                    file_lines = [f"- {f['path']} ({f['size']} bytes)" for f in files]
                    method_str = "Dynamically generated via AI" if r.get("used_dynamic") else "Offline template fallback"
                    summary_lines.append(
                        f"Project created: `{r.get('path')}` ({method_str})\n"
                        + "Files verified:\n"
                        + "\n".join(file_lines)
                    )
                elif action == "exists":
                    path = r.get("path", "")
                    if r.get("exists"):
                        kind = "folder" if r.get("is_dir") else "file"
                        summary_lines.append(f"✅ Found {kind}: `{path}`")
                    else:
                        summary_lines.append(f"❌ Not found: `{path}`")
                elif action == "open_url":
                    summary_lines.append(f"🌐 Opened: {r.get('url')}")
                elif action == "open_path":
                    summary_lines.append(f"Opened: `{r.get('path')}`")
                elif action == "edge_search":
                    hits = r.get("results", [])
                    lines = []
                    for idx, hit in enumerate(hits[:5], start=1):
                        title = hit.get("title") or "Untitled"
                        url = hit.get("url") or ""
                        snippet = hit.get("snippet") or ""
                        lines.append(f"{idx}. {title}\n{url}\n{snippet}")
                    result_text = "\n\n".join(lines) if lines else "No search results were returned."
                    summary_lines.append(
                        f"Opened Edge search for: {r.get('query')}\n"
                        f"Search page: {r.get('url')}\n\n"
                        f"Top results:\n{result_text}"
                    )
                elif action == "chrome_search":
                    hits = r.get("results", [])
                    lines = []
                    for idx, hit in enumerate(hits[:5], start=1):
                        title = hit.get("title") or "Untitled"
                        url = hit.get("url") or ""
                        snippet = hit.get("snippet") or ""
                        lines.append(f"{idx}. {title}\n{url}\n{snippet}")
                    result_text = "\n\n".join(lines) if lines else "No search results were returned."
                    summary_lines.append(
                        f"Opened Chrome search for: {r.get('query')}\n"
                        f"Search page: {r.get('url')}\n\n"
                        f"Top results:\n{result_text}"
                    )
                elif action == "web_search":
                    hits = r.get("results", [])
                    summary_lines.append(f"🔍 Found {len(hits)} results for: {r.get('query')}")
                elif action == "launch_app":
                    summary_lines.append(f"🚀 Launched: {r.get('app')}")
                elif action == "reminder":
                    summary_lines.append(f"⏰ Reminder set (id: {r.get('id')})")
                elif action == "coder_write":
                    path = r.get("path")
                    lang = r.get("language", "code")
                    if path:
                        summary_lines.append(f"✅ Generated {lang} source code and saved to `{path}` ({r.get('size', 0)} bytes).")
                    else:
                        summary_lines.append(f"📄 Generated {lang} source code:\n```\n{r.get('code', '')}\n```")
                elif action == "spotify_play":
                    summary_lines.append(f"🎵 Playing: `{r.get('query')}` on Spotify.")
                elif action == "research_web":
                    summary_lines.append(r.get("summary", ""))
                elif action == "vision_analyze":
                    summary_lines.append(r.get("analysis", ""))
                elif action == "whatsapp_send":
                    summary_lines.append(f"✅ WhatsApp message sent to `{r.get('recipient')}` saying: \"{r.get('message_text')}\"")
                elif action == "sync_calendar":
                    provider = r.get("provider", "calendar").title()
                    summary_lines.append(f"✅ Successfully synced {r.get('count', 0)} events from {provider}.")
                elif action == "search_codebase_rag":
                    summary_lines.append(r.get("summary", ""))

            if summary_lines:
                clean = clean.strip() + "\n\n" + "\n".join(summary_lines)

        return clean.strip(), results

    async def process_research_query(self, query: str) -> dict:
        """
        Execute an autonomous web research loop using the ResearchAgentService.
        """
        logger.info(f"Initiating autonomous web research for: {query}")
        try:
            from jarvis.services.research_agent import ResearchAgentService
            agent = ResearchAgentService()
            res = await agent.run_research_loop(query)
            return res
        except Exception as e:
            logger.exception(f"Failed during autonomous web research: {e}")
            return {
                "ok": False,
                "error": str(e),
                "query": query
            }

    async def process_vision_query(self, prompt: str) -> dict:
        """
        Capture the screen and analyze it based on the prompt.
        """
        logger.info(f"Initiating visual screen recognition for prompt: {prompt}")
        try:
            analysis = await self.vision.analyze_screen(prompt)
            return {
                "ok": True,
                "prompt": prompt,
                "analysis": analysis.strip()
            }
        except Exception as e:
            logger.exception(f"Failed during visual screen analysis: {e}")
            return {
                "ok": False,
                "error": str(e),
                "prompt": prompt
            }

    async def process_whatsapp_query(self, recipient: str, message: str) -> dict:
        """
        Send a WhatsApp message to the specified recipient (contact name or phone number).
        """
        logger.info(f"Initiating WhatsApp message to {recipient} with message: {message}")
        try:
            res = await self.automation.send_whatsapp_message(recipient, message)
            return {
                "ok": res.get("ok", False),
                "recipient": recipient,
                "message_text": message,
                "details": res.get("details", ""),
                "error": res.get("error")
            }
        except Exception as e:
            logger.exception(f"Failed during WhatsApp messaging: {e}")
            return {
                "ok": False,
                "error": str(e),
                "recipient": recipient,
                "message_text": message
            }

    async def process_calendar_sync_query(
        self, session: AsyncSession, profile_id: str, provider: str
    ) -> dict:
        """
        Retrieve calendar token from settings, decrypt it, and sync the appropriate
        calendar provider (google or outlook) into the local database.
        """
        logger.info(f"Initiating calendar sync for provider: {provider}")
        token_key = f"{provider}_calendar_token"
        try:
            from jarvis.core.security import decrypt_secret
            row = await session.execute(
                select(Setting).where(
                    Setting.profile_id == profile_id,
                    Setting.key == token_key,
                )
            )
            setting = row.scalar_one_or_none()
            if not setting:
                return {
                    "ok": False,
                    "provider": provider,
                    "error": (
                        f"{provider.title()} Calendar token is missing. "
                        f"Please save your {token_key} in Settings first."
                    ),
                }
            if setting.is_secret and setting.value_encrypted:
                token = decrypt_secret(setting.value_encrypted)
            else:
                token = setting.value_plain or ""
            if not token:
                return {
                    "ok": False,
                    "provider": provider,
                    "error": f"The {token_key} stored in Settings is empty.",
                }
            cal_service = ExternalCalendarService()
            if provider == "outlook":
                count = await cal_service.sync_outlook_calendar(session, profile_id, token)
            else:
                count = await cal_service.sync_google_calendar(session, profile_id, token)
            return {"ok": True, "provider": provider, "count": count}
        except Exception as e:
            logger.exception(f"Failed during calendar sync ({provider}): {e}")
            return {"ok": False, "provider": provider, "error": str(e)}

    async def process_coderag_query(self, session: AsyncSession, query: str) -> dict:
        """
        Perform codebase search for code snippets and format them for display.
        """
        logger.info(f"Initiating codebase RAG search for query: {query}")
        try:
            from jarvis.services.indexer import CodebaseIndexerService
            indexer = CodebaseIndexerService()
            hits = await indexer.search_codebase(session, query, top_k=5)
            if not hits:
                return {
                    "ok": True,
                    "action": "search_codebase_rag",
                    "hits": [],
                    "summary": "No matching code snippets found in the workspace, sir."
                }
            
            summary_lines = ["Here are the most relevant codebase snippets I found:"]
            for idx, hit in enumerate(hits, 1):
                f_path = hit["file_path"]
                try:
                    rel_path = Path(f_path).relative_to(indexer.workspace)
                    path_str = f"workspace://{rel_path.as_posix()}"
                except Exception:
                    path_str = f_path
                summary_lines.append(f"\n**{idx}. {path_str}** (Relevance: {hit['similarity']:.2f})")
                summary_lines.append(f"```python\n{hit['content']}\n```")
            
            summary = "\n".join(summary_lines)
            return {
                "ok": True,
                "action": "search_codebase_rag",
                "hits": hits,
                "summary": summary
            }
        except Exception as e:
            logger.exception("Error in process_coderag_query: %s", e)
            return {"ok": False, "action": "search_codebase_rag", "error": str(e)}
