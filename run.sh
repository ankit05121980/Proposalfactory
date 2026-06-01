#!/usr/bin/env bash
# Local deployment bootstrap for Proposal Factory.
# Creates a virtualenv, installs dependencies and starts the web app.
#
# Usage:
#   ./run.sh                # serve on http://localhost:8000
#   PORT=9000 ./run.sh      # serve on a custom port
#   ./run.sh --reload       # dev mode with autoreload
set -euo pipefail

cd "$(dirname "$0")"

PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"
PYTHON="${PYTHON:-python3}"

if [ ! -d ".venv" ]; then
  echo "==> Creating virtual environment (.venv)"
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo "==> Installing dependencies"
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo "==> Starting Proposal Factory on http://${HOST}:${PORT}"
echo "    (offline mode by default; set PF_LLM_API_KEY to use a real LLM)"
exec python -m proposal_factory serve --host "$HOST" --port "$PORT" "$@"
