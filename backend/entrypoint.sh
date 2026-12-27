#!/bin/sh
set -e
mkdir -p "$(dirname "${DATABASE_PATH:-/app/persistent/twiggy.db}")"
python backend/scripts/import_dataset.py
exec uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
