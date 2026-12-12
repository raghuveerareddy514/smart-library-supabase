@echo off
REM ============================================================
REM  Smart Library - setup and run (Windows)
REM  Just double-click this file. It works from this folder
REM  regardless of where Windows puts your terminal.
REM ============================================================
cd /d "%~dp0"

echo ============================================
echo   Smart Library - setup ^& run (backend)
echo ============================================
echo Working folder: %CD%
echo.

REM Make sure we are in the right place
if not exist "requirements.txt" (
    echo [ERROR] requirements.txt not found in this folder:
    echo         %CD%
    echo.
    echo This file must sit next to requirements.txt, app\ and frontend\.
    echo Look for the folder that contains those and double-click setup.bat there.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found on your PATH.
    echo Install Python 3.11+ from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during install.
    pause
    exit /b 1
)

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing dependencies (this can take a minute)...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt

if not exist .env (
    copy .env.example .env >nul
    echo Created .env from .env.example
)

echo.
echo ============================================
echo   Starting API at http://localhost:8000
echo   Docs at  http://localhost:8000/docs
echo   Press Ctrl+C to stop.
echo ============================================
echo.
python run.py

pause
