@echo off
setlocal
cd /d "%~dp0..\frontend"

if not exist node_modules (
  echo Installing frontend dependencies...
  npm install
  if errorlevel 1 exit /b 1
)

if "%VITE_API_URL%"=="" set VITE_API_URL=http://localhost:8000
if "%VITE_API_KEY%"=="" set VITE_API_KEY=dev-api-key

echo.
echo Building frontend...
npm run build
if errorlevel 1 exit /b 1

echo.
echo Frontend build complete (dist/).
