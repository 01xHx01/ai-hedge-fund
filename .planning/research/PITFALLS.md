# Domain Pitfalls

**Domain:** MCP server + Docker containerization for an existing AI hedge fund project (Python 3.11, FastAPI backend, LangGraph agents, React Flow frontend)
**Researched:** 2026-04-26

---

## Critical Pitfalls

Mistakes that cause rewrites, data corruption, or broken existing functionality.

### Pitfall 1: FastAPI Lifespan Conflict with MCP Session Manager

**What goes wrong:** The existing FastAPI app uses the deprecated `@app.on_event("startup")` handler (in `app/backend/main.py` line 32). When you mount the MCP Streamable HTTP ASGI sub-app via Starlette `Mount()`, you must also run the MCP `session_manager.run()` in a combined lifespan context. If you keep the deprecated `on_event` pattern AND add a Starlette lifespan for MCP, they silently conflict -- the MCP session manager may not start, or the FastAPI startup event may never fire, because Starlette lifespan and legacy `on_event` do not compose cleanly in all versions.

**Why it happens:** FastAPI/Starlette has two lifecycle systems (legacy events vs. modern lifespan context managers). The MCP SDK requires the modern lifespan pattern (`@asynccontextmanager`). Mixing both in one application leads to undefined ordering.

**Consequences:** MCP tools hang on initialize, or Ollama check never runs on startup, or SQLite tables are never created.

**Prevention:**
1. Migrate `app/backend/main.py` from `@app.on_event("startup")` to the modern `lifespan` parameter on `FastAPI()`.
2. Create a combined lifespan that runs both the MCP session manager AND the existing startup logic (DB table creation, Ollama check).
3. Do NOT use `@app.on_event` anywhere once lifespan is adopted.

**Detection:** If MCP initialize requests timeout, or if `Base.metadata.create_all()` never runs (tables missing), check for lifespan conflict.

**Phase:** Must be addressed in Phase 1 (MCP server integration) -- before any MCP transport testing.

---

### Pitfall 2: Synchronous Blocking Code in MCP Tool Handlers Starves the Event Loop

**What goes wrong:** Every existing agent function (`warren_buffett_agent`, `technicals_agent`, etc.) is synchronous and makes blocking HTTP calls via `requests.get()`/`requests.post()` (in `src/tools/api.py`). The data layer (`_make_api_request`) uses `time.sleep()` for rate-limit backoff (up to 150 seconds). If MCP tool handlers call these directly, they block the single asyncio event loop, making the MCP server unresponsive to all other clients.

**Why it happens:** The existing codebase was designed for CLI use where blocking is acceptable. The FastAPI backend already works around this with `run_in_executor` (see `app/backend/services/graph.py` line 137). MCP tool handlers are async by default -- calling sync code directly blocks the loop.

**Consequences:** All MCP clients hang when one tool call is processing. Streamable HTTP sessions timeout. Concurrent MCP requests serialize. The backtest tool, which runs N*tickers sequential API calls over many days, can block the entire server for minutes.

**Prevention:**
1. Wrap every sync agent/data function call in MCP tools with `asyncio.to_thread()` or `loop.run_in_executor()`.
2. Consider a dedicated thread pool executor with bounded size for MCP tool calls, separate from the FastAPI default executor.
3. Never call `requests.get/post` or `time.sleep` directly from an async MCP handler.

**Detection:** If a second MCP client cannot even get a `tools/list` response while another client is running a tool call, the event loop is blocked.

**Phase:** Must be addressed in Phase 1 (MCP server integration) -- tool handler implementation.

---

### Pitfall 3: SQLite Concurrent Access Corruption with Dual Servers

**What goes wrong:** The project uses SQLite with a file-based database at `app/backend/hedge_fund.db` (see `app/backend/database/connection.py`). SQLite does not handle concurrent writes from multiple processes well. If MCP tool handlers and FastAPI endpoints both write to the same database file from different threads (via `run_in_executor`), you can get `database is locked` errors or, worse, silent corruption.

**Why it happens:** The existing `connect_args={"check_same_thread": False}` allows multi-threaded access but does NOT make SQLite safe for concurrent writes. With MCP tools running in thread executors alongside FastAPI request handlers, write concurrency increases significantly.

**Consequences:** `OperationalError: database is locked` under load, or corrupted API key storage, or lost run history.

**Prevention:**
1. Ensure all database writes go through the same SQLAlchemy `SessionLocal` with proper session scoping.
2. Add WAL mode to SQLite: `connect_args={"check_same_thread": False}` + execute `PRAGMA journal_mode=WAL` on engine creation.
3. Keep database access on the FastAPI side only -- MCP tools should not need direct database access (they call agent functions which do not write to the DB).
4. If MCP tools must persist data, route through the existing FastAPI service layer rather than opening new DB connections.

**Detection:** Intermittent `OperationalError: database is locked` during concurrent MCP + web UI usage.

**Phase:** Phase 1 (MCP integration). Easy to miss because it only manifests under concurrent load.

---

### Pitfall 4: Stdout Pollution Breaks MCP stdio Transport

**What goes wrong:** The existing codebase is littered with `print()` calls and `show_agent_reasoning()` output that writes to stdout. The MCP stdio transport uses stdin/stdout for JSON-RPC message exchange. Any stray `print()` output corrupts the JSON-RPC stream, causing parse errors and client disconnections.

**Why it happens:** The project was built as a CLI tool where `print()` to stdout is normal. MCP stdio protocol requires stdout to contain ONLY JSON-RPC messages. Even a single `print("Starting analysis...")` between messages breaks the protocol.

**Consequences:** stdio transport is completely unusable. Clients see `JSONDecodeError` or unexpected token errors. This is not a subtle bug -- it breaks every time.

**Prevention:**
1. When running in MCP stdio mode, redirect ALL stdout output to stderr. This can be done at the process level: `sys.stdout = sys.stderr` before starting the MCP server, or by patching the `print` function.
2. Replace `show_agent_reasoning()` output with Python `logging` (which writes to stderr by default) for MCP mode.
3. Add a mode flag (`MCP_MODE=1` environment variable) that suppresses stdout output globally.
4. Test stdio transport with a simple tool first before connecting complex agents.

**Detection:** MCP stdio client reports JSON parse errors immediately on first tool call that triggers a `print()`.

**Phase:** Phase 1 (MCP stdio transport). This is the single most likely cause of "stdio doesn't work" reports.

---

### Pitfall 5: LangGraph StateGraph Not Thread-Safe Across Concurrent MCP Requests

**What goes wrong:** Multiple MCP clients calling the `run_analysis` tool concurrently will each invoke `graph.invoke()` on a compiled `StateGraph`. The existing codebase already notes this risk (see CONCERNS.md): LangGraph is not thread-safe for shared state, and the `run_in_executor` approach means concurrent requests run in different threads sharing the same process.

**Why it happens:** Each MCP tool call for analysis needs to compile a graph and invoke it. If graph instances are shared or the compilation is not isolated, concurrent invocations can corrupt the `AgentState` merge operations (`merge_dicts` in `src/graph/state.py`).

**Consequences:** Incorrect analyst signals (mixed between requests), wrong portfolio decisions, or runtime errors from corrupted state.

**Prevention:**
1. Compile a NEW StateGraph instance for every MCP tool invocation -- do not cache/reuse compiled graphs across requests.
2. Ensure `AgentState` is never shared between concurrent invocations.
3. Consider using a process pool executor (not thread pool) for graph invocations if thread safety cannot be guaranteed.
4. Test with concurrent MCP clients from the start.

**Detection:** Analyst signals from one ticker appear in another ticker's results. `merge_dicts` produces unexpected key collisions.

**Phase:** Phase 1 (MCP server integration). Test concurrent requests early.

---

### Pitfall 6: Docker Volume Mount Overwrites Container-Built Frontend

**What goes wrong:** The development docker-compose uses volume mounts for hot-reload (`../.env:/app/.env`). If you mount the entire project directory (`..:/app`) for code hot-reload, it overwrites the container's `node_modules` and any built frontend assets. The `Dockerfile` does not build the frontend (it only installs Python deps), so there are no frontend build artifacts in the container to begin with -- but a naive volume mount strategy will also prevent `npm install` from persisting inside the container.

**Why it happens:** Docker volume mounts replace container directories entirely. If you mount `./app/frontend:/app/app/frontend`, the container's `node_modules/` (if it existed) gets hidden. The current Dockerfile does not run `npm install` at all, so the frontend is not available in the container.

**Consequences:** Frontend does not load in Docker. `npm run dev` inside the container fails because `node_modules` is missing. Developers waste time figuring out why the web UI is blank.

**Prevention:**
1. Use anonymous volumes for `node_modules`: `-v /app/app/frontend/node_modules` to prevent host override.
2. Add a multi-stage Dockerfile that builds the frontend as static assets (or run `npm install && npm run build` in the Dockerfile).
3. For development mode, either run the frontend outside Docker (recommended: host-mounted dev server) or use a separate Dockerfile/service for the frontend with proper node base image.
4. The single-container approach should pre-build the frontend in the Dockerfile and serve it as static files via FastAPI.

**Detection:** Frontend returns 404 or blank page in Docker. `ls /app/app/frontend/node_modules` shows empty directory.

**Phase:** Phase 2 (Docker containerization). Address in Dockerfile design.

---

## Moderate Pitfalls

### Pitfall 7: CORS Not Configured for MCP Streamable HTTP Endpoint

**What goes wrong:** The existing FastAPI CORS middleware (`app/backend/main.py` lines 21-27) only allows `localhost:5173` origins. The MCP Streamable HTTP endpoint needs the `Mcp-Session-Id` header exposed in CORS. If the MCP endpoint is mounted as a sub-app under the same Starlette application, the CORS middleware on the parent FastAPI app does NOT automatically apply to mounted sub-applications.

**Why it happens:** Starlette/FastAPI middleware wraps the root application, but mounted sub-applications are separate ASGI applications. The `CORSMiddleware` added to the FastAPI app does not cover routes in the MCP-mounted ASGI sub-app.

**Consequences:** Browser-based MCP clients (like MCP Inspector or web-based agents) cannot read the `Mcp-Session-Id` header, breaking session management. Cross-container calls from browser-based tools fail entirely.

**Prevention:**
1. Add CORS middleware to the MCP streamable HTTP ASGI sub-app directly (as documented in MCP SDK: `CORSMiddleware` with `expose_headers=["Mcp-Session-Id"]`).
2. Or wrap the combined Starlette application (not just FastAPI) with CORS middleware.
3. Ensure `allow_methods=["GET", "POST", "DELETE"]` covers MCP transport requirements.

**Detection:** Browser-based MCP client can connect but session initialization fails. Console shows CORS header errors.

**Phase:** Phase 1 (MCP Streamable HTTP transport).

---

### Pitfall 8: Environment Variable Scattering Across Three Config Sources

**What goes wrong:** The project loads API keys from three sources: `.env` file (via `python-dotenv`), SQLite `api_keys` table (via `ApiKeyService`), and per-request parameters. MCP tool calls have no natural "request" object to pass API keys through. If MCP tools use `os.environ.get("FINANCIAL_DATASETS_API_KEY")` (as the data layer does), they will silently return empty data when the key is missing from the environment, rather than raising an error.

**Why it happens:** The data layer in `src/tools/api.py` silently returns `[]` on API errors (line 81, 87, etc.). When `api_key` is `None` and the env var is not set, the API returns 401, which is treated as "no data" rather than "authentication failure."

**Consequences:** MCP tools return empty/zero results without any error message. Analysts produce "neutral" signals because they got no data. Users think the analysis ran correctly but results are garbage.

**Prevention:**
1. Create a centralized config/service for MCP tools that hydrates API keys from the SQLite database (same as FastAPI's `ApiKeyService`).
2. Add explicit validation: if `FINANCIAL_DATASETS_API_KEY` is not set and no key is provided, the MCP tool should return an error, not empty data.
3. Pass API keys through MCP tool parameters or use a server-level configuration that reads from the database on startup.

**Detection:** MCP analysis returns all "neutral" signals with no data. Check if `analyst_signals` has empty data fields.

**Phase:** Phase 1 (MCP tool implementation). Critical for correctness.

---

### Pitfall 9: In-Memory Cache Does Not Survive Container Restarts

**What goes wrong:** The data layer uses an in-memory `Cache` class (singleton in `src/data/cache.py`) that stores API responses in Python dicts. Container restarts lose all cached data. For long-running MCP server scenarios, this means every restart triggers a flood of API calls to Financial Datasets, potentially hitting rate limits (the `_make_api_request` function has 60-150 second backoff for 429s).

**Why it happens:** The cache was designed for CLI single-run usage where memory cache is sufficient. Docker containers restart on crash, update, or Compose restart.

**Consequences:** After container restart, the first analysis request takes much longer (cold cache). Multiple tickers analyzed simultaneously after restart can trigger rate limiting (429 responses from the API), causing multi-minute delays.

**Prevention:**
1. For the initial implementation, accept cold-start behavior. Document that first request after restart will be slow.
2. Consider a file-based or Redis cache for Phase 2 (but do NOT build this in Phase 1 -- keep scope tight).
3. At minimum, add a warmup mechanism or document expected cold-start times.

**Detection:** First analysis after container restart takes 3-10x longer than subsequent runs. API logs show 429 rate limiting.

**Phase:** Phase 2 (Docker optimization). Not a blocker for Phase 1.

---

### Pitfall 10: Docker Networking `localhost` Does Not Reach Other Containers

**What goes wrong:** The existing Ollama utility defaults to `http://localhost:11434` (in `src/utils/ollama.py` line 14). When running in Docker, `localhost` inside a container refers to the container itself, not the host or other containers. External agent containers trying to reach the MCP server via `localhost:8000` will fail.

**Why it happens:** The existing `docker-compose.yml` handles this for Ollama via `OLLAMA_BASE_URL: http://ollama:11434`. But the MCP server URL for external agents needs similar DNS-based addressing. Developers often test with `localhost` on the host machine and then wonder why it fails in Docker.

**Consequences:** External agent containers cannot connect to the MCP server. "Connection refused" errors. Works on host, breaks in Docker.

**Prevention:**
1. In docker-compose.yml, define a custom network and use service names as hostnames.
2. For external agent containers, provide the MCP server URL as `http://hedge-fund:8000/mcp` (service name, not localhost).
3. Document clearly: use `host.docker.internal:8000` on Docker Desktop (Mac/Windows) for host-side access; use service name for container-to-container.
4. Add a health check endpoint that external containers can use to verify connectivity.

**Detection:** External agent container logs show `ConnectionRefusedError` or `curl: (7) Failed to connect to localhost port 8000`.

**Phase:** Phase 2 (Docker Compose networking). Must be tested with actual external agent container.

---

### Pitfall 11: MCP Streamable HTTP Path Collision with FastAPI Routes

**What goes wrong:** The MCP SDK's Streamable HTTP transport defaults to the `/mcp` path. The existing FastAPI routes use prefixes like `/hedge-fund/run`, `/hedge-fund/backtest`, `/agents`, etc. If you mount the MCP sub-app at `/mcp`, it works. But if you naively mount it at `/` or at a path that overlaps with any FastAPI route, requests are routed to the wrong handler.

**Why it happens:** Starlette routing resolves mounts before routes. A mount at `/` catches ALL requests before FastAPI routes see them. A mount at `/hedge-fund` would shadow the FastAPI `/hedge-fund/*` routes.

**Consequences:** REST API endpoints return MCP protocol errors (JSON-RPC parse failures), or MCP endpoints return 404 because FastAPI handled the request.

**Prevention:**
1. Mount the MCP sub-app at a dedicated path that does not conflict: `/mcp` is the SDK default and is safe.
2. In the combined Starlette application, define the MCP mount BEFORE FastAPI routes to ensure clean separation, or better, use the Starlette `Mount` at a distinct path.
3. Test both REST API and MCP endpoints after integration.
4. The MCP path can be customized via `FastMCP(streamable_http_path="/custom")` if needed.

**Detection:** REST API `/hedge-fund/run` returns `{"jsonrpc": "2.0", "error": ...}` or MCP endpoint returns HTML 404.

**Phase:** Phase 1 (MCP server mounting). Test immediately after first mount.

---

### Pitfall 12: MCP Tool Return Types Not Matching Existing Agent Signal Format

**What goes wrong:** Existing agents return signals as `{"signal": "bullish"|"bearish"|"neutral", "confidence": 0-100, "reasoning": str}` stored in `state["data"]["analyst_signals"]`. If MCP tools return this dict directly, the MCP SDK may wrap it in structured output format (`{"result": {...}}`), breaking client expectations.

**Why it happens:** The MCP SDK's structured output handling automatically wraps certain return types (see SDK docs: lists and generic types get wrapped in `{"result": value}`). If the return type annotation is not explicit, the SDK may add unexpected nesting.

**Consequences:** MCP clients receive double-nested data (`{"result": {"signal": "bullish"...}}`) and must handle the extra layer, or the data does not match the expected schema.

**Prevention:**
1. Define explicit Pydantic models for all MCP tool return types (e.g., `class AnalystSignal(BaseModel)` with `signal`, `confidence`, `reasoning` fields).
2. Test tool return values with the MCP Inspector before building client integrations.
3. Use `structured_output=False` on `@mcp.tool()` if the automatic wrapping causes issues.

**Detection:** MCP client receives data in unexpected format. `result.structuredContent` has extra nesting.

**Phase:** Phase 1 (MCP tool definitions). Test each tool individually.

---

## Minor Pitfalls

### Pitfall 13: Poetry Virtualenv Conflict with Docker MCP Entry Point

**What goes wrong:** The existing Dockerfile configures `poetry config virtualenvs.create false` (line 15). If the MCP server entry point uses `uvicorn` or a custom script that assumes a different Python environment layout, module imports may fail.

**Why it happens:** Poetry with `virtualenvs.create false` installs packages into the system Python. This is fine for Docker but can conflict with local development setups where Poetry uses virtualenvs.

**Consequences:** `ModuleNotFoundError` when starting the MCP server in Docker.

**Prevention:**
1. Ensure the MCP entry point script is in the `pyproject.toml` `[tool.poetry.scripts]` section.
2. Test the Docker image builds and starts correctly with `docker run --rm ai-hedge-fund python -c "from mcp.server.fastmcp import FastMCP; print('OK')"`.
3. Keep `PYTHONPATH=/app` in the Dockerfile (already present).

**Detection:** Container exits immediately with `ModuleNotFoundError`.

**Phase:** Phase 2 (Docker containerization).

---

### Pitfall 14: Windows Line Endings in Mounted Config Files

**What goes wrong:** The project is developed on Windows (the git status shows Windows paths). When `.env` files or shell scripts are volume-mounted into Linux containers, Windows-style CRLF line endings can cause parsing failures.

**Why it happens:** Docker on Windows mounts files with their original line endings. Python's `python-dotenv` handles this gracefully, but shell scripts in `run.sh` will fail with `\r: command not found`.

**Consequences:** Shell scripts in Docker fail. `.env` files usually work fine due to Python's line ending handling, but watch for edge cases.

**Prevention:**
1. Add a `.gitattributes` file with `*.sh text eol=lf` to enforce LF for shell scripts.
2. In docker-compose.yml, use `env_file:` directive instead of volume-mounting `.env` directly.
3. The existing `docker-compose.yml` uses `volumes: ../.env:/app/.env` which works but `env_file: ../.env` is cleaner.

**Detection:** Docker container logs show `/bin/sh: \r: command not found` or similar errors.

**Phase:** Phase 2 (Docker Compose configuration).

---

### Pitfall 15: MCP Session State Accumulates Memory in Long-Running Container

**What goes wrong:** The MCP Streamable HTTP transport supports stateful sessions. If using stateful mode (default), session state accumulates in memory over time. In a long-running Docker container, this can cause gradual memory growth.

**Why it happens:** Each MCP client connection creates a session. If clients connect, run analysis, and disconnect without proper session cleanup, the session objects remain in memory.

**Consequences:** Container OOM after days/weeks of operation. Memory usage grows linearly with number of unique client connections.

**Prevention:**
1. Use `stateless_http=True` and `json_response=True` on the FastMCP server (the SDK recommends this for production: "Use `stateless_http=True` and `json_response=True` for optimal scalability").
2. Stateful sessions are only needed if using MCP's server-to-client notification features (sampling, elicitation). The hedge fund tools don't need these.
3. If stateful mode is needed, configure session timeouts.

**Detection:** `docker stats` shows steadily increasing memory usage over time.

**Phase:** Phase 1 (MCP server configuration). Set `stateless_http=True` from the start.

---

### Pitfall 16: Progress Reporting Does Not Map to MCP Progress Notifications

**What goes wrong:** The existing FastAPI backend uses a custom `progress` singleton with registered handlers (`src/utils/progress.py`) to stream agent progress via SSE. MCP has its own progress reporting mechanism (`ctx.report_progress()`). These two systems are incompatible -- you cannot simply reuse the progress handler for MCP tools.

**Why it happens:** The SSE-based progress system is tightly coupled to the FastAPI StreamingResponse pattern. MCP progress is per-tool-call via the context object. The underlying agent functions don't use either system directly -- they use `print()` and `show_agent_reasoning()`.

**Consequences:** MCP clients see no progress updates during long-running analysis. Users think the tool is hung.

**Prevention:**
1. For MCP tools, implement progress reporting using `ctx.report_progress()` within the tool handler, estimating progress based on number of tickers and agents.
2. Do NOT try to bridge the existing `progress` handler system into MCP -- they serve different purposes.
3. Accept that MCP progress will be coarser-grained (per-tool, not per-agent) for the initial implementation.

**Detection:** MCP client shows "running" state for minutes with no progress updates during analysis.

**Phase:** Phase 1 (MCP tool implementation). Can be deferred to a later iteration.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| MCP server setup | Lifespan conflict (#1) | Migrate to modern lifespan, test MCP initialize works |
| MCP tool handlers | Event loop blocking (#2) | Wrap all sync code in `asyncio.to_thread()` |
| MCP stdio transport | Stdout pollution (#4) | Redirect stdout to stderr in MCP mode |
| MCP Streamable HTTP | CORS misconfiguration (#7) | Add CORS to MCP sub-app with `Mcp-Session-Id` exposure |
| MCP Streamable HTTP | Path collision (#11) | Mount at `/mcp` path exclusively |
| MCP tool definitions | Return type wrapping (#12) | Use explicit Pydantic models for return types |
| Docker image build | Frontend not included (#6) | Add frontend build step to Dockerfile |
| Docker Compose | Networking localhost (#10) | Use service names, document both host and container URLs |
| Docker Compose | Volume mount overwrites (#6) | Use anonymous volumes for node_modules |
| Environment config | API key missing silently (#8) | Validate API keys before running analysis |
| Container long-running | Memory leak from sessions (#15) | Use `stateless_http=True` from day one |
| Concurrent MCP usage | LangGraph state corruption (#5) | Compile new graph per request |

## Cross-Cutting Risk: Existing Functionality Regression

The project constraint is "preserve existing FastAPI REST API and frontend." Every phase must include regression testing of the existing web UI. The most common pattern in MCP+FastAPI integration projects is accidentally breaking existing routes while setting up MCP mounting. Specific risks:

- **Import order changes** can trigger circular imports when the MCP server module imports from `src/` and `src/` imports from `app/`.
- **ASGI application structure changes** (wrapping FastAPI in a Starlette app with mounts) can break middleware, session handling, or static file serving.
- **New dependency additions** (`mcp[cli]`) can conflict with existing pinned versions (e.g., `pydantic` version conflicts between FastAPI and MCP SDK).

**Mitigation:** Run the existing test suite (`pytest`) and manually test the web UI after every significant change.

## Sources

- MCP Python SDK README (GitHub `modelcontextprotocol/python-sdk`): Official mounting patterns, lifespan requirements, Streamable HTTP configuration -- HIGH confidence
- MCP Transport Specification (`modelcontextprotocol.io/docs/concepts/transports`): stdio vs Streamable HTTP protocol details, session management, CORS requirements -- HIGH confidence
- Project source code analysis (`app/backend/main.py`, `src/tools/api.py`, `src/graph/state.py`, `app/backend/database/connection.py`): Architecture-specific risks -- HIGH confidence
- Docker networking patterns: Standard Docker Compose networking behavior -- HIGH confidence
- LangGraph thread safety concerns: Identified in project's own `CONCERNS.md` -- HIGH confidence
