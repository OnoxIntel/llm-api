@echo off
setlocal
cd /d "%~dp0.."

echo Starting full stack (db + api + admin + frontend)...
docker compose up --build
if errorlevel 1 (
  echo.
  echo Docker compose failed.
  exit /b 1
)
