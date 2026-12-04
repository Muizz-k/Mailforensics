@echo off
REM MailForensics - one-click start for Windows.
REM First run: creates the virtual environment, installs dependencies and creates .env.
REM Every run: starts the server on a free port and opens the browser.
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
  echo [setup] Creating virtual environment...
  python -m venv .venv || py -m venv .venv || (echo Python 3.10+ is required: https://www.python.org & pause & exit /b 1)
  echo [setup] Installing dependencies...
  .venv\Scripts\python.exe -m pip install --upgrade pip >nul
  .venv\Scripts\python.exe -m pip install -r requirements.txt || (echo Dependency install failed. & pause & exit /b 1)
)

if not exist .env (
  echo [setup] Creating .env from .env.example
  copy .env.example .env >nul
)

set MF_OPEN_BROWSER=1
.venv\Scripts\python.exe run.py
pause
