#!/usr/bin/env bash
#
# One-shot environment bootstrap for SlackOps Agent.
# Creates the Python virtualenv, installs backend deps, and installs frontend deps.
# Safe to run repeatedly (idempotent).
#
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Pick a Python >= 3.9 interpreter.
PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "==> [SlackOps] Setting up Python backend (venv: backend/.venv)"
if [ ! -d "backend/.venv" ]; then
  "$PYTHON_BIN" -m venv backend/.venv
fi

# Upgrade pip tooling, then install pinned-floor requirements.
backend/.venv/bin/python -m pip install --upgrade pip wheel setuptools >/dev/null
backend/.venv/bin/python -m pip install -r backend/requirements.txt

echo "==> [SlackOps] Installing frontend dependencies"
( cd frontend && npm install )

echo "==> [SlackOps] Setup complete."
echo "    1) Copy .env.example -> .env and fill in your credentials."
echo "    2) Build the RAG index:   npm run ingest"
echo "    3) Start everything:      npm run dev"
