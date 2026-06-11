# Create virtual environment and install dependencies (Windows PowerShell)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Checking Python..."
$python = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $python = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $python = "py"
} else {
    Write-Error "Python not found. Install from https://www.python.org/downloads/ and enable 'Add to PATH'."
}

& $python --version

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment in .venv ..."
    & $python -m venv .venv
} else {
    Write-Host "Virtual environment .venv already exists."
}

Write-Host "Installing dependencies..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host ""
Write-Host "Setup complete."
Write-Host "Next steps:"
Write-Host "  1. Copy .env.example to .env and fill Snowflake credentials"
Write-Host "  2. Activate venv:  .\.venv\Scripts\Activate.ps1"
Write-Host "  3. Run once:       python -m src.main --scheduled --once"
Write-Host "  4. Run continuous: python -m src.main --scheduled"
