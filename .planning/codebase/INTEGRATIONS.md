# External Integrations

**Analysis Date:** 2026-04-26

## APIs & External Services

**Financial Data:**
- Financial Datasets API (`https://api.financialdatasets.ai`) - Primary data source for all financial data
  - SDK/Client: Raw `requests` library with custom wrappers in `src/tools/api.py`; dedicated `FDClient` class in `v2/data/client.py`
  - Auth: `FINANCIAL_DATASETS_API_KEY` env var or `X-API-KEY` header
  - Endpoints used:
    - `GET /prices/` - OHLCV price data
    - `GET /financial-metrics/` - Financial ratios and metrics
    - `POST /financials/search/line-items` - Specific financial statement line items
    - `GET /insider-trades/` - SEC insider trading data
    - `GET /news/` - Company news articles
    - `GET /company/facts/` - Company metadata and market cap
    - `GET /earnings` - Quarterly and annual earnings data
  - Rate limiting: 429 handling with linear backoff (60s, 90s, 120s) in `src/tools/api.py`; exponential backoff (5s, 15s, 30s) in `v2/data/client.py`

**LLM Providers (via LangChain):**
- OpenAI API - GPT-5.4, GPT-4.1, and custom models
  - SDK: `langchain-openai` `ChatOpenAI`
  - Auth: `OPENAI_API_KEY` env var
  - Config: Optional `OPENAI_API_BASE` for custom endpoints
- Anthropic API - Claude Opus 4.7, Sonnet 4.6, Haiku 4.6
  - SDK: `langchain-anthropic` `ChatAnthropic`
  - Auth: `ANTHROPIC_API_KEY` env var
- Google AI - Gemini 3 Pro
  - SDK: `langchain-google-genai` `ChatGoogleGenerativeAI`
  - Auth: `GOOGLE_API_KEY` env var
- DeepSeek API - R1, V3
  - SDK: `langchain-deepseek` `ChatDeepSeek`
  - Auth: `DEEPSEEK_API_KEY` env var
- Groq API - Hosted models (Llama, DeepSeek, etc.)
  - SDK: `langchain-groq` `ChatGroq`
  - Auth: `GROQ_API_KEY` env var
- xAI API - Grok 4
  - SDK: `langchain-xai` `ChatXAI`
  - Auth: `XAI_API_KEY` env var
- OpenRouter API - Aggregated access to multiple models
  - SDK: `langchain-openai` `ChatOpenAI` with OpenRouter base URL (`https://openrouter.ai/api/v1`)
  - Auth: `OPENROUTER_API_KEY` env var
- Moonshot/Kimi API - K2, Latest, Moonshot v1
  - SDK: `langchain-openai` `ChatOpenAI` with Moonshot base URL
  - Auth: `MOONSHOT_API_KEY` or `KIMI_API_KEY` env var
  - Config: `MOONSHOT_BASE_URL` for regional endpoint override
- GigaChat API - GigaChat-2-Max
  - SDK: `langchain-gigachat` `GigaChat`
  - Auth: `GIGACHAT_API_KEY` or `GIGACHAT_CREDENTIALS` env var; also supports `GIGACHAT_USER`/`GIGACHAT_PASSWORD`
- Azure OpenAI API - Custom deployments
  - SDK: `langchain-openai` `AzureChatOpenAI`
  - Auth: `AZURE_OPENAI_API_KEY` env var
  - Config: `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_DEPLOYMENT_NAME` env vars; API version `2024-10-21`
- Ollama - Local LLM inference
  - SDK: `langchain-ollama` `ChatOllama`; `ollama` Python client for server management
  - Auth: None (local service)
  - Config: `OLLAMA_HOST` (default: `localhost`), `OLLAMA_BASE_URL` (default: `http://{host}:11434`)
  - Server management: Full lifecycle via `app/backend/services/ollama_service.py` (start, stop, download, delete models)

## Data Storage

**Databases:**
- SQLite (local file-based)
  - Connection: `sqlite:///./hedge_fund.db` (relative to `app/backend/`)
  - Client: SQLAlchemy ORM
  - Connection config: `app/backend/database/connection.py`
  - ORM models: `app/backend/database/models.py`
  - Tables:
    - `hedge_fund_flows` - React Flow graph configurations (nodes, edges, viewport)
    - `hedge_fund_flow_runs` - Execution run tracking (status, timing, results)
    - `hedge_fund_flow_run_cycles` - Individual analysis cycles within runs
    - `api_keys` - Stored API key credentials per provider
  - Migrations: Alembic (`app/backend/alembic/`)

**File Storage:**
- Local filesystem only
- In-memory cache: `src/data/cache.py` - Python dict-based cache for API responses (prices, metrics, trades, news)

**Caching:**
- In-memory only via `src/data/cache.py` (`Cache` class)
- Per-process singleton, no persistence across runs
- Merge strategy: deduplicates by key field (time, report_period, filing_date, date)

## Authentication & Identity

**Auth Provider:**
- No user authentication system
- API key management: Keys stored in SQLite `api_keys` table via backend API
  - Service: `app/backend/services/api_key_service.py`
  - Repository: `app/backend/repositories/api_key_repository.py`
  - Routes: `app/backend/routes/api_keys.py`
  - Keys are stored as plaintext in SQLite (noted: "encrypted in production" comment but not implemented)

**API Key Resolution Order:**
1. Request-level `api_keys` dict (from frontend)
2. Database-stored keys (if request has none)
3. Environment variables (`.env` file)

## Monitoring & Observability

**Error Tracking:**
- None (no Sentry, Datadog, etc.)

**Logs:**
- Python `logging` module with basic `logging.basicConfig(level=logging.INFO)` in `app/backend/main.py`
- Per-module loggers via `logging.getLogger(__name__)`
- Console-only output, no log aggregation

**Progress Tracking:**
- Custom `AgentProgress` class in `src/utils/progress.py`
- Rich-based terminal UI with live table updates
- Handler registration pattern for SSE streaming to frontend

## CI/CD & Deployment

**Hosting:**
- Local development (CLI mode via `python src/main.py`)
- Docker containerized deployment via `docker/docker-compose.yml`
- Backend API server: FastAPI with Uvicorn (implied by `fastapi[standard]`)

**CI Pipeline:**
- GitHub: Issue templates only (`.github/ISSUE_TEMPLATE/`)
- No CI/CD pipeline detected (no GitHub Actions workflows, no `.github/workflows/`)

**Docker Services:**
- `hedge-fund` - Main CLI runner
- `hedge-fund-reasoning` - CLI with reasoning output
- `hedge-fund-ollama` - CLI with Ollama
- `backtester` - Backtesting CLI
- `backtester-ollama` - Backtesting with Ollama
- `ollama` - Optional embedded Ollama server (profile: `embedded-ollama`)

## Environment Configuration

**Required env vars (for full functionality):**
- `FINANCIAL_DATASETS_API_KEY` - Financial data API
- `OPENAI_API_KEY` - OpenAI models
- `ANTHROPIC_API_KEY` - Claude models
- `DEEPSEEK_API_KEY` - DeepSeek models
- `GROQ_API_KEY` - Groq models
- `GOOGLE_API_KEY` - Gemini models
- `XAI_API_KEY` - xAI/Grok models
- `OPENROUTER_API_KEY` - OpenRouter models
- `MOONSHOT_API_KEY` - Kimi/Moonshot models
- `GIGACHAT_API_KEY` - GigaChat models
- `AZURE_OPENAI_API_KEY` - Azure OpenAI
- `AZURE_OPENAI_ENDPOINT` - Azure endpoint
- `AZURE_OPENAI_DEPLOYMENT_NAME` - Azure deployment

**Optional env vars:**
- `OPENAI_API_BASE` - Custom OpenAI-compatible endpoint
- `OLLAMA_HOST` - Ollama server hostname (default: `localhost`)
- `OLLAMA_BASE_URL` - Full Ollama URL (default: `http://{OLLAMA_HOST}:11434`)
- `MOONSHOT_BASE_URL` / `KIMI_BASE_URL` - Moonshot regional endpoint
- `GIGACHAT_USER` / `GIGACHAT_PASSWORD` - GigaChat auth alternative
- `GIGACHAT_CREDENTIALS` - GigaChat credentials alternative
- `YOUR_SITE_URL` - OpenRouter referer header
- `YOUR_SITE_NAME` - OpenRouter title header

**Secrets location:**
- `.env` file at project root (git-ignored)
- SQLite database `api_keys` table (backend-managed)
- No vault or secret manager integration

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

**Server-Sent Events (SSE):**
- Backend streams progress and results to frontend via SSE
- Event types: `start`, `progress`, `error`, `complete`
- Implementation: `app/backend/models/events.py` with `to_sse()` format
- Used by: `app/backend/routes/hedge_fund.py` (run and backtest endpoints)

## Frontend Integration

**Backend API:**
- FastAPI backend serves REST endpoints for a React frontend
- CORS configured for `http://localhost:5173` and `http://127.0.0.1:5173`
- Frontend uses React Flow for graph-based agent configuration
- Frontend code not included in this repository (referenced via CORS config)

**API Routes (prefix via `app/backend/routes/`):**
- `/hedge-fund/run` (POST) - Run hedge fund analysis with SSE streaming
- `/hedge-fund/backtest` (POST) - Run backtest with SSE streaming
- `/hedge-fund/agents` (GET) - List available agents
- `/health` - Health check
- `/flows` - CRUD for React Flow configurations
- `/flow-runs` - Flow execution tracking
- `/ollama` - Ollama server management
- `/language-models` - Available LLM model listing
- `/api-keys` - API key management
- `/storage` - Storage operations

---

*Integration audit: 2026-04-26*
