# JARVIS Project Structure

```
jarvis/
├── apps/
│   └── desktop/                 # Tauri 2 + React + TypeScript
│       ├── src/
│       │   ├── components/      # HUD UI components
│       │   ├── hooks/           # Voice, WebSocket
│       │   ├── lib/             # API client
│       │   ├── store/           # Zustand state
│       │   └── styles/          # Tailwind + HUD theme
│       └── src-tauri/           # Rust shell, API sidecar spawn
├── services/
│   └── api/                     # Python FastAPI core
│       ├── jarvis/
│       │   ├── api/
│       │   │   ├── routes/      # REST + WebSocket handlers
│       │   │   ├── deps.py      # Auth middleware
│       │   │   └── schemas.py   # Pydantic models
│       │   ├── core/            # Config, logging, security
│       │   ├── db/              # SQLAlchemy models, schema.sql
│       │   ├── plugins/         # Plugin manager
│       │   └── services/        # Domain services (SOLID)
│       │       ├── llm.py
│       │       ├── voice.py
│       │       ├── memory.py
│       │       ├── orchestrator.py
│       │       ├── automation.py
│       │       ├── productivity.py
│       │       ├── vision.py
│       │       └── ...
│       └── requirements.txt
├── plugins/
│   └── example_plugin/          # Reference plugin
├── scripts/
│   ├── install-all.ps1
│   ├── start-api.ps1
│   └── start-desktop.ps1
└── docs/
    ├── ARCHITECTURE.md
    ├── API.md
    ├── INSTALLATION.md
    └── DEPLOYMENT.md
```

## Layer Responsibilities

| Layer | Responsibility |
|-------|----------------|
| `apps/desktop` | UX, voice capture, settings UI, Tauri lifecycle |
| `services/api` | Business logic, AI, persistence, plugins |
| `plugins/` | Optional extensions |
| `docs/` | Architecture, API, ops guides |
