# JARVIS Installation Guide (Windows)

## Prerequisites

| Component | Version | Purpose |
|-----------|---------|---------|
| Windows | 10/11 | Host OS |
| Node.js | 20+ | Desktop UI build |
| Rust | 1.77+ | Tauri shell |
| Python | 3.11+ | Core API |
| Ollama | Latest | Local LLM |
| Tesseract | 5+ | OCR (optional) |
| Visual Studio Build Tools | Latest | Rust/Tauri on Windows |

### Recommended

- **OpenAI API key** — cloud LLM when online
- **Microphone** — voice input and "Hey Jarvis"
- **NVIDIA GPU** — faster Whisper (CPU works with `base` model)

## Quick Install

```powershell
cd d:\jarvis
.\scripts\install-all.ps1
```

## Manual Setup

### 1. Python API

```powershell
cd d:\jarvis\services\api
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Optional browser automation:

```powershell
playwright install chromium
```

### 2. Ollama

```powershell
# Install from https://ollama.com then:
ollama pull llama3.2
```

### 3. Tesseract (OCR)

Download installer: https://github.com/UB-Mannheim/tesseract/wiki

Add to PATH or set:

```powershell
$env:TESSDATA_PREFIX = "C:\Program Files\Tesseract-OCR\tessdata"
```

### 4. Desktop UI

```powershell
cd d:\jarvis\apps\desktop
npm install
```

### 5. Tauri / Rust

```powershell
rustup update stable
cargo install tauri-cli --version "^2.0.0" --locked
```

## Running in Development

**Terminal 1 — API:**

```powershell
d:\jarvis\scripts\start-api.ps1
```

On first run, copy the API key from:

`%APPDATA%\Jarvis\.api_key`

**Terminal 2 — Desktop:**

```powershell
d:\jarvis\scripts\start-desktop.ps1
```

Paste the API key in **Settings → Local API Key → Save**.

## Environment Variables

Copy `services/api/.env.example` to `services/api/.env`:

| Variable | Description |
|----------|-------------|
| `JARVIS_OPENAI_API_KEY` | OpenAI key |
| `JARVIS_OLLAMA_MODEL` | Default Ollama model |
| `JARVIS_OFFLINE_MODE` | `true` disables web tools |
| `JARVIS_WHISPER_MODEL` | `tiny`, `base`, `small`, etc. |

## Plugins

Copy plugin folders to:

`%APPDATA%\Jarvis\plugins\<name>\plugin.py`

Reload via Settings or `POST /api/v1/plugins/reload`.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| API connection refused | Start `start-api.ps1`, check port 8765 |
| 401 Unauthorized | Set API key in desktop Settings |
| Ollama unavailable | Run `ollama serve`, pull model |
| Whisper slow | Use `JARVIS_WHISPER_MODEL=tiny` |
| OCR empty | Install Tesseract, verify PATH |
| Tauri build fails | Install VS Build Tools + WebView2 |
