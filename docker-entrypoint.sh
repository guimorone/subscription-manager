#!/bin/sh

set -e

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Creating superuser..."
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_EMAIL" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --noinput 2>/dev/null || echo "Superuser already exists or creation failed"
else
  echo "Skipping superuser creation (DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL, or DJANGO_SUPERUSER_PASSWORD not set)"
fi

echo "Populating history..."
python manage.py populate_history --auto

echo "Removing stale constance keys..."
python manage.py constance remove_stale_keys

echo "Collecting static files..."
python manage.py collectstatic --noinput

CPU_CORES=$(nproc 2>/dev/null || echo 2)
WORKERS=${UVICORN_WORKERS:-$((2 * CPU_CORES + 1))}
if [ "$WORKERS" -lt 2 ]; then
  WORKERS=2
elif [ "$WORKERS" -gt 8 ]; then
  WORKERS=8
fi

echo "Starting Uvicorn server with $WORKERS workers (CPU cores: $CPU_CORES)..."
exec uvicorn backend.asgi:application --host 0.0.0.0 --port 8000 --workers "$WORKERS" --timeout-keep-alive 30
