@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python start_wifi.py
) else (
  py -3.12 start_wifi.py
)
if errorlevel 1 (
  echo Check that Python 3.12 is installed and the ZIP has been extracted.
  pause
)
