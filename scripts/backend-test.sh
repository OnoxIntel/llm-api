#!/usr/bin/env sh
set -e

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$ROOT_DIR/backend"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

echo "Installing dependencies..."
./.venv/bin/python -m pip install --upgrade pip >/dev/null
./.venv/bin/python -m pip install -r requirements.txt

export DATABASE_URL="sqlite+pysqlite:///:memory:"
export MOCK_MODE="true"
export API_KEY="test-api-key"

echo ""
echo "[1/3] Ruff..."
./.venv/bin/python -m ruff check .

echo ""
echo "[2/3] Mypy..."
./.venv/bin/python -m mypy app tests

echo ""
echo "[3/3] Pytest..."
./.venv/bin/python -m pytest -v

echo ""
echo "All backend checks passed."
