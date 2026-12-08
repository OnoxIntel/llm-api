@echo off
setlocal
cd /d "%~dp0..\admin"

if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)

echo Installing dependencies...
.\.venv\Scripts\python -m pip install --upgrade pip >nul
.\.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

if "%DB_ENGINE%"=="" set DB_ENGINE=django.db.backends.postgresql
if "%DB_NAME%"=="" set DB_NAME=llm_eval
if "%DB_USER%"=="" set DB_USER=postgres
if "%DB_PASSWORD%"=="" set DB_PASSWORD=postgres
if "%DB_HOST%"=="" set DB_HOST=localhost
if "%DB_PORT%"=="" set DB_PORT=5432
if "%DJANGO_SECRET_KEY%"=="" set DJANGO_SECRET_KEY=dev-secret-change-me
if "%DJANGO_DEBUG%"=="" set DJANGO_DEBUG=true
if "%DJANGO_ALLOWED_HOSTS%"=="" set DJANGO_ALLOWED_HOSTS=*

echo.
echo Applying migrations...
.\.venv\Scripts\python manage.py migrate
if errorlevel 1 exit /b 1

echo.
echo Starting Django Admin on http://localhost:8001/admin/
.\.venv\Scripts\python manage.py runserver 0.0.0.0:8001
