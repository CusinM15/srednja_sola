# ============================================================
#  Zagon Srednja šola app — en klik (Windows PowerShell)
#  Dela: git pull -> venv -> pip install -> zagon uvicorn
#  Uporaba:  desni klik -> "Run with PowerShell"  ali:
#            powershell -ExecutionPolicy Bypass -File .\start.ps1
# ============================================================
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host "=== 1. git pull ===" -ForegroundColor Cyan
git pull origin main

Write-Host "=== 2. Python virtualno okolje ===" -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$venvPip = Join-Path $PSScriptRoot ".venv\Scripts\pip.exe"

Write-Host "=== 3. Namestitev odvisnosti ===" -ForegroundColor Cyan
& $venvPip install --upgrade pip
& $venvPip install -r requirements.txt

Write-Host "=== 4. Zagon app ===" -ForegroundColor Green
Write-Host "Odpri:  http://127.0.0.1:8500/"
& $venvPy -m uvicorn main:app --host 127.0.0.1 --port 8500