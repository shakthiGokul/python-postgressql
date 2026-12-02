# syntax=docker/dockerfile:1
# Production image for the CRM API (FastAPI + uvicorn), built with uv.
#
#   Build:       docker build -t crm-api .
#   Run (dev):   docker run --rm -p 8000:8000 --env-file .env.dev -e APP_ENV=dev crm-api
#   Migrations:  docker run --rm --env-file .env.production crm-api alembic upgrade head
#                (one-off step before each deploy, never at container startup)
#
# Apple-chip Macs build ARM (arm64) images by default: run them on AWS Fargate with the ARM64
# CPU architecture (about 20% cheaper than x86).

# ---------- Stage 1: build the virtual environment ----------
FROM python:3.15-slim AS builder

# uv, pinned to the same version used locally
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# 1) Dependencies only: this layer is cached until pyproject.toml or uv.lock changes
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-dev

# 2) The app itself, installed as a normal (non-editable) package
COPY pyproject.toml uv.lock ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# ---------- Stage 2: small runtime image ----------
FROM python:3.15-slim

# Run as an unprivileged user, never as root
RUN groupadd --system app && useradd --system --gid app --no-create-home app

WORKDIR /app
COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app migrations ./migrations

# Secure by default: production unless told otherwise. Settings come only from environment
# variables (no .env file is ever copied into the image; see .dockerignore).
ENV PATH="/app/.venv/bin:$PATH" \
    APP_ENV=production \
    PYTHONUNBUFFERED=1

USER app
EXPOSE 8000

# One uvicorn process per container: scale by running more containers, not more workers.
# --forwarded-allow-ips "*" trusts the load balancer's X-Forwarded-* headers (real scheme and
# client chain). Safe ONLY because the container's firewall accepts traffic from the load balancer.
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
