# Architecture Patterns

**Domain:** MCP server integrated into existing AI hedge fund project
**Researched:** 2026-04-26

## Recommended Architecture

The MCP server is a **new protocol layer** alongside the existing FastAPI REST API, not a replacement. Both share the same core engine (`src/`). A single ASGI application serves both protocols. Docker Compose runs one container for the main service, with optional sibling containers for external agents that call in via Streamable HTTP.

```
                    Docker Network
    ================================================

    +------------------------------------------+
    |  ai-hedge-fund container                 |
    |                                          |
    |  +-----------+     +------------------+  |
    |  |  uvicorn   |     |  stdio adapter   |  |
    |  |  :8000     |     |  (entrypoint)    |  |
    |  +-----+------+     +--------+---------+  |
    |        |                      |           |
    |  +-----v----------------------v--------+  |
    |  |       Combined ASGI Application     |  |
    |  |                                      |  |
    |  |  +----------+    +----------------+ |  |
    |  |  | FastAPI   |    | FastMCP        | |  |
    |  |  | REST API  |    | streamable_http| |  |
    |  |  | /api/*    |    | /mcp           | |  |
    |  |  +-----+----+    +-------+--------+ |  |
    |  |        |                  |          |  |
    |  |  +-----v------------------v--------+|  |
    |  |  |   Shared Lifespan Manager       ||  |
    |  |  +--------------+------------------+|  |
    |  +-----------------|-------------------+  |
    |                    |                      |
    |  +-----------------v--------------------+ |
    |  |   Core Engine Layer (src/)            | |
    |  |   - Agent functions                  | |
    |  |   - LangGraph StateGraph             | |
    |  |   - LLM provider factory             | |
    |  |   - Data tools (Financial Datasets)  | |
    |  |   - Backtest engine                  | |
    |  +--------------------------------------+ |
    |                    |                      |
    |  +-----------------v--------------------+ |
    |  |   Persistence (SQLAlchemy + SQLite)  | |
    |  +--------------------------------------+ |
    +------------------------------------------+
                         |
         +---------------+---------------+
         |                               |
    +----v------+                  +------v----+
    | Frontend  |                  |  External |
    | React App |                  |  Agent    |
    | :5173     |                  |  Container|
    +-----------+                  +-----------+
    (dev only)      (calls MCP via Streamable HTTP)
```

### Component Boundaries

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| **FastMCP Server** (`src/mcp/server.py`) | Registers MCP tools/resources/prompts; handles MCP protocol messages | Core engine agents, data tools, backtest engine |
| **FastAPI App** (`app/backend/main.py`) | REST API endpoints, SSE streaming for frontend | Core engine via services layer, SQLite DB |
| **Combined ASGI Router** | Mounts FastAPI at `/` and FastMCP's `streamable_http_app()` at `/mcp` | Delegates to FastAPI or FastMCP based on path |
| **Shared Lifespan** | Initializes resources (DB, API keys, Ollama check) once for both protocols | FastMCP session_manager, FastAPI startup events |
| **MCP Tool Adapters** (`src/mcp/tools/`) | Thin wrappers converting MCP tool args to core engine function calls | Core agent functions, graph builder, data tools |
| **Stdio Entrypoint** (`src/mcp/__main__.py`) | CLI entry point for `python -m src.mcp` using stdio transport | Same FastMCP instance, different transport |
| **Docker Compose** | Orchestrates main container + external agent containers | Network aliases for inter-container MCP calls |
| **Frontend** (React + React Flow) | Visual workflow editor, unchanged | FastAPI REST/SSE (not MCP) |

### Data Flow

#### MCP Tool Call Flow (Streamable HTTP)

1. External agent container sends JSON-RPC POST to `http://hedge-fund:8000/mcp`
2. Combined ASGI router matches `/mcp` path, delegates to FastMCP's `streamable_http_app()`
3. FastMCP deserializes JSON-RPC, routes to registered tool handler
4. Tool adapter function converts MCP arguments into core engine call:
   - For analysis: builds `AgentState`, invokes LangGraph via `run_graph_async()`
   - For data: calls `src/tools/api.py` functions directly
   - For backtest: creates `BacktestEngine`, runs iteration loop
5. Core engine executes (fetches data, calls LLM, runs graph)
6. Result flows back: core engine -> tool adapter -> FastMCP -> JSON-RPC response -> HTTP response

#### MCP Tool Call Flow (stdio)

1. Local process spawns `python -m src.mcp` via subprocess
2. `FastMCP.run(transport="stdio")` reads JSON-RPC from stdin, writes to stdout
3. Same tool handlers execute; no HTTP involved
4. Result written to stdout as JSON-RPC response

#### FastAPI Flow (unchanged)

1. Frontend POSTs to `/hedge-fund/run` (SSE)
2. FastAPI route compiles React Flow graph -> LangGraph StateGraph
3. Agents execute, SSE events stream back
4. MCP layer is not involved in this path

### Dual Transport Architecture

The MCP server supports **two transports** from a single `FastMCP` instance:

```
                    +-----------------+
                    |  FastMCP("ai-   |
                    |  hedge-fund")   |
                    |  + tools,       |
                    |    resources,   |
                    |    prompts      |
                    +--------+--------+
                             |
              +--------------+--------------+
              |                             |
    +---------v---------+       +-----------v----------+
    | stdio transport    |       | streamable-http      |
    | (stdin/stdout)     |       | transport             |
    |                    |       |                       |
    | python -m src.mcp  |       | Mounted in ASGI app  |
    |                    |       | at /mcp path          |
    +--------------------+       +-----------+-----------+
                                             |
                                    +--------v--------+
                                    |  uvicorn :8000  |
                                    +-----------------+
```

**Key insight:** The `FastMCP` class is transport-agnostic. `mcp.run(transport="stdio")` and `mcp.streamable_http_app()` both serve the same tools. You define tools once, serve via both transports. The stdio entry point is a separate `__main__.py` that creates the same `FastMCP` instance but calls `mcp.run(transport="stdio")` instead of mounting to ASGI.

### Docker Container Model

```
docker-compose.yml
    |
    +-- hedge-fund-mcp (main service)
    |       |
    |       +-- CMD: uvicorn src.mcp.asgi:app --host 0.0.0.0 --port 8000
    |       |   (serves both FastAPI REST and MCP streamable-http on port 8000)
    |       |
    |       +-- Alternative CMD: python -m src.mcp
    |       |   (stdio-only mode for local/container-internal use)
    |       |
    |       +-- Volumes: .env, source code mount (dev mode)
    |       +-- Exposes: 8000 (HTTP), stdin/stdout (stdio via docker exec)
    |
    +-- external-agent (example caller)
            |
            +-- Uses http://hedge-fund-mcp:8000/mcp as MCP server URL
            +-- On same Docker network
```

The container uses a **single-process model** (uvicorn) for the HTTP mode. The stdio mode uses a different `CMD` override in Docker Compose -- it runs `python -m src.mcp` directly without uvicorn. This avoids needing supervisord.

## Patterns to Follow

### Pattern 1: FastMCP Mounted in FastAPI via Starlette Mount

**What:** FastAPI inherits from Starlette, so you can mount any ASGI sub-application. The MCP SDK's `streamable_http_app()` returns a Starlette/ASGI app that you mount at `/mcp` on the FastAPI app.

**When:** This is the primary integration pattern for coexistence.

**Example:**
```python
# src/mcp/asgi.py - Combined ASGI application
import contextlib
from fastapi import FastAPI
from starlette.routing import Mount
from mcp.server.fastmcp import FastMCP

# Import existing FastAPI app
from app.backend.main import app as fastapi_app

# Create MCP server
mcp = FastMCP("ai-hedge-fund", stateless_http=True, json_response=True)

# ... register tools ...

# Combined lifespan: manage both FastAPI startup and MCP session manager
@contextlib.asynccontextmanager
async def combined_lifespan(app):
    # FastAPI startup logic (DB init, Ollama check, etc.)
    async with contextlib.AsyncExitStack() as stack:
        # Start MCP session manager
        await stack.enter_async_context(mcp.session_manager.run())
        yield

# Mount MCP under /mcp on the FastAPI app
# Must happen AFTER FastAPI routes to avoid conflicts
fastapi_app.mount("/mcp", mcp.streamable_http_app())

# Optionally replace lifespan if FastAPI's @app.on_event("startup") is insufficient
app = fastapi_app
```

**Confidence:** HIGH -- directly from MCP Python SDK official documentation showing Starlette Mount pattern.

### Pattern 2: Thin Tool Adapters over Core Engine

**What:** MCP tool functions are thin wrappers that translate MCP arguments into calls to existing core engine functions. They do NOT reimplement business logic.

**When:** Every MCP tool registration.

**Example:**
```python
# src/mcp/tools/analysis.py
from mcp.server.fastmcp import Context, FastMCP

def register_analysis_tools(mcp: FastMCP):
    @mcp.tool()
    async def analyze_stock(
        ticker: str,
        analysts: list[str] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict:
        """Run analyst agents on a stock and return trading signals.

        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL')
            analysts: List of analyst keys to use (null = all)
            start_date: Start date for analysis (YYYY-MM-DD)
            end_date: End date for analysis (YYYY-MM-DD)
        """
        from src.utils.analysts import ANALYST_CONFIG
        from src.graph.state import AgentState
        # ... invoke existing graph building and execution ...

    @mcp.tool()
    async def run_backtest(
        tickers: list[str],
        start_date: str,
        end_date: str,
        initial_portfolio: dict | None = None,
    ) -> dict:
        """Run a multi-day backtest against historical data."""
        from src.backtesting.engine import BacktestEngine
        # ... invoke existing backtester ...
```

### Pattern 3: Modular Tool Registration

**What:** Tool registrations are organized into separate modules by domain (analysis, data, backtest), each exporting a `register_xxx_tools(mcp)` function. The main MCP server file calls all registrars.

**When:** Keeps the MCP layer maintainable as tool count grows.

**Example:**
```python
# src/mcp/server.py
from mcp.server.fastmcp import FastMCP
from src.mcp.tools.analysis import register_analysis_tools
from src.mcp.tools.data import register_data_tools
from src.mcp.tools.backtest import register_backtest_tools
from src.mcp.tools.portfolio import register_portfolio_tools

def create_mcp_server() -> FastMCP:
    mcp = FastMCP(
        "ai-hedge-fund",
        stateless_http=True,
        json_response=True,
    )
    register_analysis_tools(mcp)
    register_data_tools(mcp)
    register_backtest_tools(mcp)
    register_portfolio_tools(mcp)
    return mcp
```

### Pattern 4: Stdio Entrypoint as Separate Module

**What:** A `__main__.py` that imports the shared `FastMCP` instance and runs with stdio transport. This is the entry point for local/container-internal MCP calls.

**When:** Always needed for dual transport support.

**Example:**
```python
# src/mcp/__main__.py
from src.mcp.server import create_mcp_server

mcp = create_mcp_server()
mcp.run(transport="stdio")
```

**Usage:** `python -m src.mcp` or configured in `claude_desktop_config.json` as a command.

### Pattern 5: Stateless HTTP for Production

**What:** Use `stateless_http=True` and `json_response=True` on the FastMCP instance for the Streamable HTTP transport. This avoids server-side session state, making the server more resilient for containerized deployments.

**When:** Always for container deployments where cross-container calls happen.

**Why:** Stateful MCP sessions require sticky routing and in-memory state. Stateless mode serializes all context in each request, which is simpler for Docker networking.

**Confidence:** HIGH -- directly recommended in MCP Python SDK docs.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Running MCP and FastAPI as Separate Processes in One Container

**What:** Using supervisord or similar to run both a uvicorn process (FastAPI) and a separate MCP HTTP process.

**Why bad:** Violates the Docker "one process per container" principle; adds complexity; port conflicts; health check complexity.

**Instead:** Mount the MCP ASGI app as a sub-application on the same FastAPI/Starlette app. Both run in a single uvicorn process.

### Anti-Pattern 2: Reimplementing Business Logic in MCP Tools

**What:** Duplicating agent execution logic, data fetching, or backtest logic inside MCP tool handlers.

**Why bad:** Divergence between REST API behavior and MCP behavior; double maintenance burden.

**Instead:** Thin adapter pattern -- MCP tools call the same core engine functions that FastAPI routes call. Import from `src/` directly.

### Anti-Pattern 3: Modifying Existing FastAPI Routes to Accommodate MCP

**What:** Changing the FastAPI app structure, route paths, or middleware to make MCP work.

**Why bad:** Breaks existing frontend integration; unnecessary coupling.

**Instead:** MCP mounts as a sub-app at `/mcp`. FastAPI routes remain unchanged. The only modification to `app/backend/main.py` is adding the mount line.

### Anti-Pattern 4: Using SSE Transport Instead of Streamable HTTP

**What:** Using the legacy SSE transport (`mcp.sse_app()`) for MCP HTTP.

**Why bad:** SSE transport is deprecated in the MCP specification in favor of Streamable HTTP.

**Instead:** Use `mcp.streamable_http_app()` with `stateless_http=True, json_response=True`.

**Confidence:** HIGH -- MCP specification explicitly states SSE transport is deprecated.

### Anti-Pattern 5: Sharing SQLite Between FastAPI and MCP Without Coordination

**What:** Both FastAPI routes and MCP tools reading/writing SQLite concurrently without awareness of each other.

**Why bad:** SQLite has limited concurrent write support. Both protocols may try to write simultaneously.

**Instead:** Only FastAPI manages persistent state (flow configs, run history, API keys). MCP tools are read-only consumers of persisted data, or write to separate state. For API key access, MCP tools should read from the same SQLAlchemy session but avoid write-path conflicts.

## Component Dependency Graph (Build Order)

```
Phase 1: MCP Server Core
    |
    +-- FastMCP instance with basic tool registration
    +-- Stdio entrypoint (__main__.py)
    +-- Tool adapter pattern (thin wrappers)
    |
    v
Phase 2: Tool Registration (by complexity)
    |
    +-- Data tools (simplest -- direct API calls)
    +-- Analyst tools (medium -- agent function invocation)
    +-- Portfolio/risk tools (medium -- graph subset execution)
    +-- Backtest tools (complex -- multi-day iteration)
    |
    v
Phase 3: FastAPI Coexistence
    |
    +-- Mount FastMCP streamable_http_app on FastAPI
    +-- Shared lifespan management
    +-- CORS configuration for MCP endpoint
    |
    v
Phase 4: Docker Containerization
    |
    +-- Updated Dockerfile (add mcp dependency)
    +-- Updated docker-compose.yml (new MCP service, network)
    +-- Volume mounts for dev mode
    +-- Entrypoint script supporting both modes
    |
    v
Phase 5: External Agent Integration
    |
    +-- Example external agent container
    +-- Network configuration
    +-- End-to-end testing
```

**Build order rationale:**
1. MCP Server Core first because it establishes the tool adapter pattern all subsequent tools follow.
2. Tool Registration second, ordered by complexity, so simpler tools validate the architecture before complex ones.
3. FastAPI Coexistence third because it requires a working MCP server to mount. It modifies the existing app minimally.
4. Docker Containerization fourth because it packages what was built in phases 1-3.
5. External Agent Integration last because it validates the cross-container networking that the entire system is designed to support.

## Scalability Considerations

| Concern | At dev (1 user) | At team (10 users) | At org (100+ users) |
|---------|-----------------|---------------------|---------------------|
| MCP sessions | Stateless, no concern | Stateless handles this | Stateless handles this |
| Concurrent LLM calls | Sequential is fine | May need queue/rate limit | Need LLM API rate limit strategy |
| SQLite writes | Single writer, fine | Potential lock contention | Migrate to PostgreSQL |
| Docker resources | 1 container, 2-4GB RAM | 1 container, scale up | Consider horizontal scaling |
| MCP tool response time | 5-30s per analyst | Same, parallel helps | Same, need caching |

**Key insight:** The stateless HTTP mode means MCP scales trivially -- no session affinity needed. The bottleneck is LLM API calls and data fetching, not MCP protocol overhead.

## File Structure (Proposed)

```
src/
  mcp/
    __init__.py           # Package init
    __main__.py           # Stdio entry: python -m src.mcp
    server.py             # FastMCP instance creation, tool registration orchestrator
    asgi.py               # Combined ASGI app (FastAPI + MCP mount), lifespan
    tools/
      __init__.py
      analysis.py         # Stock analysis tools (run_analyst, analyze_stock)
      data.py             # Market data tools (get_prices, get_financials)
      backtest.py         # Backtesting tools (run_backtest)
      portfolio.py        # Portfolio/risk management tools
    resources/
      __init__.py
      analysts.py         # MCP resources exposing analyst registry
      models.py           # MCP resources exposing available LLM models
```

## Sources

- [MCP Python SDK - Official GitHub README](https://github.com/modelcontextprotocol/python-sdk) -- HIGH confidence. Official source, v1.27.0 (Apr 2026). Contains explicit patterns for `streamable_http_app()`, Starlette Mount, `session_manager.run()`, stateless HTTP, and dual transport.
- [MCP Specification - Transports](https://modelcontextprotocol.io/docs/concepts/transports) -- HIGH confidence. Official spec confirming stdio and Streamable HTTP as the two standard transports, SSE deprecated.
- [MCP Python SDK Examples - Starlette Mount](https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/snippets/servers/streamable_starlette_mount.py) -- HIGH confidence. Official example showing multiple FastMCP servers mounted in a Starlette app with shared lifespan.
- [MCP Python SDK Examples - Basic Mounting](https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/snippets/servers/streamable_http_basic_mounting.py) -- HIGH confidence. Official example of mounting StreamableHTTP in an existing ASGI server.
- Existing codebase analysis of `app/backend/main.py`, `src/utils/analysts.py`, `src/graph/state.py`, `app/backend/services/graph.py`, `docker/Dockerfile`, `docker/docker-compose.yml` -- HIGH confidence. Direct codebase inspection.

---
*Architecture research: 2026-04-26*
