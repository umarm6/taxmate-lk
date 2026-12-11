#!/bin/sh
# Container start command: update the database, then start the server.
set -e
echo "Running database migrations..."
alembic upgrade head
echo "Starting TaxMate LK on port ${PORT:-8000}"
# --proxy-headers: trust X-Forwarded-* from the host's load balancer (correct https URLs)
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"
