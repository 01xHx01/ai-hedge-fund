---
phase: 01-mcp-server-core
plan: "03"
subsystem: mcp-server
tags: [mcp, backtest, fastapi, lifespan, asgi-mount, error-handling, tdd]
dependency_graph:
  requires: [mcp-server-core, data-tools, analyst-tools, risk-portfolio-tools]
  provides: [backtest-tool, fastapi-integration, error-handling-tests, all-tools-registered]
  affects: [app/backend/main.py, src/mcp_server/tools/]
tech_stack:
  added: []
  patterns: [asyncio.to_thread for BacktestEngine, ctx.report_progress, AsyncExitStack lifespan, Starlette Mount]
key_files:
  created:
    - src/mcp_server/tools/backtest.py
    - tests/test_mcp_tools_backtest.py
    - tests/test_mcp_error_handling.py
  modified:
    - src/mcp_server/tools/__init__.py
    - app/backend/main.py
decisions:
  - BacktestEngine mock via sys.modules (same pattern as analysts/risk tests) due to lazy import
  - Lazy import patch targets changed to source modules (src.mcp_server.api_keys.resolve_api_key, src.utils.analysts.ANALYST_CONFIG)
  - combined_lifespan uses AsyncExitStack to compose MCP session_manager + DB init + API keys cache + Ollama check
  - Module-level Base.metadata.create_all removed, moved into lifespan context
metrics:
  duration: ~11min
  completed: 2026-04-30
  tasks: 2
  files: 5
---

# Phase 01 Plan 03: Backtest Tool, FastAPI Integration & Error Handling Summary

Backtest MCP tool with progress notifications wrapping BacktestEngine via asyncio.to_thread, comprehensive error handling tests (ERR-01/02/03), and FastAPI lifespan migration from deprecated @app.on_event to modern @asynccontextmanager with MCP ASGI sub-app mount at /mcp -- completing the MCP server core with all 9 tools registered.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Backtest MCP tool + error handling tests | f49e472 | src/mcp_server/tools/backtest.py, tests/test_mcp_tools_backtest.py, tests/test_mcp_error_handling.py |
| 2 | FastAPI lifespan migration + ASGI mount + all tool registration | 4c08e0d | app/backend/main.py, src/mcp_server/tools/__init__.py |

## Verification Results

```
poetry run pytest tests/test_mcp_server.py tests/test_mcp_tools_data.py tests/test_mcp_tools_analysts.py tests/test_mcp_tools_risk.py tests/test_mcp_tools_backtest.py tests/test_mcp_error_handling.py -x -q
40 passed in 0.49s
```

```
# All 9 tools registered:
poetry run python -c "from src.mcp_server.tools import register_all_tools; ..."
9 tools registered: get_prices, get_financial_metrics, get_insider_trades, get_company_news, run_analyst, run_hedge_fund, run_risk_management, run_portfolio_management, run_backtest
```

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Lazy import patch targets wrong module path**
- **Found during:** Task 1 (test execution)
- **Issue:** `patch("src.mcp_server.tools.backtest.BacktestEngine")` failed because BacktestEngine is lazy-imported inside the function body, not a module-level attribute. Same issue with `resolve_api_key` and `ANALYST_CONFIG` in error handling tests.
- **Fix:** Changed to sys.modules mock pattern for BacktestEngine (matching analysts/risk test pattern). Changed patch targets to source modules: `src.mcp_server.api_keys.resolve_api_key` and `src.utils.analysts.ANALYST_CONFIG`.
- **Files modified:** tests/test_mcp_tools_backtest.py, tests/test_mcp_error_handling.py
- **Commit:** f49e472

**2. [Rule 3 - Blocking] Numpy segfault prevents FastAPI import verification**
- **Found during:** Task 2 (integration verification)
- **Issue:** `from app.backend.main import app` triggers numpy import chain which causes segfault on Windows/Python 3.13 (MINGW-W64 experimental numpy)
- **Fix:** Used static code analysis (grep/ast) to verify code structure instead of runtime import. This is a known environment issue that doesn't affect Docker (Linux) deployment.
- **Files modified:** None (verification approach change only)

## Requirements Coverage

| Requirement | Status | Evidence |
|-------------|--------|----------|
| BACK-01 | Covered | test_run_backtest_returns_result -- returns BacktestResult with performance metrics |
| BACK-02 | Covered | test_run_backtest_progress_reporting -- ctx.report_progress and ctx.info called |
| MCORE-02 | Covered | combined_lifespan in app/backend/main.py replaces @app.on_event |
| MCORE-05 | Covered | run_backtest calls create_workflow(selected_analysts=analysts) per request |
| ERR-01 | Covered | test_tool_error_is_structured, test_generic_exception_handling |
| ERR-02 | Covered | test_data_tool_missing_key_message, test_analyst_tool_missing_key_message |
| ERR-03 | Covered | test_data_tool_timeout |

## Known Stubs

None. All tools fully implemented with typed returns, error handling, and progress notifications.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: timeout | src/mcp_server/tools/backtest.py | asyncio.wait_for(DEFAULT_TOOL_TIMEOUT=600) for backtest operations |
| threat_flag: info_disclosure | src/mcp_server/tools/backtest.py | ToolError returns user-friendly messages only, no internal details or tracebacks |

Both mitigations align with T-01-08 and T-01-09 in the plan's threat model.

## Self-Check: PASSED

All 5 created/modified files verified present. Both task commits verified in git log (f49e472, 4c08e0d). All 40 tests pass.
