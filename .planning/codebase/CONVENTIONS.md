# Coding Conventions

**Analysis Date:** 2026-04-26

## Naming Patterns

**Files:**
- Use `snake_case.py` for all Python modules: `warren_buffett.py`, `risk_manager.py`, `api_key.py`
- Agent files are named after the investor/analyst persona: `src/agents/warren_buffett.py`, `src/agents/cathie_wood.py`
- Utility files use descriptive names: `progress.py`, `display.py`, `visualize.py`
- Test files use `test_` prefix: `test_controller.py`, `test_portfolio.py`, `test_metrics.py`
- Test fixture directories match API endpoint names: `tests/fixtures/api/prices/`, `tests/fixtures/api/financial_metrics/`
- Backend route files use plural nouns: `routes/flows.py`, `routes/api_keys.py`, `routes/flow_runs.py`

**Functions:**
- Use `snake_case` for all functions: `get_prices()`, `calculate_trend_signals()`, `compute_portfolio_summary()`
- Private helpers prefixed with underscore: `_make_api_request()`, `_calculate_book_value_cagr()`, `_merge_data()`
- Agent entry points follow pattern `{name}_agent(state: AgentState, agent_id: str = "{name}_agent")`: see `src/agents/warren_buffett.py`
- LLM output generation functions follow pattern `generate_{agent}_output()`: `generate_buffett_output()` in `src/agents/warren_buffett.py`
- Boolean checks use `is_` prefix: `is_deepseek()`, `is_gemini()`, `is_ollama()` in `src/llm/models.py`
- Factory functions use `_factory` suffix in tests: `price_df_factory` in `tests/backtesting/conftest.py`

**Variables:**
- Use `snake_case` for all variables: `technical_analysis`, `market_cap`, `current_prices`
- Constants use UPPER_SNAKE_CASE: `PRICES_ROOT`, `FM_ROOT`, `AVAILABLE_MODELS`
- Global singletons use lowercase: `_cache`, `progress`, `console`
- Private module-level variables prefixed with underscore: `_cache` in `src/data/cache.py`
- Dollar amounts use underscore separators for readability: `initial_cash=100_000.0`, `cost=5_000`

**Types:**
- Pydantic models use PascalCase: `WarrenBuffettSignal`, `PortfolioDecision`, `AgentState`
- TypedDict state types use PascalCase: `PortfolioSnapshot`, `AgentOutput`, `PositionState`
- Enums use PascalCase: `Action`, `ModelProvider`
- Type aliases use PascalCase: `PriceDataFrame`, `AgentDecisions`, `ActionLiteral`
- Response models use `{Entity}Response` pattern: `PriceResponse`, `FinancialMetricsResponse`, `CompanyNewsResponse`
- Use Python 3.11+ union syntax `X | None` (not `Optional[X]`): `start_date: str | None = None`
- Use `dict[str, any]` and `list[...]` (lowercase generics), not `Dict`, `List` for most code
- TypedDict and typed signatures still import `Dict`, `List` from `typing` when needed: see `src/backtesting/types.py`

## Code Style

**Formatting:**
- Tool: Black (configured in `pyproject.toml`)
- Line length: 420 (very wide, essentially unlimited)
- Target: Python 3.11
- Include: `\.pyi?$` files
- Config in `pyproject.toml`:
  ```toml
  [tool.black]
  line-length = 420
  target-version = ['py311']
  ```

**Linting:**
- Tool: flake8 (configured in `pyproject.toml`)
- Tool: isort for import sorting
- isort profile: "black" with `force_alphabetical_sort_within_sections = true`
- Config in `pyproject.toml`:
  ```toml
  [tool.isort]
  profile = "black"
  force_alphabetical_sort_within_sections = true
  ```

**Key style observations:**
- Functions consistently include docstrings (triple double quotes)
- Agent functions use `##### Name Agent #####` section header comments for visual separation
- Inline comments explain "why", not "what"
- F-string formatting used throughout for string interpolation
- Walrus operator `:=` used for conditional assignment: `if cached_data := _cache.get_prices(cache_key)` in `src/tools/api.py`
- Type hints on function signatures but not always on local variables
- `from __future__ import annotations` used in newer files: `src/backtesting/portfolio.py`, `src/backtesting/types.py`
- Keyword-only arguments enforced with `*` in class constructors: `def __init__(self, *, tickers, initial_cash, ...)` in `src/backtesting/portfolio.py`

## Import Organization

**Order:**
1. Standard library: `import json`, `import os`, `import datetime`
2. Third-party: `import pandas as pd`, `import numpy as np`, `from langchain_core.messages import HumanMessage`
3. Local application: `from src.graph.state import AgentState`, `from src.tools.api import get_prices`

**Observed pattern in agent files (e.g., `src/agents/warren_buffett.py`):**
```python
from src.graph.state import AgentState, show_agent_reasoning
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
import json
from typing_extensions import Literal
from src.tools.api import get_financial_metrics, get_market_cap, search_line_items
from src.utils.llm import call_llm
from src.utils.progress import progress
from src.utils.api_key import get_api_key_from_state
```

**Path Aliases:**
- No path aliases configured. All imports use absolute paths from project root: `from src.graph.state import ...`
- Backend imports use `app.backend.` prefix: `from app.backend.database import get_db`
- Test imports use full path: `from src.backtesting.portfolio import Portfolio`

## Error Handling

**Patterns:**
- Return empty collections on API failure: `return []` when response status is not 200 in `src/tools/api.py`
- Return `None` on missing data: `return None` in `get_market_cap()` when no data available
- Use `try/except` with broad `Exception` for API parsing: `except Exception as e:` in `src/tools/api.py`
- Log warnings via `logging.getLogger(__name__)`: `logger.warning("Failed to parse price response for %s: %s", ticker, e)`
- LLM calls use retry with default fallback factory pattern in `src/utils/llm.py`:
  ```python
  def create_default_warren_buffett_signal():
      return WarrenBuffettSignal(signal="neutral", confidence=50, reasoning="Insufficient data")
  return call_llm(prompt=prompt, pydantic_model=WarrenBuffettSignal,
                   default_factory=create_default_warren_buffett_signal)
  ```
- Validation errors raise `ValueError` with descriptive messages: `raise ValueError("Groq API key not found...")` in `src/llm/models.py`
- FastAPI routes catch exceptions and raise `HTTPException`: `raise HTTPException(status_code=500, detail=...)` in `app/backend/routes/flows.py`
- Bare `except:` used sparingly for non-critical paths: `except: pass` in `src/agents/warren_buffett.py` line 424

**Logging:**
- Module-level logger: `logger = logging.getLogger(__name__)` in `src/tools/api.py`
- Use `print()` for user-facing output: `print(f"Rate limited (429)...")` in `src/tools/api.py`
- Use `progress.update_status()` for agent progress tracking throughout agent files

## Logging

**Framework:** `logging` standard library + `rich` for console output

**Patterns:**
- Create module logger at top of file: `logger = logging.getLogger(__name__)`
- Use `logger.warning()` for recoverable errors
- Use `print()` for direct user feedback (rate limit messages, error messages)
- Use `progress.update_status(agent_id, ticker, status)` for agent progress in all agent files
- Use `show_agent_reasoning()` for debug output when `state["metadata"]["show_reasoning"]` is True

## Comments

**When to Comment:**
- Section headers for agent definitions: `##### Technical Analyst #####`
- Docstrings on all public functions (Google-style, not strictly enforced)
- Inline comments for business logic explanations: `# Negative means the company spent money on buybacks`
- TODO-style comments for future work: `# (would compare to market/sector in real implementation)`

**Docstrings:**
- Present on most public functions
- Use triple double quotes: `"""Description."""`
- Include Args/Returns sections for complex functions
- Example from `src/tools/api.py`:
  ```python
  def get_prices(ticker: str, start_date: str, end_date: str, api_key: str = None) -> list[Price]:
      """Fetch price data from cache or API."""
  ```

## Function Design

**Size:** Functions range from small helpers (5-10 lines) to large analysis functions (50-100+ lines). No strict limit enforced.

**Parameters:**
- Use keyword-only args with defaults: `period: str = "ttm"`, `limit: int = 10`, `api_key: str = None`
- API functions accept `api_key` as optional parameter, falling back to `os.environ.get()`
- Agent functions accept `state: AgentState` as primary parameter and `agent_id: str` for identification

**Return Values:**
- API functions return typed lists: `list[Price]`, `list[FinancialMetrics]`
- API functions return empty list `[]` on failure (not exceptions)
- Analysis functions return dicts with `"score"`, `"details"`, and optional `"max_score"` keys
- Agent functions return `dict` with `"messages"` and `"data"` keys
- LLM output functions return Pydantic model instances: `WarrenBuffettSignal`, `PortfolioDecision`

## Module Design

**Exports:**
- No barrel files or `__init__.py` re-exports (most `__init__.py` files are empty)
- Direct imports from module path: `from src.tools.api import get_prices`
- Backend uses explicit imports: `from app.backend.database import get_db`

**Agent Pattern:**
- Each agent is a standalone module with one main entry function
- Agent file structure:
  1. Pydantic signal model class
  2. Main agent function accepting `AgentState`
  3. Private analysis helper functions
  4. LLM output generation function
  5. Return dict with `messages` and `data` keys

**Singleton Pattern:**
- Global singletons initialized at module level: `_cache = Cache()`, `progress = AgentProgress()`
- Accessor functions for singletons: `get_cache()` in `src/data/cache.py`

## Type Annotations

**Usage:**
- Function signatures are type-annotated
- Return types specified: `-> list[Price]`, `-> dict[str, any]`, `-> float | None`
- Local variables generally not annotated
- Use `any` (lowercase) in generic parameters: `dict[str, any]` (not `Any` from typing)
- Pydantic models use `|` union syntax: `market_cap: float | None`
- TypedDict used for structured dict types in `src/backtesting/types.py`
- `Literal` from `typing_extensions` for signal types: `Literal["bullish", "bearish", "neutral"]`

## Agent Output Convention

All agents follow a consistent output pattern:
1. Iterate over `tickers` from `state["data"]`
2. Fetch data via `src/tools/api.py` functions
3. Compute analysis/scores
4. Call LLM for final signal (using `call_llm()` with Pydantic model)
5. Store analysis in `state["data"]["analyst_signals"][agent_id]`
6. Return `{"messages": [HumanMessage(...)], "data": state["data"]}`

Signal output structure per ticker:
```python
{
    "signal": "bullish" | "bearish" | "neutral",
    "confidence": int,  # 0-100
    "reasoning": str,
}
```

## Backend Conventions (app/backend/)

**Route pattern:**
- Use FastAPI `APIRouter` with prefix and tags
- Async handler functions
- Repository pattern for data access
- SQLAlchemy ORM models in `app/backend/database/models.py`
- Pydantic schemas in `app/backend/models/schemas.py`
- Response model pattern: `FlowResponse.from_orm(flow)`

**Error handling in routes:**
```python
try:
    repo = FlowRepository(db)
    result = repo.method(...)
    return ResponseModel.from_orm(result)
except Exception as e:
    raise HTTPException(status_code=500, detail=f"Failed to ...: {str(e)}")
```

---

*Convention analysis: 2026-04-26*
