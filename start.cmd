@echo off
rem ============================================================
rem  start.cmd - enostaven dvoklik za start.ps1 (Srednja sola)
rem  (zaobide Execution Policy; skripta samo pozenje: venv+run;
rem  git pull in pip install naredi uporabnik sam na zacetku)
rem ============================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
pause