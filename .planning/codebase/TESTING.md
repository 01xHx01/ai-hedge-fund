# Testing Patterns

**Analysis Date:** 2026-04-26

## Test Framework

**Runner:**
- pytest ^7.4.0
- Config: No dedicated `pytest.ini` or `conftest.py` at root level; configured via `pyproject.toml`
- Dependency declared in `[tool.poetry.group.dev.dependencies]`

**Assertion Library:**
- Standard pytest assertions: `assert`, `pytest.approx()`
- No additional assertion libraries (no assertpy, sure, etc.)

**Run Commands:**
```bash
pytest                          # Run all tests
pytest tests/backtesting/       # Run backtesting tests only
pytest tests/test_cache.py      # Run specific test file
pytest -x                       # Stop on first failure
```

## Test File Organization

**Location:**
- Separate `tests/` directory at project root (not co-located with source)
- Unit tests mirror source structure under `tests/backtesting/`
- Integration tests in `tests/backtesting/integration/`
- No `__init__.py` required (pytest discovery)

**Naming:**
- Test files: `test_{module_name}.py` (e.g., `test_controller.py` tests `src/backtesting/controller.py`)
- Test classes: `Test{Feature}` (e.g., `TestCacheInit`, `TestRateLimiting`)
- Test functions: `test_{behavior_description}` (e.g., `test_apply_long_buy_basic`, `test_metrics_zero_volatility_sharpe_zero`)

**Structure:**
```
tests/
├── __init__.py
├── test_cache.py                           # Unit tests for src/data/cache.py
├── test_api_rate_limiting.py               # Unit tests for src/tools/api.py rate limiting
├── backtesting/
│   ├── conftest.py                         # Shared fixtures for backtesting unit tests
│   ├── test_controller.py                  # Unit tests for src/backtesting/controller.py
│   ├── test_execution.py                   # Unit tests for src/backtesting/trader.py
│   ├── test_metrics.py                     # Unit tests for src/backtesting/metrics.py
│   ├── test_portfolio.py                   # Unit tests for src/backtesting/portfolio.py
│   ├── test_results.py                     # Unit tests for src/backtesting/output.py
│   ├── test_valuation.py                   # Unit tests for src/backtesting/valuation.py
│   └── integration/
│       ├── conftest.py                     # Integration test fixtures + monkeypatching
│       ├── mocks.py                        # Mock agent for integration tests
│       ├── test_integration_long_only.py
│       ├── test_integration_long_short.py
│       └── test_integration_short_only.py
└── fixtures/
    └── api/                                # JSON fixture files for API responses
        ├── prices/
        ├── financial_metrics/
        ├── news/
        └── insider_trades/
```

## Test Structure

**Suite Organization:**

Test functions are the primary unit (no required class grouping). When classes are used, they group related behaviors:

```python
# Class-based grouping (from tests/test_cache.py)
class TestPricesCache:
    """Test price data caching."""

    def test_set_and_get(self):
        cache = Cache()
        prices = [{"time": "2024-01-01", "close": 150.0}]
        cache.set_prices("AAPL", prices)
        assert cache.get_prices("AAPL") == prices

    def test_get_returns_none_for_unknown_ticker(self):
        cache = Cache()
        assert cache.get_prices("UNKNOWN") is None
```

```python
# Standalone function style (from tests/backtesting/test_portfolio.py)
def test_apply_long_buy_basic(portfolio: Portfolio) -> None:
    executed = portfolio.apply_long_buy("AAPL", quantity=100, price=50.0)
    assert executed == 100
    snap = portfolio.get_snapshot()
    assert snap["positions"]["AAPL"]["long"] == 100
```

**Patterns:**
- Docstrings on test functions describe the test purpose: `"""Test a strategy that buys shares, holds, then sells some shares to test realized gains/losses."""`
- Type hints on test parameters for IDE support: `portfolio: Portfolio`, `action: str`
- Return type annotation `-> None` on test functions
- Descriptive assertion messages: `f"AAPL position mismatch: expected {expected_final_aapl} shares, got {positions['AAPL']['long']}"`
- Parametrized tests for covering multiple inputs:
  ```python
  @pytest.mark.parametrize("action", [
      ("buy"), ("sell"), ("short"), ("cover")
  ])
  def test_zero_or_negative_quantity_is_noop(portfolio: Portfolio, action: str) -> None:
  ```

## Fixtures

**Core fixtures in `tests/backtesting/conftest.py`:**
```python
@pytest.fixture()
def portfolio() -> Portfolio:
    return Portfolio(tickers=["AAPL", "MSFT"], initial_cash=100_000.0, margin_requirement=0.5)

@pytest.fixture()
def prices() -> dict[str, float]:
    return {"AAPL": 100.0, "MSFT": 200.0}

@pytest.fixture()
def price_df_factory():
    import pandas as pd
    def _factory(closes: list[float]):
        return pd.DataFrame({"close": closes})
    return _factory
```

**Fixture usage patterns:**
- `portfolio` fixture used across `test_portfolio.py`, `test_execution.py`, `test_results.py`, `test_valuation.py`
- `prices` fixture (dict of ticker -> price) used for valuation tests
- Factory fixtures for flexible data creation: `price_df_factory`
- Fixtures have return type annotations: `portfolio() -> Portfolio`

**Integration test fixtures in `tests/backtesting/integration/conftest.py`:**
- `autouse=True` fixture that monkeypatches all API calls to use local JSON fixture files
- `patch_engine_prices` replaces `src.backtesting.engine.get_prices`, `get_price_data`, `get_financial_metrics`, etc.

## Mocking

**Framework:** `unittest.mock` (stdlib) + pytest `monkeypatch`

**Patterns:**

1. **monkeypatch for module-level functions** (preferred for integration tests):
```python
# From tests/backtesting/test_results.py
def test_results_builder_builds_rows_and_summary(monkeypatch, portfolio):
    monkeypatch.setattr("src.backtesting.output.format_backtest_row", fake_format_backtest_row)
    monkeypatch.setattr("src.backtesting.output.print_backtest_results", fake_print_backtest_results)
```

2. **monkeypatch for API calls** (autouse in integration conftest):
```python
# From tests/backtesting/integration/conftest.py
@pytest.fixture(autouse=True)
def patch_engine_prices(monkeypatch):
    monkeypatch.setattr("src.backtesting.engine.get_prices", lambda *a, **k: None)
    monkeypatch.setattr("src.backtesting.engine.get_price_data", _fake_get_price_data)
```

3. **unittest.mock.patch with decorators** (for rate limiting tests):
```python
# From tests/test_api_rate_limiting.py
@patch('src.tools.api.time.sleep')
@patch('src.tools.api.requests.get')
def test_handles_single_rate_limit(self, mock_get, mock_sleep):
    mock_429_response = Mock()
    mock_429_response.status_code = 429
    mock_200_response = Mock()
    mock_200_response.status_code = 200
    mock_get.side_effect = [mock_429_response, mock_200_response]
```

4. **Mock agent for integration tests** (`tests/backtesting/integration/mocks.py`):
```python
class MockConfigurableAgent:
    """Mock agent that executes a predefined sequence of trading decisions."""
    def __init__(self, decision_sequence: list[dict], tickers: list[str]):
        self.decision_sequence = decision_sequence
        self.tickers = tickers
        self.call_count = 0

    def __call__(self, **kwargs) -> AgentOutput:
        tickers = kwargs.get("tickers", self.tickers)
        if self.call_count < len(self.decision_sequence):
            day_decisions = self.decision_sequence[self.call_count]
        else:
            day_decisions = {}
        self.call_count += 1
        # ...build decisions dict...
        return {"decisions": decisions, "analyst_signals": {}}
```

**What to Mock:**
- External API calls (HTTP requests to financialdatasets.ai)
- `time.sleep()` for rate limiting tests
- LLM calls are avoided by using mock agents with predefined decisions
- Module-level imports in the system under test (monkeypatch target path matters)

**What NOT to Mock:**
- Portfolio state management (tested directly)
- Cache logic (tested with real `Cache()` instances)
- Calculation functions (metrics, valuation, exposures)
- Trade execution logic (Portfolio methods)

## Fixtures and Factories

**Test Data:**

JSON fixture files stored in `tests/fixtures/api/` with naming pattern `{TICKER}_{START}_{END}.json`:
```
tests/fixtures/api/
├── prices/
│   ├── AAPL_2024-03-01_2024-03-08.json
│   ├── MSFT_2024-03-01_2024-03-08.json
│   └── TSLA_2024-03-01_2024-03-08.json
├── financial_metrics/
│   ├── AAPL_2024-03-01_2024-03-08.json
│   └── ...
├── news/
│   └── ...
└── insider_trades/
    └── ...
```

Fixture loading pattern from `tests/backtesting/integration/conftest.py`:
```python
PRICES_ROOT = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "api" / "prices"

def _find_price_fixture_file(ticker: str, start: str, end: str) -> Path | None:
    candidates = sorted(PRICES_ROOT.glob(f"{ticker}_*.json"))
    for p in candidates:
        parts = p.stem.split("_")
        _, start_str, end_str = parts[0], parts[1], parts[2]
        if not (end < start_str or start > end_str):
            return p
    return None
```

**Location:**
- JSON fixtures: `tests/fixtures/api/{endpoint}/`
- Mock classes: `tests/backtesting/integration/mocks.py`
- Shared fixtures: `tests/backtesting/conftest.py`

## Coverage

**Requirements:** None enforced. No coverage configuration in `pyproject.toml`.

**View Coverage:**
```bash
pytest --cov=src --cov-report=term-missing    # With pytest-cov (if installed)
```

## Test Types

**Unit Tests:**
- Scope: Individual functions, classes, and methods in isolation
- Location: `tests/backtesting/test_*.py`, `tests/test_cache.py`, `tests/test_api_rate_limiting.py`
- Approach: Direct instantiation of classes, no external dependencies
- Examples:
  - `test_portfolio.py`: Tests `Portfolio` class methods (buy, sell, short, cover)
  - `test_cache.py`: Tests `Cache` class CRUD and deduplication
  - `test_api_rate_limiting.py`: Tests `_make_api_request` retry logic
  - `test_metrics.py`: Tests `PerformanceMetricsCalculator`

**Integration Tests:**
- Scope: Full backtest engine with mocked external APIs
- Location: `tests/backtesting/integration/test_integration_*.py`
- Approach: `BacktestEngine` runs with `MockConfigurableAgent` and JSON fixtures
- Uses `autouse=True` fixture to monkeypatch all API calls
- Tests end-to-end flows: buy/sell cycles, portfolio rebalancing, liquidation, short covering
- Each integration test defines an explicit `decision_sequence` for deterministic behavior

**E2E Tests:**
- Not present in the test suite

## Common Patterns

**Async Testing:**
- Not used. All tests are synchronous. Backend uses async FastAPI handlers but no async tests exist.

**Error Testing:**
```python
# Testing graceful degradation (from test_metrics.py)
def test_metrics_insufficient_data_no_update():
    calc = PerformanceMetricsCalculator()
    metrics = {"sharpe_ratio": None, "sortino_ratio": None, "max_drawdown": None}
    calc.update_metrics(metrics, _build_values([100_000.0]))  # Single data point
    assert metrics["sharpe_ratio"] is None  # Gracefully stays None

# Testing boundary behavior (from test_portfolio.py)
def test_apply_long_buy_partial_fill_when_insufficient_cash() -> None:
    p = Portfolio(tickers=["AAPL"], initial_cash=120.0, margin_requirement=0.5)
    executed = p.apply_long_buy("AAPL", quantity=10, price=20.0)
    assert executed == 6  # Partial fill, not full quantity

# Testing clamp behavior (from test_portfolio.py)
def test_apply_long_sell_clamps_to_owned() -> None:
    p = Portfolio(tickers=["AAPL"], initial_cash=10_000.0, margin_requirement=0.5)
    p.apply_long_buy("AAPL", 10, 100.0)
    executed = p.apply_long_sell("AAPL", 20, 100.0)  # Request 20, only have 10
    assert executed == 10
```

**Snapshot Testing:**
```python
# Get portfolio snapshot for assertions (used across all portfolio tests)
snap = portfolio.get_snapshot()
assert snap["positions"]["AAPL"]["long"] == 100
assert snap["cash"] == pytest.approx(95_000.0)
assert snap["realized_gains"]["AAPL"]["long"] == pytest.approx(1_000.0)
```

**Floating Point Assertions:**
- Always use `pytest.approx()` for float comparisons:
  ```python
  assert snap["cash"] == pytest.approx(95_000.0)
  assert exp["Long Exposure"] == pytest.approx(1000.0)
  assert snap["positions"]["AAPL"]["short_margin_used"] == pytest.approx(1_500.0)
  ```

**Integration Test Verification Pattern:**
Each integration test follows a consistent verification structure:
1. Run backtest with `MockConfigurableAgent`
2. Get `final_portfolio = engine._portfolio.get_snapshot()`
3. Verify positions match expected trading plan
4. Verify realized gains are correct
5. Verify cost basis resets
6. Compute `portfolio_summary` and verify return percentage consistency
7. Verify `final_portfolio_value == final_cash + total_position_value`

**Private helper for building test data:**
```python
# From test_metrics.py - helper to build portfolio value points
def _build_values(values: list[float]):
    start = datetime(2024, 1, 1)
    points = []
    for i, v in enumerate(values):
        points.append({
            "Date": start + timedelta(days=i),
            "Portfolio Value": v,
            "Long Exposure": 0.0,
            "Short Exposure": 0.0,
            "Gross Exposure": 0.0,
            "Net Exposure": 0.0,
            "Long/Short Ratio": np.inf,
        })
    return points
```

## Test Coverage Gaps

**Untested areas:**
- All agent files in `src/agents/` (20 agents with no unit tests)
- `src/main.py` workflow creation and execution
- `src/graph/state.py` AgentState and show_agent_reasoning
- `src/utils/llm.py` call_llm and JSON extraction
- `src/llm/models.py` model selection logic
- `app/backend/` routes, repositories, services
- `v2/` module implementations
- Frontend code in `app/frontend/`

**Well-tested areas:**
- `src/backtesting/portfolio.py` (comprehensive unit tests)
- `src/backtesting/trader.py` (route dispatch tests)
- `src/backtesting/metrics.py` (calculator tests)
- `src/backtesting/valuation.py` (exposure and summary tests)
- `src/backtesting/controller.py` (agent normalization tests)
- `src/backtesting/output.py` (row building tests)
- `src/data/cache.py` (CRUD and deduplication tests)
- `src/tools/api.py` (rate limiting retry logic tests)

---

*Testing analysis: 2026-04-26*
