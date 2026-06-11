# Launch Streamlit UI — Version 2 (Dashboard 1 + V1 screens)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtual environment not found. Running setup..." -ForegroundColor Yellow
    & "$PSScriptRoot\setup.ps1"
}

if (-not (Test-Path ".env")) {
    Write-Host "WARNING: .env not found. Copy .env.example to .env and add credentials." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Starting Snowflake Task Monitor UI (Version 2)..." -ForegroundColor Cyan
Write-Host "  URL: http://localhost:8502" -ForegroundColor Green
Write-Host "  Screens: Dashboard 1, Dashboard (V1), Execution Monitor (V1)" -ForegroundColor Green
Write-Host ""

& "$PSScriptRoot\.venv\Scripts\python.exe" -m streamlit run app/v2/streamlit_app.py --server.headless true --server.port 8502
