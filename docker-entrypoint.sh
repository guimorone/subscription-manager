#!/bin/sh

set -e

ROLE="${1:-web}"
ENVIRONMENT="${ENVIRONMENT:-local}"
RUN_MIGRATIONS="${RUN_MIGRATIONS:-true}"

is_local() {
  [ "$ENVIRONMENT" = "local" ]
}

require_or_generate() {
  name="$1"
  generator="$2"
  current="$(printenv "$name" 2>/dev/null || true)"

  if [ -n "$current" ]; then
    return 0
  fi

  if ! is_local; then
    echo "FATAL: $name is not set and ENVIRONMENT is '$ENVIRONMENT'." >&2
    echo "       Secrets are only generated when ENVIRONMENT=local. Set $name and start again." >&2
    exit 1
  fi

  value="$(python -c "$generator")"
  export "$name=$value"
  echo "WARNING: $name was not set, so an ephemeral one was generated for THIS container only."
  echo "WARNING: Set it explicitly before running more than one role, or they will disagree."
  if [ -n "$extra" ]; then
    echo "WARNING: $extra"
  fi
}

bootstrap_secrets() {
  extra=""
  require_or_generate DJANGO__SECRET_KEY \
    'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
  require_or_generate JWT__SECRET_KEY \
    'import secrets; print(secrets.token_hex(32))'

  extra="Anything written to an encrypted column is permanently unreadable after a restart."
  require_or_generate DJANGO__ENCRYPTION_SECRET_KEY \
    'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
  extra=""
}

bootstrap_database() {
  if [ "$RUN_MIGRATIONS" != "true" ]; then
    echo "Skipping migrations (RUN_MIGRATIONS=$RUN_MIGRATIONS)..."
    return 0
  fi

  echo "Running database migrations..."
  python manage.py migrate --noinput

  echo "Populating history..."
  python manage.py populate_history --auto

  echo "Removing stale constance keys..."
  python manage.py constance remove_stale_keys
}

bootstrap_superuser() {
  if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_EMAIL" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    echo "Creating superuser..."
    python manage.py createsuperuser --noinput 2>/dev/null || echo "Superuser already exists or creation failed"
  else
    echo "Skipping superuser creation (DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL, or DJANGO_SUPERUSER_PASSWORD not set)"
  fi
}

resolve_workers() {
  cpu_cores="$(nproc 2>/dev/null || echo 2)"
  workers="${UVICORN_WORKERS:-$((2 * cpu_cores + 1))}"
  if [ "$workers" -lt 2 ]; then
    workers=2
  elif [ "$workers" -gt 8 ]; then
    workers=8
  fi

  echo "$workers"
}

bootstrap_secrets

case "$ROLE" in
  web)
    bootstrap_database
    bootstrap_superuser
    workers="$(resolve_workers)"
    echo "Starting Uvicorn with $workers workers..."
    exec uvicorn backend.asgi:application --host 0.0.0.0 --port 8000 --workers "$workers" --timeout-keep-alive 30
    ;;
  worker)
    shift
    echo "Starting Celery worker..."
    exec celery -A backend worker --loglevel="${CELERY_LOG_LEVEL:-INFO}" "$@"
    ;;
  beat)
    shift
    echo "Starting Celery beat..."
    exec celery -A backend beat --loglevel="${CELERY_LOG_LEVEL:-INFO}" \
      --scheduler django_celery_beat.schedulers:DatabaseScheduler "$@"
    ;;
  migrate)
    echo "Running database migrations..."
    exec python manage.py migrate --noinput
    ;;
  *)
    exec "$@"
    ;;
esac
