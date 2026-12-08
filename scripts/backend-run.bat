@echo off
setlocal
cd /d "%~dp0..\backend"

if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)

echo Installing dependencies...
.\.venv\Scripts\python -m pip install --upgrade pip >nul
.\.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

if "%DATABASE_URL%"=="" set DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/llm_eval
if "%API_KEY%"=="" set API_KEY=dev-api-key
if "%MOCK_MODE%"=="" set MOCK_MODE=true
if "%CORS_ORIGINS%"=="" set CORS_ORIGINS=http://localhost:5173,http://localhost:3000

echo.
echo Starting FastAPI on http://localhost:8000 (docs: /docs)
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
