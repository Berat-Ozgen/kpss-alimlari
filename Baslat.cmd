@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" goto run
where py >nul 2>&1
if errorlevel 1 (
  python -m venv .venv || goto fail
) else (
  py -3 -m venv .venv || goto fail
)
:run
".venv\Scripts\python.exe" -c "import requests, bs4, pypdf, tzdata" 2>nul || (
  ".venv\Scripts\python.exe" -m pip install -r scraper\requirements.txt || goto fail
)
".venv\Scripts\python.exe" baslat.py || goto fail
exit /b 0
:fail
echo Python 3.12 kurulumunu, internet baglantisini ve 8765 portunu kontrol edin.
pause
exit /b 1
