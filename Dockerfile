FROM ghcr.io/astral-sh/uv:python3.14-alpine AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_LINK_MODE=copy
ENV UV_COMPILE_BYTECODE=1
ENV UV_PYTHON_DOWNLOADS=never

RUN apk add --no-cache build-base cargo libffi-dev openssl-dev postgresql-dev rust

WORKDIR /usr/src

COPY app/uv.lock app/pyproject.toml ./

RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-dev --no-install-workspace --no-editable

FROM ghcr.io/astral-sh/uv:python3.14-alpine AS runtime

LABEL org.opencontainers.image.source="https://github.com/guimorone/subscription-manager"
LABEL org.opencontainers.image.description="Unified Subscription Manager System for all apps"
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/home/app
ENV PATH="/usr/src/.venv/bin:$PATH"

RUN apk update && \
  apk upgrade --no-cache && \
  apk add --no-cache curl libffi libpq openssl && \
  rm -rf /var/cache/apk/* && \
  addgroup -S -g 10001 app && \
  adduser -S -G app -u 10001 -h /home/app app

WORKDIR /usr/src

COPY --from=builder --chown=app:app /usr/src/.venv ./.venv
COPY --chown=app:app app app
COPY --chmod=0755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

WORKDIR /usr/src/app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/health/ || exit 1

USER app
ENTRYPOINT ["docker-entrypoint.sh"]
