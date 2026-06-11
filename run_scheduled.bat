@echo off
cd /d "%~dp0"
if "%1"=="--once" (
  powershell -ExecutionPolicy Bypass -File "%~dp0run_scheduled.ps1" --once
) else (
  powershell -ExecutionPolicy Bypass -File "%~dp0run_scheduled.ps1"
)
