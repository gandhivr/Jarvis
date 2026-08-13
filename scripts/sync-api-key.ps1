# Copy API key from AppData into desktop .env.local for dev
$ErrorActionPreference = "Stop"
$keyFile = Join-Path $env:APPDATA "Jarvis\.api_key"
if (-not (Test-Path $keyFile)) {
    Write-Host "No API key yet. Start the API first: .\scripts\start-api.ps1"
    exit 1
}
$key = (Get-Content $keyFile -Raw).Trim()
$envPath = Join-Path (Split-Path $PSScriptRoot -Parent) "apps\desktop\.env.local"
@"
# Auto-synced from %APPDATA%\Jarvis\.api_key
VITE_JARVIS_API_KEY=$key
"@ | Set-Content -Path $envPath -Encoding UTF8
Write-Host "Updated $envPath"
Write-Host "Restart the desktop dev server (npm run dev) and hard-refresh the browser."
