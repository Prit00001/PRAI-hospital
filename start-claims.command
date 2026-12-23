#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-foundation.txt pgserver==0.1.4
exec .venv/bin/python practice.py
