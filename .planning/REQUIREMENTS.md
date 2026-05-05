# Requirements: AI Hedge Fund MCP Server

**Defined:** 2026-04-26
**Core Value:** MCP 服务器可靠地暴露所有核心交易分析能力，外部 agent 能通过标准 MCP 协议（stdio + Streamable HTTP）调用分析师、风险管理、回测、数据获取等全部功能

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### MCP Server Core

- [x] **MCORE-01**: MCP server uses official `mcp[cli]>=1.25,<2` SDK with FastMCP, mounted as ASGI sub-app on FastAPI
- [x] **MCORE-02**: FastAPI deprecated `@app.on_event("startup")` migrated to modern lifespan context manager
- [x] **MCORE-03**: All sync agent/data calls wrapped with `asyncio.to_thread()` to avoid blocking event loop
- [x] **MCORE-04**: stdout suppressed in MCP stdio mode (redirect to stderr) to prevent protocol corruption
- [x] **MCORE-05**: Each MCP request compiles a fresh LangGraph StateGraph for thread safety

### MCP Tools — Data Fetching

- [x] **DATA-01**: Tool `get_prices` returns historical price data for a ticker and date range
- [x] **DATA-02**: Tool `get_financial_metrics` returns financial metrics for a ticker
- [x] **DATA-03**: Tool `get_insider_trades` returns insider trade data for a ticker
- [x] **DATA-04**: Tool `get_company_news` returns company news for a ticker

### MCP Tools — Analyst Agents

- [x] **ANLY-01**: Tool `run_analyst` runs a single specified analyst agent and returns its trading signal
- [x] **ANLY-02**: Tool `run_hedge_fund` runs the full pipeline (all analysts parallel -> risk -> portfolio) and returns final decisions
- [x] **ANLY-03**: All 19 analyst agents auto-discovered from `ANALYST_CONFIG` as callable tools
- [x] **ANLY-04**: Caller can specify which analysts to include in a pipeline run via `analysts` parameter
- [x] **ANLY-05**: Caller can specify LLM model provider per tool call via `model_provider` and `model_name` parameters

### MCP Tools — Risk & Portfolio

- [x] **RISK-01**: Tool `run_risk_management` runs risk management agent and returns position limits
- [x] **RISK-02**: Tool `run_portfolio_management` runs portfolio manager and returns buy/sell/hold decisions

### MCP Tools — Backtesting

- [x] **BACK-01**: Tool `run_backtest` runs strategy backtest over a date range and returns performance metrics
- [x] **BACK-02**: Backtest tool sends progress notifications via `ctx.report_progress()` for long-running operations

### MCP Transport

- [x] **TRNS-01**: stdio transport works for local/same-container MCP client connections
- [x] **TRNS-02**: Streamable HTTP transport works for cross-container network calls with `stateless_http=True`
- [x] **TRNS-03**: MCP server and FastAPI REST API coexist on single uvicorn process without port conflicts

### MCP Resources & Prompts

- [x] **RSRC-01**: Resource `analyst://{analyst_id}` returns analyst profile metadata
- [x] **RSRC-02**: Resource `analysts://list` returns all available analysts with descriptions
- [x] **RPMT-01**: Prompt `analyze_stock` provides template for stock analysis workflow
- [x] **RPMT-02**: Prompt `compare_analysts` provides template for multi-analyst comparison
- [x] **RPMT-03**: Prompt `full_due_diligence` provides template for comprehensive analysis

### Error Handling

- [x] **ERR-01**: All MCP tools return structured error responses (`isError=True`) instead of raising exceptions
- [x] **ERR-02**: Missing API keys produce clear user-friendly error messages at tool invocation time
- [x] **ERR-03**: Long-running tools respect configurable timeout limits

### Docker Containerization

- [x] **DOCK-01**: Single Dockerfile builds container image with MCP server, FastAPI backend, and React frontend
- [x] **DOCK-02**: Dockerfile uses multi-stage build (Node.js for frontend, Python for backend)
- [x] **DOCK-03**: Container runs as non-root user
- [x] **DOCK-04**: Docker Compose file provides one-command development environment with volume mounts for hot-reload
- [x] **DOCK-05**: Docker Compose exposes MCP (Streamable HTTP), FastAPI, and frontend ports
- [x] **DOCK-06**: Docker Compose includes sample external agent container demonstrating MCP client connection
- [x] **DOCK-07**: Docker Compose networking enables cross-container MCP calls between agent and server

### Health & Monitoring

- [x] **HLTH-01**: `/health` endpoint verifies MCP server liveness and dependency availability (API keys, data source)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Developer Experience

- **DX-01**: Completion handlers for ticker symbols and analyst IDs in MCP Inspector
- **DX-02**: Streaming/progressive results for analyst-by-analyst partial signal delivery

### Production Readiness

- **PROD-01**: Production deployment configuration (K8s manifests, load balancing)
- **PROD-02**: User authentication/authorization for MCP server access
- **PROD-03**: Persistent state between tool calls for multi-step workflows

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Real-time market data streaming | On-demand architecture; streaming would require completely different data layer |
| Order execution / trade placement | Educational project; execution is consumer's responsibility |
| Multi-container microservice split | User chose single-container approach |
| MCP Sampling (server-side LLM callbacks) | Server already has its own LLM integration via LangChain |
| MCP Elicitation (interactive user prompts) | Headless server in containers; no interactive user available |
| v2 Protocol-based data abstraction integration | v2 code incomplete and not integrated into main pipeline |
| Custom MCP client SDK | Standard MCP SDK clients are sufficient; document examples instead |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| MCORE-01 | Phase 1 | Done (01-01) |
| MCORE-02 | Phase 1 | Done (01-03) |
| MCORE-03 | Phase 1 | Done (01-01) |
| MCORE-04 | Phase 1 | Done (01-01) |
| MCORE-05 | Phase 1 | Done (01-02) |
| DATA-01 | Phase 1 | Done (01-01) |
| DATA-02 | Phase 1 | Done (01-01) |
| DATA-03 | Phase 1 | Done (01-01) |
| DATA-04 | Phase 1 | Done (01-01) |
| ANLY-01 | Phase 1 | Done (01-02) |
| ANLY-02 | Phase 1 | Done (01-02) |
| ANLY-03 | Phase 1 | Done (01-02) |
| ANLY-04 | Phase 1 | Done (01-02) |
| ANLY-05 | Phase 1 | Done (01-02) |
| RISK-01 | Phase 1 | Done (01-02) |
| RISK-02 | Phase 1 | Done (01-02) |
| BACK-01 | Phase 1 | Done (01-03) |
| BACK-02 | Phase 1 | Done (01-03) |
| ERR-01 | Phase 1 | Done (01-01) |
| ERR-02 | Phase 1 | Done (01-01) |
| ERR-03 | Phase 1 | Done (01-01) |
| TRNS-01 | Phase 2 | Done (02-03) |
| TRNS-02 | Phase 2 | Done (02-03) |
| TRNS-03 | Phase 2 | Done (02-03) |
| RSRC-01 | Phase 2 | Done (02-01, 02-03) |
| RSRC-02 | Phase 2 | Done (02-01, 02-03) |
| RPMT-01 | Phase 2 | Done (02-02, 02-03) |
| RPMT-02 | Phase 2 | Done (02-02, 02-03) |
| RPMT-03 | Phase 2 | Done (02-02, 02-03) |
| HLTH-01 | Phase 2 | Done (02-02) |
| DOCK-01 | Phase 3 | Done (03-01, 03-04) |
| DOCK-02 | Phase 3 | Done (03-01, 03-04) |
| DOCK-03 | Phase 3 | Done (03-01, 03-04) |
| DOCK-04 | Phase 3 | Done (03-02, 03-04, 03-05) |
| DOCK-05 | Phase 3 | Done (03-02) |
| DOCK-06 | Phase 3 | Done (03-03) |
| DOCK-07 | Phase 3 | Done (03-03) |

**Coverage:**
- v1 requirements: 37 total
- Mapped to phases: 37
- Unmapped: 0

---
*Requirements defined: 2026-04-26*
*Last updated: 2026-05-05 after Phase 4 cleanup*
