"""Tests for MCP risk and portfolio tools (RISK-01, RISK-02)."""
import sys
import json
import pytest
import asyncio
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage

from mcp.server.fastmcp import FastMCP


# Stub out src.tools.api to avoid importing numpy/pandas which
# cause access violations in this test environment (Python 3.14).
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
]:
    _AGENT_MOCKS[_mod_name] = MagicMock()


@pytest.fixture(autouse=True)
def _mock_heavy_deps():
    """Auto-mock heavy dependencies to prevent numpy/pandas import crashes."""
    # Create fresh mocks for risk_manager and portfolio_manager each test
    risk_manager_mod = MagicMock()
    portfolio_manager_mod = MagicMock()
    mocks = {
        "src.tools.api": _src_tools_api_mock,
        "src.agents.risk_manager": risk_manager_mod,
        "src.agents.portfolio_manager": portfolio_manager_mod,
        "src.utils.progress": MagicMock(),
        "src.utils.display": MagicMock(),
        "src.utils.visualize": MagicMock(),
        "src.cli.input": MagicMock(),
        "src.main": MagicMock(),
    }
    mocks.update(_AGENT_MOCKS)
    with patch.dict(sys.modules, mocks):
        yield


@pytest.fixture
def mcp_instance():
    return FastMCP("Test Risk Server", stateless_http=True, json_response=True)


class TestRiskManagement:
    """RISK-01: run_risk_management."""

    @pytest.mark.asyncio
    async def test_run_risk_management_returns_result(self, mcp_instance, mock_env_api_key):
        """run_risk_management returns RiskManagementResult."""
        from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
        register_risk_portfolio_tools(mcp_instance)

        mock_result = {
            "messages": [HumanMessage(content="test")],
            "data": {
                "tickers": ["AAPL"],
                "portfolio": {"cash": 100000.0, "positions": {}},
                "start_date": "2024-01-01",
                "end_date": "2024-03-01",
                "analyst_signals": {
                    "risk_management_agent": {
                        "AAPL": {
                            "remaining_position_limit": 20000.0,
                            "current_price": 150.0,
                            "volatility_metrics": {"daily_volatility": 0.02, "annualized_volatility": 0.3},
                            "reasoning": {"portfolio_value": 100000.0},
                        }
                    }
                },
            },
            "metadata": {},
        }

        # Configure via sys.modules to ensure same reference as lazy import
        sys.modules["src.agents.risk_manager"].risk_management_agent.return_value = mock_result

        tools = mcp_instance._tool_manager._tools
        fn = tools["run_risk_management"].fn
        result = await fn(tickers=["AAPL"], start_date="2024-01-01", end_date="2024-03-01")
        assert hasattr(result, "risk_analysis")
        assert "AAPL" in result.risk_analysis
        assert result.risk_analysis["AAPL"].remaining_position_limit == 20000.0

    @pytest.mark.asyncio
    async def test_run_risk_management_missing_api_key(self, mcp_instance):
        """Missing API key raises ToolError."""
        from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_risk_portfolio_tools(mcp_instance)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            tools = mcp_instance._tool_manager._tools
            fn = tools["run_risk_management"].fn
            with pytest.raises((ToolError, ValueError)):
                await fn(tickers=["AAPL"], start_date="2024-01-01", end_date="2024-03-01")


class TestPortfolioManagement:
    """RISK-02: run_portfolio_management."""

    @pytest.mark.asyncio
    async def test_run_portfolio_management_returns_result(self, mcp_instance, mock_env_api_key):
        """run_portfolio_management returns PortfolioManagementResult."""
        from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
        register_risk_portfolio_tools(mcp_instance)

        mock_result = {
            "messages": [HumanMessage(content=json.dumps({
                "AAPL": {"action": "buy", "quantity": 10, "confidence": 80, "reasoning": "Strong buy signal"}
            }))],
            "data": {
                "tickers": ["AAPL"],
                "portfolio": {"cash": 100000.0, "positions": {}},
                "start_date": "2024-01-01",
                "end_date": "2024-03-01",
                "analyst_signals": {
                    "warren_buffett": {"AAPL": {"signal": "bullish", "confidence": 85}},
                    "risk_management_agent": {"AAPL": {"remaining_position_limit": 20000.0, "current_price": 150.0}},
                },
                "current_prices": {"AAPL": 150.0},
            },
            "metadata": {},
        }

        # Configure via sys.modules to ensure same reference as lazy import
        sys.modules["src.agents.portfolio_manager"].portfolio_management_agent.return_value = mock_result

        tools = mcp_instance._tool_manager._tools
        fn = tools["run_portfolio_management"].fn
        result = await fn(
            tickers=["AAPL"],
            start_date="2024-01-01",
            end_date="2024-03-01",
            analyst_signals={"warren_buffett": {"AAPL": {"signal": "bullish", "confidence": 85}}},
            risk_analysis={"AAPL": {"remaining_position_limit": 20000.0, "current_price": 150.0}},
        )
        assert hasattr(result, "decisions")
        assert "AAPL" in result.decisions
        assert result.decisions["AAPL"].action == "buy"
        assert result.decisions["AAPL"].quantity == 10
