@echo off
setlocal enabledelayedexpansion

echo ========================================
echo  NLP 問答系統 - Streamlit 啟動器
echo ========================================
echo.

REM Check if venv exists
if not exist "venv" (
    echo 建立虛擬環境...
    python -m venv venv
    if errorlevel 1 (
        echo 虛擬環境建立失敗
        pause
        exit /b 1
    )
)

REM Activate venv
echo 啟動虛擬環境...
call venv\Scripts\activate.bat

REM Install requirements
echo 安裝依賴套件...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo 依賴套件安裝失敗
    pause
    exit /b 1
)

REM Create output directory
if not exist "output" (
    mkdir output
)

REM Launch Streamlit app
echo.
echo ========================================
echo 🚀 啟動 Streamlit 應用...
echo.
echo 網址: http://localhost:8501
echo 按 Ctrl+C 停止伺服器
echo ========================================
echo.

streamlit run app_streamlit.py

pause
