@echo off
setlocal
cd /d "%~dp0"
title ASTU Academic Management System
echo Starting the AMS portal. Leave this window open while using the portal.
echo Expand Actor accounts and click a name to sign in immediately.
echo Use fictional records only. Anyone here can open the five actor accounts.
echo Your browser will open when the service is ready. Press Ctrl+C to stop.
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -B app.py --actors-dir actor-data --auto-port --open
  goto :finish
)
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
  echo Install standard 64-bit Python 3.10 or newer with pip, then try again.
  echo You can also open AMS-Standalone.html for the browser-only demo.
  pause
  exit /b 1
)
python -B app.py --actors-dir actor-data --auto-port --open
:finish
if errorlevel 1 (
  echo The service stopped. Check the message above and README.md.
  pause
  exit /b 1
)
endlocal
