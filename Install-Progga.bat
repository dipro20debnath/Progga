@echo off
rem Double-click to install PROGGA AI. Add --portable style flags by running from a terminal:
rem   Install-Progga.bat -Name "Rafi" -Portable
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install.ps1" %*
pause
