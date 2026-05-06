#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ ! -x "./venv/bin/python" ]]; then
  echo "Missing venv at ./venv. Create it first."
  exit 1
fi

export FLASK_DEBUG=0
exec ./venv/bin/flask --app app run --host 0.0.0.0 --port 5001 --no-reload --no-debugger

