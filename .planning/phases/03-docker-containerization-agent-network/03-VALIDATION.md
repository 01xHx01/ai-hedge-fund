---
phase: 3
slug: docker-containerization-agent-network
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-05-04
updated: 2026-05-04
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

> **Note:** 此阶段以 grep 结构验证和 Docker Compose 配置验证为主。所有任务均有 `<automated>` verify 命令。Docker 集成测试（实际构建和运行容器）在执行后通过手动验证完成，记录在 Manual-Only Verifications 部分。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | DOCK-01 | T-3-01 / — | Non-root user, no privilege escalation | structural (grep) | `grep -c "FROM node:18-alpine AS frontend-builder" docker/Dockerfile && grep -c "USER appuser" docker/Dockerfile` | yes | pending |
| 03-01-02 | 01 | 1 | DOCK-01 | — | Multi-stage build produces working image | structural (grep) | `grep -c "\.planning/" .dockerignore && grep -c "\.env" .dockerignore` | yes | pending |
| 03-02-01 | 02 | 2 | DOCK-04, DOCK-05 | — | Hot-reload works via volume mount | structural (grep) | `grep -c '\.\./src:/app/src' docker/docker-compose.dev.yml && grep -c '\.\./app:/app/app' docker/docker-compose.dev.yml` | yes | pending |
| 03-02-02 | 02 | 2 | DOCK-04, DOCK-05 | — | StaticFiles + Vite proxy configuration | structural (grep) | `grep -c "StaticFiles" app/backend/main.py && grep -c "proxy" app/frontend/vite.config.ts` | yes | pending |
| 03-03-01 | 03 | 3 | DOCK-06, DOCK-07 | T-3-09 / T-3-10 | External agent can call MCP tools via Docker network | structural (grep) | `grep -c "streamable_http_client" docker/agents/sample_agent.py && grep -c "sample-agent" docker/docker-compose.dev.yml` | yes | pending |
| 03-03-02 | 03 | 3 | DOCK-07 | — | Devcontainer configuration works | structural (grep) | `grep -c "dockerComposeFile" .devcontainer/devcontainer.json && grep -c "poetry install" .devcontainer/devcontainer.json` | yes | pending |

*Status: pending / green / red / flaky*

---

## Wave 0 Requirements

- [x] `tests/conftest.py` — shared fixtures (already exists)
- [ ] `tests/test_docker.py` — stubs for DOCK-01 through DOCK-07 (optional: Docker 集成测试需要 Docker daemon)

*Note: 此阶段的自动化验证以 grep 结构验证为主（配置文件内容检查），而非传统 pytest 单元测试。Docker 相关测试需要 Docker daemon 运行，CI 环境可能需要特殊配置。主要验证手段：grep 验证 + 手动 Docker Compose 测试。*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `docker compose up` builds and starts all services | DOCK-01 | Requires Docker daemon | Run `docker compose up --build` and verify all containers start |
| Hot-reload in browser for React frontend | DOCK-02 | Requires browser interaction | Modify a React component, verify browser auto-refreshes |
| Hot-reload for Python backend | DOCK-03 | Requires file system event | Modify a Python file, verify uvicorn reloads |
| External agent container connects via Docker network | DOCK-06, DOCK-07 | Requires Docker network | Run sample agent container, verify MCP tool call succeeds |
| VSCode Remote Containers support | DOCK-07 | Requires VSCode GUI | Open project in VSCode, use "Reopen in Container" |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references (optional for Docker infrastructure)
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
