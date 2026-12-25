#!/bin/sh
# Starts ClauseFlow Review inside the container.
# The app applies database migrations itself on startup (AUTO_MIGRATE=true by default),
# so this script only launches the web server.
set -eu

exec uvicorn app.main:app \
  --app-dir backend \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-*}"
