@echo off
chcp 65001 >nul
echo === Salesforce Monitor - Stop Background Process ===
echo.
powershell -ExecutionPolicy Bypass -File "%~dp0stop_background.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Failed to stop. Check the PowerShell script for details.
    pause
)
