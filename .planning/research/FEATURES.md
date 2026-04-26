# Feature Landscape

**Domain:** MCP (Model Context Protocol) server for AI-driven financial trading analysis, with Docker containerization
**Researched:** 2026-04-26

## Table Stakes

Features users expect. Missing = product feels incomplete or the MCP server is not usable.

### MCP Protocol Fundamentals

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Tool definitions for all analyst agents** | The entire point of the MCP server is to expose the 19 analyst agents as callable tools. Without these, the server has no purpose. | Med | Each agent is already a function `(state, agent_id) -> dict`. Must wrap as `@mcp.tool()` with proper input/output schemas. Agents are registered in `ANALYST_CONFIG` -- auto-discovery from this dict is the right approach. |
| **Tool definition: risk management** | Risk management is a core downstream capability that every consumer needs after analysis. Already exists as `risk_manager.py`. | Low | Single tool, wraps existing agent function. |
| **Tool definition: portfolio management** | Portfolio decisions are the actionable output of the system. Already exists as `portfolio_manager.py`. | Low | Single tool, wraps existing agent function. |
| **Tool definition: backtesting** | Backtesting validates strategies against historical data. Standard in any financial analysis platform. | Med | Wraps `BacktestEngine`. Long-running operation -- needs progress notifications (`ctx.report_progress`). |
| **Tool definition: data fetching** | Market data is the foundation for all analysis. Consumers need raw price, financials, news data. | Low | Wraps `src/tools/api.py` functions: `get_prices`, `get_financial_metrics`, `get Insider_trades`, `get_company_news`. |
| **Tool definition: full hedge fund run** | The end-to-end pipeline (all analysts parallel -> risk -> portfolio) is the primary use case for external agents. | Med | Wraps `run_hedge_fund()` from `src/main.py`. Must handle the LangGraph StateGraph orchestration internally and return final results. |
| **stdio transport** | MCP standard for local/same-container communication. Required by Claude Desktop and other MCP clients that spawn subprocess. | Low | `mcp.run(transport="stdio")`. Default in MCP SDK. |
| **Streamable HTTP transport** | Required for cross-container network calls. The only viable transport when the MCP server runs in one Docker container and the client agent runs in another. | Med | Use `mcp.run(transport="streamable-http")` with `stateless_http=True` and `json_response=True` (recommended production config from SDK docs). |
| **Proper tool schemas (input/output)** | LLM clients need precise schemas to call tools correctly. Without typed input schemas and structured output, the MCP server is unusable by agents. | Med | Use Pydantic `BaseModel` for tool parameters and return types. MCP Python SDK auto-generates JSON Schema from type annotations. |
| **Environment variable configuration** | API keys (Financial Datasets, LLM providers) must be passed via env vars, not hardcoded. Docker containers demand this. | Low | Existing project already uses `.env` files. MCP server reads same env vars. |

### Docker Containerization

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Single Dockerfile** | The project is a single-container deployment. One Dockerfile must build an image containing the MCP server, FastAPI backend, React frontend, and core engine. | Low | Extend existing `docker/Dockerfile`. Add `mcp` Python package. Add Node.js build step for frontend. |
| **Docker Compose for development** | Developers need one command to spin up the entire stack with hot-reload. | Med | New compose file (or extend existing) with volume mounts for source code, proper port exposure, and service dependencies. |
| **Volume mount for code hot-reload** | Developers will not rebuild the image on every code change during development. | Low | Standard Docker Compose pattern: `volumes: - ../src:/app/src` etc. |
| **Non-root container user** | Security baseline. Running containers as root is a well-known Docker anti-pattern. | Low | Add `USER app` to Dockerfile. Create non-root user. |
| **Port exposure for MCP + FastAPI + frontend** | The container must expose the MCP endpoint (Streamable HTTP), FastAPI REST API, and optionally the frontend dev server. | Low | Document which ports: MCP on e.g. 8001, FastAPI on 8000, frontend on 5173. |

### Error Handling and Reliability

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Structured error responses** | MCP tools must return structured errors, not crash the server. External agents need to understand what went wrong (bad ticker, API timeout, invalid date). | Low | Return `CallToolResult` with `isError=True` and descriptive error text. Never let exceptions propagate to MCP protocol layer. |
| **Graceful handling of missing API keys** | The system depends on multiple API keys. Clear errors when keys are missing, not cryptic stack traces. | Low | Check for required env vars at tool invocation time. Return user-friendly error messages. |
| **Timeout handling for long-running tools** | Backtesting and full hedge fund runs can take minutes. MCP clients need to know the tool is progressing, not deadlocked. | Med | Use `ctx.report_progress()` for long-running operations. Consider configurable timeout limits. |

## Differentiators

Features that set this MCP server apart from the typical "wrapper around a finance API" MCP servers. These leverage the unique multi-persona analyst architecture.

### High-Value Differentiators

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Multi-persona analyst selection** | Unlike generic finance MCP servers that expose raw data, this server lets external agents choose which investor persona to consult (Buffett for value, Wood for growth, Burry for contrarian). This is the unique selling point. | Low | Tool parameter `analyst_id` or `analysts: list[str]`. Consumer picks which analysts to invoke. Auto-discovered from `ANALYST_CONFIG`. |
| **Parallel analyst execution** | Running multiple analysts concurrently and merging signals is far more valuable than sequential single-analyst calls. Most finance MCP servers are synchronous single-call. | Med | LangGraph already handles parallel dispatch internally. Expose this as the default behavior of the "run_hedge_fund" tool. |
| **MCP Resources for analyst metadata** | Exposing analyst descriptions, investing styles, and signal history as MCP Resources lets client agents discover and reason about which analysts to use before calling tools. This is unusual -- most MCP servers only expose tools. | Low | `@mcp.resource("analyst://{analyst_id}")` returns analyst profile. `@mcp.resource("analysts://list")` returns available analysts. |
| **MCP Prompts for common analysis workflows** | Pre-built prompt templates guide external agents on how to use the analysis tools effectively. "Analyze this stock using value investing principles" is more useful than raw tool access. | Low | `@mcp.prompt()` templates for: "Analyze stock with multiple perspectives", "Compare analysts on a ticker", "Run full due diligence". |
| **Progressive/streaming results** | Backtesting and full pipeline runs produce intermediate results. Streaming partial signals as they complete (analyst-by-analyst) gives immediate value instead of waiting for full completion. | High | Use `ctx.report_progress()` and `ctx.info()` to stream intermediate results. The existing SSE streaming in the backend proves the architecture works. |
| **Docker Compose multi-agent network** | Providing a compose file where an external agent container (e.g., a Claude Code or custom Python agent) is pre-configured to connect to the MCP server container. This is a "works out of the box" developer experience that most finance MCP servers do not provide. | Med | Add an `agent` service to `docker-compose.yml` that demonstrates connecting to the MCP server via Streamable HTTP. Include a sample client script. |

### Moderate-Value Differentiators

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Completions for tool parameters** | Auto-complete suggestions for `ticker` symbols and `analyst_id` values improve the developer experience when using MCP Inspector or Claude Desktop. | Med | Implement completion handlers for ticker symbols (from recent data cache) and analyst IDs (from `ANALYST_CONFIG`). |
| **Server instructions metadata** | The `instructions` field on the MCP server tells client agents how to use the server. A well-crafted instruction set ("Use multiple analysts for balanced analysis, always run risk management after analysis") makes the server self-documenting. | Low | Pass `instructions=` to `FastMCP()` constructor. |
| **Health/readiness endpoint** | Docker HEALTHCHECK and orchestrators need a way to verify the MCP server is alive and its dependencies (API keys present, data source reachable) are available. | Low | Not an MCP feature per se -- add a `/health` endpoint to the co-hosted FastAPI app that checks connectivity. |
| **Configurable model provider per tool call** | Letting the caller specify which LLM provider to use (OpenAI, Anthropic, Ollama) per request is unusual flexibility. Most MCP servers have a fixed backend model. | Med | Pass `model_name` and `model_provider` as optional tool parameters. The existing `get_model()` factory supports 12+ providers. |

## Anti-Features

Features to explicitly NOT build. These would add complexity without corresponding value, or conflict with the project scope.

### Do NOT Build

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **User authentication/authorization** | Project scope explicitly excludes this. The system is single-user, developer-tool oriented. MCP servers in development contexts do not need OAuth. The existing `token_verifier` support in MCP SDK is irrelevant here. | Rely on Docker network isolation. If the container is on a private network, auth is unnecessary. |
| **Real-time market data streaming** | The project uses on-demand data fetching from Financial Datasets API, not a streaming data source. Adding WebSocket/SSE streaming of live market data would require a completely different data architecture. | Keep on-demand data fetching. Expose `get_prices` as a tool with date range parameters. |
| **Order execution / trade placement** | This is a concept-verification educational project. Connecting to broker APIs (Alpaca, Interactive Brokers) for actual trade execution is out of scope and adds regulatory and security concerns. | The MCP server outputs signals and portfolio decisions. Execution is the consumer's responsibility. |
| **Multi-container microservice split** | The project requirements explicitly state single-container. Splitting into separate containers for analysts, risk, portfolio, data would add orchestration complexity without benefit at this scale. | Single container, single process (or co-hosted MCP + FastAPI via Starlette mounting). |
| **MCP Sampling (server-side LLM calls)** | The MCP SDK supports `ctx.session.create_message()` where the server calls back to the client's LLM. This creates circular dependencies and is unnecessary -- the server already calls LLMs via its own LangChain integration. | Use the existing LLM factory directly. Sampling is for servers that don't have their own LLM access. |
| **MCP Elicitation (interactive user prompts)** | This is a headless analysis server running in containers. There is no interactive user to elicit responses from during tool execution. | Return errors or defaults for cases where user input would be needed. |
| **Persistent state between tool calls** | MCP stateless HTTP mode is recommended for production. Storing analysis state between calls adds complexity and breaks the stateless model. | Each tool call is self-contained. If a caller needs multi-step workflows, it orchestrates the calls itself. |
| **Production deployment (K8s, load balancers)** | Explicitly out of scope. The target is development and testing environments. | Focus on Docker Compose. Production deployment can be addressed in a future milestone. |
| **v2 Protocol-based data abstraction** | The v2 code is incomplete and not integrated. Do not build MCP tools on top of v2 abstractions. | Wrap v1 agent functions directly. |
| **Custom MCP client library** | Do not build a custom client SDK. The standard `mcp` Python SDK client (`mcp.client.streamable_http`) and Claude Desktop's native MCP support are sufficient. | Document how to connect using standard MCP clients. Provide example scripts, not libraries. |

## Feature Dependencies

```
Core Data Layer (src/tools/api.py, src/data/)
  |
  +--> Analyst Agents (19 agents in src/agents/)
  |      |
  |      +--> MCP Tool: run_analyst (per-analyst calls)
  |      |
  |      +--> MCP Tool: run_hedge_fund (parallel orchestration via LangGraph)
  |             |
  |             +--> Risk Management Agent
  |             |      |
  |             |      +--> MCP Tool: run_risk_management
  |             |
  |             +--> Portfolio Management Agent
  |                    |
  |                    +--> MCP Tool: run_portfolio_management
  |
  +--> MCP Tool: get_prices
  +--> MCP Tool: get_financial_metrics
  +--> MCP Tool: get_insider_trades
  +--> MCP Tool: get_company_news

MCP Resources (no dependencies, static metadata):
  +--> Resource: analyst://{analyst_id}
  +--> Resource: analysts://list

MCP Prompts (no dependencies, templates):
  +--> Prompt: analyze_stock
  +--> Prompt: compare_analysts
  +--> Prompt: full_due_diligence

Backtesting:
  run_hedge_fund --> MCP Tool: run_backtest (depends on run_hedge_fund as its agent)

Docker:
  Dockerfile --> Container Image
  Container Image --> Docker Compose (dev)
  Docker Compose --> Volume mounts (hot-reload)
  Docker Compose --> External agent container (network connectivity)
```

### Dependency Chains (must build in this order)

1. **MCP Server Shell** -- FastMCP instance with transport configuration (stdio + streamable-http)
2. **Tool Schemas** -- Pydantic models for all tool inputs/outputs
3. **Data Fetching Tools** -- Wrap `src/tools/api.py` functions (foundation for everything)
4. **Individual Analyst Tools** -- Wrap each agent function
5. **Full Pipeline Tool** -- Wrap `run_hedge_fund()` (depends on analyst tools being understood)
6. **Backtesting Tool** -- Wrap `BacktestEngine` (depends on full pipeline)
7. **Resources and Prompts** -- Add metadata discovery and workflow templates
8. **Dockerfile** -- Package everything
9. **Docker Compose** -- Development environment with networking
10. **Sample Client** -- Demonstration of external agent connecting

## MVP Recommendation

### Phase 1: Core MCP Server (must have first)
1. MCP server with FastMCP, dual transport (stdio + streamable-http)
2. Tool schemas (Pydantic models for inputs/outputs)
3. Data fetching tools (get_prices, get_financial_metrics, get_insider_trades, get_company_news)
4. Individual analyst tools (run any of the 19 analysts)
5. Full pipeline tool (run_hedge_fund end-to-end)
6. Proper error handling and structured error responses

### Phase 2: Extended Capabilities (completes the picture)
7. Risk management tool
8. Portfolio management tool
9. Backtesting tool (with progress notifications)
10. MCP Resources for analyst discovery
11. MCP Prompts for workflow templates

### Phase 3: Docker and Developer Experience (ship-ready)
12. Dockerfile (single container with MCP + FastAPI + frontend)
13. Docker Compose for development
14. Volume mounts for hot-reload
15. Sample external agent container
16. Health/readiness endpoint

### Defer to future milestones:
- **Completions for tool parameters**: Nice-to-have, not needed for initial release. Med complexity.
- **Configurable model provider per call**: Useful but adds API surface area. Can add later without breaking changes.
- **Streaming/progressive results**: High complexity, requires careful design. The synchronous model works first.

## Sources

- MCP Python SDK official README and examples: [github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) (Context7 verified, HIGH confidence)
- MCP Specification (2025-03-26 revision): [spec.modelcontextprotocol.io](https://spec.modelcontextprotocol.io/specification/2025-03-26/server/) (official, HIGH confidence)
- Existing project codebase analysis: `src/agents/`, `src/tools/api.py`, `src/utils/analysts.py`, `docker/` (local, HIGH confidence)
- Web search findings on financial MCP servers: Alpaca MCP, yfinance MCP, Polygon MCP (WebSearch only, LOW confidence -- could not verify exact URLs due to rate limiting)
- Docker containerization patterns for MCP servers: training data synthesis (MEDIUM confidence -- standard Docker patterns well-established, MCP-specific patterns emerging)
