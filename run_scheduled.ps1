# Run Lynkuet LAAD scheduled DQ monitor using project venv
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Error "Virtual environment not found. Run: .\setup.ps1"
}

$once = $args -contains "--once"
if ($once) {
    .\.venv\Scripts\python.exe -m src.main --scheduled --once
} else {
    .\.venv\Scripts\python.exe -m src.main --scheduled
}
