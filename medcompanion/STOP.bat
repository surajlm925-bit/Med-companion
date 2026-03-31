@echo off
echo Stopping MedCompanion...
taskkill /f /fi "WINDOWTITLE eq MedCompanion*" >nul 2>&1
taskkill /f /im ngrok.exe >nul 2>&1
echo Done.
timeout /t 2 >nul
