# Start JARVIS Desktop (Vite + Tauri dev)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Desktop = Join-Path $Root "apps\desktop"

if (-not (Test-Path (Join-Path $Desktop "node_modules"))) {
    Set-Location $Desktop
    npm install
}

Set-Location $Desktop
npm run tauri dev
