@echo off
cd /d "%~dp0"
if "%1"=="--force-test" (
  powershell -ExecutionPolicy Bypass -File "%~dp0run_all_steps.ps1" -ForceTest
) else (
  powershell -ExecutionPolicy Bypass -File "%~dp0run_all_steps.ps1" %*
)
pause
