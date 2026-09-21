FROM ghcr.io/astral-sh/uv:python3.14-trixie-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_LINK_MODE=copy
ENV UV_COMPILE_BYTECODE=1
ENV UV_PYTHON_DOWNLOADS=never
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
  apt-get install -y --no-install-recommends build-essential libpq-dev && \
  rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src

COPY app/uv.lock app/pyproject.toml ./

RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-dev --no-install-workspace --no-editable

FROM ghcr.io/astral-sh/uv:python3.14-trixie-slim AS runtime

LABEL org.opencontainers.image.source="https://github.com/guimorone/subscription-manager"
LABEL org.opencontainers.image.description="Unified Subscription Manager System for all apps"
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/home/app
ENV PATH="/usr/src/.venv/bin:$PATH"
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get install -y --no-install-recommends curl libpq5 && \
  rm -rf /var/lib/apt/lists/* && \
  groupadd -r -g 10001 app && \
  useradd -r -g app -u 10001 -m -d /home/app app

WORKDIR /usr/src

COPY --from=builder --chown=app:app /usr/src/.venv ./.venv
COPY --chown=app:app app app
COPY --chmod=0755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

WORKDIR /usr/src/app

RUN DJANGO__SECRET_KEY=build \
  DJANGO__ENCRYPTION_SECRET_KEY="$(python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')" \
  JWT__SECRET_KEY=build \
  DATABASE__HOST=localhost DATABASE__NAME=build DATABASE__USER=build DATABASE__PASSWORD=build \
  python manage.py collectstatic --no-input && \
  chown -R app:app /usr/src/app/staticfiles

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/health/ || exit 1

USER app
ENTRYPOINT ["docker-entrypoint.sh"]
