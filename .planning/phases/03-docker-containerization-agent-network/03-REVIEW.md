---
phase: 03-docker-containerization-agent-network
reviewed: 2026-05-04T00:00:00Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - .devcontainer/devcontainer.json
  - .dockerignore
  - app/backend/main.py
  - app/frontend/vite.config.ts
  - docker/Dockerfile
  - docker/README.md
  - docker/agents/Dockerfile.agent
  - docker/agents/sample_agent.py
  - docker/docker-compose.dev.yml
findings:
  critical: 2
  warning: 5
  info: 3
  total: 10
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-05-04T00:00:00Z
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

Reviewed Docker containerization and agent networking files: Dockerfile (multi-stage build), docker-compose.dev.yml (dev environment with hot-reload), agent container, devcontainer config, backend CORS/MCP mount, frontend Vite proxy, and dockerignore. Found a path traversal vulnerability in the SPA static file handler, a CORS misconfiguration for Docker deployments, several correctness and robustness warnings, and minor info items.

## Critical Issues

### CR-01: Path traversal vulnerability in SPA fallback handler

**File:** `app/backend/main.py:100-105`
**Issue:** The `serve_spa` endpoint accepts arbitrary `full_path` input from the URL and directly joins it with `frontend_dist` using `os.path.join` without any validation. An attacker can use path traversal sequences (e.g., `GET /../../../etc/passwd`) to read files outside the `frontend_dist` directory. Although FastAPI's `FileResponse` may reject paths pointing to absolute locations on some platforms, the use of `os.path.join` with user input creates a classic path traversal pattern. In a Docker container running as root (or if the non-root user has read access to sensitive files), this could leak environment variables, source code, or other secrets.

```python
# Current vulnerable code:
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    file_path = os.path.join(frontend_dist, full_path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(frontend_dist, "index.html"))
```

**Fix:** Validate that the resolved path stays within `frontend_dist`:

```python
import os

@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    file_path = os.path.normpath(os.path.join(frontend_dist, full_path))
    if not file_path.startswith(os.path.normpath(frontend_dist)):
        return FileResponse(os.path.join(frontend_dist, "index.html"))
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(frontend_dist, "index.html"))
```

### CR-02: CORS origins do not cover Docker container access

**File:** `app/backend/main.py:77`
**Issue:** The CORS `allow_origins` list only includes `http://localhost:5173` and `http://127.0.0.1:5173`. When the frontend runs inside a Docker container and the browser on the host accesses it via `http://localhost:5173`, the browser's Origin header will correctly be `http://localhost:5173`. However, if any user accesses the app via the container's IP, hostname, or `0.0.0.0`, the CORS check will fail. More critically, the `sample-agent` container accesses the MCP server at `http://mcp-server:8000/mcp/` -- if the MCP server has any browser-based tools or if future web clients are served from different origins, they will be blocked. The current configuration is fragile for containerized deployments.

```python
allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Frontend URLs
```

**Fix:** Use an environment variable to configure allowed origins, defaulting to localhost:

```python
import os

ALLOWED_ORIGINS = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Then set `CORS_ORIGINS` in docker-compose.dev.yml as needed.

## Warnings

### WR-01: SPA catch-all route may shadow API routes in production

**File:** `app/backend/main.py:100`
**Issue:** The `/{full_path:path}` catch-all route is registered after `api_router` and the `/mcp` mount, which is correct for FastAPI's route matching order. However, this catch-all uses `@app.get` which registers on the main `app` object, not via the router. If any future route is accidentally added after this catch-all using `@app.get` or `@app.post`, it will never be reached because the catch-all will intercept all GET requests. The current ordering works but is fragile -- a comment warning would help, or the SPA handler should be mounted as the last item with an explicit guard.

**Fix:** Add a prominent comment:

```python
# WARNING: This catch-all MUST be the last route registered on `app`.
# Any @app.get/@app.post added AFTER this line will be unreachable.
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
```

### WR-02: `.dockerignore` excludes docker-compose files but main Dockerfile references them

**File:** `.dockerignore:40`
**Issue:** The `.dockerignore` excludes `docker/docker-compose*.yml`, `docker/agents/`, and `docker/README.md`. This is correct for the build context since the Dockerfile does not need these files. However, the `docker/docker-compose.yml` (legacy CLI mode) is also excluded from its own build context, which is fine. The real concern is that if anyone adds a Dockerfile or script inside `docker/` that needs files from `docker/agents/`, the build will silently fail. This is currently not an issue but the blanket exclusion of `docker/agents/` could cause confusion.

**Fix:** No immediate fix required, but consider narrowing the exclusion to specific files rather than the entire `docker/agents/` directory:

```
docker/docker-compose*.yml
docker/agents/Dockerfile.agent
docker/agents/sample_agent.py
docker/README.md
```

### WR-03: `sample-agent` depends on `service_started` which does not guarantee MCP readiness

**File:** `docker/docker-compose.dev.yml:53-54`
**Issue:** The `sample-agent` service uses `depends_on` with `condition: service_started`, which only ensures the `mcp-server` container has started (its process is running), not that the FastAPI/MCP server inside is actually ready to accept connections. The sample agent may attempt to connect before uvicorn has finished binding to port 8000 and the MCP session manager has initialized, leading to connection refused errors. This is especially likely on cold starts when Poetry dependencies need to be installed.

```yaml
depends_on:
  mcp-server:
    condition: service_started
```

**Fix:** Use a health check with `condition: service_healthy`. Add a health check to `mcp-server` and reference it:

```yaml
mcp-server:
  # ... existing config ...
  healthcheck:
    test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/ping')"]
    interval: 5s
    timeout: 3s
    retries: 10
    start_period: 30s

sample-agent:
  # ... existing config ...
  depends_on:
    mcp-server:
      condition: service_healthy
```

### WR-04: Dev container runs processes as root despite `remoteUser: appuser`

**File:** `.devcontainer/devcontainer.json:7`, `docker/docker-compose.dev.yml:22-26`
**Issue:** The devcontainer config sets `remoteUser: appuser`, but the `docker-compose.dev.yml` command runs `uvicorn` and `vite` without explicitly switching to that user. The `Dockerfile` switches to `appuser` via `USER appuser` at the end, so the container's default process runs as `appuser`. However, the bind-mounted volumes (`../src:/app/src`, `../app:/app/app`) may have different ownership on the host, potentially causing permission issues. The dev compose file does not set `user: appuser` explicitly, relying on the Dockerfile's `USER` directive, which is correct but fragile -- if the Dockerfile is modified, the security posture changes silently.

**Fix:** Explicitly set the user in docker-compose.dev.yml:

```yaml
mcp-server:
  # ... existing config ...
  user: appuser
```

### WR-05: `npm ci` requires `package-lock.json` but Dockerfile uses glob pattern

**File:** `docker/Dockerfile:7`
**Issue:** The Dockerfile copies `package-lock.json*` with a glob (allowing it to be absent), then runs `npm ci`. The `npm ci` command strictly requires `package-lock.json` to exist -- it will fail if the file is missing. The glob pattern suggests the build should work without a lock file, but `npm ci` will error in that case. This is a minor inconsistency that could cause confusing build failures if `package-lock.json` is accidentally deleted.

```dockerfile
COPY app/frontend/package.json app/frontend/package-lock.json* ./
RUN npm ci
```

**Fix:** Either use `npm install` (which works without a lock file) or remove the glob and ensure the lock file is always present:

```dockerfile
# Option A: Strict (recommended for reproducible builds)
COPY app/frontend/package.json app/frontend/package-lock.json ./
RUN npm ci

# Option B: Lenient (if lock file is truly optional)
COPY app/frontend/package.json app/frontend/package-lock.json* ./
RUN npm install
```

## Info

### IN-01: `ollama/ollama:latest` tag is not pinned

**File:** `docker/docker-compose.dev.yml:33`, `docker/docker-compose.yml:5`
**Issue:** Both compose files use `ollama/ollama:latest` which means builds are non-reproducible -- different runs may pull different Ollama versions. For a development environment this is acceptable, but it should be documented as intentional.

**Fix:** Pin to a specific version if reproducibility matters:

```yaml
image: ollama/ollama:0.5.4
```

### IN-02: Vite proxy entries are repetitive

**File:** `app/frontend/vite.config.ts:17-56`
**Issue:** The Vite proxy configuration has 8 separate entries that all proxy to `http://localhost:8000` with `changeOrigin: true`. These could be consolidated into a single catch-all proxy or a function-based proxy to reduce duplication.

**Fix:** Use a single proxy with a rewrite function:

```typescript
proxy: {
  "/(mcp|hedge-fund|api-keys|flows|storage|ollama|language-models|health|ping)": {
    target: "http://localhost:8000",
    changeOrigin: true,
  },
},
```

### IN-03: `docker/README.md` references `docker compose run hedge-fund` but no `hedge-fund` service in dev compose

**File:** `docker/README.md:55-57`
**Issue:** The CLI Mode section says `docker compose run hedge-fund python src/main.py --ticker AAPL,MSFT,NVDA`, but the `hedge-fund` service is defined in `docker/docker-compose.yml` (legacy), not in `docker/docker-compose.dev.yml`. The README should specify which compose file to use.

**Fix:** Update the README to specify the compose file:

```bash
docker compose -f docker/docker-compose.yml run hedge-fund python src/main.py --ticker AAPL,MSFT,NVDA
```

---

_Reviewed: 2026-05-04T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
