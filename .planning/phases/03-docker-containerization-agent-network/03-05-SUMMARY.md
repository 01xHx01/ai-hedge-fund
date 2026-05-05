---
phase: 03-docker-containerization-agent-network
plan: 05
subsystem: docker
tags: [docker, dev-mode, vite, hot-reload, nodejs]
dependency_graph:
  requires: [03-04]
  provides: [DOCK-04-full]
  affects: [docker/Dockerfile.dev, docker/docker-compose.dev.yml]
tech_stack:
  added: [Node.js 18.x in dev image]
  patterns: [setsid process detachment, reload-exclude]
key_files:
  created: [docker/Dockerfile.dev, docker/entrypoint-dev.sh]
  modified: [docker/docker-compose.dev.yml, docker/README.md]
decisions: []
metrics:
  duration: 30min
  completed_date: 2026-05-05
---

# Phase 3 Plan 05: Vite Dev Server Hot-Reload Fix Summary

Create Dockerfile.dev with Node.js for Vite dev server, fixing the root cause of non-functional React frontend hot-reload in development mode. The production Dockerfile (python:3.11-slim) lacks Node.js/npm/npx, so the dev compose command `npm install && npx vite` silently failed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Bind mount permission mismatch killed npm install**
- **Found during:** Task 2 (verification)
- **Issue:** The anonymous volume `/app/app/frontend/node_modules` in docker-compose.dev.yml was created as root-owned by Docker. When the container ran as `appuser` (UID 10001), `npm install` failed with EACCES permission denied.
- **Fix:** Removed the anonymous volume mount (no longer needed since Dockerfile.dev now includes Node.js) and removed `USER appuser` from Dockerfile.dev so the container runs as root for bind mount compatibility. The `appuser` account is still created for devcontainer `remoteUser` support.
- **Files modified:** docker/Dockerfile.dev, docker/docker-compose.dev.yml
- **Commit:** 9fdeff8

**2. [Rule 1 - Bug] Backgrounded Vite process killed by shell process group**
- **Found during:** Task 2 (verification)
- **Issue:** The inline `sh -c "... npx vite & ... uvicorn --reload"` command caused the backgrounded Vite process to be killed when uvicorn's WatchFiles reloader sent signals to the process group after detecting npm install file changes in node_modules.
- **Fix:** Replaced inline shell command with `docker/entrypoint-dev.sh` entrypoint script that uses `setsid` to fully detach Vite into a new session. Also added `--reload-exclude 'app/frontend/node_modules/*'` to uvicorn to prevent WatchFiles from triggering reloads on npm install writes.
- **Files modified:** docker/docker-compose.dev.yml, docker/entrypoint-dev.sh (new)
- **Commit:** 9fdeff8

**3. [Rule 1 - Bug] Stale anonymous volume persisted across container restarts**
- **Found during:** Task 2 (verification)
- **Issue:** Docker cached anonymous volumes from previous container starts (before Dockerfile.dev existed). These root-owned volumes persisted even after `docker compose down`, causing permission errors on restart.
- **Fix:** Required `docker volume prune -f` to clean up stale anonymous volumes. Root cause resolved by removing the anonymous volume from compose config.
- **Files modified:** None (operational fix)
- **Commit:** N/A (no code change)

## Verification Results

| Check | Result | Evidence |
|-------|--------|----------|
| docker compose build succeeds | PASS | Build completed, Node.js 18.x installed |
| curl localhost:5173 returns 200 | PASS | Vite dev server responds |
| curl localhost:8000/health returns JSON | PASS | FastAPI health endpoint responds |
| node --version in container | PASS | v18.20.8 |
| npm --version in container | PASS | 10.8.2 |
| Production Dockerfile unchanged | PASS | Still has frontend-builder stage |
| Dockerfile.dev no frontend-builder | PASS | Single-stage, no COPY --from |
| README updated | PASS | Dockerfile.dev note added |

## Architecture Notes

- **Dockerfile.dev**: Single-stage (no frontend-builder), adds Node.js 18.x via NodeSource APT, runs as root for bind mount compatibility, exposes ports 8000 + 5173
- **Dockerfile** (production): Unchanged. Multi-stage with frontend-builder, runs as appuser, only exposes port 8000
- **entrypoint-dev.sh**: Uses `setsid` for process isolation between Vite and Uvicorn, `--reload-exclude` prevents WatchFiles restart storms

## Threat Surface

No new threat surface beyond what was documented in the plan's threat model (T-03-05 through T-03-07). NodeSource APT repo uses HTTPS with `curl -fsSL`, and Dockerfile.dev is clearly separated from production.
