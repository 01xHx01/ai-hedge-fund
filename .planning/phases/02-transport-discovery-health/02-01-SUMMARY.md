---
phase: 02-transport-discovery-health
plan: 01
subsystem: api, database
tags: [mcp-resources, fastmcp, sqlalchemy, sqlite, analyst-stats, alembic]

# Dependency graph
requires:
  - phase: 01-mcp-server-core
    provides: "FastMCP instance (stateless_http=True), ANALYST_CONFIG registry, tool registration pattern"
provides:
  - "AnalystStats ORM model with analyst_id PK and 6 stat columns"
  - "Alembic migration e2f3a4b5c6d7 for analyst_stats table"
  - "stats.py with async record_analyst_call (fire-and-forget) and sync get_analyst_stats"
  - "MCP Resources: analyst://{analyst_id} (RSRC-01) and analysts://list (RSRC-02)"
  - "resources/__init__.py registration hub following tools/__init__.py pattern"
affects: [02-02, 02-03, future-plans-needing-stats-recording]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Resource registration hub: register_resources(mcp) -> register_analyst_resources(mcp)"
    - "Fire-and-forget async stats: asyncio.to_thread wrapping sync SQLite upsert"
    - "Lazy import inside resource handlers to avoid numpy crash at module load"

key-files:
  created:
    - "app/backend/alembic/versions/add_analyst_stats_table.py"
    - "src/mcp_server/stats.py"
    - "src/mcp_server/resources/__init__.py"
    - "src/mcp_server/resources/analysts.py"
    - "tests/test_mcp_resources.py"
  modified:
    - "app/backend/database/models.py"

key-decisions:
  - "URIs without parameters (analysts://list) register in _resources, not _templates; URIs with parameters (analyst://{analyst_id}) register in _templates"
  - "AnalystStats constructor explicitly initializes all counters to 0 because SQLAlchemy Column defaults only apply at DB level, not Python object construction"
  - "Lazy import of ANALYST_CONFIG inside resource handler functions (not module level) to avoid numpy crash"

patterns-established:
  - "Resource registration hub: register_resources(mcp) mirrors register_all_tools(mcp) pattern"
  - "Resource handler function: async, returns dict/list[dict], lazy imports, validates input"
  - "Fire-and-forget stats: asyncio.to_thread + try/except + logger.warning"

requirements-completed: [RSRC-01, RSRC-02]

# Metrics
duration: 5min
completed: 2026-05-02
---

# Phase 2 Plan 1: Analyst Discovery Resources Summary

**MCP Resources for analyst discovery (analyst://{id}, analysts://list) with SQLite-backed performance statistics via AnalystStats ORM model**

## Performance

- **Duration:** 5 min
- **Started:** 2026-05-02T07:34:19Z
- **Completed:** 2026-05-02T07:40:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- AnalystStats ORM model with analyst_id PK, 6 stat columns (total_calls, bullish/bearish/neutral_calls, total_confidence, last_called_at)
- Alembic migration e2f3a4b5c6d7 chained from latest migration d5e78f9a1b2c
- Async fire-and-forget stats recording service (record_analyst_call) with computed stats retrieval (get_analyst_stats)
- MCP Resources: analyst://{analyst_id} returns individual profile + stats (RSRC-01), analysts://list returns all 19 analysts (RSRC-02)
- 13 unit tests covering ORM schema, upsert logic, fire-and-forget error handling, computed stats, resource handlers, registration

## Task Commits

Each task was committed atomically:

1. **Task 1: AnalystStats ORM + Alembic migration + stats recording service** - `e64b70b` (feat)
2. **Task 2: MCP Resources registration (analyst://, analysts://list) + Resource unit tests** - `7fe914b` (feat)

## Files Created/Modified
- `app/backend/database/models.py` - Added AnalystStats ORM model with 7 columns
- `app/backend/alembic/versions/add_analyst_stats_table.py` - Alembic migration for analyst_stats table
- `src/mcp_server/stats.py` - Async record_analyst_call() and sync get_analyst_stats()
- `src/mcp_server/resources/__init__.py` - Resource registration hub (register_resources)
- `src/mcp_server/resources/analysts.py` - analyst://{analyst_id} and analysts://list resource handlers
- `tests/test_mcp_resources.py` - 13 unit tests (6 stats + 5 resource + 3 registration)

## Decisions Made
- URIs without parameters register in `_resources` dict, URIs with template parameters register in `_templates` dict -- this is MCP SDK internal behavior discovered during testing
- AnalystStats constructor explicitly passes all counter defaults (0) because SQLAlchemy `Column(default=0)` only applies at DB insert, not at Python object creation
- Lazy import of ANALYST_CONFIG inside resource handler function bodies (not at module level) to avoid numpy crash per RESEARCH.md Pitfall 2

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] AnalystStats Python constructor missing default values**
- **Found during:** Task 1 (stats recording service tests)
- **Issue:** SQLAlchemy `Column(default=0)` only applies at DB level. When creating `AnalystStats(analyst_id=...)` in Python, all counter attributes are `None`, causing `TypeError: unsupported operand type(s) for +=: 'NoneType' and 'int'`
- **Fix:** Explicitly pass all counter defaults in the `_record_sync` constructor call: `AnalystStats(analyst_id=..., total_calls=0, bullish_calls=0, ...)`
- **Files modified:** `src/mcp_server/stats.py`
- **Verification:** test_record_analyst_call_creates_new_analyst passes
- **Committed in:** `e64b70b`

**2. [Rule 1 - Bug] Test mock SessionLocal context manager not returning mock session**
- **Found during:** Task 1 (stats tests)
- **Issue:** `patch("src.mcp_server.stats.SessionLocal")` failed with AttributeError because SessionLocal is lazy-imported inside function bodies and doesn't exist at module level. After fixing patch target to `app.backend.database.connection.SessionLocal`, the `with SessionLocal() as db:` context manager created a new MagicMock for `db` instead of returning the mock session.
- **Fix:** Set `mock_session.__enter__` and `mock_session.__exit__` explicitly on each mock session, and patch at source module (`app.backend.database.connection.SessionLocal`)
- **Files modified:** `tests/test_mcp_resources.py`
- **Verification:** All 6 stats tests pass
- **Committed in:** `e64b70b`

**3. [Rule 1 - Bug] analysts://list URI without parameters registers in _resources, not _templates**
- **Found during:** Task 2 (Resource registration tests)
- **Issue:** Plan's test pattern assumed all resources go to `_resource_manager._templates`, but FastMCP SDK stores parameterless URIs in `_resource_manager._resources` and parameterized URIs in `_templates`
- **Fix:** Updated test assertions to check `_resources["analysts://list"]` instead of `_templates["analysts://list"]`. Both `FunctionResource` and `ResourceTemplate` have `fn` and `mime_type` attributes so the call pattern is identical.
- **Files modified:** `tests/test_mcp_resources.py`
- **Verification:** All 13 tests pass
- **Committed in:** `7fe914b`

**4. [Rule 1 - Bug] Test mock config only had 1 analyst but test queried warren_buffett (index 12)**
- **Found during:** Task 2 (analyst profile test)
- **Issue:** `_make_mock_analyst_config(1)` only created `aswath_damodaran`, but test called with `analyst_id="warren_buffett"` which wasn't in the mock, causing the error dict path instead of the profile path
- **Fix:** Changed to `_make_mock_analyst_config(19)` to include all 19 analysts
- **Files modified:** `tests/test_mcp_resources.py`
- **Verification:** test_analyst_resource_returns_full_profile passes
- **Committed in:** `7fe914b`

---

**Total deviations:** 4 auto-fixed (4 bugs - all in test infrastructure or implementation correctness)
**Impact on plan:** All auto-fixes were necessary for tests to pass and implementation correctness. No scope creep. The MCP SDK internal behavior discovery (_resources vs _templates) is valuable context for future Resource plans.

## Issues Encountered
- MCP SDK stores parameterless resource URIs in `_resources` and parameterized URIs in `_templates` -- not documented in plan, discovered through runtime introspection
- SQLAlchemy Column defaults don't apply to Python object construction, only DB inserts -- needed explicit constructor arguments
- unittest.mock `__enter__`/`__exit__` on MagicMock doesn't automatically return self -- needed explicit configuration for SessionLocal context manager mocking

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: input_validation | src/mcp_server/resources/analysts.py | analyst_id validated against ANALYST_CONFIG keys; invalid IDs return error dict (T-02-01 mitigated) |
| threat_flag: sql_injection | src/mcp_server/stats.py | All SQLite queries use SQLAlchemy ORM filter_by with parameterized queries (T-02-02 mitigated) |

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- analyst_stats table migration ready to run via Alembic
- stats.py ready to be wired into MCP tool handlers (record_analyst_call after each tool invocation)
- resources/ registration hub ready for health.py resource in a future plan
- No blockers for plans 02-02 and 02-03

---
*Phase: 02-transport-discovery-health*
*Completed: 2026-05-02*
