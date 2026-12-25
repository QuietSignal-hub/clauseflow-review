# ClauseFlow Review — production image
#
#   Stage 1 builds the React frontend.
#   Stage 2 runs the FastAPI app, which also serves the built UI at "/".
#
#   Build:  docker build -t clauseflow-review .
#   Run:    docker run -p 8000:8000 clauseflow-review
#           (SQLite + rules baseline; see docker-compose.yml for PostgreSQL)
#
# Only classic-builder features are used, so `az acr build` (ACR Tasks) can build it too.

ARG NODE_VERSION=22
ARG PYTHON_VERSION=3.12

# ---------- Stage 1: build the frontend ----------
FROM node:${NODE_VERSION}-alpine AS frontend

WORKDIR /build/frontend

# Install dependencies first so source edits don't invalidate this layer.
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build

# ---------- Stage 2: Python runtime ----------
FROM python:${PYTHON_VERSION}-slim AS runtime

LABEL org.opencontainers.image.title="ClauseFlow Review" \
      org.opencontainers.image.description="AI-assisted first-pass review of supplier contracts against a clause playbook"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore \
    APP_ENV=prod \
    PORT=8000 \
    FORWARDED_ALLOW_IPS="*" \
    FRONTEND_DIST=/app/frontend/dist \
    LOCAL_STORAGE_DIR=/app/data/uploads

# The app treats the parent of backend/ as the repository root, so everything lives under /app.
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY backend/ ./backend/
COPY playbook/ ./playbook/
COPY prompts/ ./prompts/
# Synthetic sample contracts and the canned answers used by LLM_PROVIDER=fake.
COPY samples/ ./samples/
COPY docker/start.sh docker/healthcheck.py ./docker/
COPY --from=frontend /build/frontend/dist ./frontend/dist

# Precompile for a faster cold start (Container Apps scales to zero), then drop root.
RUN python -m compileall -q backend \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --home-dir /app --no-create-home --shell /usr/sbin/nologin app \
 && chmod 0755 /app/docker/start.sh \
 && mkdir -p /app/data/uploads \
 && chown -R app:app /app/data

USER app

EXPOSE 8000

# Container Apps uses its own probes; this one is for `docker run` and docker compose.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD ["python", "/app/docker/healthcheck.py"]

CMD ["/app/docker/start.sh"]
