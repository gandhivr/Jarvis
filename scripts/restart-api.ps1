# Restart JARVIS Python API (loads latest code)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $Root "services\api"

Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique |
    Where-Object { $_ -and $_ -ne 0 } |
    ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }

Start-Sleep -Seconds 2

Start-Process -FilePath (Join-Path $apiDir ".venv\Scripts\python.exe") `
    -ArgumentList "-m", "uvicorn", "jarvis.main:app", "--host", "127.0.0.1", "--port", "8765" `
    -WorkingDirectory $apiDir -WindowStyle Minimized

Start-Sleep -Seconds 4
$health = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/v1/health" -TimeoutSec 5
Write-Host "[OK] API restarted - $($health.status)" -ForegroundColor Green
