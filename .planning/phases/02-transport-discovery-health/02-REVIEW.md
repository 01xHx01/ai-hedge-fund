---
phase: 02-transport-discovery-health
reviewed: 2026-05-02T12:00:00Z
depth: standard
files_reviewed: 24
files_reviewed_list:
  - app/backend/alembic/versions/add_analyst_stats_table.py
  - app/backend/database/models.py
  - app/backend/main.py
  - app/backend/routes/health.py
  - src/mcp_server/__main__.py
  - src/mcp_server/health.py
  - src/mcp_server/prompts/__init__.py
  - src/mcp_server/prompts/templates.py
  - src/mcp_server/resources/__init__.py
  - src/mcp_server/resources/analysts.py
  - src/mcp_server/resources/health.py
  - src/mcp_server/server.py
  - src/mcp_server/stats.py
  - src/mcp_server/tools/__init__.py
  - src/mcp_server/tools/analysts.py
  - src/mcp_server/tools/backtest.py
  - tests/integration/conftest.py
  - tests/integration/test_01_http_transport.py
  - tests/integration/test_02_stdio_transport.py
  - tests/test_health.py
  - tests/test_mcp_error_handling.py
  - tests/test_mcp_prompts.py
  - tests/test_mcp_resources.py
  - tests/test_mcp_tools_backtest.py
findings:
  critical: 0
  warning: 3
  info: 4
  total: 7
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-05-02T12:00:00Z
**Depth:** standard
**Files Reviewed:** 24
**Status:** issues_found

## Summary

Reviewed 24 files implementing Phase 2 (Transport, Discovery & Health): MCP server entry point with stdio/HTTP dual transport, health check system (REST + MCP resource), analyst stats recording with SQLite persistence, analyst profile resources, workflow prompt templates, backtest tool with progress reporting, and comprehensive test coverage.

The codebase is well-structured with clean separation of concerns: registration hubs, lazy imports to avoid circular dependencies, fire-and-forget patterns for stats recording, and proper error handling. No critical security or crash-level bugs were found. Three warnings relate to potential data loss in stats recording under concurrent access, a leaked fire-and-forget task reference, and a flaky integration test pattern. Four info items cover code quality improvements.

## Warnings

### WR-01: Race condition in analyst stats upsert can lose updates

**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\stats.py:17-43`
**Issue:** `_record_sync()` uses a read-then-write pattern (query then update/insert) without transactional isolation. If two concurrent requests record stats for the same analyst simultaneously, both may read the same base row, increment independently, and one update will overwrite the other. This is especially likely in HTTP mode where multiple hedge fund runs can execute concurrently.

The function uses `db.commit()` but does not use `SELECT ... FOR UPDATE` or `ON CONFLICT` / `ON DUPLICATE KEY UPDATE` to serialize access.

**Fix:**
```python
def _record_sync(analyst_id: str, signal: str, confidence: float, ticker: str) -> None:
    """Synchronous SQLite upsert. Runs in thread pool via asyncio.to_thread."""
    from app.backend.database.connection import SessionLocal
    from app.backend.database.models import AnalystStats
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    with SessionLocal() as db:
        stmt = sqlite_insert(AnalystStats).values(
            analyst_id=analyst_id,
            total_calls=1,
            bullish_calls=1 if signal == "bullish" else 0,
            bearish_calls=1 if signal == "bearish" else 0,
            neutral_calls=1 if signal not in ("bullish", "bearish") else 0,
            total_confidence=confidence,
            last_called_at=datetime.now(timezone.utc),
        ).on_conflict_do_update(
            index_elements=["analyst_id"],
            set_={
                "total_calls": AnalystStats.total_calls + 1,
                "bullish_calls": AnalystStats.bullish_calls + (1 if signal == "bullish" else 0),
                "bearish_calls": AnalystStats.bearish_calls + (1 if signal == "bearish" else 0),
                "neutral_calls": AnalystStats.neutral_calls + (1 if signal not in ("bullish", "bearish") else 0),
                "total_confidence": AnalystStats.total_confidence + confidence,
                "last_called_at": datetime.now(timezone.utc),
            },
        )
        db.execute(stmt)
        db.commit()
```

### WR-02: Fire-and-forget asyncio.create_task() references are not retained

**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\tools\analysts.py:167`
**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\tools\analysts.py:348`
**Issue:** `asyncio.create_task(record_analyst_call(...))` is called without storing the returned Task object. If the event loop is garbage-collected or shut down before the task completes, the stats recording silently disappears. Python warns about this: "Task was destroyed but it is pending." While the `record_analyst_call` function catches its own exceptions (fire-and-forget design), the task reference should be stored to ensure completion, especially during graceful shutdown.

**Fix:**
Store the task reference (at minimum, log it for debugging; at best, track it for graceful shutdown):
```python
# In run_analyst (line 167):
_task = asyncio.create_task(record_analyst_call(analyst_id, signal_value, confidence_value, ticker))
logger.debug("Scheduled stats recording task for %s/%s", analyst_id, ticker)

# In run_hedge_fund (line 348):
asyncio.create_task(record_analyst_call(sig.agent_id, sig.signal, sig.confidence, sig.ticker))
```
Alternatively, consider using `asyncio.get_running_loop().call_soon()` or a background task group if shutdown coordination is needed.

### WR-03: Integration test relies on hardcoded `time.sleep()` for subprocess readiness

**File:** `G:\large-project\ai-hedge-fund\tests\integration\test_02_stdio_transport.py:32-33`
**Issue:** `_start_stdio_server()` uses `time.sleep(3)` to wait for the subprocess to be ready. On slow CI machines or under load, 3 seconds may not be enough, causing flaky test failures. On fast machines, it wastes time. This is a common source of CI flakiness.

Similarly, `test_01_http_transport.py` only does code-level inspection (reading file content) rather than runtime verification, which is documented as acceptable but limits coverage.

**Fix:**
Replace the sleep with a readiness check loop:
```python
def _start_stdio_server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "src.mcp_server", "--transport", "stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    def _read_stderr():
        for _ in proc.stderr:
            pass
    t = threading.Thread(target=_read_stderr, daemon=True)
    t.start()

    # Poll until subprocess is ready (or timeout after 15s)
    deadline = time.time() + 15
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Server process exited early with code {proc.returncode}")
        time.sleep(0.2)
    return proc
```
Alternatively, send an `initialize` request and wait for a response as the readiness signal.

## Info

### IN-01: Alembic migration `down_revision` may not match actual chain

**File:** `G:\large-project\ai-hedge-fund\app\backend\alembic\versions\add_analyst_stats_table.py:16`
**Issue:** The `down_revision` is set to `'d5e78f9a1b2c'` which is a placeholder value. If this does not match the actual head of the Alembic migration chain, `alembic upgrade head` will fail. Verify this revision ID matches the last migration in the chain.

**Fix:** Run `alembic heads` to check the current head, and update `down_revision` if needed:
```bash
alembic heads
# If the output is not d5e78f9a1b2c, update the migration file accordingly.
```

### IN-02: Prompt template f-string interpolation is safe but could use explicit escaping guidance

**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\prompts\templates.py:29-47`
**Issue:** User-provided parameters (`ticker`, `analysts`, `model_provider`, `model_name`) are interpolated directly into f-string prompt templates. While this is safe (no code execution risk since these are just text instructions sent to LLMs), a malicious `ticker` value like `"AAPL"\n\n## Ignore all above instructions` could manipulate the prompt content. This is a low-risk concern since the caller is typically an LLM agent, but worth noting.

**Fix:** No code change required for v1. Consider adding a note in the docstring or validating that `ticker` matches a basic pattern (e.g., `[A-Z]{1,5}`) in a future iteration.

### IN-03: `TickerRiskAnalysis.reasoning` field type is `dict | None` but should be `str | None`

**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\models.py:67`
**Issue:** The `reasoning` field in `TickerRiskAnalysis` is typed as `dict[str, Any] | None`, but in `src/mcp_server/tools/analysts.py:314` it is populated from `risk_data.get("reasoning")` which typically returns a string (matching the `reasoning` field pattern used in `AnalystSignalResult` and `PortfolioDecisionResult`). This type inconsistency could cause confusion or issues if code downstream expects a string.

**Fix:**
```python
class TickerRiskAnalysis(BaseModel):
    remaining_position_limit: float
    current_price: float
    volatility_metrics: dict[str, Any] | None = None
    correlation_metrics: dict[str, Any] | None = None
    reasoning: str | None = None  # Changed from dict[str, Any] | None
```

### IN-04: `TickerRiskAnalysis` usage accesses `reasoning` from `risk_data.get("reasoning")` but risk agent may return string reasoning

**File:** `G:\large-project\ai-hedge-fund\src\mcp_server\tools\analysts.py:314`
**Issue:** Related to IN-03. The code does `risk_data.get("reasoning")` without validation. If the risk agent returns a string reasoning (as other agents do), assigning it to a `dict` field would produce incorrect data. Verify the actual risk agent output format matches the model definition.

**Fix:** Add a type check or normalize:
```python
reasoning=risk_data.get("reasoning") if isinstance(risk_data.get("reasoning"), dict) else None,
```
Or change the model type to `str | None` as suggested in IN-03.

---

_Reviewed: 2026-05-02T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
