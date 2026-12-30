#!/usr/bin/env bash
# Run MorphKit from source on macOS / Linux (no build needed).
# Requires Python 3.10+  (on Linux you also need Tk: e.g. `sudo apt install python3-tk`)
set -e
cd "$(dirname "$0")"

if [ ! -d "run-venv" ]; then
    echo "First run: setting up a local environment..."
    python3 -m venv run-venv
    ./run-venv/bin/pip install --upgrade pip
    ./run-venv/bin/pip install -r requirements.txt
fi

./run-venv/bin/python app.py
