#!/usr/bin/env bash
# Jalankan aplikasi di laptop: ./run_local.sh  (hentikan dengan Ctrl+C)
# Port bisa diganti: PORT=5051 ./run_local.sh
set -e
cd "$(dirname "$0")"
exec venv/bin/python -m gunicorn --bind "127.0.0.1:${PORT:-5050}" --limit-request-line 0 --workers 2 --threads 4 --timeout 300 main:app
