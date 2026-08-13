<div align="center">

```
      ██╗  █████╗  ██████╗  ██╗   ██╗ ██╗ ███████╗
      ██║ ██╔══██╗ ██╔══██╗ ██║   ██║ ██║ ██╔════╝
      ██║ ███████║ ██████╔╝ ██║   ██║ ██║ ███████╗
 ██   ██║ ██╔══██║ ██╔══██╗ ╚██╗ ██╔╝ ██║ ╚════██║
 ╚█████╔╝ ██║  ██║ ██║  ██║  ╚████╔╝  ██║ ███████║
  ╚════╝  ╚═╝  ╚═╝ ╚═╝  ╚═╝   ╚═══╝   ╚═╝ ╚══════╝
```

### ⚡ JUST A RATHER VERY INTELLIGENT SYSTEM ⚡
*The Ultimate Local-First Autonomous Desktop AI Co-Pilot for Windows*

---

[![JARVIS Version](https://img.shields.io/badge/JARVIS-v2.0_HUD-00E5FF?style=for-the-badge&logo=electron&logoColor=black)](https://github.com/)
[![Platform](https://img.shields.io/badge/Platform-Windows_10_%2F_11-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://microsoft.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Tauri](https://img.shields.io/badge/Tauri-2.0-FFC131?style=for-the-badge&logo=tauri&logoColor=black)](https://tauri.app)
[![React](https://img.shields.io/badge/React-18.0-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-000000?style=for-the-badge&logo=ollama&logoColor=white)](https://ollama.com)
[![License](https://img.shields.io/badge/License-MIT-00E676?style=for-the-badge)](LICENSE)

<br/>

[ 📖 Overview ](#-overview) • [ ⚡ Features ](#-key-features) • [ 🚀 Start Guide ](#-start-guide) • [ 🏗️ Architecture ](#%EF%B8%8F-system-architecture) • [ 📁 Structure ](#-project-structure) • [ ⌨️ Shortcuts ](#%EF%B8%8F-keyboard-shortcuts) • [ ❓ FAQ ](#-troubleshooting--faq)

<br/>

---

</div>

## 📖 Overview

> [!NOTE]
> **JARVIS** (Just A Rather Very Intelligent System) is a production-grade, local-first Windows AI Assistant inspired by Iron Man. It blends a sci-fi HUD desktop interface with high-performance Python FastAPI services, offline LLM orchestration, hands-free voice control, and deep OS automation.

Designed from the ground up for maximum **privacy, speed, and intelligence**, JARVIS operates **100% offline** using Ollama and local Faster-Whisper engines, while seamlessly connecting to cloud LLMs (OpenAI GPT-4o) when online access is available.

---

## ⚡ Key Features

<table>
  <tr>
    <td width="50%">
      <h3 align="center">🎙️ Voice & Speech Engine</h3>
      <ul>
        <li><b>Hands-Free Wake Word:</b> Always listening for <code>"Hey Jarvis"</code>.</li>
        <li><b>Local Whisper STT:</b> Fast, GPU/CPU powered speech recognition.</li>
        <li><b>Natural Edge TTS:</b> Expressive, fluid voice responses.</li>
        <li><b>Real-time Audio Visualizer:</b> Dynamic HUD wave animation.</li>
      </ul>
    </td>
    <td width="50%">
      <h3 align="center">🧠 AI & Model Orchestration</h3>
      <ul>
        <li><b>Local LLM Support:</b> Powered by <b>Ollama</b> (Llama 3.2, Mistral, Qwen).</li>
        <li><b>Cloud LLM Support:</b> Seamless integration with <b>OpenAI GPT-4o</b>.</li>
        <li><b>Smart Auto-Routing:</b> Offline fallback & context management.</li>
        <li><b>Long-Term Memory:</b> Remembers users, conversations & notes.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <h3 align="center">🛠️ System & Task Automation</h3>
      <ul>
        <li><b>Application Control:</b> Launch, monitor, & terminate Windows apps.</li>
        <li><b>File System Ops:</b> Search, create, edit, & index local files.</li>
        <li><b>Web Automation:</b> Playwright automated browsing & research.</li>
        <li><b>OCR & Screenshot:</b> Screen text extraction via Tesseract.</li>
      </ul>
    </td>
    <td width="50%">
      <h3 align="center">🎨 Sci-Fi HUD Desktop UI</h3>
      <ul>
        <li><b>Tauri 2 + React 18:</b> Lightning-fast native Windows shell.</li>
        <li><b>Cyberpunk Dark Theme:</b> Neon glow widgets & telemetry cards.</li>
        <li><b>Plugin Ecosystem:</b> Dynamic Python extension architecture.</li>
        <li><b>Zero-Knowledge Vault:</b> Machine-encrypted SQLite database.</li>
      </ul>
    </td>
  </tr>
</table>

---

## 🚀 Start Guide

> [!IMPORTANT]
> Follow this step-by-step guide to install, configure, and launch JARVIS on your machine.

### 📋 Prerequisites Checklist

Ensure your Windows system satisfies the following setup dependencies:

| Tool | Recommended Version | Purpose | Download |
| :--- | :---: | :--- | :---: |
| **Windows OS** | 10 / 11 (64-bit) | Host OS | — |
| **Python** | `3.11.x` | Core FastAPI Backend & AI Services | [Download](https://python.org) |
| **Node.js** | `20.x` or higher | React Desktop Frontend | [Download](https://nodejs.org) |
| **Rust Compiler** | `1.77+` | Tauri Native Executable Shell | [Download](https://rustup.rs) |
| **Ollama** | Latest | Offline Local LLM Host | [Download](https://ollama.com) |
| **VS Build Tools** | 2022 (C++) | Tauri Compilation Dependencies | [Download](https://visualstudio.microsoft.com) |

---

### ⚡ Method 1: One-Click Quick Start (Recommended)

If you already have prerequisites installed, launch the entire system using the PowerShell runner:

```powershell
# 1. Open PowerShell and navigate to the project directory
cd d:\jarvis

# 2. Run the one-click system launcher
.\START-JARVIS.ps1
```

```
┌──────────────────────────────────────────────────────────┐
│  JARVIS LAUNCHER SYSTEM v2.0                             │
├──────────────────────────────────────────────────────────┤
│  [✓] Checking Python virtual environment... Done         │
│  [✓] Starting FastAPI Backend on http://127.0.0.1:8765   │
│  [✓] Synchronizing encryption API Keys... Done           │
│  [✓] Compiling Tauri React Desktop HUD UI... Done        │
│  [✓] Launching Desktop Window at http://localhost:1420   │
└──────────────────────────────────────────────────────────┘
```

---

### 🛠️ Method 2: Manual Step-by-Step Installation

#### Step 1 ── Clone Repository

```powershell
git clone https://github.com/your-username/jarvis.git d:\jarvis
cd d:\jarvis
```

#### Step 2 ── Install All Project Dependencies

Run the automated dependency script:

```powershell
.\scripts\install-all.ps1
```

*Or manually set up both layers:*

```powershell
# Setup Python Backend API
cd services\api
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
cd ..\..

# Setup Desktop React UI
cd apps\desktop
npm install
cd ..\..
```

#### Step 3 ── Download Local AI Model (Ollama)

To enable offline intelligence, launch Ollama and pull your model:

```powershell
ollama pull llama3.2
```

#### Step 4 ── Start Backend API Server

In **Terminal 1**, run:

```powershell
.\scripts\start-api.ps1
```
*API runs at `http://127.0.0.1:8765`. Your local key is generated at `%APPDATA%\Jarvis\.api_key`.*

#### Step 5 ── Start HUD Desktop Application

In **Terminal 2**, run:

```powershell
.\scripts\start-desktop.ps1
```
*The Tauri HUD desktop interface will compile and pop up on screen.*

#### Step 6 ── Synchronize API Key

To authorize the UI with the backend API:

```powershell
.\scripts\sync-api-key.ps1
```
*Or paste your key manually in **JARVIS HUD Settings → Local API Key**.*

---

## 🏗️ System Architecture

JARVIS uses a modular 3-tier architecture separating native UI, core API orchestration, and specialized domain services.

```mermaid
flowchart TD
    subgraph Client["🖥️ NATIVE DESKTOP SHELL (Tauri 2 + React 18)"]
        HUD["🌌 Futuristic HUD UI"]
        VoiceClient["🎙️ Wake Word & STT Hook"]
        SettingsUI["⚙️ Settings & System Tray"]
    end

    subgraph Bridge["🔗 IPC & WEBSOCKET BRIDGE"]
        REST["HTTP REST (127.0.0.1:8765)"]
        WS["WebSocket Event Stream"]
    end

    subgraph Core["🧠 FASTAPI CORE BACKEND"]
        Orchestrator["⚡ Conversation Orchestrator"]
        MemoryEngine["💾 Long-term Memory Service"]
        PluginManager["🔌 Dynamic Plugin Sandbox"]
    end

    subgraph Services["⚙️ DOMAIN SERVICES LAYER"]
        LLMRouter{"🤖 LLM Router"}
        OllamaLocal["💻 Ollama (Llama 3.2)"]
        OpenAICloud["☁️ OpenAI (GPT-4o)"]
        SpeechSTT["🗣️ Faster-Whisper STT"]
        SpeechTTS["🔊 Edge Speech Synthesis"]
        SysControl["🖥️ Windows OS Automation"]
        BrowserAuto["🌐 Playwright Browser"]
        VisionOCR["👁️ Screenshot & Tesseract OCR"]
    end

    subgraph Storage["🔒 SECURE ENCRYPTED STORAGE"]
        DB[("🗄️ SQLite + SQLCipher DB")]
        Vault["🔑 Fernet Secrets Vault"]
    end

    HUD --> REST
    VoiceClient --> WS
    SettingsUI --> REST
    REST --> Orchestrator
    WS --> Orchestrator
    Orchestrator --> MemoryEngine
    Orchestrator --> PluginManager
    Orchestrator --> LLMRouter
    LLMRouter -->|Offline| OllamaLocal
    LLMRouter -->|Online| OpenAICloud
    PluginManager --> SysControl
    PluginManager --> BrowserAuto
    PluginManager --> VisionOCR
    MemoryEngine --> DB
    SettingsUI --> Vault
```

---

## 📁 Project Structure

```
d:\jarvis\
├── 📁 apps/
│   └── 📁 desktop/                 # Tauri 2 + React 18 + TypeScript Frontend
│       ├── 📁 src/
│       │   ├── 📁 components/      # Sci-Fi HUD Widgets, Audio Waveforms, Panels
│       │   ├── 📁 hooks/           # Voice Activation & WebSocket listeners
│       │   ├── 📁 store/           # Zustand state management
│       │   └── 📁 styles/          # Neon HUD Dark Palette & Tailwind CSS
│       └── 📁 src-tauri/           # Rust native window shell & launcher
├── 📁 services/
│   └── 📁 api/                     # Core Python FastAPI Backend
│       ├── 📁 jarvis/
│       │   ├── 📁 api/             # REST Endpoints & WebSocket Handlers
│       │   ├── 📁 core/            # Security, Auth, Logging, Encryption
│       │   ├── 📁 db/              # SQLAlchemy Models & SQLite Schemas
│       │   ├── 📁 plugins/         # Plugin loader & execution sandbox
│       │   └── 📁 services/        # LLM, Voice, Automation, Memory, Vision
│       └── requirements.txt        # Python backend dependencies
├── 📁 plugins/                     # Custom user Python plugins
├── 📁 scripts/                     # One-click PowerShell launchers & utility scripts
│   ├── START-JARVIS.ps1            # Master system launcher
│   ├── install-all.ps1             # Full setup automation
│   ├── start-api.ps1               # Backend starter
│   ├── start-desktop.ps1           # Frontend HUD starter
│   └── sync-api-key.ps1            # API key synchronization
├── 📁 docs/                        # Technical Specifications
│   ├── ARCHITECTURE.md             # In-depth architectural blueprint
│   ├── API.md                      # Complete OpenAPI / REST specification
│   ├── INSTALLATION.md             # Detailed installation guide
│   └── DEPLOYMENT.md               # Production build & installer guide
├── AGENTS.md                       # Internal multi-agent development framework
├── STRUCTURE.md                    # File layout specification
└── README.md                       # Master Repository Documentation
```

---

## ⌨️ Keyboard Shortcuts

Customize and trigger core commands instantly from anywhere in Windows:

| Shortcut | Action | Scope |
| :--- | :--- | :--- |
| <kbd>Ctrl</kbd> + <kbd>Space</kbd> | Toggle JARVIS Voice Input / Wake Word | Global |
| <kbd>Alt</kbd> + <kbd>J</kbd> | Focus / Bring HUD to Front | Global |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | Capture Screenshot for Vision Analysis | Desktop HUD |
| <kbd>Esc</kbd> | Mute Speech Output / Cancel Command | Desktop HUD |

---

## ⚙️ Configuration & Environment

Environment variables can be customized in `services/api/.env`:

| Key | Default | Description |
| :--- | :---: | :--- |
| `JARVIS_PORT` | `8765` | Local FastAPI Backend port |
| `JARVIS_HOST` | `127.0.0.1` | Network interface binding (Localhost only) |
| `JARVIS_OPENAI_API_KEY` | *None* | OpenAI API Key for cloud GPT-4o access |
| `JARVIS_OLLAMA_MODEL` | `llama3.2` | Default offline model in Ollama |
| `JARVIS_OFFLINE_MODE` | `false` | Disable all external web requests when set to `true` |
| `JARVIS_WHISPER_MODEL` | `base` | Speech recognition model size (`tiny`/`base`/`small`) |
| `TESSDATA_PREFIX` | *System* | Path to Tesseract OCR language files |

---

## ❓ Troubleshooting & FAQ

<details>
<summary><b>1. API server fails to launch or throws port error</b></summary>
<br>

> Ensure port `8765` is free. Run `netstat -ano | findstr 8765` in PowerShell to see if a process is holding the port. Kill the process or restart your PC.
</details>

<details>
<summary><b>2. Desktop HUD displays "401 Unauthorized"</b></summary>
<br>

> Run `.\scripts\sync-api-key.ps1` to sync the key file at `%APPDATA%\Jarvis\.api_key` directly into your UI configuration settings.
</details>

<details>
<summary><b>3. Ollama local model is slow or unresponsive</b></summary>
<br>

> Test Ollama status by running `ollama run llama3.2` in terminal. Ensure your system has sufficient RAM/VRAM allocated. You can switch to a smaller model such as `qwen2:1.5b`.
</details>

<details>
<summary><b>4. Microphone wake word "Hey Jarvis" is not responding</b></summary>
<br>

> Check Windows Microphone Privacy Settings to ensure apps have permission to access your microphone. Verify audio input level in JARVIS HUD Settings.
</details>

---

## 🤝 Contributing & Extension

We welcome community contributions! You can extend JARVIS by writing custom Python plugins in the `plugins/` directory.

1. Fork the Repository.
2. Create your Feature Branch (`git checkout -b feature/CoolPlugin`).
3. Commit your Changes (`git commit -m 'Add CoolPlugin'`).
4. Push to the Branch (`git push origin feature/CoolPlugin`).
5. Open a Pull Request.

Please refer to [`AGENTS.md`](AGENTS.md) to understand our multi-agent coding standards.

---

## 📄 License

This project is open-source software licensed under the **MIT License**. See `LICENSE` for details.

---

<div align="center">

**Made with ❤️ for AI Enthusiasts & Power Users.**  
*“Jarvis, launch protocol...”*

</div>
