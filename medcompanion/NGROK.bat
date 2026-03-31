@echo off
cd /d "%~dp0"
title MedCompanion - Tunnel
color 0E

echo.
echo  ============================================
echo     MedCompanion - Telegram Tunnel
echo  ============================================
echo.
echo  After ngrok starts:
echo    1. Copy the https://xxx.ngrok-free.app URL
echo    2. Open config.ini
echo    3. Paste as NGROK_URL value
echo    4. Save config.ini
echo    5. Then run START.bat
echo.
echo  Keep this window open during the demo!
echo.

if exist "ngrok.exe" (
    ".\ngrok.exe" http 8000
) else (
    ngrok http 8000
)

pause
