@echo off
chcp 65001 >nul
title DBD Match Scoreboard v. 1.0

cd /d "%~dp0"

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found.
    echo Install Python 3.11 from https://www.python.org
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

python -c "import websockets" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing websockets...
    python -m pip install websockets --quiet
)

echo [OK] Starting...
echo [OK] OBS URL: http://localhost:8767/match_widget.html
echo.

python match_server.py

pause
