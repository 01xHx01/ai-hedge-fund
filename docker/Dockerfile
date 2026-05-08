# syntax=docker/dockerfile:1

# Stage 1: Build React frontend (per D-01)
FROM node:18-slim AS frontend-builder
WORKDIR /build
# Copy dependency files first for layer caching
COPY app/frontend/package.json app/frontend/package-lock.json* ./
RUN npm ci
# Copy source code
COPY app/frontend/ .
RUN npm run build
# Output: /build/dist/

# Stage 2: Python runtime (per D-02: python:3.11-slim)
FROM python:3.11-slim AS runtime

WORKDIR /app

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Create non-root user (per D-04, DOCK-03)
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# Install Poetry and Python dependencies (reusing existing Dockerfile pattern)
RUN pip install --no-cache-dir poetry==1.7.1
COPY pyproject.toml poetry.lock* /app/
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --no-root

# Install system dependencies for akshare (Chinese A-share data source)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       gcc g++ libxml2-dev libxslt1-dev curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy frontend build artifacts from Stage 1 (per D-03: FastAPI StaticFiles will be configured in Plan 02)
COPY --from=frontend-builder /build/dist /app/app/frontend/dist

# Copy application code
COPY . /app/

# Fix file ownership (per DOCK-03: non-root user needs write permissions)
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Production CMD: uvicorn running FastAPI (includes MCP /mcp mount)
CMD ["uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
