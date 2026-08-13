# JARVIS Build & Deployment Guide

## Development Build

```powershell
# API only
cd d:\jarvis\services\api
.\.venv\Scripts\python -m jarvis.main

# Desktop dev (hot reload)
cd d:\jarvis\apps\desktop
npm run tauri dev
```

## Production Build

### 1. Build frontend

```powershell
cd d:\jarvis\apps\desktop
npm run build
```

### 2. Build Tauri installer

```powershell
cd d:\jarvis\apps\desktop
npm run tauri build
```

Output:

- `apps/desktop/src-tauri/target/release/bundle/msi/` — Windows installer
- `apps/desktop/src-tauri/target/release/jarvis-desktop.exe` — binary

### 3. Bundle Python API

For distribution, package the API with PyInstaller or embed Python:

```powershell
cd d:\jarvis\services\api
.\.venv\Scripts\pip install pyinstaller
.\.venv\Scripts\pyinstaller --onefile --name jarvis-api `
  --hidden-import=uvicorn.logging `
  --collect-all faster_whisper `
  -m jarvis.main
```

Place `jarvis-api.exe` beside the Tauri binary and update `src-tauri/src/lib.rs` to spawn the bundled executable instead of `python -m uvicorn`.

## Auto-Update

JARVIS checks GitHub releases via `GET /api/v1/updates/check`.

Production flow:

1. Publish release with signed MSI/NSIS on GitHub
2. Tauri updater plugin validates signature (configure in `tauri.conf.json`)
3. Desktop prompts user → download → restart

To enable Tauri updater, add to `tauri.conf.json`:

```json
"plugins": {
  "updater": {
    "active": true,
    "endpoints": ["https://releases.jarvis.ai/{{target}}/{{arch}}/{{current_version}}"],
    "pubkey": "<YOUR_UPDATER_SIGNATURE_PUBKEY>"
  }
}
```

## Security Checklist

- [ ] API binds to `127.0.0.1` only
- [ ] Rotate local API key after install
- [ ] Store OpenAI key in encrypted settings, not `.env` in production
- [ ] Enable Windows code signing for MSI
- [ ] Restrict plugin directory permissions
- [ ] CSP configured in `tauri.conf.json`

## CI/CD (GitHub Actions outline)

```yaml
jobs:
  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20 }
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - uses: dtolnay/rust-toolchain@stable
      - run: .\scripts\install-all.ps1
      - run: cd apps/desktop && npm run tauri build
      - uses: actions/upload-artifact@v4
        with:
          name: jarvis-windows
          path: apps/desktop/src-tauri/target/release/bundle/
```

## Data Locations

| Path | Content |
|------|---------|
| `%APPDATA%\Jarvis\jarvis.db` | SQLite database |
| `%APPDATA%\Jarvis\.api_key` | Local API authentication |
| `%APPDATA%\Jarvis\plugins\` | User plugins |
| `%APPDATA%\Jarvis\logs\` | Application logs |

## Offline Deployment

Set `JARVIS_OFFLINE_MODE=true` and ensure Ollama + Whisper models are pre-cached on the machine. Disable Playwright and web search in air-gapped environments.
