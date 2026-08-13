# Full JARVIS installation script for Windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "=== JARVIS Installer ===" -ForegroundColor Cyan

# Python API
$ApiDir = Join-Path $Root "services\api"
python -m venv (Join-Path $ApiDir ".venv")
& (Join-Path $ApiDir ".venv\Scripts\pip.exe") install -r (Join-Path $ApiDir "requirements.txt")
Write-Host "[OK] Python API dependencies" -ForegroundColor Green

# Playwright browsers (optional)
$installPlaywright = Read-Host "Install Playwright Chromium for browser automation? (y/N)"
if ($installPlaywright -eq "y") {
    & (Join-Path $ApiDir ".venv\Scripts\playwright.exe") install chromium
}

# Desktop
$Desktop = Join-Path $Root "apps\desktop"
Set-Location $Desktop
npm install
Write-Host "[OK] Desktop dependencies" -ForegroundColor Green

# Copy example plugin to AppData
$pluginsDest = Join-Path $env:APPDATA "Jarvis\plugins\example"
$pluginsSrc = Join-Path $Root "plugins\example_plugin"
New-Item -ItemType Directory -Force -Path $pluginsDest | Out-Null
Copy-Item -Path (Join-Path $pluginsSrc "*") -Destination $pluginsDest -Recurse -Force
Write-Host "[OK] Example plugin installed to $pluginsDest" -ForegroundColor Green

Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Install Ollama: https://ollama.com  then: ollama pull llama3.2"
Write-Host "  2. Install Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki"
Write-Host "  3. Run API:  .\scripts\start-api.ps1"
Write-Host "  4. Copy API key from %APPDATA%\Jarvis\.api_key into Settings"
Write-Host "  5. Run UI:   .\scripts\start-desktop.ps1"
