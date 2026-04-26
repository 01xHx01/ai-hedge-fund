# Project Research Summary

**Project:** AI Hedge Fund MCP Server
**Domain:** MCP server integration + Docker containerization for an existing multi-agent financial analysis platform
**Researched:** 2026-04-26
**Confidence:** HIGH

## Executive Summary

This project transforms an existing AI-driven hedge fund analysis engine into a Docker-containerized MCP (Model Context Protocol) server. The existing system already implements 19 persona-based analyst agents orchestrated via LangGraph, with a FastAPI REST backend and React Flow frontend. The task is to expose these capabilities through the MCP protocol so that external LLM agents in sibling containers can invoke analysis, backtesting, and data fetching as standard MCP tools -- while preserving the existing REST API and frontend unchanged.

The recommended approach uses the official Anthropic MCP Python SDK (`mcp[cli] >=1.25,<2`) with its built-in `FastMCP` class, mounted as an ASGI sub-application on the existing FastAPI server via Starlette `Mount`. A single uvicorn process serves both protocols. Stateless Streamable HTTP (`stateless_http=True, json_response=True`) handles cross-container calls; stdio transport handles local/same-container calls. Both transports share the same tool definitions. Docker Compose orchestrates the single main container plus optional external agent containers on a shared network.

The key risks are concentrated in Phase 1: the existing codebase is synchronous (blocking HTTP calls, `time.sleep`, `print()` to stdout) and was designed for CLI use, not concurrent server operation. The five critical pitfalls -- FastAPI lifespan conflict, event loop starvation from sync code, SQLite concurrent write corruption, stdout pollution breaking stdio transport, and LangGraph thread-safety issues -- must all be addressed before MCP tool handlers will work reliably. These are well-understood problems with clear mitigations (lifespan migration, `asyncio.to_thread`, WAL mode, stdout redirection, per-request graph compilation).

## Key Findings

### Recommended Stack

The stack adds a single new dependency (`mcp[cli]`) to the existing project. Everything else is already in place -- FastAPI, Pydantic v2, SQLAlchemy, LangGraph, uvicorn, and the core agent engine. The official MCP SDK is the clear choice over the third-party FastMCP framework by PrefectHQ, which adds an unnecessary dependency layer with confusing name overlap. Version pin to `>=1.25,<2` because v1.x is the stable maintenance branch while v2 on `main` has breaking changes.

**Core technologies:**
- `mcp[cli] >=1.25,<2`: Official MCP Python SDK -- FastMCP class with decorator-based tool registration, dual transport (stdio + Streamable HTTP), ASGI mounting via `streamable_http_app()`
- FastAPI (existing): REST API backend and ASGI host for MCP sub-app -- no version change needed, Starlette `Mount` handles coexistence
- `asyncio.to_thread`: Critical for wrapping existing synchronous agent functions without blocking the event loop
- Docker Compose v2 (existing): Orchestration for main container + external agent containers on shared network
- Pydantic v2 (existing): MCP tool input/output schemas -- SDK auto-generates JSON Schema from type annotations

### Expected Features

**Must have (table stakes):**
- MCP tool definitions for all 19 analyst agents, risk management, portfolio management, backtesting, and data fetching -- these are the entire purpose of the server
- Dual transport: stdio (local/same-container) and Streamable HTTP (cross-container, stateless mode)
- Proper Pydantic tool schemas with structured error responses (never let exceptions propagate to protocol layer)
- Single Dockerfile packaging MCP server + FastAPI + core engine + pre-built frontend
- Docker Compose with volume mounts for development hot-reload
- Environment variable configuration for API keys (existing `.env` pattern)

**Should have (competitive):**
- Multi-persona analyst selection via tool parameter (the unique differentiator vs generic finance MCP servers)
- MCP Resources exposing analyst metadata for agent discovery (`analyst://{id}`, `analysts://list`)
- MCP Prompts for common workflows ("Analyze with multiple perspectives", "Full due diligence")
- Docker Compose multi-agent network with sample external agent container
- Server instructions metadata for self-documenting API

**Defer (v2+):**
- Tool parameter completions (auto-complete ticker symbols and analyst IDs)
- Configurable LLM provider per tool call (the existing `get_model()` factory supports it, but adds API surface area)
- Streaming/progressive results (high complexity; synchronous model works first)
- Persistent cross-request state (conflicts with stateless HTTP design)
- File-based or Redis cache to survive container restarts

### Architecture Approach

The MCP server is a new protocol layer alongside the existing FastAPI REST API, not a replacement. A single combined ASGI application serves both protocols: FastAPI handles `/api/*` and existing routes, while FastMCP's `streamable_http_app()` is mounted at `/mcp`. Tool handlers are thin adapters that translate MCP arguments into calls to the existing core engine functions in `src/` -- no business logic duplication. The `FastMCP` class is transport-agnostic: `mcp.run(transport="stdio")` and `mcp.streamable_http_app()` both serve the same registered tools.

**Major components:**
1. **FastMCP Server** (`src/mcp/server.py`) -- Creates the FastMCP instance, orchestrates tool registration from modular registrars
2. **MCP Tool Adapters** (`src/mcp/tools/`) -- Thin wrappers organized by domain (analysis, data, backtest, portfolio) converting MCP args to core engine calls
3. **Combined ASGI Router** (`src/mcp/asgi.py`) -- Mounts FastAPI at `/` and MCP at `/mcp`, manages shared lifespan for both protocols
4. **Stdio Entrypoint** (`src/mcp/__main__.py`) -- CLI entry point for `python -m src.mcp` using stdio transport
5. **Docker Compose** -- Orchestrates main container + external agent containers on shared Docker network

### Critical Pitfalls

1. **FastAPI lifespan conflict** -- Existing `@app.on_event("startup")` must migrate to modern `lifespan` context manager to compose cleanly with MCP `session_manager.run()`. Without this, MCP initialize hangs or DB tables are never created.
2. **Synchronous blocking code starves event loop** -- All existing agent functions use blocking `requests` and `time.sleep`. Every sync call from an async MCP handler MUST be wrapped in `asyncio.to_thread()` or the entire server freezes for all clients during analysis.
3. **Stdout pollution breaks stdio transport** -- The codebase has `print()` calls everywhere. MCP stdio requires stdout to contain ONLY JSON-RPC. Redirect stdout to stderr in MCP mode (`sys.stdout = sys.stderr`).
4. **LangGraph StateGraph not thread-safe** -- Concurrent MCP requests sharing graph instances will corrupt `AgentState`. Compile a NEW StateGraph per request.
5. **SQLite concurrent write corruption** -- Add WAL mode (`PRAGMA journal_mode=WAL`) and keep DB writes on the FastAPI side only. MCP tools should not directly write to the database.

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: MCP Server Core and Tool Adapters
**Rationale:** The MCP server core and tool adapter pattern must be established first -- everything else depends on it. This phase also addresses the most critical pitfalls (lifespan migration, sync wrapping, stdout redirection, graph isolation) because they are prerequisites for any MCP functionality to work at all.
**Delivers:** Working MCP server with all analyst, risk, portfolio, data, and backtest tools, accessible via both stdio and Streamable HTTP, mounted alongside the existing FastAPI app.
**Addresses:** All table-stakes MCP features from FEATURES.md -- tool definitions, dual transport, schemas, error handling
**Avoids:** Pitfalls 1-5 (lifespan conflict, event loop blocking, stdout pollution, thread safety, SQLite corruption)

### Phase 2: MCP Resources, Prompts, and Developer Experience
**Rationale:** With core tools working, add the discovery layer (Resources for analyst metadata, Prompts for workflow templates) and developer experience features (server instructions, health endpoint). These are non-blocking enhancements that make the server self-documenting and easier to use.
**Delivers:** Analyst discovery via MCP Resources, workflow templates via MCP Prompts, server instructions, health/readiness endpoint.
**Addresses:** High-value differentiators from FEATURES.md -- multi-persona discovery, workflow templates, self-documenting server
**Avoids:** Pitfall 12 (return type wrapping) -- explicit testing of Resource/Prompt output formats

### Phase 3: Docker Containerization
**Rationale:** Docker packaging comes after the MCP server is functionally complete. The Dockerfile must build the frontend, package everything, and the Compose file must handle networking, volumes, and environment configuration. This phase validates the entire system works in containerized form.
**Delivers:** Single-container Docker image with MCP + FastAPI + frontend, Docker Compose with dev volume mounts and networking.
**Addresses:** All Docker table-stakes features from FEATURES.md -- Dockerfile, Compose, volume mounts, non-root user, port exposure
**Avoids:** Pitfalls 6 (volume mount overwrites), 10 (localhost networking), 13 (Poetry virtualenv), 14 (Windows line endings), 15 (memory leak from stateful sessions)

### Phase 4: External Agent Integration and Validation
**Rationale:** The entire point of the MCP server is external agent consumption. This phase adds the sample external agent container, validates cross-container networking end-to-end, and produces documentation. It must come last because it validates everything built in phases 1-3.
**Delivers:** Sample external agent container, end-to-end validation of MCP tool calls across Docker network, developer documentation.
**Addresses:** Docker Compose multi-agent network (differentiator from FEATURES.md), external agent connectivity requirement from PROJECT.md
**Avoids:** Pitfall 10 (localhost vs service name networking), CORS issues (pitfall 7) for browser-based clients

### Phase Ordering Rationale

- **Phase 1 is the critical path.** All five critical pitfalls must be resolved before any MCP functionality works. The tool adapter pattern is the foundation for all subsequent features.
- **Phase 2 is separated from Phase 1** to keep scope tight. Resources and Prompts are low-complexity but require the server to be functional first. Bundling them with Phase 1 would bloat the critical path.
- **Phase 3 comes after server features are complete** because Docker packaging of a broken server is wasted effort. Build-test-iterate is faster locally than in containers.
- **Phase 4 is integration validation** -- it proves the system works as designed across container boundaries. It must come last because it depends on everything else.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 1:** The exact pattern for wrapping LangGraph `StateGraph` invocation in MCP async handlers needs validation. LangGraph's async support and thread-safety behavior under `asyncio.to_thread` should be tested with a spike before committing to the adapter pattern.
- **Phase 4:** Cross-container MCP client patterns are emerging. The exact configuration for an external Python agent container connecting via Streamable HTTP to the MCP server may need research on the MCP client SDK side.

Phases with standard patterns (skip research-phase):
- **Phase 1 (tool registration):** The `@mcp.tool()` decorator pattern, Pydantic schema generation, and dual transport are thoroughly documented in the official MCP Python SDK.
- **Phase 2 (Resources/Prompts):** These are standard MCP features with clear SDK APIs. Low complexity, well-documented.
- **Phase 3 (Docker):** Standard Docker patterns for Python/Node.js multi-build, Compose networking, and volume mounts. No special research needed.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Official MCP SDK v1.27.0 verified on GitHub releases. Version pinning strategy validated. Compatibility matrix checked against existing `pyproject.toml`. Zero version conflicts expected. |
| Features | HIGH | Feature list is derived directly from existing codebase capabilities (19 agents already implemented). MCP tool wrapping is straightforward. Anti-features clearly bounded. |
| Architecture | HIGH | Starlette Mount pattern is from official MCP SDK examples. Dual transport is the SDK's standard capability. Thin adapter pattern is well-established. Existing codebase architecture is well-documented in CLAUDE.md. |
| Pitfalls | HIGH | 6 critical pitfalls identified from direct codebase analysis (`app/backend/main.py`, `src/tools/api.py`, `src/graph/state.py`). All have clear, specific mitigations. The project's own CONCERNS.md confirms the LangGraph thread-safety risk. |

**Overall confidence:** HIGH

### Gaps to Address

- **MCP tool return format for complex agent signals:** The MCP SDK's automatic wrapping of return types (structured output) may add unexpected nesting to the existing signal format `{"signal": ..., "confidence": ..., "reasoning": ...}`. Test each tool with MCP Inspector before building client integrations. Use explicit Pydantic return models.
- **LangGraph async compatibility under `asyncio.to_thread`:** The existing graph compilation and invocation is synchronous. The `asyncio.to_thread` wrapper should work but needs a spike test to confirm no deadlocks or state corruption, especially for parallel analyst dispatch within the graph.
- **Frontend build integration in Docker:** The existing Dockerfile does not build the frontend. The exact build step (`npm run build` + static file serving via FastAPI) needs validation. If the frontend always runs as a dev server, it should remain a separate Compose service.
- **API key hydration for MCP tools:** MCP tools have no request object to pass API keys through. The centralized config approach (reading from SQLite or env vars at tool invocation) needs design. The current silent-failure pattern in `src/tools/api.py` (returning empty data on auth errors) must be replaced with explicit error reporting.
- **Cache cold-start behavior after container restart:** The in-memory cache loses all data on restart, triggering API rate limits. Document expected cold-start times. Consider a warmup mechanism for a future milestone.

## Sources

### Primary (HIGH confidence)
- MCP Python SDK GitHub (modelcontextprotocol/python-sdk) v1.27.0 -- FastMCP class, Streamable HTTP transport, Starlette Mount pattern, session manager, stateless HTTP configuration, dual transport
- MCP Specification (spec.modelcontextprotocol.io, 2025-03-26 revision) -- Transport protocols, tool/resource/prompt definitions, session management
- MCP Python SDK official examples (streamable_starlette_mount.py, streamable_http_basic_mounting.py) -- Mounting patterns, lifespan management
- Existing project codebase analysis -- `app/backend/main.py`, `src/tools/api.py`, `src/graph/state.py`, `src/utils/analysts.py`, `docker/Dockerfile`, `docker/docker-compose.yml`, `pyproject.toml`

### Secondary (MEDIUM confidence)
- Docker containerization patterns for MCP servers -- standard Docker/Compose patterns well-established, MCP-specific patterns emerging
- Context7 library data for `modelcontextprotocol/python-sdk` -- API patterns validated, but version numbers stale (reported v1.12.4 vs actual v1.27.0)
- Web search findings on financial MCP servers (Alpaca MCP, yfinance MCP, Polygon MCP) -- could not verify exact URLs, but confirm the competitive landscape

### Tertiary (LOW confidence)
- PyPI package details for `mcp` -- could not access due to client challenge page; version verified via GitHub releases instead

---
*Research completed: 2026-04-26*
*Ready for roadmap: yes*
