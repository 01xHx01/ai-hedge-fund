# Milestone v1.0: MVP

**Status:** SHIPPED 2026-05-06
**Phases:** 1-4
**Total Plans:** 13

## Overview

Transform the existing AI hedge fund analysis engine into a Docker-containerized MCP server. All core trading analysis capabilities are callable as MCP tools via stdio and Streamable HTTP transports, with Docker Compose orchestration for development and external agent validation.

## Phases

### Phase 1: MCP Server Core & Tool Adapters

**Goal**: All core trading analysis capabilities are callable as MCP tools returning structured results
**Depends on**: Nothing (first phase)
**Requirements**: MCORE-01~05, DATA-01~04, ANLY-01~05, RISK-01~02, BACK-01~02, ERR-01~03
**Plans**: 3 plans

Plans:

- [x] 01-01: MCP 服务器基础设施 + 数据获取工具 (Wave 1) — completed 2026-04-30
- [x] 01-02: 分析师 + 风险管理 + 投资组合工具 (Wave 1) — completed 2026-04-30
- [x] 01-03: 回测工具 + FastAPI 集成 + 错误处理 (Wave 2) — completed 2026-04-30

**Details:**
- FastMCP server with Pydantic typed return models and layered API key resolution
- 9 MCP tools: get_prices, get_financial_metrics, get_insider_trades, get_company_news, run_analyst, run_hedge_fund, run_risk_management, run_portfolio_management, run_backtest
- 19 analyst agents auto-discovered from ANALYST_CONFIG
- asyncio.to_thread adapter for all sync core engine calls
- FastAPI lifespan migration from deprecated @app.on_event
- Starlette Mount("/mcp") for MCP + REST coexistence
- 40 unit tests passing

### Phase 2: Transport, Discovery & Health

**Goal**: MCP server accessible via stdio and HTTP, self-documenting through Resources/Prompts, health-checkable
**Depends on**: Phase 1
**Requirements**: TRNS-01~03, RSRC-01~02, RPMT-01~03, HLTH-01
**Plans**: 3 plans

Plans:

- [x] 02-01: MCP Resources (analyst://) + Stats Infrastructure (Wave 1) — completed 2026-05-02
- [x] 02-02: MCP Prompts + Health Check (Wave 1) — completed 2026-05-02
- [x] 02-03: Registration Wiring + Transport Integration Tests (Wave 2) — completed 2026-05-02

**Details:**
- MCP Resources: analyst://{id} (individual profile + stats), analysts://list (all 19 analysts)
- MCP Prompts: analyze_stock, compare_analysts, full_due_diligence
- AnalystStats ORM model with fire-and-forget async recording
- Health check dual exposure: GET /health REST + health://status MCP Resource
- Unified register_all() hub for tools + resources + prompts
- stdio and HTTP transport integration tests (5 tests)
- Fixed critical __main__.py stdout redirect bug

### Phase 3: Docker Containerization & Agent Network

**Goal**: Entire system runs in single Docker container with Compose orchestration, external agent containers can call MCP tools
**Depends on**: Phase 2
**Requirements**: DOCK-01~07
**Plans**: 5 plans

Plans:

- [x] 03-01: Multi-stage Dockerfile + .dockerignore (Wave 1) — completed 2026-05-04
- [x] 03-02: Dev Compose + FastAPI StaticFiles + Vite Config (Wave 2) — completed 2026-05-04
- [x] 03-03: Sample Agent Container + Devcontainer + Docker Docs (Wave 3) — completed 2026-05-04
- [x] 03-04: Fix Dockerfile Base Image (alpine->slim) (Wave 1, gap closure) — completed 2026-05-05
- [x] 03-05: Create Dockerfile.dev for Vite Hot-Reload (Wave 1, gap closure) — completed 2026-05-05

**Details:**
- Multi-stage Dockerfile: node:18-slim frontend build + python:3.11-slim runtime
- Non-root container (appuser UID 10001)
- docker-compose.dev.yml with volume mounts for hot-reload
- Dockerfile.dev with Node.js for Vite dev server
- entrypoint-dev.sh with setsid process isolation
- Sample MCP client agent with 5-step discovery flow
- VSCode devcontainer configuration
- Docker HEALTHCHECK on both Dockerfiles
- Alembic auto-migration in dev entrypoint

### Phase 4: Milestone Cleanup & Debt Resolution

**Goal**: All documentation reflects v1 state, code debt resolved, Docker infrastructure hardened
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: (none — cleanup phase)
**Plans**: 2 plans

Plans:

- [x] 04-01: REQUIREMENTS.md checkboxes + traceability table update — completed 2026-05-05
- [x] 04-02: Vite proxy dead code cleanup + flow-service.ts + HEALTHCHECK + Alembic — completed 2026-05-05

**Details:**
- All 37 v1 requirement checkboxes updated to [x] Done
- Traceability table fully aligned with audit results
- Removed 9 dead Vite proxy rules
- Unified flow-service.ts env var pattern with other service files
- Docker HEALTHCHECK on both Dockerfiles
- Alembic auto-migration in dev entrypoint

---

## Milestone Summary

**Key Decisions:**
- FastAPI upgraded to >=0.115.0 for anyio compatibility with mcp SDK
- Poetry switched to Python 3.13 (3.14 lacks jiter pre-built wheel)
- Lazy ANALYST_CONFIG import to avoid numpy crash at module load time
- sys.modules mock pattern for test isolation (Windows numpy compatibility)
- combined_lifespan with AsyncExitStack for MCP + DB + API keys + Ollama
- builtins.print redirect instead of sys.stdout = sys.stderr for stdio transport
- node:18-slim over node:18-alpine (npm/cli bug #7666/#8974)
- Dockerfile.dev as separate single-stage image with Node.js
- Alembic migration failure non-fatal (create_all fallback in lifespan)

**Issues Resolved:**
- FastAPI anyio version conflict with mcp SDK
- ToolError import path in mcp.server.fastmcp.exceptions
- Python 3.14 jiter pre-built wheel missing
- numpy segfault in Windows test environment
- __main__.py stdout redirect breaking MCP stdio protocol
- MCP SDK stdio_client incompatible with Windows subprocess pipes
- npm ci crash on node:18-alpine
- Python 3.11 f-string syntax errors in prompt templates
- Vite dev server not starting in production Docker image
- Bind mount permission mismatch for npm install
- Background Vite process killed by shell process group

**Issues Deferred:**
- Phase 01/02 runtime verification checks (Windows numpy MINGW limitation)
- Phase 02 UAT: 2 pending scenarios
- Nyquist validation tasks (3 phases)

**Technical Debt:**
- HTTP transport integration tests use code-level inspection (not runtime subprocess)
- Windows numpy MINGW segfault prevents full integration testing on Windows

---

_For current project status, see .planning/ROADMAP.md_
