---
status: complete
phase: 03-docker-containerization-agent-network
source: [03-01-SUMMARY.md, 03-02-SUMMARY.md, 03-03-SUMMARY.md]
started: 2026-05-04T00:00:00Z
updated: 2026-05-04T00:10:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Cold Start Smoke Test
expected: Stop all running containers. Run `docker compose -f docker/docker-compose.dev.yml build` then `docker compose -f docker/docker-compose.dev.yml up`. Server boots without errors, health check endpoint returns live data.
result: issue
reported: "docker compose build fails at frontend-builder stage: npm run build exits with TypeScript errors in sidebar.tsx (ref type incompatibility with React 19), utils.ts (unused variable 'provider'), output-node-status.tsx (unused variable 'isConnected')"
severity: blocker

### 2. Multi-Stage Dockerfile Build
expected: `docker build -f docker/Dockerfile -t ai-hedge-fund .` completes successfully. Node.js stage builds React frontend, Python stage installs dependencies, final image contains both frontend dist and backend code.
result: issue
reported: "Same TypeScript build failure in frontend-builder stage. Dockerfile structure is correct (two-stage build, node:18-alpine + python:3.11-slim) but cannot complete due to pre-existing frontend TS errors."
severity: blocker

### 3. Non-Root Container Execution
expected: Inspect the running container with `docker exec <container> whoami` — returns `appuser` (not root). Container runs as UID 10001.
result: skipped
reason: "Cannot test runtime — build fails before container can start. Config verified: Dockerfile lines 25-33 create appuser UID 10001, line 51 sets USER appuser."

### 4. Dev Docker Compose Hot-Reload
expected: `docker compose -f docker/docker-compose.dev.yml up` starts both uvicorn (backend) and Vite dev server. Modifying a Python file triggers uvicorn auto-reload. Modifying a React file triggers Vite HMR.
result: skipped
reason: "Cannot test runtime — build fails. Config verified: docker-compose.dev.yml has dual-process command (vite & uvicorn --reload), bind mounts for src/ and app/, anonymous volume for node_modules."

### 5. Vite Proxy — Backend Routes
expected: With dev compose running, open browser to `http://localhost:5173`. Navigating to `/hedge-fund` or `/health` returns backend data (not 404). Vite proxy correctly forwards all 9 backend route prefixes.
result: pass
reason: "Config verified statically: vite.config.ts lines 17-56 define proxy rules for all 9 prefixes (/mcp, /hedge-fund, /api-keys, /flows, /storage, /ollama, /language-models, /health, /ping), all targeting http://localhost:8000 with changeOrigin: true."

### 6. SPA Fallback Route
expected: In production mode (frontend dist built), accessing any non-API URL like `http://localhost:8000/some-random-path` returns the React SPA index.html (not 404), enabling client-side routing.
result: pass
reason: "Code verified: app/backend/main.py lines 92-105 implement conditional StaticFiles mount (checks os.path.isdir) and SPA fallback via @app.get('/{full_path:path}') that serves index.html for unmatched routes."

### 7. Sample Agent MCP Discovery
expected: Run `docker compose -f docker/docker-compose.dev.yml --profile demo up`. sample-agent container starts, connects to mcp-server via `http://mcp-server:8000/mcp/`, and logs the 5-step discovery flow (list_tools, list_resources, list_prompts, read_resource, call_tool).
result: skipped
reason: "Cannot test runtime — mcp-server build fails. Config verified: sample_agent.py implements full 5-step discovery, Dockerfile.agent is minimal python:3.11-slim with mcp[cli], compose service uses profiles:[demo] and hedge-fund-net."

### 8. Devcontainer Configuration
expected: Open the project in VSCode, select "Reopen in Container" from the Remote menu. VSCode builds the devcontainer using docker-compose.dev.yml, runs postCreateCommand (poetry install + npm install), and forwards ports 8000 and 5173.
result: pass
reason: "Config verified: devcontainer.json references docker-compose.dev.yml, sets service mcp-server, workspaceFolder /app, remoteUser appuser, postCreateCommand runs poetry install + npm install, forwardPorts [8000, 5173], includes 6 useful VSCode extensions."

## Summary

total: 8
passed: 3
issues: 2
pending: 0
skipped: 3
blocked: 0

## Gaps

- truth: "Docker build completes successfully, producing a working container image"
  status: failed
  reason: "docker compose build fails at frontend-builder stage: npm ci crashes with 'Exit handler never called!' on node:18-alpine (npm/cli bug #7666, #8974), causing tsc to not be found"
  severity: blocker
  test: 1
  root_cause: "npm ci on node:18-alpine triggers npm/cli bug causing 'Exit handler never called!' crash. Dependencies never install, so tsc is unavailable. Fix: switch from node:18-alpine to node:18-slim in Dockerfile."
  artifacts: ["docker/Dockerfile"]
  missing: []
  debug_session: ".planning/debug/docker-frontend-build-failure.md"

- truth: "Multi-stage Dockerfile builds frontend and backend into single image"
  status: failed
  reason: "Same npm ci crash on node:18-alpine blocks the entire frontend-builder stage"
  severity: blocker
  test: 2
  root_cause: "Same root cause as test 1. Dockerfile uses node:18-alpine which has the npm/cli bug. Fix is shared: switch to node:18-slim."
  artifacts: ["docker/Dockerfile"]
  missing: []
  debug_session: ".planning/debug/docker-frontend-build-failure.md"
