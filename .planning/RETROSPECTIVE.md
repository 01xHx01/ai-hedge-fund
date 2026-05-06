# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — MVP

**Shipped:** 2026-05-06
**Phases:** 4 | **Plans:** 13 | **Sessions:** ~6

### What Was Built
- FastMCP server with 9 typed MCP tools (data, analysts, risk, portfolio, backtest)
- Dual transport (stdio + Streamable HTTP) with MCP + REST API coexistence
- MCP Resources (analyst://, analysts://list, health://status) and Prompts (3 workflow templates)
- Multi-stage Docker containerization with dev/prod Dockerfiles
- Docker Compose orchestration with hot-reload, HEALTHCHECK, Alembic auto-migration
- Sample external agent container with 5-step MCP discovery flow
- VSCode devcontainer configuration

### What Worked
- YOLO mode for execution — auto-approval dramatically reduced context overhead
- Lazy import pattern (ANALYST_CONFIG, BacktestEngine) cleanly solved numpy crash without modifying core engine
- sys.modules mock pattern provided reliable test isolation on Windows
- Phase 4 cleanup phase was effective — caught 4 real issues (dead proxy code, env var inconsistency, missing HEALTHCHECK, missing Alembic)
- Gap closure plans (03-04, 03-05) resolved Docker build and Vite hot-reload issues efficiently
- TDD approach in Phase 2 caught bugs early (5 auto-fixed deviations across 3 plans)

### What Was Inefficient
- Phase 2 Plan 03 took 46 minutes — mostly debugging Windows-specific issues (numpy segfault, MCP SDK stdio_client hang, FastAPI 307 redirect)
- Phase 3 needed 2 gap closure plans (03-04, 03-05) after initial implementation — Docker base image choice and dev mode Vite issues could have been caught in planning
- Windows numpy MINGW segfault blocked runtime integration testing for both Phase 1 and Phase 2 — no non-Windows CI available
- HTTP transport tests use code-level inspection instead of runtime verification — acceptable workaround but reduces confidence

### Patterns Established
- **asyncio.to_thread adapter**: All sync core engine calls wrapped for async MCP context
- **Lazy import + sys.modules mock**: Windows-compatible test isolation for modules with heavy native dependencies
- **Registration hub pattern**: register_all() as single entry point for tools + resources + prompts
- **Fire-and-forget stats**: asyncio.create_task for non-blocking side effects after tool calls
- **Dual Dockerfile pattern**: Production (multi-stage, non-root) vs Dev (single-stage, root, Node.js included)
- **setsid process isolation**: Background Vite process in dev entrypoint survives uvicorn reload signals

### Key Lessons
1. **Windows numpy MINGW is a hard blocker for integration testing** — any test that imports both mcp SDK and app.backend.main (numpy-dependent) will segfault. Plan for non-Windows CI early.
2. **MCP SDK stdio_client doesn't work on Windows subprocess pipes** — raw subprocess with JSON-RPC is more reliable and portable.
3. **Don't redirect sys.stdout in MCP stdio mode** — MCP SDK uses sys.stdout.buffer for protocol output. Use builtins.print redirect instead.
4. **node:18-alpine has known npm ci bugs** — prefer node:18-slim (Debian) for Docker builds requiring npm.
5. **SQLAlchemy Column(default=N) doesn't apply to Python constructors** — must explicitly pass defaults when creating ORM objects.
6. **FastMCP stores parameterless URIs in _resources, parameterized in _templates** — not documented, discovered via runtime introspection.
7. **Docker anonymous volumes persist root ownership across restarts** — `docker volume prune -f` needed if switching from root to non-root.

### Cost Observations
- Model mix: ~60% sonnet, ~40% opus (estimation based on task complexity)
- Sessions: ~6 distinct sessions
- Notable: Phase 1 (infrastructure-heavy) was most expensive, Phase 4 (cleanup) was cheapest. Gap closure plans added ~15% overhead but prevented shipped defects.

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | ~6 | 4 | Established MCP integration patterns, Docker containerization, Windows-compatible testing |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | ~68 (40 unit + 13 resource + 15 prompts/health) | Not measured | 0 |

### Top Lessons (Verified Across Milestones)

1. Lazy import pattern is essential for test isolation with heavy native dependencies
2. Docker base image choice matters — Alpine has edge-case npm bugs, prefer Debian-slim
3. Code-level inspection is acceptable when platform limitations block runtime testing
