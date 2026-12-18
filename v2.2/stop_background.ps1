# Salesforce Monitor - Stop Script
# This script stops the background agent_orchestrator.py process

$ErrorActionPreference = "Stop"

Write-Host "=== Salesforce Monitor - Stop Background Process ===" -ForegroundColor Cyan

# Find existing process
$ExistingProcess = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -match '^python' -and $_.CommandLine -like '*agent_orchestrator.py*'
}

if ($ExistingProcess) {
    Write-Host "Found process (PID: $($ExistingProcess.ProcessId))" -ForegroundColor Yellow
    Stop-Process -Id $ExistingProcess.ProcessId -Force
    Write-Host "Process stopped successfully!" -ForegroundColor Green
} else {
    Write-Host "No agent_orchestrator.py process found running." -ForegroundColor Yellow
}
