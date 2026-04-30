---
phase: 01-mcp-server-core
plan: "02"
subsystem: mcp-server
tags: [mcp, analysts, risk, portfolio, tdd, tool-adapters]
dependency_graph:
  requires: [mcp-server-core, data-tools, typed-models, api-key-resolution]
  provides: [analyst-tools, hedge-fund-pipeline, risk-portfolio-tools]
  affects: [src/mcp_server/tools/]
tech_stack:
  added: []
  patterns: [asyncio.to_thread adapter, lazy ANALYST_CONFIG import, sys.modules mock for numpy compat, keyword-arg create_workflow]
key_files:
  created:
    - src/mcp_server/tools/analysts.py
    - src/mcp_server/tools/risk_portfolio.py
    - tests/test_mcp_tools_analysts.py
    - tests/test_mcp_tools_risk.py
  modified:
    - src/mcp_server/tools/__init__.py
decisions:
  - ANALYST_CONFIG lazy-imported inside run_analyst to avoid numpy crash at module load time
  - sys.modules mock pattern extended with all 19 agent modules + src.main + risk_manager + portfolio_manager
  - create_workflow called with keyword arg selected_analysts (not positional)
  - Test mocks configured via sys.modules direct access to ensure same reference as lazy imports
metrics:
  duration: ~23min
  completed: 2026-04-30
  tasks: 2
  files: 5
---

# Phase 01 Plan 02: Analyst, Risk & Portfolio MCP Tools Summary

Analyst tools (run_analyst + run_hedge_fund) and risk/portfolio tools (run_risk_management + run_portfolio_management) wrapping 19 auto-discovered analysts via ANALYST_CONFIG, risk_management_agent, and portfolio_management_agent as MCP tools with asyncio.to_thread, typed Pydantic returns, and per-request StateGraph compilation.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Analyst MCP tools (run_analyst + run_hedge_fund) + tests | 911fde0 | src/mcp_server/tools/analysts.py, tests/test_mcp_tools_analysts.py |
| 2 | Risk/portfolio MCP tools + tests + tool registration update | 4cbabe3 | src/mcp_server/tools/risk_portfolio.py, src/mcp_server/tools/__init__.py, tests/test_mcp_tools_risk.py |

## Verification Results

```
poetry run pytest tests/test_mcp_server.py tests/test_mcp_tools_data.py tests/test_mcp_tools_analysts.py tests/test_mcp_tools_risk.py -x -q
32 passed in 0.48s
```

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] ANALYST_CONFIG import triggers numpy access violation**
- **Found during:** Task 1 (test execution)
- **Issue:** Top-level `from src.utils.analysts import ANALYST_CONFIG` in analysts.py triggers import chain -> src.agents.* -> src.tools.api -> pandas -> numpy -> access violation on Python 3.14/Windows
- **Fix:** Changed ANALYST_CONFIG to lazy import inside run_analyst function body
- **Files modified:** src/mcp_server/tools/analysts.py
- **Commit:** 911fde0

**2. [Rule 3 - Blocking] sys.modules mock requires all agent module stubs**
- **Found during:** Task 1 (test execution)
- **Issue:** Patching src.utils.analysts.ANALYST_CONFIG triggers import of src.utils.analysts which imports all 19 agent modules. Individual agent mocks needed in sys.modules to prevent numpy crash
- **Fix:** Added all 19 agent module stubs, src.agents.risk_manager, src.agents.portfolio_manager, src.main, src.utils.progress/display/visualize/cli.input to sys.modules mock
- **Files modified:** tests/test_mcp_tools_analysts.py, tests/test_mcp_tools_risk.py
- **Commit:** 911fde0, 4cbabe3

**3. [Rule 1 - Bug] Lazy import patch targets wrong module path**
- **Found during:** Task 1 (test execution)
- **Issue:** `patch("src.mcp_server.tools.analysts.resolve_api_key")` failed because resolve_api_key is lazy-imported inside function, not a module attribute. Same for create_workflow.
- **Fix:** Changed patch targets to source modules: `src.mcp_server.api_keys.resolve_api_key` and direct `sys.modules` mock configuration for `src.main.create_workflow`
- **Files modified:** tests/test_mcp_tools_analysts.py
- **Commit:** 911fde0

**4. [Rule 1 - Bug] assert with or propagates IndexError instead of trying second branch**
- **Found during:** Task 1 (test execution)
- **Issue:** `assert call_args[0][0] == [...] or call_args.kwargs.get(...)` raised IndexError because `call_args[0]` is empty tuple when using keyword args, and the IndexError propagates before evaluating the `or` branch
- **Fix:** Changed to only check `call_args.kwargs.get("selected_analysts")` since create_workflow uses keyword arg
- **Files modified:** tests/test_mcp_tools_analysts.py
- **Commit:** 911fde0

**5. [Rule 1 - Bug] Global MagicMock state leaks between tests for portfolio agent**
- **Found during:** Task 2 (test execution)
- **Issue:** _portfolio_manager_mock was module-level global; test mock IDs diverged from lazy import IDs because register_risk_portfolio_tools captured a different auto-created attribute reference
- **Fix:** Created fresh MagicMock per test in autouse fixture for risk_manager and portfolio_manager modules; configured return_values via `sys.modules["src.agents.portfolio_manager"].portfolio_management_agent.return_value`
- **Files modified:** tests/test_mcp_tools_risk.py
- **Commit:** 4cbabe3

## Requirements Coverage

| Requirement | Status | Evidence |
|-------------|--------|----------|
| ANLY-01 | Covered | test_run_analyst_returns_signal, test_run_analyst_unknown_analyst, test_run_analyst_missing_api_key |
| ANLY-02 | Covered | test_run_hedge_fund_returns_result |
| ANLY-03 | Covered | test_analyst_config_has_19_analysts, test_all_analysts_have_agent_func |
| ANLY-04 | Covered | test_selected_analysts_passed_to_workflow |
| ANLY-05 | Covered | test_model_config_passed_to_state |
| RISK-01 | Covered | test_run_risk_management_returns_result, test_run_risk_management_missing_api_key |
| RISK-02 | Covered | test_run_portfolio_management_returns_result |
| MCORE-05 | Covered | run_hedge_fund calls create_workflow(selected_analysts=analysts) per request |

## Known Stubs

None. All tools fully implemented with typed returns and error handling.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: timeout | src/mcp_server/tools/analysts.py | asyncio.wait_for(DEFAULT_TOOL_TIMEOUT=300) for analyst and hedge fund pipeline |
| threat_flag: timeout | src/mcp_server/tools/risk_portfolio.py | asyncio.wait_for(DEFAULT_TOOL_TIMEOUT=300) for risk and portfolio agents |

Both mitigations align with T-01-07 in the plan's threat model.

## Self-Check: PASSED

All 5 created/modified files verified present. Both task commits verified in git log (911fde0, 4cbabe3). All 32 tests pass.
