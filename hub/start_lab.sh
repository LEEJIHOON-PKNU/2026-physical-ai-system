#!/usr/bin/env bash
# One command for teammates: create the venv if needed, make the TLS cert, start the
# lab station, print the QR code for phones.   ./start_lab.sh
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "[setup] creating .venv ..."
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv >/dev/null && uv pip install --python .venv/bin/python -e . >/dev/null
  else
    python3 -m venv .venv && .venv/bin/python -m pip install -q -e .
  fi
fi
if [ ! -x ../ml/.venv/bin/python ]; then
  echo "[setup] ml venv missing -> training button will fall back to python3 (install: cd ../ml && uv venv .venv && uv pip install --python .venv/bin/python -e .)"
fi
export GS_MQTT="${GS_MQTT:-0}"          # set GS_MQTT=1 + MQTT_HOST=<broker ip> to use the team broker
exec .venv/bin/python main.py
