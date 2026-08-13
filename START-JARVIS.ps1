# One-click JARVIS launcher for Windows
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

Write-Host "Starting JARVIS..." -ForegroundColor Cyan

# 1. API
$apiDir = Join-Path $Root "services\api"
if (-not (Test-Path (Join-Path $apiDir ".venv"))) {
    python -m venv (Join-Path $apiDir ".venv")
    & (Join-Path $apiDir ".venv\Scripts\pip.exe") install -q -r (Join-Path $apiDir "requirements.txt")
}

$apiRunning = $false
try {
    $null = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/v1/health" -TimeoutSec 2
    $apiRunning = $true
    Write-Host "[OK] API already running" -ForegroundColor Green
} catch {}

if (-not $apiRunning) {
    $logDir = Join-Path $env:APPDATA "Jarvis\logs"
    if (-not (Test-Path $logDir)) {
        New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    }
    $logFileOut = Join-Path $logDir "uvicorn.stdout.log"
    $logFileErr = Join-Path $logDir "uvicorn.stderr.log"
    Start-Process -FilePath (Join-Path $apiDir ".venv\Scripts\python.exe") `
        -ArgumentList "-m", "uvicorn", "jarvis.main:app", "--host", "127.0.0.1", "--port", "8765" `
        -WorkingDirectory $apiDir -WindowStyle Hidden -RedirectStandardOutput $logFileOut -RedirectStandardError $logFileErr
    Start-Sleep 4
    Write-Host "[OK] API started" -ForegroundColor Green
}

# 2. Sync API key for the UI
& (Join-Path $Root "scripts\sync-api-key.ps1")

# 3. Desktop UI
$desktop = Join-Path $Root "apps\desktop"
if (-not (Test-Path (Join-Path $desktop "node_modules"))) {
    Set-Location $desktop
    npm install
}

$uiRunning = $false
try {
    $null = Invoke-WebRequest -Uri "http://localhost:1420" -TimeoutSec 2 -UseBasicParsing
    $uiRunning = $true
    Write-Host "[OK] UI already running" -ForegroundColor Green
} catch {}

if (-not $uiRunning) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$desktop'; npm run tauri dev"
    Start-Sleep 5
    Write-Host "[OK] UI starting in new window" -ForegroundColor Green
}

Start-Process "http://localhost:1420"

Write-Host ""
Write-Host "JARVIS is ready at http://localhost:1420" -ForegroundColor Cyan
Write-Host "For AI chat, install Ollama from https://ollama.com then run: ollama pull llama3.2" -ForegroundColor Yellow
