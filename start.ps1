# ============================================================
#  Zagon Srednja sola app - en klik (Windows PowerShell)
#  Zazene app: venv (ce ga ni, ga ustvari) -> uvicorn (port 8500)
#  POZOR: git pull in pip install naredi uporabnik SAM na zacetku
#  (rocno v terminalu) - tukaj se vsakic samo pozenemo.
#  Uporaba:  desni klik -> "Run with PowerShell"  ali:
#            powershell -ExecutionPolicy Bypass -File .\start.ps1
#  POZOR: datoteka je namenoma ASCII-only (Windows PowerShell 5.1
#  bere .ps1 brez BOM kot Windows-1252, ne UTF-8). Ne dodajaj
#  sumnikov/specialnih znakov!
# ============================================================
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host "=== 1. Python virtualno okolje ===" -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "=== 2. Zagon app ===" -ForegroundColor Green
Write-Host "Odpri:  http://127.0.0.1:8500/"
& $venvPy -m uvicorn main:app --host 127.0.0.1 --port 8500
