# Launch Streamlit UI — Version 1 (original)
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
Write-Host "Starting Snowflake Task Monitor UI (Version 1)..." -ForegroundColor Cyan
Write-Host "  URL: http://localhost:8501" -ForegroundColor Green
Write-Host ""

& "$PSScriptRoot\.venv\Scripts\python.exe" -m streamlit run app/streamlit_app.py --server.headless true --server.port 8501
