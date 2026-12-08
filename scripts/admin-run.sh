#!/usr/bin/env sh
set -e

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$ROOT_DIR/admin"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

echo "Installing dependencies..."
./.venv/bin/python -m pip install --upgrade pip >/dev/null
./.venv/bin/python -m pip install -r requirements.txt

export DB_ENGINE="${DB_ENGINE:-django.db.backends.postgresql}"
export DB_NAME="${DB_NAME:-llm_eval}"
export DB_USER="${DB_USER:-postgres}"
export DB_PASSWORD="${DB_PASSWORD:-postgres}"
export DB_HOST="${DB_HOST:-localhost}"
export DB_PORT="${DB_PORT:-5432}"
export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-dev-secret-change-me}"
export DJANGO_DEBUG="${DJANGO_DEBUG:-true}"
export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-*}"

echo ""
echo "Applying migrations..."
./.venv/bin/python manage.py migrate

echo ""
echo "Starting Django Admin on http://localhost:8001/admin/"
./.venv/bin/python manage.py runserver 0.0.0.0:8001
