# Run all monitoring steps: check Task 1 -> DQ Task 1 -> check Task 2 -> DQ Task 2
# Usage:
#   .\run_all_steps.ps1
#   .\run_all_steps.ps1 -ForceTest

param(
    [switch]$ForceTest
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Snowflake Task Monitoring - All Steps" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtual environment not found. Running setup first..." -ForegroundColor Yellow
    & "$PSScriptRoot\setup.ps1"
}

if (-not (Test-Path ".env")) {
    Write-Host "ERROR: .env file not found." -ForegroundColor Red
    Write-Host "Copy .env.example to .env and fill in Snowflake credentials:" -ForegroundColor Yellow
    Write-Host "  copy .env.example .env" -ForegroundColor Yellow
    exit 1
}

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "[1/4] Using Python:" -ForegroundColor Green
& $python --version
Write-Host ""

Write-Host "[2/4] Project folder:" -ForegroundColor Green
Write-Host "  $PSScriptRoot"
Write-Host ""

if ($ForceTest) {
    Write-Host "[3/4] Mode: FORCE TEST (bypass pipeline gates)" -ForegroundColor Yellow
    & $python -m src.tools.run_all_steps --force-test
} else {
    Write-Host "[3/4] Mode: NORMAL (respects executed-today + pipeline order)" -ForegroundColor Green
    & $python -m src.tools.run_all_steps
}

$exitCode = $LASTEXITCODE
Write-Host ""
Write-Host "[4/4] Finished with exit code: $exitCode" -ForegroundColor $(if ($exitCode -eq 0) { "Green" } else { "Red" })
Write-Host ""
Write-Host "Tips:" -ForegroundColor Cyan
Write-Host "  Normal run:       .\run_all_steps.ps1"
Write-Host "  Test bypass run:  .\run_all_steps.ps1 -ForceTest"
Write-Host "  Single task chk:  .\.venv\Scripts\python.exe -m src.main --check-task TASK_IQVIA_LAAD_L1"
Write-Host "  Single task DQ:   .\.venv\Scripts\python.exe -m src.main --run-dq TASK_IQVIA_LAAD_L2 --force-test"
Write-Host ""

exit $exitCode
