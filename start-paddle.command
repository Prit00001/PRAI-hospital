#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -d .paddle-env ]; then python3.12 -m venv .paddle-env; fi
source .paddle-env/bin/activate
if [ ! -f .paddle-env/installed ]; then
  python -m pip install -r requirements-paddle.txt
  python setup_models.py
  python -c 'from vision import model; model()'
  touch .paddle-env/installed
fi
export PRAI_OCR=auto
exec python -m uvicorn server:app --host 127.0.0.1 --port 8000
