@echo off
chcp 65001 >nul
echo === Salesforce Monitor Background Startup ===
echo.
powershell -ExecutionPolicy Bypass -File "%~dp0start_background.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Failed to start. Check the PowerShell script for details.
    pause
)
