# ============================================================
#  Uvoz podatkov iz 1KA izvoza (xlsx ali csv) v lokalno bazo
#  Uporaba (v mapi repozitorija):
#    powershell -ExecutionPolicy Bypass -File .\import.ps1
#  V smislu drag&drop: pot do datoteke kot argument
#    powershell -ExecutionPolicy Bypass -File .\import.ps1 "C:\pot\do\izvoz.xlsx"
# ============================================================
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$file = $args[0]
if (-not $file) {
    Write-Host "Vnesi pot do izvoza (.xlsx ali .csv):" -ForegroundColor Cyan
    $file = Read-Host "Pot"
}

if (-not (Test-Path $file)) {
    Write-Host "Datoteka ne obstaja: $file" -ForegroundColor Red
    exit 1
}

# venv
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    & ".\.venv\Scripts\pip.exe" install -r requirements.txt
}
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# razširi na csv ali xlsx
if ($file -like "*.xlsx") {
    & $py importer.py --xlsx $file
} else {
    & $py importer.py --csv $file
}

Write-Host ""
Write-Host "Gotovo. Znova odpri (ali refresh) app: http://127.0.0.1:8500/" -ForegroundColor Green