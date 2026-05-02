---
phase: 02-transport-discovery-health
plan: 02
subsystem: api
tags: [mcp, prompts, health-check, fastapi, resources]

# Dependency graph
requires:
  - phase: 01-mcp-server-core
    provides: "FastMCP instance, tool registration pattern, server.py, api_keys.py, database/connection.py"
provides:
  - "3 MCP workflow prompts (analyze_stock, compare_analysts, full_due_diligence)"
  - "Health check shared logic (check_health + HealthStatus)"
  - "GET /health REST endpoint for ops/container probes"
  - "health://status MCP Resource for agent queries"
  - "prompts/ and resources/ registration hubs"
affects: [02-03-transport-tests, 02-01-mcp-resources]

# Tech tracking
tech-stack:
  added: []
  patterns: [prompt-registration-hub, resource-registration-hub, health-check-dual-exposure]

key-files:
  created:
    - src/mcp_server/prompts/__init__.py
    - src/mcp_server/prompts/templates.py
    - src/mcp_server/health.py
    - src/mcp_server/resources/__init__.py
    - src/mcp_server/resources/health.py
    - tests/test_mcp_prompts.py
    - tests/test_health.py
  modified:
    - app/backend/routes/health.py

key-decisions:
  - "Extracted _get_mcp_instance() helper for testability of health check"
  - "resources/__init__.py contains only health resource (analyst resources from Plan 01 not yet merged)"

patterns-established:
  - "Prompt registration hub: register_prompts(mcp) -> register_workflow_prompts(mcp)"
  - "Resource registration hub: register_resources(mcp) -> register_health_resource(mcp)"
  - "Health check dual exposure: shared check_health() used by both REST and MCP Resource"
  - "Defensive multi-strategy MCP check: _tool_manager first, session_manager fallback (A3)"

requirements-completed: [RPMT-01, RPMT-02, RPMT-03, HLTH-01]

# Metrics
duration: 3min
completed: 2026-05-02
---

# Phase 2 Plan 2: Prompts & Health Check Summary

**3 imperative-style MCP workflow prompts and dual-exposure health check (REST + MCP Resource) with defensive mid-depth monitoring**

## Performance

- **Duration:** 3 min
- **Started:** 2026-05-02T07:42:35Z
- **Completed:** 2026-05-02T07:45:57Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- 3 MCP prompts registered: analyze_stock (step-by-step workflow), compare_analysts (multi-analyst comparison), full_due_diligence (single run_hedge_fund call per D-06)
- Health check with mid-depth monitoring: MCP session state, API keys configured, SQLite reachable -- no external network requests per D-08
- Dual exposure of health check: GET /health REST endpoint for ops + health://status MCP Resource for agents per D-09
- All checks wrapped in try/except, returns degraded/unhealthy instead of raising (Pitfall 6)

## Task Commits

Each task was committed atomically (TDD: RED -> GREEN):

1. **Task 1: MCP Prompts + tests** - `054321e` (test RED) -> `415766c` (feat GREEN)
2. **Task 2: Health check + tests** - `c4819f1` (test RED) -> `f45d104` (feat GREEN)

## Files Created/Modified
- `src/mcp_server/prompts/__init__.py` - Prompt registration hub (register_prompts)
- `src/mcp_server/prompts/templates.py` - 3 workflow prompt templates (analyze_stock, compare_analysts, full_due_diligence)
- `src/mcp_server/health.py` - Shared health check logic (check_health, HealthStatus, _get_mcp_instance)
- `src/mcp_server/resources/__init__.py` - Resource registration hub (register_resources)
- `src/mcp_server/resources/health.py` - health://status MCP Resource (register_health_resource)
- `app/backend/routes/health.py` - Added GET /health endpoint (preserved existing / and /ping)
- `tests/test_mcp_prompts.py` - 15 tests for RPMT-01/02/03 and registration verification
- `tests/test_health.py` - 10 tests for HLTH-01 and D-09 health resource

## Decisions Made
- Extracted `_get_mcp_instance()` helper function in health.py for testability -- allows patching MCP instance without importing server module
- resources/__init__.py only includes health resource registration; analyst resources from Plan 01 will be added when that plan's worktree merges

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test mock targets for health check tests**
- **Found during:** Task 2 (GREEN phase)
- **Issue:** test_unhealthy_all_fail was missing engine mock patch, causing real SQLite to be used. test_health_resource_returns_dict patched wrong module path for check_health (patched resources.health instead of health module)
- **Fix:** Added `patch("app.backend.database.connection.engine", mock_engine)` to test_unhealthy_all_fail and test_exception_handling. Changed patch target from `src.mcp_server.resources.health.check_health` to `src.mcp_server.health.check_health` for resource test
- **Files modified:** tests/test_health.py
- **Verification:** All 10 tests pass
- **Committed in:** `f45d104` (Task 2 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix)
**Impact on plan:** Mock target fix necessary for test correctness. No scope creep.

## Issues Encountered
- Patching `app.backend.database.connection.engine` works for function-level `from ... import engine` because the import re-executes each call and picks up the patched module attribute
- SQLAlchemy MovedIn20Warning from declarative_base() -- pre-existing, out of scope

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Prompts and health resources ready for registration in server.py via register_all() pattern
- Plan 01 (analyst resources) needs to merge before resources/__init__.py is complete
- Plan 03 (transport integration tests) can verify health endpoint and prompts via MCP client

## TDD Gate Compliance

- RED commit exists: `054321e` (Task 1 prompts), `c4819f1` (Task 2 health)
- GREEN commit exists: `415766c` (Task 1 prompts), `f45d104` (Task 2 health)
- REFACTOR commit: not needed (no cleanup required)
- All gates satisfied.

## Self-Check: PASSED

---
*Phase: 02-transport-discovery-health*
*Completed: 2026-05-02*
