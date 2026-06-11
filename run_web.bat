@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

echo ====================================
echo   NLP QA System - Static Web UI
echo ====================================
echo.

if not exist "venv\Scripts\activate.bat" (
    echo [1/3] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create venv. Make sure Python is installed.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Virtual environment already exists, skipping.
)

call venv\Scripts\activate.bat

echo [2/3] Installing dependencies...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

if not exist "output" mkdir output

echo [3/3] Starting local web server...
echo Open your browser at http://127.0.0.1:8000
python web_server.py
pause
