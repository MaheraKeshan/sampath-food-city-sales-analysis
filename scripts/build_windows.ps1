$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

python -m pip install --upgrade pip
python -m pip install -e ".[windows]"
python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onedir `
    --name SampathSalesDesk `
    --collect-all PySide6 `
    --collect-all matplotlib `
    scripts/launch_desktop.py

Copy-Item README.md dist/SampathSalesDesk/README.md -Force
Copy-Item LICENSE dist/SampathSalesDesk/LICENSE -Force
Write-Host "Portable app built at: $repoRoot\dist\SampathSalesDesk\SampathSalesDesk.exe"
Write-Host "User data is stored under %LOCALAPPDATA%\Sampath Food City\Sales Desk by default."
