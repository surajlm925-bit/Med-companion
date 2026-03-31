@echo off
title MedCompanion
color 0A

echo.
echo  ============================================
echo     MedCompanion - Starting Server
echo  ============================================

REM Check setup was done
if not exist backend\static\index.html (
    echo.
    echo  ERROR: Run INSTALL.bat first!
    pause
    exit /b 1
)

if not exist config.ini (
    if exist .env (
        echo  [INFO] config.ini not found, using .env instead.
        set "CONFIG_FILE=.env"
    ) else (
        echo.
        echo  ERROR: config.ini or .env not found!
        echo  Run INSTALL.bat first
        pause
        exit /b 1
    )
) else (
    set "CONFIG_FILE=config.ini"
)

REM Load config into environment variables
setlocal enabledelayedexpansion
for /f "usebackq tokens=1,* delims==" %%a in ("!CONFIG_FILE!") do (

    set "line=%%a"
    if not "!line:~0,1!"=="#" (
        if not "%%b"=="" (
            set "%%a=%%b"
        )
    )
)

REM Trim spaces
for /f "tokens=* delims= " %%a in ("!OPENAI_API_KEY!") do set "OPENAI_API_KEY=%%a"
for /f "tokens=* delims= " %%a in ("!TELEGRAM_BOT_TOKEN!") do set "TELEGRAM_BOT_TOKEN=%%a"

REM Validate
if "!OPENAI_API_KEY!"=="" goto :missing_key
if "!OPENAI_API_KEY!"=="sk-paste-your-key-here" goto :missing_key
if "!TELEGRAM_BOT_TOKEN!"=="" goto :missing_token
if "!TELEGRAM_BOT_TOKEN!"=="paste-your-token-here" goto :missing_token

REM Set defaults
rem set DATABASE_URL=sqlite:///./medcompanion.db
set VIDEO_STORAGE_PATH=./videos
set TIMEZONE=Asia/Kolkata
set BACKEND_URL=http://localhost:8000
set FRONTEND_URL=http://localhost:8000

echo  [OK] !CONFIG_FILE! loaded
echo  [OK] API key: !OPENAI_API_KEY:~0,8!...
echo  [OK] Bot token: !TELEGRAM_BOT_TOKEN:~0,8!...

REM Open browser after delay
start /b cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8000"

echo.
echo  Dashboard: http://localhost:8000
echo  Press Ctrl+C to stop
echo.

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
cd ..
pause
goto :eof

:missing_key
echo.
echo  ERROR: OpenAI API key not set in config.ini
echo  Get one from: https://platform.openai.com/api-keys
pause
exit /b 1

:missing_token
echo.
echo  ERROR: Telegram bot token not set in config.ini
echo  Get one from: Telegram @BotFather
pause
exit /b 1
