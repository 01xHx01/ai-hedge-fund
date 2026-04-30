---
phase: 01-mcp-server-core
verified: 2026-04-30T12:00:00Z
status: human_needed
score: 5/5 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Run full MCP test suite: poetry run pytest tests/test_mcp_server.py tests/test_mcp_tools_data.py tests/test_mcp_tools_analysts.py tests/test_mcp_tools_risk.py tests/test_mcp_tools_backtest.py tests/test_mcp_error_handling.py -v"
    expected: "All 40 tests pass (per SUMMARY claims: 21+11+8+4+3+tests = 40 total)"
    why_human: "Poetry/Python runtime not available in verification shell environment; cannot execute tests programmatically"
  - test: "Verify MCP server starts and registers 9 tools: poetry run python -c \"from src.mcp_server.server import mcp; print(len(mcp._tool_manager._tools), 'tools registered')\""
    expected: "9 tools registered: get_prices, get_financial_metrics, get_insider_trades, get_company_news, run_analyst, run_hedge_fund, run_risk_management, run_portfolio_management, run_backtest"
    why_human: "Python runtime unavailable in verification shell; SUMMARY reports 9 tools registered"
  - test: "Verify FastAPI + MCP integration works end-to-end: poetry run python -c \"from app.backend.main import app; print([r.path for r in app.routes])\""
    expected: "Routes include /mcp mount point"
    why_human: "Numpy segfault on Windows/Python 3.13 prevents runtime import verification (known environment issue, not a code defect); static analysis confirms mount exists"
---

# Phase 1: MCP Server Core & Tool Adapters Verification Report

**Phase Goal:** All core trading analysis capabilities are callable as MCP tools returning structured results
**Verified:** 2026-04-30
**Status:** human_needed
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

The 5 success criteria from ROADMAP.md define what must be TRUE:

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | MCP client can call `run_analyst` with ticker + analyst ID, receive structured signal (bullish/bearish/neutral + confidence + reasoning) | VERIFIED | `src/mcp_server/tools/analysts.py` lines 79-168: `run_analyst` validates `analyst_id` against `ANALYST_CONFIG`, constructs `AgentState`, calls `agent_func` via `asyncio.to_thread`, extracts signal and returns `AnalystSignalResult(signal, confidence, reasoning, agent_id, ticker)`. Test `test_run_analyst_returns_signal` covers this. |
| 2 | MCP client can call `run_hedge_fund` with multiple tickers, receive complete portfolio decisions from full pipeline | VERIFIED | `src/mcp_server/tools/analysts.py` lines 170-340: `run_hedge_fund` compiles fresh `StateGraph` via `create_workflow(selected_analysts=analysts)`, invokes pipeline via `asyncio.to_thread`, returns `HedgeFundResult` with `analyst_signals`, `risk_analysis`, `portfolio_decisions`. Tests `test_run_hedge_fund_returns_result`, `test_selected_analysts_passed_to_workflow` cover this. |
| 3 | MCP client can call `get_prices`, `get_financial_metrics`, `get_insider_trades`, `get_company_news` and receive real financial data | VERIFIED | `src/mcp_server/tools/data.py` lines 41-206: 4 tools registered, each wraps corresponding `src/tools/api.py` function via `_call_with_timeout(asyncio.to_thread(...))`, returns typed Pydantic models (`PriceDataResult`, `MetricsDataResult`, `InsiderTradesDataResult`, `CompanyNewsDataResult`). Tests `test_get_prices_returns_price_data` etc. cover all 4. |
| 4 | MCP client can call `run_backtest` and receive performance metrics with progress notifications | VERIFIED | `src/mcp_server/tools/backtest.py` lines 20-126: `run_backtest` wraps `BacktestEngine.run_backtest()` via `asyncio.to_thread`, returns `BacktestResult(performance_metrics, portfolio_values)`. Progress notifications via `ctx.report_progress()` at 0%, 10%, 90%, 100%. Tests `test_run_backtest_returns_result`, `test_run_backtest_progress_reporting` cover this. |
| 5 | When API keys missing or data fetches fail, tools return structured error responses with clear messages | VERIFIED | All 9 tools check `resolve_api_key()` and raise `ToolError("No API key found for financial_datasets. Provide via api_keys parameter, configure in the database, or set FINANCIAL_DATASETS_API_KEY environment variable.")`. Timeout errors produce `ToolError` with timeout duration. Tests `test_missing_api_key_returns_error`, `test_tool_error_is_structured`, `test_data_tool_timeout` cover ERR-01/02/03. |

**Score:** 5/5 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mcp_server/server.py` | FastMCP instance creation and configuration | VERIFIED | FastMCP("AI Hedge Fund", stateless_http=True, json_response=True), lazy tool registration, `mcp_app = _get_mcp_app()` returns `mcp.streamable_http_app()` |
| `src/mcp_server/models.py` | All Pydantic return models | VERIFIED | 13 models: PriceDataResult, MetricsDataResult, InsiderTradesDataResult, CompanyNewsDataResult, AnalystSignalResult, TickerRiskAnalysis, RiskManagementResult, PortfolioDecisionResult, PortfolioManagementResult, AnalystSignalsByTicker, HedgeFundResult, BacktestResult, ToolErrorResult |
| `src/mcp_server/api_keys.py` | API key layered loading | VERIFIED | `resolve_api_key()` with 3-tier priority (caller > cache > env), `load_api_keys_cache()` from SQLite |
| `src/mcp_server/__main__.py` | stdio/HTTP entry + stdout suppression | VERIFIED | `sys.stdout = sys.stderr` for stdio mode, argparse with --transport/--host/--port |
| `src/mcp_server/tools/__init__.py` | Register all 4 tool modules | VERIFIED | `register_all_tools()` imports and calls `register_data_tools`, `register_analyst_tools`, `register_risk_portfolio_tools`, `register_backtest_tools` |
| `src/mcp_server/tools/data.py` | 4 data fetching MCP tools | VERIFIED | `register_data_tools()` with `get_prices`, `get_financial_metrics`, `get_insider_trades`, `get_company_news` |
| `src/mcp_server/tools/analysts.py` | run_analyst + run_hedge_fund | VERIFIED | 2 tools, `ANALYST_CONFIG` auto-discovery, `create_workflow` per-request compilation |
| `src/mcp_server/tools/risk_portfolio.py` | run_risk_management + run_portfolio_management | VERIFIED | 2 tools wrapping `risk_management_agent` and `portfolio_management_agent` |
| `src/mcp_server/tools/backtest.py` | run_backtest with progress | VERIFIED | `BacktestEngine` integration, `ctx.report_progress` at 4 stages, 600s timeout |
| `app/backend/main.py` | Lifespan migration + MCP mount | VERIFIED | `combined_lifespan` with `AsyncExitStack` composing MCP session_manager + DB init + API keys cache + Ollama check. `app.mount("/mcp", mcp_app)`. No `@app.on_event` present (only in comment). |
| `tests/test_mcp_server.py` | MCORE infrastructure tests | VERIFIED | File exists. SUMMARY reports tests for MCORE-01/03/04 passing. |
| `tests/test_mcp_tools_data.py` | Data tool tests | VERIFIED | File exists. SUMMARY reports 21 tests passing. |
| `tests/test_mcp_tools_analysts.py` | Analyst tool tests | VERIFIED | File exists. SUMMARY reports tests for ANLY-01~05 passing. |
| `tests/test_mcp_tools_risk.py` | Risk/portfolio tool tests | VERIFIED | File exists. SUMMARY reports tests for RISK-01/02 passing. |
| `tests/test_mcp_tools_backtest.py` | Backtest tool tests | VERIFIED | File exists. SUMMARY reports tests for BACK-01/02 passing. |
| `tests/test_mcp_error_handling.py` | Error handling tests | VERIFIED | File exists. SUMMARY reports tests for ERR-01/02/03 passing. |
| `pyproject.toml` | mcp[cli]>=1.25,<2 + fastapi>=0.115.0 | VERIFIED | `mcp = {version = ">=1.25,<2", extras = ["cli"]}` and `fastapi = {version = ">=0.115.0", extras = ["standard"]}` confirmed in pyproject.toml |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `tools/data.py` | `src/tools/api.py` | `asyncio.to_thread` wrapping `get_prices` etc. | WIRED | All 4 data functions wrapped via `_call_with_timeout(asyncio.to_thread(...))` |
| `tools/data.py` | `api_keys.py` | `resolve_api_key` for API key resolution | WIRED | All 4 tools call `resolve_api_key("financial_datasets", api_keys)` before fetch |
| `server.py` | `tools/__init__.py` | `register_all_tools` registration | WIRED | Lazy registration via `_register_tools()` called in `_get_mcp_app()` |
| `tools/analysts.py` | `src/utils/analysts.py` | `ANALYST_CONFIG` auto-discovery | WIRED | Lazy import `from src.utils.analysts import ANALYST_CONFIG` inside `run_analyst`, validates `analyst_id` against config (19 entries confirmed) |
| `tools/analysts.py` | `src/main.py` | `create_workflow` for StateGraph | WIRED | Lazy import `from src.main import create_workflow`, called with `selected_analysts=analysts` per request |
| `tools/analysts.py` | `src/graph/state.py` | AgentState construction | WIRED | `_build_minimal_agent_state()` constructs valid AgentState with messages/data/metadata channels |
| `tools/risk_portfolio.py` | `src/agents/risk_manager.py` | `asyncio.to_thread(risk_management_agent, ...)` | WIRED | Lazy import, `asyncio.to_thread` + `asyncio.wait_for(timeout=300)` |
| `tools/risk_portfolio.py` | `src/agents/portfolio_manager.py` | `asyncio.to_thread(portfolio_management_agent, ...)` | WIRED | Lazy import, `asyncio.to_thread` + `asyncio.wait_for(timeout=300)` |
| `tools/backtest.py` | `src/backtesting/engine.py` | `BacktestEngine` via `asyncio.to_thread` | WIRED | Lazy import `from src.backtesting.engine import BacktestEngine`, `asyncio.to_thread(engine.run_backtest)` |
| `tools/backtest.py` | MCP SDK Context | `ctx.report_progress` | WIRED | 4 progress reports: init(0%), running(10%), computing(90%), complete(100%) |
| `app/backend/main.py` | `src/mcp_server/server.py` | `Starlette Mount` + `combined_lifespan` | WIRED | `app.mount("/mcp", mcp_app)` + `await stack.enter_async_context(mcp.session_manager.run())` in lifespan |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `tools/data.py: get_prices` | `prices` list | `src.tools.api.get_prices(ticker, start_date, end_date, api_key=api_key)` via `asyncio.to_thread` | Real Financial Datasets API call | FLOWING |
| `tools/data.py: get_financial_metrics` | `metrics` list | `src.tools.api.get_financial_metrics(...)` via `asyncio.to_thread` | Real Financial Datasets API call | FLOWING |
| `tools/data.py: get_insider_trades` | `trades` list | `src.tools.api.get_insider_trades(...)` via `asyncio.to_thread` | Real Financial Datasets API call | FLOWING |
| `tools/data.py: get_company_news` | `news` list | `src.tools.api.get_company_news(...)` via `asyncio.to_thread` | Real Financial Datasets API call | FLOWING |
| `tools/analysts.py: run_analyst` | `result` dict | `ANALYST_CONFIG[analyst_id]["agent_func"](state, analyst_id)` via `asyncio.to_thread` | LLM-powered analysis (requires API key + LLM) | FLOWING |
| `tools/analysts.py: run_hedge_fund` | `final_state` dict | `agent.invoke(initial_state)` via `asyncio.to_thread` | Full pipeline: parallel analysts -> risk -> portfolio | FLOWING |
| `tools/risk_portfolio.py: run_risk_management` | `result` dict | `risk_management_agent(state, "risk_management_agent")` via `asyncio.to_thread` | LLM + market data analysis | FLOWING |
| `tools/risk_portfolio.py: run_portfolio_management` | `result` dict | `portfolio_management_agent(state, "portfolio_manager")` via `asyncio.to_thread` | LLM + signals + risk analysis | FLOWING |
| `tools/backtest.py: run_backtest` | `metrics` dict | `BacktestEngine.run_backtest()` via `asyncio.to_thread` | Real backtesting engine (iterates daily, calls workflow per day) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| MCP test suite | `poetry run pytest tests/test_mcp_*.py -v` | Poetry unavailable in verification shell | SKIP |
| MCP server creation | `poetry run python -c "from src.mcp_server.server import mcp; print(mcp.name)"` | Poetry unavailable | SKIP |
| ANALYST_CONFIG count | Source code analysis | 19 analysts confirmed (order 0-18 in `src/utils/analysts.py`) | PASS |
| FastAPI mount | Static grep of `app.mount("/mcp", mcp_app)` | Found at `app/backend/main.py:85` | PASS |
| No `@app.on_event` | Static grep of `on_event` in main.py | Only in comment (line 22: "Old @app.on_event...") | PASS |

Step 7b note: 3 checks skipped due to Poetry/Python runtime unavailability in verification environment. These map directly to the human verification items in Step 8.

### Requirements Coverage

| Requirement | Plan | Description | Status | Evidence |
|-------------|------|-------------|--------|----------|
| MCORE-01 | 01-01 | FastMCP SDK + ASGI sub-app mount | SATISFIED | `server.py`: FastMCP("AI Hedge Fund"), `main.py`: `app.mount("/mcp", mcp_app)` |
| MCORE-02 | 01-03 | Lifespan migration from `@app.on_event` | SATISFIED | `main.py`: `combined_lifespan` with `AsyncExitStack`, no `@app.on_event` decorator |
| MCORE-03 | 01-01 | `asyncio.to_thread()` for all sync calls | SATISFIED | All 9 tools use `asyncio.to_thread` (confirmed 10 call sites across 4 tool modules) |
| MCORE-04 | 01-01 | stdout suppressed in stdio mode | SATISFIED | `__main__.py`: `sys.stdout = sys.stderr` when `args.transport == "stdio"` |
| MCORE-05 | 01-02 | Fresh StateGraph per request | SATISFIED | `analysts.py`: `create_workflow(selected_analysts=analysts)` per call, `backtest.py`: same pattern |
| DATA-01 | 01-01 | `get_prices` tool | SATISFIED | `data.py`: `get_prices` tool wrapping `src.tools.api.get_prices`, returns `PriceDataResult` |
| DATA-02 | 01-01 | `get_financial_metrics` tool | SATISFIED | `data.py`: `get_financial_metrics` tool, returns `MetricsDataResult` |
| DATA-03 | 01-01 | `get_insider_trades` tool | SATISFIED | `data.py`: `get_insider_trades` tool, returns `InsiderTradesDataResult` |
| DATA-04 | 01-01 | `get_company_news` tool | SATISFIED | `data.py`: `get_company_news` tool, returns `CompanyNewsDataResult` |
| ANLY-01 | 01-02 | `run_analyst` tool | SATISFIED | `analysts.py`: validates analyst_id, calls agent_func, returns `AnalystSignalResult` |
| ANLY-02 | 01-02 | `run_hedge_fund` tool | SATISFIED | `analysts.py`: full pipeline via `create_workflow` + `agent.invoke`, returns `HedgeFundResult` |
| ANLY-03 | 01-02 | 19 analysts auto-discovered | SATISFIED | `analysts.py`: lazy import `ANALYST_CONFIG` with 19 entries (order 0-18) |
| ANLY-04 | 01-02 | `analysts` parameter for subset | SATISFIED | `run_hedge_fund` accepts `analysts` list, passes to `create_workflow(selected_analysts=analysts)` |
| ANLY-05 | 01-02 | `model_provider`/`model_name` parameters | SATISFIED | Both `run_analyst` and `run_hedge_fund` accept and pass model config to `AgentState.metadata` |
| RISK-01 | 01-02 | `run_risk_management` tool | SATISFIED | `risk_portfolio.py`: wraps `risk_management_agent`, returns `RiskManagementResult` |
| RISK-02 | 01-02 | `run_portfolio_management` tool | SATISFIED | `risk_portfolio.py`: wraps `portfolio_management_agent`, returns `PortfolioManagementResult` |
| BACK-01 | 01-03 | `run_backtest` tool | SATISFIED | `backtest.py`: wraps `BacktestEngine`, returns `BacktestResult` with `performance_metrics` + `portfolio_values` |
| BACK-02 | 01-03 | Progress notifications | SATISFIED | `backtest.py`: 4 `ctx.report_progress` calls at 0%, 10%, 90%, 100% |
| ERR-01 | 01-01 | Structured error responses | SATISFIED | All tools raise `ToolError` (imported from `mcp.server.fastmcp.exceptions`) for API key, timeout, validation errors |
| ERR-02 | 01-01 | Missing API key clear messages | SATISFIED | Consistent message across all tools: "No API key found for financial_datasets. Provide via api_keys parameter, configure in the database, or set FINANCIAL_DATASETS_API_KEY environment variable." |
| ERR-03 | 01-01 | Timeout limits | SATISFIED | `asyncio.wait_for` with 300s (data/analysts/risk) and 600s (backtest) timeouts, raising `ToolError` on `TimeoutError` |

No orphaned requirements: All 21 requirements from REQUIREMENTS.md Phase 1 traceability are accounted for in the plans and verified above.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| None | - | No anti-patterns found | - | - |

No TODO/FIXME/PLACEHOLDER comments, no empty implementations, no `return null`/`return {}` stubs, no `console.log`-only handlers found in `src/mcp_server/` directory.

### Human Verification Required

### 1. MCP Test Suite Execution

**Test:** Run `poetry run pytest tests/test_mcp_server.py tests/test_mcp_tools_data.py tests/test_mcp_tools_analysts.py tests/test_mcp_tools_risk.py tests/test_mcp_tools_backtest.py tests/test_mcp_error_handling.py -v`
**Expected:** All tests pass (SUMMARY reports 40 total: 21 from Plan 01, +11 from Plan 02, +8 from Plan 03)
**Why human:** Poetry/Python runtime not available in the verification shell environment. SUMMARY reports all tests passing, but this needs runtime confirmation.

### 2. MCP Server Tool Registration

**Test:** Run `poetry run python -c "from src.mcp_server.server import mcp; print(len(mcp._tool_manager._tools), 'tools registered')"`
**Expected:** "9 tools registered" with tool names: get_prices, get_financial_metrics, get_insider_trades, get_company_news, run_analyst, run_hedge_fund, run_risk_management, run_portfolio_management, run_backtest
**Why human:** Python runtime unavailable. Static code analysis confirms all 4 registration modules are imported in `tools/__init__.py` and each registers its tools, but runtime registration success needs confirmation.

### 3. FastAPI + MCP Integration

**Test:** Run `poetry run python -c "from app.backend.main import app; print([r.path for r in app.routes])"` to verify /mcp mount
**Expected:** Routes list includes `/mcp` or similar mount path
**Why human:** Known numpy segfault on Windows/Python 3.13 prevents runtime import (documented in SUMMARY as auto-fixed deviation). Static analysis confirms `app.mount("/mcp", mcp_app)` exists at line 85 of `app/backend/main.py`. Docker (Linux) deployment should work. Human should verify in their development environment or Docker context.

### Gaps Summary

No code gaps found. All 21 requirements have corresponding implementations that are substantively complete and properly wired:

- **MCORE (5/5):** FastMCP SDK, lifespan migration, asyncio.to_thread, stdout suppression, per-request StateGraph -- all verified in code.
- **DATA (4/4):** Four data fetching tools with typed Pydantic returns -- all wired to `src/tools/api.py` via `asyncio.to_thread`.
- **ANLY (5/5):** Analyst auto-discovery (19 analysts), run_analyst, run_hedge_fund, analyst subset selection, model config -- all implemented.
- **RISK (2/2):** Risk management and portfolio management tools -- both wired to core engine agents.
- **BACK (2/2):** Backtest tool with progress notifications -- wired to `BacktestEngine`.
- **ERR (3/3):** Structured errors (ToolError), clear missing-key messages, timeout limits -- all verified.

The only verification gap is **runtime confirmation** due to the Poetry/Python environment being unavailable in the verification shell. All static analysis checks (file existence, code content, import wiring, anti-pattern scanning) passed. The human verification items are confidence-building checks rather than gap closures.

---

_Verified: 2026-04-30_
_Verifier: Claude (gsd-verifier)_
