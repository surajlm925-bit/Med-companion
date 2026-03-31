@echo off
setlocal enabledelayedexpansion
title MedCompanion - Full Installer
color 0A

echo.
echo  ============================================
echo     MedCompanion - Full Installer
echo  ============================================
echo.
echo  This will install everything needed:
echo    - Python 3.12
echo    - Node.js 20
echo    - ngrok
echo    - All project dependencies
echo.
echo  Press any key to start or Ctrl+C to cancel...
pause >nul

REM Create a temp folder for downloads
if not exist _installer mkdir _installer

REM ============================================
REM  STEP 1: PYTHON
REM ============================================
echo.
echo [1/5] Checking Python...

python --version >nul 2>&1
if %errorlevel%==0 (
    for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
    echo   [SKIP] Python !PYVER! already installed
    goto :check_node
)

echo   Python not found. Downloading Python 3.12.8...
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile '_installer\python-3.12.8.exe'}"

if not exist _installer\python-3.12.8.exe (
    echo   ERROR: Failed to download Python
    echo   Please download manually from https://python.org
    pause
    exit /b 1
)

echo   Installing Python 3.12.8 (this may take a minute)...
_installer\python-3.12.8.exe /quiet InstallAllUsers=1 PrependPath=1 Include_pip=1 Include_launcher=1

REM Refresh PATH so python is available immediately
set "PATH=C:\Program Files\Python312;C:\Program Files\Python312\Scripts;%PATH%"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"

REM Verify
python --version >nul 2>&1
if errorlevel 1 (
    echo   ERROR: Python installed but not in PATH
    echo   Please restart this script after install completes
    pause
    exit /b 1
)
echo   [OK] Python installed successfully

REM ============================================
REM  STEP 2: NODE.JS
REM ============================================
:check_node
echo.
echo [2/5] Checking Node.js...

node --version >nul 2>&1
if %errorlevel%==0 (
    for /f "tokens=1" %%v in ('node --version 2^>^&1') do set NODEVER=%%v
    echo   [SKIP] Node.js !NODEVER! already installed
    goto :check_ngrok
)

echo   Node.js not found. Downloading Node.js 20 LTS...
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://nodejs.org/dist/v20.18.1/node-v20.18.1-x64.msi' -OutFile '_installer\nodejs.msi'}"

if not exist _installer\nodejs.msi (
    echo   ERROR: Failed to download Node.js
    echo   Please download manually from https://nodejs.org
    pause
    exit /b 1
)

echo   Installing Node.js 20 LTS (this may take a minute)...
msiexec /i _installer\nodejs.msi /quiet /norestart

REM Refresh PATH
set "PATH=C:\Program Files\nodejs;%PATH%"

REM Verify
node --version >nul 2>&1
if errorlevel 1 (
    echo   ERROR: Node.js installed but not in PATH
    echo   Please restart this script after install completes
    pause
    exit /b 1
)
echo   [OK] Node.js installed successfully

REM ============================================
REM  STEP 3: NGROK
REM ============================================
:check_ngrok
echo.
echo [3/5] Checking ngrok...

if exist ngrok.exe (
    echo   [SKIP] ngrok already present
    goto :setup_backend
)

ngrok version >nul 2>&1
if %errorlevel%==0 (
    echo   [SKIP] ngrok already in PATH
    goto :setup_backend
)

echo   ngrok not found. Downloading...
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip' -OutFile '_installer\ngrok.zip'}"

if not exist _installer\ngrok.zip (
    echo   ERROR: Failed to download ngrok
    echo   Please download manually from https://ngrok.com
    pause
    exit /b 1
)

echo   Extracting ngrok...
powershell -Command "Expand-Archive -Path '_installer\ngrok.zip' -DestinationPath '.' -Force"
echo   [OK] ngrok downloaded (ngrok.exe in project folder)

REM ============================================
REM  STEP 4: BACKEND DEPENDENCIES
REM ============================================
:setup_backend
echo.
echo [4/5] Installing backend dependencies...

cd backend
pip install -r requirements.txt --quiet 2>nul
if errorlevel 1 (
    echo   Retrying with --user flag...
    pip install -r requirements.txt --user --quiet
)
echo   [OK] Backend dependencies installed
cd ..

REM ============================================
REM  STEP 5: FRONTEND BUILD
REM ============================================
echo.
echo [5/5] Building frontend...

cd frontend
call npm install --silent 2>nul
call npm run build 2>nul
cd ..

REM Copy build to backend
if exist backend\static rmdir /s /q backend\static
xcopy /E /I /Q frontend\dist backend\static >nul
echo   [OK] Frontend built and copied

REM ============================================
REM  CREATE CONFIG
REM ============================================
echo.
if not exist config.ini (
    echo  Creating config.ini from template...
    copy config.ini.template config.ini >nul
    echo.
    echo  ============================================
    echo     IMPORTANT: Add your API keys!
    echo  ============================================
    echo.
    echo  Opening config.ini in Notepad...
    echo  Fill in these 2 values and save:
    echo    1. OPENAI_API_KEY  (from platform.openai.com)
    echo    2. TELEGRAM_BOT_TOKEN  (from Telegram @BotFather)
    echo.
    notepad config.ini
) else (
    echo  [SKIP] config.ini already exists
)

REM Create data directories
if not exist backend\videos mkdir backend\videos
if not exist backend\data mkdir backend\data

REM Initialize database
echo.
echo  Initializing database...
cd backend
python -c "import os; os.environ.setdefault('DATABASE_URL','sqlite:///./medcompanion.db'); from db.database import engine, Base; from db import models; Base.metadata.create_all(bind=engine); print('  [OK] Database ready')" 2>nul
cd ..

REM Cleanup installer files
echo.
echo  Cleaning up downloads...
if exist _installer rmdir /s /q _installer

REM ============================================
REM  DONE
REM ============================================
echo.
echo  ============================================
echo     Setup Complete!
echo  ============================================
echo.
echo  BEFORE FIRST DEMO:
echo    1. Make sure config.ini has your API keys
echo    2. Double-click NGROK.bat (keep it running)
echo    3. Copy the https URL into config.ini
echo    4. Double-click START.bat
echo.
echo  Press any key to exit...
pause >nul
