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

set DATABASE_URL=sqlite+pysqlite:///:memory:
set MOCK_MODE=true
set API_KEY=test-api-key

echo.
echo [1/3] Ruff...
.\.venv\Scripts\python -m ruff check .
if errorlevel 1 exit /b 1

echo.
echo [2/3] Mypy...
.\.venv\Scripts\python -m mypy app tests
if errorlevel 1 exit /b 1

echo.
echo [3/3] Pytest...
.\.venv\Scripts\python -m pytest -v
if errorlevel 1 exit /b 1

echo.
echo All backend checks passed.
