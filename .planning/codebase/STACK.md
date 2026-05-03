# Technology Stack

**Analysis Date:** 2026-04-26

## Languages

**Primary:**
- Python 3.11+ - All backend, agent logic, data processing, CLI, and API code

**Secondary:**
- JSON - LLM model configuration files (`src/llm/api_models.json`, `src/llm/ollama_models.json`)
- SQL (via SQLAlchemy/Alembic) - Database migrations and schema definitions
- YAML (Docker Compose) - Container orchestration in `docker/docker-compose.yml`

## Runtime

**Environment:**
- Python 3.11 (specified `^3.11` in `pyproject.toml`)
- CPython (standard Python runtime)

**Package Manager:**
- Poetry 1.7.1 (Docker uses `poetry==1.7.1`)
- Lockfile: `poetry.lock` present (472KB, committed)

## Frameworks

**Core:**
- LangChain 0.3.7+ - LLM orchestration, prompt templates, message handling
- LangGraph 0.2.56 - Multi-agent workflow as a directed graph (`StateGraph`)
- FastAPI 0.104.0+ - Backend REST API server with SSE streaming (`app/backend/main.py`)

**Data Validation:**
- Pydantic 2.4.2+ - Request/response schemas, agent signal models, data models

**CLI / Terminal UI:**
- Questionary 2.1.0+ - Interactive CLI prompts for model/analyst selection
- Rich 13.9.4+ - Terminal progress display, formatted output
- Colorama 0.4.6+ - Cross-platform colored terminal output

**Database:**
- SQLAlchemy 2.0.22+ - ORM for SQLite database models
- Alembic 1.12.0+ - Database migration management

**Testing:**
- Pytest 7.4.0+ - Test runner

**Build/Dev:**
- Black 23.7.0+ - Code formatter (line-length: 420, target: py311)
- isort 5.12.0+ - Import sorting (profile: black)
- Flake8 6.1.0+ - Linting

## Key Dependencies

**LLM Provider SDKs (via LangChain):**
- `langchain-openai` 0.3.5+ - OpenAI GPT models, Azure OpenAI
- `langchain-anthropic` 0.3.5 - Anthropic Claude models
- `langchain-deepseek` 0.1.2+ - DeepSeek models
- `langchain-groq` 0.2.3 - Groq-hosted models
- `langchain-google-genai` 2.0.11+ - Google Gemini models
- `langchain-ollama` 0.3.6 - Local Ollama models
- `langchain-xai` 0.2.5+ - xAI Grok models
- `langchain-gigachat` 0.3.12+ - GigaChat models
- `ollama` (Python client) - Ollama server management in backend

**Data & Computation:**
- pandas 2.1.0+ - Price data DataFrames, financial data manipulation
- numpy 1.24.0+ - Numerical computation
- scipy 1.11.0+ - Statistical analysis (z-scores, percentiles for v2 signals)

**HTTP:**
- httpx 0.27.0+ - Async HTTP client
- requests (transitive) - Synchronous HTTP for Financial Datasets API

**Utilities:**
- python-dotenv 1.0.0 - `.env` file loading
- matplotlib 3.9.2+ - Chart/graph generation
- tabulate 0.9.0+ - Tabular output formatting
- python-dateutil - Date parsing and relative deltas (`relativedelta`)

## Configuration

**Environment:**
- `.env` file loaded via `python-dotenv` at startup (`src/main.py`)
- `.env.example` documents all required env vars (API keys)
- API keys can also be stored in SQLite database via the backend API

**Build:**
- `pyproject.toml` - Poetry project config, dependencies, tool settings
- `app/backend/alembic.ini` - Alembic database migration config
- `docker/Dockerfile` - Container image definition (Python 3.11-slim)
- `docker/docker-compose.yml` - Multi-service orchestration

**Entry Points (pyproject.toml scripts):**
- `backtester` -> `src.backtesting.cli:main`

## Platform Requirements

**Development:**
- Python 3.11+
- Poetry for dependency management
- Optional: Ollama for local LLM inference
- API keys for at least one LLM provider

**Production:**
- Docker support via `docker/` directory
- SQLite database file (auto-created at `app/backend/hedge_fund.db`)
- Expects frontend at `http://localhost:5173` (CORS configured in `app/backend/main.py`)

## LLM Model Support

**Cloud Providers** (configured in `src/llm/api_models.json`):
- OpenAI: GPT-5.4, GPT-4.1
- Anthropic: Claude Opus 4.7, Claude Sonnet 4.6, Claude Haiku 4.6
- Google: Gemini 3 Pro
- DeepSeek: R1, V3
- xAI: Grok 4
- Kimi/Moonshot: K2, Latest, v1-128k
- OpenRouter: GLM-4.5 Air, GLM-4.5, Qwen 3 (235B) Thinking
- GigaChat: GigaChat-2-Max
- Azure OpenAI: Custom deployment

**Local Models** (configured in `src/llm/ollama_models.json`):
- OpenAI: gpt-oss (20B, 120B)
- Google: Gemma 3 (4B, 12B, 27B)
- Alibaba: Qwen 3 (4B, 8B, 30B)
- Meta: Llama 3.1 (8B), Llama 3.3 (70B)
- Mistral: Mistral Small 3.1 (24B)

**Model Resolution:**
- `src/llm/models.py` - `ModelProvider` enum, `LLMModel` Pydantic class, `get_model()` factory
- `src/utils/llm.py` - `call_llm()` with retry logic, structured output, JSON mode handling

---

*Stack analysis: 2026-04-26*
