@echo off
rem ============================================================
rem  start.cmd - enostaven dvoklik za start.ps1 (Srednja sola)
rem  (zaobide Execution Policy; skripta naredi pull+venv+run)
rem ============================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
pause