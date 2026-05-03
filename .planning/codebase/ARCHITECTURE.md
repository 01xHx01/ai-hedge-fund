# Architecture

**Analysis Date:** 2026-04-26

## Pattern Overview

**Overall:** Multi-agent LangGraph orchestration with a React Flow visual frontend and FastAPI backend.

**Key Characteristics:**
- Agent-based pipeline: analyst agents run in parallel, feeding into a risk manager then portfolio manager
- Visual workflow editor using React Flow (drag-and-drop node graph) that compiles to a LangGraph StateGraph at runtime
- Server-Sent Events (SSE) streaming from backend to frontend for real-time agent progress
- Dual interface: CLI for headless runs and Web UI for interactive visual analysis
- v2 codebase emerging alongside v1 with Protocol-based data abstractions

## Layers

### Frontend Layer (React + TypeScript)
- Purpose: Visual node-based editor for composing trading workflows, monitoring agent execution, and viewing results
- Location: `app/frontend/src/`
- Contains: React components, React Flow canvas, contexts (state management), API services, custom hooks
- Depends on: FastAPI backend via SSE and REST calls
- Used by: End users through a browser

### Backend API Layer (FastAPI)
- Purpose: REST API and SSE streaming endpoint; orchestrates graph compilation and execution
- Location: `app/backend/`
- Contains: Routes, Pydantic schemas, SQLAlchemy models, service classes, Alembic migrations
- Depends on: Core engine (`src/`) for agents and graph logic, SQLite database
- Used by: Frontend via HTTP/SSE

### Core Engine Layer (Python - LangGraph)
- Purpose: Trading agent implementations, LangGraph state machine, LLM integration, data fetching
- Location: `src/`
- Contains: Agent functions, graph state definition, API tool wrappers, LLM provider abstraction, backtesting engine
- Depends on: External APIs (Financial Datasets), LLM providers (OpenAI, Anthropic, etc.)
- Used by: Backend API layer and CLI entry points

### Data Layer (v2 Protocol-based)
- Purpose: Clean-room rebuild with Protocol-based data provider abstractions
- Location: `v2/`
- Contains: Data client protocol, typed models, portfolio optimizer, risk manager, signal base classes
- Depends on: External APIs via client implementations
- Used by: Emerging; not yet integrated into the main pipeline

### Persistence Layer (SQLAlchemy + SQLite)
- Purpose: Store flow configurations (nodes/edges), run history, and API keys
- Location: `app/backend/database/`
- Contains: SQLAlchemy ORM models, connection setup, Alembic migrations
- Depends on: SQLite database file
- Used by: Backend API routes and repositories

## Data Flow

### Live Trading Analysis Flow

1. User composes a workflow in the React Flow canvas by dragging analyst nodes, stock input nodes, and portfolio manager nodes
2. User clicks "Run" -- frontend serializes the graph (nodes + edges) into a `HedgeFundRequest` payload
3. Frontend POSTs to `POST /hedge-fund/run`, opening an SSE connection
4. Backend deserializes the graph structure and compiles it into a LangGraph `StateGraph` via `app/backend/services/graph.py:create_graph()`
5. LangGraph executes: `start_node` fans out to analyst agents in parallel; each fetches financial data and produces a signal
6. Analyst signals flow into `risk_management_agent` which calculates volatility-adjusted position limits
7. Risk output flows into `portfolio_management_agent` which generates final buy/sell/hold decisions via LLM
8. Progress events stream back to the frontend via SSE, updating node statuses in real time
9. Final `CompleteEvent` delivers decisions and analyst signals to the frontend

**State Management:**
- `AgentState` (TypedDict): shared state flowing through LangGraph with `messages`, `data`, and `metadata` fields
- `data.analyst_signals`: accumulator dict where each agent writes its output keyed by agent_id
- Frontend: React Context (`NodeContext`, `FlowContext`, `TabsContext`, `LayoutContext`) manages UI state
- Flow-aware composite keys (`flowId:nodeId`) isolate state between multiple open flows

### Backtesting Flow

1. User configures a backtest through the UI or CLI with date range and tickers
2. `BacktestService` iterates day-by-day through the date range
3. Each day: portfolio is snapshotted, the LangGraph is invoked with current portfolio state, decisions are extracted
4. `BacktestService.execute_trade()` simulates order fills against historical prices
5. Daily results and final performance metrics (Sharpe, Sortino, max drawdown) stream back via SSE

### CLI Flow

1. User runs `python src/main.py` or `python src/backtester.py` with argparse flags
2. Interactive prompts (questionary) guide ticker, analyst, and model selection
3. `create_workflow()` builds a static LangGraph pipeline (all selected analysts -> risk -> portfolio)
4. Graph executes synchronously with Rich-based terminal progress display

## Key Abstractions

### Agent Function
- Purpose: Represents a single trading analyst (e.g., Warren Buffett, Michael Burry)
- Examples: `src/agents/warren_buffett.py`, `src/agents/technicals.py`, `src/agents/risk_manager.py`, `src/agents/portfolio_manager.py`
- Pattern: Each agent is a plain function `(state: AgentState, agent_id: str) -> dict` that reads state, calls tools/APIs, invokes LLM, and returns updated state. Agent functions are wrapped with `functools.partial` to inject unique `agent_id` at graph construction time via `app/backend/services/agent_service.py:create_agent_function()`.

### Analyst Config Registry
- Purpose: Single source of truth for all available analysts (display names, descriptions, agent functions, ordering)
- Examples: `src/utils/analysts.py` (`ANALYST_CONFIG` dict)
- Pattern: Dict keyed by analyst key (e.g., `"warren_buffett"`) with metadata. Used by CLI, backend API (`/hedge-fund/agents`), and frontend (via API).

### Graph State
- Purpose: Shared mutable state flowing through the LangGraph pipeline
- Examples: `src/graph/state.py` (`AgentState` TypedDict)
- Pattern: Three channels -- `messages` (append-only list of LangChain messages), `data` (merge-dict with tickers, portfolio, analyst_signals), `metadata` (model config, reasoning flag, request reference).

### LLM Provider Abstraction
- Purpose: Multi-provider LLM instantiation supporting OpenAI, Anthropic, Google, Groq, DeepSeek, Ollama, xAI, GigaChat, Azure, OpenRouter, Kimi
- Examples: `src/llm/models.py` (`get_model()`), `src/utils/llm.py` (`call_llm()`)
- Pattern: Factory function `get_model()` returns a LangChain chat model instance. `call_llm()` wraps invocation with retry logic, structured output (JSON mode), and fallback defaults.

### Data Provider (v2 Protocol)
- Purpose: Structural typing interface for data sources, enabling swap-in replacement of financial data providers
- Examples: `v2/data/protocol.py` (`DataClient` Protocol), `v2/data/client.py` (`FDClient` implementation)
- Pattern: `@runtime_checkable` Protocol class defining methods like `get_prices()`, `get_financial_metrics()`, `get_news()`. Any class implementing these methods works.

### SSE Event System
- Purpose: Real-time streaming of agent progress and results from backend to frontend
- Examples: `app/backend/models/events.py` (`StartEvent`, `ProgressUpdateEvent`, `CompleteEvent`, `ErrorEvent`)
- Pattern: Pydantic models with a `to_sse()` method producing `event: type\ndata: json\n\n` format. Frontend parses SSE stream in `app/frontend/src/services/api.ts`.

## Entry Points

### CLI - Main Hedge Fund
- Location: `src/main.py`
- Triggers: `python src/main.py` (command line)
- Responsibilities: Parse CLI args, build LangGraph workflow, invoke synchronously, print trading decisions

### CLI - Backtester
- Location: `src/backtester.py`
- Triggers: `python src/backtester.py` (command line) or `poetry run backtester`
- Responsibilities: Parse CLI args, create `BacktestEngine`, run multi-day backtest loop, display performance metrics

### Backend API Server
- Location: `app/backend/main.py`
- Triggers: `fastapi dev app/backend/main.py` or Docker
- Responsibilities: Create FastAPI app, configure CORS, initialize SQLite tables, check Ollama availability, mount all route routers

### Frontend Dev Server
- Location: `app/frontend/src/main.tsx`
- Triggers: `npm run dev` (Vite dev server)
- Responsibilities: Mount React app with `ThemeProvider`, `NodeProvider`, and `Layout` component tree

### Docker
- Location: `docker/Dockerfile`, `docker/docker-compose.yml`
- Triggers: `docker compose up` from `docker/` directory
- Responsibilities: Containerized execution of CLI hedge fund, backtester, and optional embedded Ollama service

## Error Handling

**Strategy:** Fail-safe with fallbacks at each layer.

**Patterns:**
- LLM calls: 3 retries with `call_llm()`, falling back to `default_factory` or `create_default_response()` producing safe default Pydantic models
- API data fetching: `_make_api_request()` in `src/tools/api.py` retries on 429 with linear backoff (60s+30n); returns empty list on failure
- Agent execution: Each agent returns empty/neutral signals when data is unavailable (never raises into the graph)
- Frontend SSE: Handles `AbortError` for clean disconnect; marks all nodes as ERROR on stream failure
- Backend: Global `try/except` in route handlers wrapping in HTTP 500 responses
- Backtesting: Graceful `KeyboardInterrupt` handling showing partial results

## Cross-Cutting Concerns

**Logging:** Python `logging` module throughout backend (`logging.getLogger(__name__)`); `print()` statements in CLI agents; Rich console for progress display via `src/utils/progress.py`

**Validation:** Pydantic v2 models for all API schemas (`app/backend/models/schemas.py`) and data models (`src/data/models.py`); `field_validator` for business rules (e.g., positive trade prices)

**Authentication:** API keys stored in SQLite `api_keys` table, managed via `/api-keys` routes. Keys are hydrated into requests from the database when not provided in the request body. No user-level authentication -- single-user system.

**Progress Tracking:** `src/utils/progress.py` implements a handler pattern where backend routes register callbacks to receive agent status updates, forwarding them through SSE to the frontend.

---

*Architecture analysis: 2026-04-26*
