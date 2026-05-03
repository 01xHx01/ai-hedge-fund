# Codebase Structure

**Analysis Date:** 2026-04-26

## Directory Layout

```
ai-hedge-fund/
├── app/                        # Full-stack web application
│   ├── backend/                # FastAPI Python backend
│   │   ├── alembic/            # Database migration scripts
│   │   │   └── versions/       # Individual migration files
│   │   ├── database/           # SQLAlchemy models and connection
│   │   ├── models/             # Pydantic schemas and event types
│   │   ├── repositories/       # Data access layer for DB entities
│   │   ├── routes/             # FastAPI route definitions
│   │   └── services/           # Business logic services
│   └── frontend/               # React + TypeScript + Vite frontend
│       └── src/
│           ├── components/     # React components (UI, panels, nodes, tabs, settings)
│           ├── contexts/       # React Context providers for state management
│           ├── data/           # Static data, agent definitions, node mappings
│           ├── edges/          # React Flow custom edge types
│           ├── hooks/          # Custom React hooks
│           ├── lib/            # Utility functions (cn helper)
│           ├── nodes/          # React Flow custom node types and components
│           ├── providers/      # Theme provider
│           ├── services/       # API client, flow service, storage services
│           ├── types/          # TypeScript type definitions
│           └── utils/          # Frontend utility functions
├── docker/                     # Docker configuration
│   ├── Dockerfile              # Python 3.11 slim image with Poetry
│   └── docker-compose.yml      # Multi-service: hedge-fund, backtester, ollama
├── src/                        # Core Python engine (v1)
│   ├── agents/                 # Trading analyst agent implementations
│   ├── backtesting/            # Backtesting engine and components
│   ├── cli/                    # CLI argument parsing and interactive prompts
│   ├── data/                   # Data models and caching
│   ├── graph/                  # LangGraph state definition
│   ├── llm/                    # LLM provider configuration and model registry
│   ├── tools/                  # External API tool wrappers (financial data)
│   └── utils/                  # Shared utilities (progress, display, API keys)
├── tests/                      # Test suite
│   ├── backtesting/            # Backtesting-specific tests
│   │   └── integration/        # Integration tests with mocks
│   └── fixtures/               # Test fixture data (API responses)
├── v2/                         # Emerging v2 codebase (quant rebuild)
│   ├── backtesting/            # v2 backtesting engine
│   ├── data/                   # Protocol-based data abstraction
│   ├── event_study/            # Event study analysis
│   ├── features/               # Feature engineering
│   ├── pipeline/               # Pipeline execution
│   ├── portfolio/              # Portfolio optimization
│   ├── risk/                   # Risk management
│   ├── signals/                # Signal generation
│   └── validation/             # Validation utilities
├── .env                        # Environment variables (not committed)
├── .env.example                # Example environment file
├── pyproject.toml              # Poetry project config and dependencies
├── poetry.lock                 # Locked dependency versions
└── README.md                   # Project documentation
```

## Directory Purposes

### `src/` - Core Engine
- Purpose: The primary trading analysis engine containing all agent logic, graph orchestration, and data tooling
- Contains: Python modules for agents, backtesting, CLI, data fetching, LLM integration, state management
- Key files: `src/main.py` (CLI entry), `src/graph/state.py` (AgentState), `src/tools/api.py` (financial data), `src/utils/analysts.py` (agent registry)

### `src/agents/` - Agent Implementations
- Purpose: Individual trading analyst functions, each embodying a different investing philosophy
- Contains: 21 agent modules, one per analyst (e.g., `warren_buffett.py`, `michael_burry.py`) plus `risk_manager.py` and `portfolio_manager.py`
- Key files: `src/agents/portfolio_manager.py` (final trading decisions), `src/agents/risk_manager.py` (position sizing)

### `src/backtesting/` - Backtesting System
- Purpose: Historical simulation engine for testing trading strategies over time periods
- Contains: Controller, engine, portfolio, trader, metrics, types, benchmarks, output builder
- Key files: `src/backtesting/engine.py` (`BacktestEngine`), `src/backtesting/controller.py` (`AgentController`), `src/backtesting/types.py` (type definitions)

### `src/llm/` - LLM Configuration
- Purpose: Multi-provider LLM model registry and instantiation
- Contains: Model provider enum, model class, factory functions, JSON config files for available models
- Key files: `src/llm/models.py` (`get_model()`, `ModelProvider` enum, `LLMModel` class)

### `app/backend/` - FastAPI Backend
- Purpose: Web API server handling requests from the React frontend, orchestrating graph execution
- Contains: Routes, services, database models, Pydantic schemas, SSE event types, Alembic migrations
- Key files: `app/backend/main.py` (FastAPI app), `app/backend/services/graph.py` (graph compilation), `app/backend/routes/hedge_fund.py` (run/backtest endpoints)

### `app/backend/routes/` - API Routes
- Purpose: FastAPI route definitions organized by domain
- Contains: 8 route modules each with an `APIRouter`
- Key files: `app/backend/routes/__init__.py` (assembles `api_router`), `app/backend/routes/hedge_fund.py` (run/backtest/agents endpoints), `app/backend/routes/flows.py` (flow CRUD)

### `app/backend/services/` - Business Logic
- Purpose: Service layer encapsulating business logic behind the routes
- Contains: Graph compilation, agent service, backtest service, portfolio creation, API key management, Ollama integration
- Key files: `app/backend/services/graph.py` (`create_graph()`, `run_graph_async()`), `app/backend/services/backtest_service.py` (`BacktestService`)

### `app/backend/database/` - Database
- Purpose: SQLAlchemy ORM models, connection setup, and session management
- Contains: Connection module with engine/session factory, ORM models for flows, runs, cycles, API keys
- Key files: `app/backend/database/connection.py` (SQLite config), `app/backend/database/models.py` (all SQLAlchemy tables)

### `app/backend/repositories/` - Data Access
- Purpose: Repository pattern for database CRUD operations
- Contains: Separate repository modules for flows, flow runs, and API keys
- Key files: `app/backend/repositories/flow_repository.py`, `app/backend/repositories/api_key_repository.py`

### `app/frontend/src/` - React Frontend
- Purpose: Visual node-based workflow editor for composing and running trading analyses
- Contains: React components, contexts, hooks, services, type definitions, static data
- Key files: `app/frontend/src/App.tsx`, `app/frontend/src/main.tsx`, `app/frontend/src/components/Layout.tsx`

### `app/frontend/src/components/` - UI Components
- Purpose: All React UI components organized by function
- Contains: Layout components, panel components (left/right/bottom), node components, settings dialogs, shared UI primitives
- Key files: `app/frontend/src/components/Flow.tsx` (React Flow canvas), `app/frontend/src/components/Layout.tsx` (app shell)

### `app/frontend/src/contexts/` - React Contexts
- Purpose: Global state management via React Context API
- Contains: Flow context (CRUD operations), node context (agent status tracking), layout context, tabs context
- Key files: `app/frontend/src/contexts/node-context.tsx` (`NodeProvider`), `app/frontend/src/contexts/flow-context.tsx` (`FlowProvider`)

### `app/frontend/src/nodes/` - React Flow Nodes
- Purpose: Custom React Flow node type definitions and components
- Contains: Node type registry, type definitions, individual node components (agent, portfolio manager, stock analyzer, output nodes)
- Key files: `app/frontend/src/nodes/index.ts` (node type map), `app/frontend/src/nodes/types.ts` (`AppNode` union type)

### `app/frontend/src/services/` - Frontend API Layer
- Purpose: HTTP client functions communicating with the FastAPI backend
- Contains: Main API service (SSE streaming for hedge fund runs), backtest API, flow CRUD service, API keys service, storage services
- Key files: `app/frontend/src/services/api.ts` (SSE connection, agent/model fetching), `app/frontend/src/services/types.ts` (request/response TypeScript interfaces)

### `app/frontend/src/data/` - Static Data and Mappings
- Purpose: Frontend-side data definitions for agents, models, and node-to-component mappings
- Contains: Agent type definitions, model definitions, node mapping functions (agent key <-> unique node ID)
- Key files: `app/frontend/src/data/node-mappings.ts` (`extractBaseAgentKey()`), `app/frontend/src/data/agents.ts`

### `v2/` - Emerging Quant Stack
- Purpose: Clean-room rebuild focused on quantitative fundamentals with Protocol-based abstractions
- Contains: Data provider protocol, typed models, portfolio optimizer, risk manager, signal base classes, pipeline execution, event study, validation
- Key files: `v2/data/protocol.py` (`DataClient` Protocol), `v2/data/client.py` (`FDClient`), `v2/portfolio/optimizer.py`, `v2/risk/manager.py`

### `tests/` - Test Suite
- Purpose: Unit and integration tests for the backtesting system and core utilities
- Contains: Backtesting tests (controller, execution, metrics, portfolio, results, valuation), API rate limiting tests, cache tests, integration tests with mocked agents
- Key files: `tests/backtesting/conftest.py`, `tests/backtesting/integration/mocks.py`, `tests/test_cache.py`

### `docker/` - Docker Configuration
- Purpose: Containerized deployment configuration
- Contains: Dockerfile (Python 3.11 + Poetry), docker-compose.yml (multiple service profiles)
- Key files: `docker/docker-compose.yml`, `docker/Dockerfile`

## Key File Locations

### Entry Points
- `src/main.py`: CLI hedge fund runner (interactive questionary prompts + LangGraph execution)
- `src/backtester.py`: CLI backtester entry point
- `app/backend/main.py`: FastAPI application factory and startup
- `app/frontend/src/main.tsx`: React app bootstrap (ThemeProvider > NodeProvider > App)
- `docker/Dockerfile`: Container image definition

### Configuration
- `pyproject.toml`: Poetry dependencies, build config, tool settings (black, isort), entry points
- `.env.example`: Required environment variable template (API keys for LLM and financial data providers)
- `app/frontend/package.json`: Frontend npm dependencies (React, React Flow, Radix UI, Tailwind, Vite)

### Core Logic
- `src/graph/state.py`: `AgentState` TypedDict and `show_agent_reasoning()` display helper
- `src/utils/analysts.py`: `ANALYST_CONFIG` dict -- single source of truth for all 19 analysts
- `src/llm/models.py`: `ModelProvider` enum, `LLMModel` class, `get_model()` factory supporting 12+ providers
- `src/utils/llm.py`: `call_llm()` with retry, structured output, and fallback defaults
- `src/tools/api.py`: All financial data fetching (prices, metrics, news, insider trades, line items) with caching and rate limiting
- `src/data/cache.py`: In-memory `Cache` class with merge-on-write for all data types
- `src/data/models.py`: Pydantic models for financial data (Price, FinancialMetrics, InsiderTrade, CompanyNews, etc.)

### Backend Services
- `app/backend/services/graph.py`: `create_graph()` compiles React Flow structure into LangGraph StateGraph; `run_graph_async()` for non-blocking execution
- `app/backend/services/agent_service.py`: `create_agent_function()` wraps agent functions with `functools.partial` for unique agent IDs
- `app/backend/services/backtest_service.py`: `BacktestService` -- day-by-day backtest loop with trade execution
- `app/backend/services/portfolio.py`: `create_portfolio()` initializes portfolio dict structure with positions

### Database
- `app/backend/database/connection.py`: SQLAlchemy engine, session factory, `get_db()` dependency
- `app/backend/database/models.py`: ORM tables -- `HedgeFundFlow`, `HedgeFundFlowRun`, `HedgeFundFlowRunCycle`, `ApiKey`
- `app/backend/alembic/`: Alembic migration scripts for schema evolution

### Frontend Core
- `app/frontend/src/components/Layout.tsx`: App shell with collapsible sidebars, tab bar, bottom panel (VSCode-style layout)
- `app/frontend/src/components/Flow.tsx`: React Flow canvas with node/edge state management and keyboard shortcuts
- `app/frontend/src/contexts/node-context.tsx`: `NodeProvider` -- flow-aware agent status tracking with composite keys
- `app/frontend/src/contexts/flow-context.tsx`: `FlowProvider` -- flow CRUD, node additions, React Flow integration
- `app/frontend/src/services/api.ts`: SSE streaming client for `/hedge-fund/run` and `/hedge-fund/backtest`

### Testing
- `tests/backtesting/conftest.py`: Shared fixtures for backtesting tests
- `tests/backtesting/integration/mocks.py`: Mock implementations for integration testing
- `tests/test_cache.py`: Unit tests for the data cache

## Naming Conventions

### Files
- Python modules: `snake_case.py` (e.g., `warren_buffett.py`, `risk_manager.py`, `api_key_repository.py`)
- React components: `kebab-case.tsx` (e.g., `left-sidebar.tsx`, `flow-actions.tsx`, `agent-node.tsx`)
- React hooks: `use-kebab-case.ts` or `use-kebab-case.tsx` (e.g., `use-flow-management.ts`, `use-mobile.tsx`)
- Test files: `test_*.py` (e.g., `test_controller.py`, `test_cache.py`)
- Type definition files: `*.ts` with named exports (e.g., `types.ts`, `models.ts`)
- Index/barrel files: `index.ts` or `index.tsx` for re-exports

### Directories
- Python packages: `snake_case/` with `__init__.py` (e.g., `src/agents/`, `src/backtesting/`)
- React component groups: `kebab-case/` (e.g., `panels/left/`, `panels/bottom/tabs/`)
- Test directories: mirror source structure under `tests/`

### Identifiers
- Python agent functions: `{analyst_key}_agent` (e.g., `warren_buffett_agent`, `technicals_analyst_agent`)
- Python classes: `PascalCase` (e.g., `BacktestEngine`, `AgentProgress`, `FDClient`)
- React components: `PascalCase` named exports (e.g., `Flow`, `Layout`, `LeftSidebar`)
- React contexts: `PascalCase` + `Provider` suffix (e.g., `FlowProvider`, `NodeProvider`)
- LangGraph node IDs: `{analyst_key}_agent` or `{analyst_key}_agent_{suffix}` for unique instances

## Where to Add New Code

### New Analyst Agent
- Agent implementation: `src/agents/{analyst_name}.py` -- create a function `(state: AgentState, agent_id: str) -> dict`
- Register in config: Add entry to `ANALYST_CONFIG` in `src/utils/analysts.py` with display_name, description, investing_style, agent_func, type, and order
- No backend or frontend code changes needed -- agents are auto-discovered from `ANALYST_CONFIG`

### New Backend API Route
- Route module: `app/backend/routes/{domain}.py` -- create an `APIRouter` with route handlers
- Register router: Import and include in `app/backend/routes/__init__.py` on the `api_router`
- Schemas: Add request/response models to `app/backend/models/schemas.py`

### New Database Model
- ORM model: Add class to `app/backend/database/models.py` inheriting from `Base`
- Migration: Run `alembic revision --autogenerate` from `app/backend/`
- Repository: Create `app/backend/repositories/{entity}_repository.py` for CRUD operations

### New React Flow Node Type
- Node component: `app/frontend/src/nodes/components/{node-name}-node.tsx`
- Register type: Add to `nodeTypes` map in `app/frontend/src/nodes/index.ts`
- Add type: Extend `AppNode` union in `app/frontend/src/nodes/types.ts`
- Map in sidebar: Add to `baseNodeTypeDefinitions` in `app/frontend/src/data/node-mappings.ts`

### New Frontend Component
- UI primitive: `app/frontend/src/components/ui/{component-name}.tsx`
- Feature component: `app/frontend/src/components/{category}/{component-name}.tsx`
- Hook: `app/frontend/src/hooks/use-{feature}.ts`

### New Backtesting Feature
- Core logic: `src/backtesting/{module_name}.py`
- Types: Add to `src/backtesting/types.py`
- Tests: `tests/backtesting/test_{module_name}.py`

### New v2 Module
- Module directory: `v2/{module_name}/` with `__init__.py`
- Protocol interface: Define in `v2/{module_name}/` if applicable
- Implementation: Concrete class implementing the protocol

## Special Directories

### `app/backend/alembic/versions/`
- Purpose: Database schema migration scripts
- Generated: Yes (by `alembic revision`)
- Committed: Yes

### `app/frontend/src/components/ui/`
- Purpose: Shared UI primitives (Button, Dialog, Tabs, etc.) built on Radix UI + Tailwind (shadcn/ui pattern)
- Generated: Partially (some scaffolded by shadcn)
- Committed: Yes

### `tests/fixtures/api/`
- Purpose: Static JSON fixtures for API responses used in tests
- Generated: No
- Committed: Yes

### `v2/`
- Purpose: Emerging next-generation codebase not yet integrated into the main pipeline
- Generated: No
- Committed: Yes (early stage, mostly stubs and protocols)

### `src/llm/` JSON config files
- Purpose: `api_models.json` and `ollama_models.json` define available LLM models for selection UIs
- Generated: No (manually maintained)
- Committed: Yes

---

*Structure analysis: 2026-04-26*
