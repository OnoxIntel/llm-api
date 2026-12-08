@echo off
setlocal
cd /d "%~dp0.."

echo Stopping stack...
docker compose down
if errorlevel 1 exit /b 1
echo Done.
