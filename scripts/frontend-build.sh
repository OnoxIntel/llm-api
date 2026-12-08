#!/usr/bin/env sh
set -e

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$ROOT_DIR/frontend"

if [ ! -d "node_modules" ]; then
  echo "Installing frontend dependencies..."
  npm install
fi

export VITE_API_URL="${VITE_API_URL:-http://localhost:8000}"
export VITE_API_KEY="${VITE_API_KEY:-dev-api-key}"

echo ""
echo "Building frontend..."
npm run build

echo ""
echo "Frontend build complete (dist/)."
