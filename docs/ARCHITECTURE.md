# JARVIS System Architecture

## Overview

JARVIS is a modular desktop AI assistant for Windows composed of three primary layers:

1. **Desktop Shell (Tauri + React)** — UI, voice capture, settings, system tray, auto-update hooks
2. **Core API (Python FastAPI)** — AI orchestration, memory, plugins, automation, persistence
3. **External Providers** — Ollama, OpenAI, Whisper, system APIs

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Desktop["Desktop Layer (Tauri + React)"]
        UI[JARVIS HUD UI]
        Voice[Voice / Wake Word Client]
        Settings[Settings & Profiles]
        Tray[System Tray]
    end

    subgraph Bridge["IPC Bridge"]
        HTTP[HTTP/WebSocket to localhost]
        TauriCmd[Tauri Native Commands]
    end

    subgraph Core["Core API (Python FastAPI)"]
        Router[API Router]
        Orchestrator[Conversation Orchestrator]
        Memory[Long-term Memory Service]
        PluginMgr[Plugin Manager]
        TaskQueue[Background Task Queue]
    end

    subgraph Services["Domain Services"]
        STT[Whisper STT]
        TTS[TTS Engine]
        LLM[LLM Router - Ollama / OpenAI]
        Apps[Application Control]
        Files[File Management]
        Browser[Browser Automation]
        Search[Internet Search]
        Cal[Calendar & Reminders]
        Notes[Notes]
        Monitor[System Monitor]
        Vision[Screenshot / OCR / PDF]
    end

    subgraph Data["Persistence"]
        SQLite[(SQLite + SQLCipher)]
        Vault[Encrypted Secrets Vault]
    end

    subgraph External["External"]
        Ollama[Ollama]
        OpenAI[OpenAI API]
        OS[Windows OS]
        Web[Web / Playwright]
    end

    UI --> HTTP
    Voice --> HTTP
    Settings --> HTTP
    Tray --> TauriCmd
    HTTP --> Router
    TauriCmd --> OS
    Router --> Orchestrator
    Orchestrator --> Memory
    Orchestrator --> PluginMgr
    Orchestrator --> LLM
    PluginMgr --> Services
    Memory --> SQLite
    Router --> Services
    LLM --> Ollama
    LLM --> OpenAI
    STT --> Whisper[Whisper Model]
    Apps --> OS
    Files --> OS
    Browser --> Web
    Vision --> OS
    Settings --> Vault
```

## Communication

| Channel | Protocol | Purpose |
|---------|----------|---------|
| UI ↔ API | REST + WebSocket | Chat, streaming, events |
| Tauri ↔ OS | Rust commands | Window, spawn Python, native dialogs |
| API ↔ DB | SQLAlchemy async | CRUD, migrations |
| Plugins | Python entry points | Extensibility |

## Security Model

- API binds to `127.0.0.1` only by default
- API key for local requests (generated on first run)
- Secrets stored in encrypted SQLite column (Fernet + machine-derived salt)
- SQLCipher optional for full DB encryption at rest
- Plugin sandbox: plugins declare capabilities; manager enforces allowlist

## Offline Mode

When offline, JARVIS routes LLM calls to Ollama only, disables web search/browser, and queues sync operations. UI shows connectivity badge.

## Module Boundaries (SOLID)

- **Handlers (routes)** — HTTP only, no business logic
- **Services** — single responsibility per domain
- **Repositories** — database access
- **Orchestrator** — composes services for conversations
- **Plugins** — implement `JarvisPlugin` protocol

## Deployment Topology

```
jarvis.exe (Tauri)
  ├── spawns: python -m jarvis (sidecar on port 8765)
  └── embeds: React static assets

%APPDATA%/Jarvis/
  ├── jarvis.db
  ├── logs/
  ├── plugins/
  └── models/ (optional Whisper cache)
```
