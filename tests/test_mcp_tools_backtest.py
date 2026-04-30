"""Tests for MCP backtest tools (BACK-01, BACK-02)."""
import sys
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from mcp.server.fastmcp import FastMCP


# Stub out src.tools.api to avoid importing numpy/pandas which
# cause access violations in this test environment.
_src_tools_api_mock = MagicMock()

_AGENT_MOCKS = {}
for _mod_name in [
    "src.agents.aswath_damodaran",
    "src.agents.ben_graham",
    "src.agents.bill_ackman",
    "src.agents.cathie_wood",
    "src.agents.charlie_munger",
    "src.agents.michael_burry",
    "src.agents.mohnish_pabrai",
    "src.agents.nassim_taleb",
    "src.agents.peter_lynch",
    "src.agents.phil_fisher",
    "src.agents.rakesh_jhunjhunwala",
    "src.agents.stanley_druckenmiller",
    "src.agents.warren_buffett",
    "src.agents.technicals",
    "src.agents.fundamentals",
    "src.agents.valuation",
    "src.agents.sentiment",
    "src.agents.news_sentiment",
    "src.agents.growth_agent",
    "src.agents.risk_manager",
    "src.agents.portfolio_manager",
]:
    _AGENT_MOCKS[_mod_name] = MagicMock()

# Mock src.main for create_workflow
_src_main_mock = MagicMock()

# Mock for backtesting engine module
_backtesting_engine_mock = MagicMock()


@pytest.fixture(autouse=True)
def _mock_heavy_deps():
    """Auto-mock heavy dependencies to prevent numpy/pandas import crashes."""
    mocks = {
        "src.tools.api": _src_tools_api_mock,
        "src.main": _src_main_mock,
        "src.utils.progress": MagicMock(),
        "src.utils.display": MagicMock(),
        "src.utils.visualize": MagicMock(),
        "src.cli.input": MagicMock(),
        # Mock backtesting sub-modules to prevent numpy/pandas import chain
        "src.backtesting": MagicMock(),
        "src.backtesting.engine": _backtesting_engine_mock,
        "src.backtesting.controller": MagicMock(),
        "src.backtesting.trader": MagicMock(),
        "src.backtesting.metrics": MagicMock(),
        "src.backtesting.portfolio": MagicMock(),
        "src.backtesting.types": MagicMock(),
        "src.backtesting.valuation": MagicMock(),
        "src.backtesting.output": MagicMock(),
        "src.backtesting.benchmarks": MagicMock(),
    }
    mocks.update(_AGENT_MOCKS)
    with patch.dict(sys.modules, mocks):
        yield


@pytest.fixture
def mcp_instance():
    return FastMCP("Test Backtest Server", stateless_http=True, json_response=True)


class TestRunBacktest:
    """BACK-01: run_backtest returns performance metrics."""

    @pytest.mark.asyncio
    async def test_run_backtest_returns_result(self, mcp_instance, mock_env_api_key):
        """run_backtest returns BacktestResult with performance metrics."""
        from src.mcp_server.tools.backtest import register_backtest_tools
        register_backtest_tools(mcp_instance)

        mock_metrics = {
            "sharpe_ratio": 1.5,
            "sortino_ratio": 2.0,
            "max_drawdown": -0.15,
            "long_short_ratio": 1.2,
            "gross_exposure": 0.8,
            "net_exposure": 0.3,
        }
        mock_engine = MagicMock()
        mock_engine.run_backtest.return_value = mock_metrics
        mock_engine.get_portfolio_values.return_value = [
            {"Date": "2024-01-02", "Portfolio Value": 100000.0}
        ]

        # Configure via sys.modules to ensure same reference as lazy import
        _backtesting_engine_mock.BacktestEngine.return_value = mock_engine

        mock_ctx = AsyncMock()

        tools = mcp_instance._tool_manager._tools
        fn = tools["run_backtest"].fn
        result = await fn(
            tickers=["AAPL"],
            start_date="2024-01-01",
            end_date="2024-03-01",
            ctx=mock_ctx,
        )
        assert hasattr(result, "performance_metrics")
        assert result.performance_metrics["sharpe_ratio"] == 1.5
        assert result.performance_metrics["max_drawdown"] == -0.15

    @pytest.mark.asyncio
    async def test_run_backtest_progress_reporting(self, mcp_instance, mock_env_api_key):
        """BACK-02: run_backtest reports progress via ctx.report_progress."""
        from src.mcp_server.tools.backtest import register_backtest_tools
        register_backtest_tools(mcp_instance)

        mock_engine = MagicMock()
        mock_engine.run_backtest.return_value = {"sharpe_ratio": 1.0}
        mock_engine.get_portfolio_values.return_value = []

        # Configure via sys.modules to ensure same reference as lazy import
        _backtesting_engine_mock.BacktestEngine.return_value = mock_engine

        mock_ctx = AsyncMock()

        tools = mcp_instance._tool_manager._tools
        fn = tools["run_backtest"].fn
        await fn(
            tickers=["AAPL"],
            start_date="2024-01-01",
            end_date="2024-03-01",
            ctx=mock_ctx,
        )
        # Verify report_progress or info was called
        assert mock_ctx.report_progress.called or mock_ctx.info.called

    @pytest.mark.asyncio
    async def test_run_backtest_missing_api_key(self, mcp_instance):
        """Missing API key raises ToolError."""
        from src.mcp_server.tools.backtest import register_backtest_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_backtest_tools(mcp_instance)

        mock_ctx = AsyncMock()

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            tools = mcp_instance._tool_manager._tools
            fn = tools["run_backtest"].fn
            with pytest.raises((ToolError, ValueError)):
                await fn(
                    tickers=["AAPL"],
                    start_date="2024-01-01",
                    end_date="2024-03-01",
                    ctx=mock_ctx,
                )
