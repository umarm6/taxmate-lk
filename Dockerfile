# ─── TaxMate LK: one image = FastAPI API + the built React app ───────────────
# Stage 1 builds the frontend; stage 2 is the small Python image that runs.

# ---------- Stage 1: build React ----------
FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci                                   # exact versions from the lock file
COPY frontend/ ./
RUN npm run build                            # → /frontend/dist

# ---------- Stage 2: run FastAPI ----------
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    ENVIRONMENT=production \
    STATIC_DIR=/app/static \
    UPLOAD_DIR=/data/uploads

# Install dependencies first (cached until pyproject/uv.lock change)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# App code + the built frontend
COPY backend/ ./
COPY --from=frontend /frontend/dist ./static

# Don't run as root; give the app its upload folder
RUN useradd --create-home appuser && mkdir -p /data/uploads && chown -R appuser /app /data
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/api/health')"
CMD ["./start.sh"]
