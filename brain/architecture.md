# Project Architecture - JARVIS

Detailed architectural documentation for the JARVIS project.

---

## 1. High-Level Architecture

JARVIS consists of a frontend desktop shell and a core backend server. The backend runs as a Python FastAPI application, which is managed as a sidecar process by the Tauri client in production.

```
+--------------------------------------------------------+
|                      Desktop UI                        |
|   (React 18 + TypeScript + Vite + Tailwind + Tauri)     |
+--------------------------------------------------------+
                           |
            REST APIs / WebSocket Channels
                           |
+--------------------------------------------------------+
|                   FastAPI Backend                      |
|           (FastAPI, Uvicorn, SQLite, DB)               |
+--------------------------------------------------------+
```

---

## 2. Component Directory

### Frontend Client (`apps/desktop/`)
- **Tauri Config** ([tauri.conf.json](file:///d:/jarvis/apps/desktop/src-tauri/tauri.conf.json)): Governs system integration, app resizing, and Content Security Policy (CSP) configurations.
- **Vite Configuration**: Bundles the client app.
- **Main React Core**: Runs the voice engine, chat terminal interface, settings console, and system dashboard.

### Core Backend API (`services/api/`)
- **Main Entrypoint** (`jarvis/main.py`): Boots up the FastAPI app and configures SQLite connection.
- **Database Layer** (`jarvis/db.py`): SQLite backend configured with WAL mode for simultaneous reads and writes.
- **Services Engine** (`jarvis/services/`):
  - [`llm.py`](file:///d:/jarvis/services/api/jarvis/services/llm.py): Contains LLM providers configuration, comma-separated key rotation, and classification routing.
  - [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py): Handles folder creation, custom code project parsing, screenshotting, OCR, and browser integration.
  - [`coder.py`](file:///d:/jarvis/services/api/jarvis/services/coder.py): Core code-writing engine. Links design systems and syntax verifications.
  - [`external_calendar.py`](file:///d:/jarvis/services/api/jarvis/services/external_calendar.py): Coordinates synchronization flows with Google and Microsoft Graph APIs.
  - [`orchestrator.py`](file:///d:/jarvis/services/api/jarvis/services/orchestrator.py): Evaluates user messages, matches intent, parses action tags, and executes services.

---

## 3. Storage Architecture

- **SQLite Database**: Stored locally at `%APPDATA%\Jarvis\jarvis.db`. Tracks system settings, active tasks, reminders, chat history, and cached calendar elements.
- **Browser Profile**: Playwright browser data cached at `%APPDATA%\Jarvis\browser_profile` to maintain active session states.
- **Local API Keys**: Stored in a raw file at `%APPDATA%\Jarvis\.api_key` or in environment files (`.env`).
