# Technology Stack

**Project:** AI Hedge Fund MCP Server + Docker Containerization
**Researched:** 2026-04-26

## Recommended Stack

### Core MCP Library

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| `mcp[cli]` | >=1.25,<2 (latest v1.27.0) | MCP server implementation: FastMCP class, transports, tool/resource/prompt registration | Official Anthropic SDK. The ONLY standard Python implementation. `FastMCP` high-level API provides decorator-based tool registration (`@mcp.tool()`), built-in Streamable HTTP and stdio transports, ASGI sub-app mounting via `streamable_http_app()`, and session management. The `[cli]` extra installs the MCP CLI inspector tool. Pin to `>=1.25,<2` because v1.25+ is the v1.x maintenance branch (security and critical bug fixes only, stable API), while v2 on `main` is under active development with breaking changes. |
| `fastapi[standard]` | ^0.104.0 (existing) | REST API backend, SSE streaming for frontend, serving as the host ASGI application | Already in the project. No version change needed. FastAPI extends Starlette, so the MCP SDK's `streamable_http_app()` ASGI sub-app can be mounted directly via `starlette.routing.Mount`. |
| `uvicorn` | ^0.30+ (existing, via fastapi[standard]) | ASGI server for both FastAPI and MCP Streamable HTTP | Already in the project. Single uvicorn process serves the combined ASGI app on port 8000. |
| `starlette` | ^0.40+ (transitive via fastapi) | ASGI routing and middleware for mounting MCP sub-app | Transitive dependency of FastAPI. Used directly for `Mount` routing to mount the MCP ASGI sub-app at `/mcp`. No separate install needed. |

### Docker Infrastructure

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| `python:3.11-slim` | 3.11-slim | Docker base image | Already used in existing Dockerfile. Slim variant keeps image small. Python 3.11 is the project's minimum version constraint. Do NOT upgrade to 3.12/3.13 without project-wide testing. |
| Docker Compose | v2 (docker compose) | Development environment orchestration | Already in project. Extend the existing `docker/docker-compose.yml` with new MCP service definitions. No need for Docker Compose v1 (`docker-compose`). |
| Poetry | 1.7.1 (existing) | Python dependency management | Already configured. No version change. The `mcp[cli]` package will be added via `poetry add mcp[cli]`. |

### Supporting Libraries (No New Installs Needed)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pydantic` | ^2.4.2 (existing) | MCP tool input/output schemas | Use `BaseModel` subclasses for MCP tool parameter validation and structured return types. The MCP SDK auto-generates JSON Schema from Pydantic models and type annotations. Already in project, no new install. |
| `langgraph` | 0.2.56 (existing) | Multi-agent orchestration | Used inside MCP tool handlers to build and invoke StateGraph. No version change. Do NOT upgrade -- LangGraph versions have frequent breaking API changes. |
| `langchain-*` | various (existing) | LLM provider abstraction | Used inside agent functions called by MCP tools. No version change. The existing `get_model()` factory supports 12+ providers. |
| `sqlalchemy` | ^2.0.22 (existing) | Database persistence | Used by FastAPI service layer for API key storage, flow configs, run history. MCP tools should NOT directly access the database -- they call core engine functions which are stateless. No version change. |

## Key Stack Decisions

### Decision 1: Use Official `mcp` SDK, NOT the standalone FastMCP framework

The Context7 search revealed a separate project called **FastMCP** (`prefecthq/fastmcp`, v3.2.x) that is a third-party framework built on top of the official MCP SDK. Do NOT use this. The official `mcp` package (`modelcontextprotocol/python-sdk`) already includes a `FastMCP` class in `mcp.server.fastmcp`. Using the third-party framework would add an unnecessary dependency layer, risk version conflicts with the official SDK, and provide no benefit since the built-in `FastMCP` class provides everything needed (decorator-based tool registration, dual transport, ASGI mounting).

**Confidence: HIGH** -- Context7 and GitHub releases confirm the official SDK v1.27.0 includes `FastMCP` with all needed features. The third-party FastMCP is a separate project with a confusing name overlap.

### Decision 2: Version Pin to `mcp>=1.25,<2`

The MCP Python SDK has adopted a branching strategy:
- `v1.x` branch: Maintenance mode (security and critical bug fixes only, with rare feature additions ported from main). Latest v1.27.0 released April 2, 2026.
- `main` branch: v2 development with breaking changes. No release date announced, but v1.x README says "Q1" for v2.

Pin to `>=1.25,<2` to stay on the stable v1.x API. The v1.25 release note explicitly states this branching strategy. Version 1.25+ includes Streamable HTTP transport, stateless HTTP mode, `json_response` option, `session_manager.run()` lifespan pattern, and `streamable_http_app()` ASGI mounting -- all required features.

**Confidence: HIGH** -- Directly from GitHub releases page for `modelcontextprotocol/python-sdk`.

### Decision 3: Single uvicorn Process for Both FastAPI and MCP

Do NOT run MCP and FastAPI as separate processes. The MCP SDK's `streamable_http_app()` returns a standard ASGI application that mounts into the existing FastAPI app via Starlette `Mount`. Both protocols run in a single uvicorn process. This avoids supervisord, port conflicts, and container complexity.

The alternative -- running a separate MCP HTTP server on a different port -- would require process management inside the container (supervisord), two separate port exposures, and a more complex Dockerfile. Not worth the complexity.

**Confidence: HIGH** -- Directly from MCP SDK official examples showing Starlette Mount pattern.

### Decision 4: Stateless HTTP Mode for Streamable HTTP

Configure `FastMCP(stateless_http=True, json_response=True)`. This is the recommended production configuration per MCP SDK docs (v1.22.0 changelog: "Update examples to use stateless HTTP with JSON responses"). Stateless mode:
- No server-side session state accumulation (avoids memory leaks in long-running containers)
- No sticky routing requirements (trivial horizontal scaling if ever needed)
- JSON responses instead of SSE (simpler client implementation)
- Each request is self-contained (fits Docker container lifecycle)

Stateful mode would require session affinity, in-memory state management, and session timeout configuration. The hedge fund analysis tools do not need stateful MCP features (no server-to-client sampling or elicitation).

**Confidence: HIGH** -- MCP SDK README and v1.22.0 release notes.

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| MCP SDK | Official `mcp[cli]` (modelcontextprotocol/python-sdk) | FastMCP by PrefectHQ (`fastmcp` on PyPI) | Third-party wrapper around the official SDK. Adds unnecessary dependency layer. The official SDK's built-in `FastMCP` class provides identical functionality. Confusing name overlap makes debugging harder. |
| MCP Transport (HTTP) | Streamable HTTP | SSE Transport | SSE transport is deprecated in the MCP specification. Streamable HTTP is the recommended replacement with better session management and JSON response support. |
| MCP Transport (HTTP) | Streamable HTTP | WebSocket Transport | WebSocket transport is not implemented in the MCP Python SDK. Only stdio and Streamable HTTP are supported. |
| ASGI Server | uvicorn (single process) | Separate processes (supervisord) | Single process is simpler, avoids port conflicts, and the ASGI Mount pattern makes coexistence trivial. Supervisord adds container complexity with no benefit. |
| ASGI Server | uvicorn (single process) | Hypercorn, Daphne | uvicorn is already in the project and is the standard for FastAPI. No reason to switch. |
| Docker Base Image | python:3.11-slim | python:3.11-alpine | Alpine uses musl libc which can cause issues with NumPy, SciPy, and other C-extension packages already in the project. Slim (Debian-based) is more compatible. |
| Container OS | Existing `python:3.11-slim` (Debian) | Distroless, Chainguard | Not worth the migration effort for this project. Debian slim is fine for development/testing target. |
| Dependency Management | Poetry (existing) | uv, pip-tools | Already locked into Poetry across the project. Switching for one dependency is not justified. |
| Frontend in Docker | Pre-built static files served by FastAPI | Separate nginx container | Project scope is single container. Static file serving via FastAPI's `StaticFiles` mount is sufficient. |
| Frontend in Docker | Pre-built static files served by FastAPI | Dev server inside container | Running `npm run dev` inside the container adds Node.js runtime to the image, increases size, and is fragile. Pre-build in Dockerfile instead. |

## Version Compatibility Matrix

| Package | Existing Version | New Requirement | Conflict Risk |
|---------|-----------------|-----------------|---------------|
| `mcp[cli]` | not installed | >=1.25,<2 | None -- new install |
| `fastapi` | ^0.104.0 | unchanged | None |
| `pydantic` | ^2.4.2 | unchanged | LOW -- MCP SDK requires Pydantic v2, project already on v2 |
| `starlette` | transitive via fastapi | unchanged | None -- MCP SDK's ASGI integration uses standard Starlette |
| `uvicorn` | transitive via fastapi[standard] | unchanged | None |
| `httpx` | ^0.27.0 | unchanged | LOW -- MCP SDK uses httpx for client-side; server-side does not add conflicts |
| `langgraph` | 0.2.56 | unchanged | None -- MCP tools call langgraph indirectly |

**Key compatibility note:** The `mcp` package depends on `pydantic>=2.0`, `httpx>=0.27`, and `starlette`. The existing project already has compatible versions of all these. No version conflicts expected.

## Installation

```bash
# Add MCP SDK to project dependencies
poetry add "mcp[cli]>=1.25,<2"

# Verify installation
poetry run python -c "from mcp.server.fastmcp import FastMCP; print('MCP SDK OK')"

# Verify MCP CLI inspector is available
poetry run mcp --version
```

### Dockerfile Changes

The existing `docker/Dockerfile` needs minimal changes:

```dockerfile
# Existing: FROM python:3.11-slim
# Existing: WORKDIR /app
# Existing: RUN pip install poetry==1.7.1
# Existing: COPY pyproject.toml poetry.lock* /app/
# Existing: RUN poetry config virtualenvs.create false && poetry install --no-interaction --no-ansi
# ^ The above will pick up the new `mcp[cli]` dependency automatically

# NEW: Install Node.js for frontend build
RUN apt-get update && apt-get install -y nodejs npm && rm -rf /var/lib/apt/lists/*

# NEW: Build frontend as static assets
COPY app/frontend/package.json app/frontend/package-lock.json* /app/app/frontend/
RUN cd /app/app/frontend && npm install && npm run build

# Existing: COPY . /app/

# NEW: Default command runs the combined ASGI app (MCP + FastAPI)
CMD ["uvicorn", "src.mcp.asgi:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Note:** The exact frontend build integration depends on whether the React app has a build step configured. If `npm run build` produces static files, they can be served via FastAPI's `StaticFiles`. If the frontend is always run as a dev server, it should remain a separate compose service.

### pyproject.toml Addition

```toml
# Add to [tool.poetry.dependencies]:
mcp = {extras = ["cli"], version = ">=1.25,<2"}
```

## Sources

- **MCP Python SDK GitHub**: [github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) -- v1.27.0 (April 2, 2026). Official source for FastMCP class, transport configuration, ASGI mounting patterns, session management. **HIGH confidence**.
- **MCP Python SDK Releases**: [github.com/modelcontextprotocol/python-sdk/releases](https://github.com/modelcontextprotocol/python-sdk/releases) -- Verified v1.27.0 is latest, v1.x branch is maintenance mode, v2 on main. **HIGH confidence**.
- **Context7 Library Resolution**: `/modelcontextprotocol/python-sdk` -- Context7 reports version v1.12.4 (stale; GitHub releases show v1.27.0 as actual latest). Context7 data is stale -- trust GitHub releases. **MEDIUM confidence for Context7 version numbers; HIGH confidence for API patterns**.
- **FastMCP Third-Party Project**: Context7 found `/prefecthq/fastmcp` v3.2.x -- Separate project, not the official SDK. Confirmed it is a third-party framework. **HIGH confidence this should NOT be used**.
- **Existing project files**: `pyproject.toml`, `docker/Dockerfile`, `docker/docker-compose.yml`, `app/backend/main.py` -- Direct codebase analysis. **HIGH confidence**.
- **MCP Specification**: [spec.modelcontextprotocol.io](https://spec.modelcontextprotocol.io/specification/2025-03-26/) -- Streamable HTTP transport specification, stdio transport specification. **HIGH confidence**.
- **PyPI**: Could not access due to client challenge page. Version number verified via GitHub releases instead. **N/A**.

---

*Stack research: 2026-04-26*
