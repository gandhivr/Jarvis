# Project Dependency Graph - JARVIS

Visual and textual mapping of internal component relationships and directory linkages in JARVIS.

---

## 1. Internal Dependency Diagram

```mermaid
graph TD
    UI[Tauri/React UI] -->|REST / WebSocket| API[FastAPI Entrypoint: main.py]
    API -->|Orchestrator| ORCH[orchestrator.py]
    ORCH -->|Actions Routing| SERV[Services Engine]
    
    subgraph SERV [Services Engine]
        LLM[llm.py]
        AUTO[automation.py]
        CODER[coder.py]
        CAL[external_calendar.py]
    end

    AUTO -->|Design System Search| DS[skills/ui-ux-pro-max/scripts/search.py]
    CODER -->|Design System Search| DS
    
    API -->|Data Store| DB[(SQLite: jarvis.db)]
    CAL -->|Sync Events| DB
```

---

## 2. Textual Dependency Links

* **Tauri Desktop Client**:
  - Dependencies: React frontend source code, Vite build output.
  - Controls: Python FastAPI background process (spawns and terminates it).
* **FastAPI Backend Core (`jarvis/main.py`)**:
  - Dependencies: FastAPI modules, SQLAlchemy session controls.
  - Links: SQLite DB configuration.
* **Orchestrator Service (`jarvis/services/orchestrator.py`)**:
  - Dependencies: [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py), [`llm.py`](file:///d:/jarvis/services/api/jarvis/services/llm.py).
* **Universal Coder (`jarvis/services/coder.py`)**:
  - Dependencies: [`llm.py`](file:///d:/jarvis/services/api/jarvis/services/llm.py), [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py) (to write output).
  - External Calls: Subprocess calls to `skills/ui-ux-pro-max/scripts/search.py`.
