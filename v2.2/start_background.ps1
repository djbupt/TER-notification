# Salesforce Monitor - Background Startup Script
# This script starts agent_orchestrator.py in the background without any console window

$ErrorActionPreference = "Stop"

# Get the script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = "C:\Users\JaneJing_Deng\AppData\Local\Programs\Python\Python314\pythonw.exe"
$ScriptPath = Join-Path $ScriptDir "agent_orchestrator.py"

Write-Host "=== Salesforce Monitor Background Startup ===" -ForegroundColor Cyan
Write-Host "Script Directory: $ScriptDir"
Write-Host "Python Executable: $PythonExe"
Write-Host "Script: $ScriptPath"

# Check if pythonw.exe exists
if (-not (Test-Path $PythonExe)) {
    Write-Host "ERROR: pythonw.exe not found at $PythonExe" -ForegroundColor Red
    exit 1
}

# Check if agent_orchestrator.py exists
if (-not (Test-Path $ScriptPath)) {
    Write-Host "ERROR: agent_orchestrator.py not found at $ScriptPath" -ForegroundColor Red
    exit 1
}

# Check for existing process
Write-Host "`nChecking for existing agent_orchestrator.py processes..." -ForegroundColor Yellow
$ExistingProcess = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -match '^python' -and $_.CommandLine -like '*agent_orchestrator.py*'
}

if ($ExistingProcess) {
    Write-Host "Found existing process (PID: $($ExistingProcess.ProcessId))" -ForegroundColor Yellow
    $Response = Read-Host "Do you want to stop it and restart? (Y/N)"
    if ($Response -eq 'Y' -or $Response -eq 'y') {
        Write-Host "Stopping existing process..." -ForegroundColor Yellow
        Stop-Process -Id $ExistingProcess.ProcessId -Force
        Start-Sleep -Seconds 2
    } else {
        Write-Host "Aborted. Existing process continues running." -ForegroundColor Yellow
        exit 0
    }
}

# Start the process in background
Write-Host "`nStarting agent_orchestrator.py in background..." -ForegroundColor Green
$Process = Start-Process pythonw -ArgumentList "agent_orchestrator.py" -WorkingDirectory $ScriptDir -WindowStyle Hidden -PassThru

if ($Process) {
    Write-Host "Process started successfully!" -ForegroundColor Green
    Write-Host "PID: $($Process.Id)"
    Write-Host "Log file: logs/orchestrator.log"
    Write-Host "`nTo stop the process, run:" -ForegroundColor Cyan
    Write-Host "  powershell -ExecutionPolicy Bypass -File stop_background.ps1"
    Write-Host "`nOr manually:" -ForegroundColor Cyan
    Write-Host "  Get-Process | Where-Object { \$_.ProcessName -like 'python' } | Stop-Process -Force"
} else {
    Write-Host "ERROR: Failed to start process" -ForegroundColor Red
    exit 1
}
