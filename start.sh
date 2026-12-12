#!/usr/bin/env bash
# ============================================================
#  Smart Library - Linux/macOS launcher
#  Run from any folder:  ./start.sh
# ============================================================
set -e
cd "$(dirname "$0")"

if [ ! -d venv ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# shellcheck disable=SC1091
source venv/bin/activate

echo "Installing dependencies..."
pip install -r requirements.txt

if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example"
fi

echo "Starting the Smart Library API..."
python run.py
