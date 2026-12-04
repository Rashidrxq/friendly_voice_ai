@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" setup_voices.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" studio.py
if not errorlevel 1 exit /b 0
:failed
echo Setup or startup failed. See the message above.
pause
exit /b 1
