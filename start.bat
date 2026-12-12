@echo off
REM ============================================================
REM  Smart Library - Windows launcher
REM  Double-click this file, or run it from any folder.
REM ============================================================
cd /d "%~dp0"

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing dependencies...
pip install -r requirements.txt

if not exist .env (
    copy .env.example .env >nul
    echo Created .env from .env.example
)

echo Starting the Smart Library API...
python run.py

pause
