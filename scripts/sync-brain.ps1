# Trigger Project Brain Memory Agent synchronization with recently modified files.
# By default checks files modified in the last 10 minutes (600 seconds).

$age = 600
if ($args.Count -ge 1) {
    $age = [int]$args[0]
}

Write-Host "Triggering automated Project Brain synchronization (Age: $age seconds)..." -ForegroundColor Cyan

# Run Python module
D:\jarvis\services\api\.venv\Scripts\python.exe -m jarvis.services.sync_brain --age $age --task "Manual CLI sync command"

Write-Host "Sync process execution completed." -ForegroundColor Green
