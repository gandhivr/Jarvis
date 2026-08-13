# Start JARVIS Python API
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ApiDir = Join-Path $Root "services\api"

if (-not (Test-Path (Join-Path $ApiDir ".venv"))) {
    Write-Host "Creating virtual environment..."
    python -m venv (Join-Path $ApiDir ".venv")
}

$VenvPython = Join-Path $ApiDir ".venv\Scripts\python.exe"
& $VenvPython -m pip install -q -r (Join-Path $ApiDir "requirements.txt")

$env:PYTHONPATH = $ApiDir
Set-Location $ApiDir
& $VenvPython -m uvicorn jarvis.main:app --host 127.0.0.1 --port 8765 --reload
