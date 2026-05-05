# Roadmap: AI Hedge Fund MCP Server

## Overview

Transform the existing AI hedge fund analysis engine into a Docker-containerized MCP server. Start by building the MCP server core with all trading analysis tools and error handling, then add dual transport (stdio + Streamable HTTP) with discovery resources and workflow prompts, and finally package everything into a single Docker container with Compose orchestration and external agent validation.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: MCP Server Core & Tool Adapters** - FastMCP server with all analyst, data, risk, portfolio, and backtest tools plus error handling
- [ ] **Phase 2: Transport, Discovery & Health** - Dual transport (stdio + Streamable HTTP), MCP Resources/Prompts, and health endpoint
- [ ] **Phase 3: Docker Containerization & Agent Network** - Single-container Docker image, Compose orchestration, and external agent validation
- [x] **Phase 4: Milestone Cleanup & Debt Resolution** - Documentation updates, code cleanup, Docker HEALTHCHECK, and integration hardening from v1 audit

## Phase Details

### Phase 1: MCP Server Core & Tool Adapters
**Goal**: All core trading analysis capabilities are callable as MCP tools returning structured results
**Depends on**: Nothing (first phase)
**Requirements**: MCORE-01, MCORE-02, MCORE-03, MCORE-04, MCORE-05, DATA-01, DATA-02, DATA-03, DATA-04, ANLY-01, ANLY-02, ANLY-03, ANLY-04, ANLY-05, RISK-01, RISK-02, BACK-01, BACK-02, ERR-01, ERR-02, ERR-03
**Success Criteria** (what must be TRUE):
  1. An MCP client can call `run_analyst` with a ticker and analyst ID, and receive a structured trading signal (bullish/bearish/neutral with confidence and reasoning)
  2. An MCP client can call `run_hedge_fund` with multiple tickers and receive complete portfolio decisions (buy/sell/hold) from the full pipeline
  3. An MCP client can call `get_prices`, `get_financial_metrics`, `get_insider_trades`, and `get_company_news` and receive real financial data for any valid ticker
  4. An MCP client can call `run_backtest` and receive performance metrics (Sharpe, Sortino, max drawdown) with progress notifications during execution
  5. When API keys are missing or data fetches fail, tools return structured error responses with clear messages instead of exceptions or silent failures
**Plans**: 3 plans

Plans:
- [x] 01-01: MCP 服务器基础设施 + 数据获取工具 (Wave 1)
- [x] 01-02: 分析师 + 风险管理 + 投资组合工具 (Wave 1)
- [x] 01-03: 回测工具 + FastAPI 集成 + 错误处理 (Wave 2)

### Phase 2: Transport, Discovery & Health
**Goal**: The MCP server is accessible via both stdio and HTTP transports, self-documenting through Resources and Prompts, and health-checkable
**Depends on**: Phase 1
**Requirements**: TRNS-01, TRNS-02, TRNS-03, RSRC-01, RSRC-02, RPMT-01, RPMT-02, RPMT-03, HLTH-01
**Success Criteria** (what must be TRUE):
  1. A local MCP client can connect via stdio transport and invoke any tool without protocol errors from stdout pollution
  2. A remote MCP client can connect via Streamable HTTP to `/mcp` endpoint and invoke any tool, with MCP and FastAPI REST API both serving on the same uvicorn process
  3. An MCP client can read `analyst://{analyst_id}` resources to discover each analyst's profile and `analysts://list` to enumerate all 19 available analysts
  4. An MCP client can use the `analyze_stock`, `compare_analysts`, and `full_due_diligence` prompts to get pre-built workflow templates
  5. A `GET /health` request returns MCP server liveness and whether API keys and data sources are accessible
**Plans**: 3 plans

Plans:
- [ ] 02-01: MCP Resources (analyst://) + Stats Infrastructure (Wave 1)
- [ ] 02-02: MCP Prompts + Health Check (Wave 1)
- [ ] 02-03: Registration Wiring + Transport Integration Tests (Wave 2)

### Phase 3: Docker Containerization & Agent Network
**Goal**: The entire system runs in a single Docker container with Compose orchestration, and external agent containers can call MCP tools across the Docker network
**Depends on**: Phase 2
**Requirements**: DOCK-01, DOCK-02, DOCK-03, DOCK-04, DOCK-05, DOCK-06, DOCK-07
**Success Criteria** (what must be TRUE):
  1. `docker compose up` builds a single container image (multi-stage: Node.js frontend build + Python backend) and starts the MCP server, FastAPI, and frontend without manual steps
  2. Volume-mounted source code triggers hot-reload for both Python backend and React frontend during development
  3. The container runs as a non-root user with MCP Streamable HTTP, FastAPI, and frontend ports exposed and accessible from the host
  4. A sample external agent container connects to the MCP server via Docker network using Streamable HTTP and successfully calls at least one analysis tool
  5. Developer can use VSCode Remote Containers with the Compose configuration for full IDE support inside the container
**Plans**: 5 plans

Plans:
- [x] 03-01: 多阶段 Dockerfile 重写 + .dockerignore 更新 (Wave 1)
- [x] 03-02: 开发环境 Compose + FastAPI StaticFiles + Vite 配置 (Wave 2)
- [x] 03-03: 示例 Agent 容器 + devcontainer + Docker 文档更新 (Wave 3)
- [x] 03-04: 修复 Dockerfile 基础镜像 (node:18-alpine -> node:18-slim) 解除 npm ci 崩溃 (Wave 1, gap closure)
- [x] 03-05: 创建 Dockerfile.dev 修复开发模式 Vite 热更新 (Wave 1, gap closure)

### Phase 4: Milestone Cleanup & Debt Resolution
**Goal**: All documentation reflects v1 implementation state, code debt from milestone audit is resolved, and Docker infrastructure is production-hardened
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: (none — cleanup phase, no new functional requirements)
**Success Criteria** (what must be TRUE):
  1. REQUIREMENTS.md all 37 v1 checkboxes are `[x]` and traceability table statuses are "Done"
  2. Vite proxy rules in vite.config.ts are removed (dead code eliminated)
  3. flow-service.ts uses VITE_API_URL environment variable like other service files
  4. Dockerfile and Dockerfile.dev include HEALTHCHECK instruction targeting /health endpoint
  5. Alembic migration is integrated into Docker startup (entrypoint or init script)
**Plans**: 2 plans

Plans:
- [x] 04-01-PLAN.md — REQUIREMENTS.md 复选框 + 可追溯表更新（Phase 2/3 的 16 项要求状态标记为 Done）
- [x] 04-02-PLAN.md — Vite proxy 死代码清理 + flow-service.ts 一致性修复 + Docker HEALTHCHECK + Alembic 迁移自动化

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. MCP Server Core & Tool Adapters | 3/3 | Complete | 2026-04-30 |
| 2. Transport, Discovery & Health | 0/3 | Planning | - |
| 3. Docker Containerization & Agent Network | 5/5 | Complete | - |
| 4. Milestone Cleanup & Debt Resolution | 2/2 | Complete    | 2026-05-05 |
