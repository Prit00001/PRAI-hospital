#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! command -v tesseract >/dev/null; then echo "Install Tesseract with brew install tesseract before trying scanned documents."; fi
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
if [ ! -f .venv/installed ]; then python -m pip install -r requirements.txt && touch .venv/installed; fi
echo "Open http://127.0.0.1:8000 after startup. Local password: demo7 unless overridden."
python -m uvicorn server:app --host 127.0.0.1 --port 8000
