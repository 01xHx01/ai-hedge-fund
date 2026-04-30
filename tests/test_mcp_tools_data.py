"""Tests for MCP data fetching tools.

Covers:
  - DATA-01: get_prices tool
  - DATA-02: get_financial_metrics tool
  - DATA-03: get_insider_trades tool
  - DATA-04: get_company_news tool
  - ERR-01: Structured error responses
  - ERR-02: Missing API key error messages
  - ERR-03: Tool timeout
"""
import asyncio
import sys
import time
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    PriceDataResult,
    MetricsDataResult,
    InsiderTradesDataResult,
    CompanyNewsDataResult,
)


# Stub out src.tools.api to avoid importing numpy/pandas which
# cause segfaults in this test environment.
# The MCP data tools import src.tools.api functions lazily inside tool handlers,
# so we mock them before any test runs.
_src_tools_api_mock = MagicMock()


@pytest.fixture(autouse=True)
def _mock_src_tools_api():
    """Auto-mock src.tools.api to prevent numpy/pandas import crashes."""
    with patch.dict(sys.modules, {"src.tools.api": _src_tools_api_mock}):
        yield


@pytest.fixture
def mcp_server():
    """Create a FastMCP instance with data tools registered."""
    server = FastMCP("Test Data Server", stateless_http=True, json_response=True)
    from src.mcp_server.tools.data import register_data_tools
    register_data_tools(server)
    return server


def _make_price_data():
    """Create mock price data as would be returned by src.tools.api.get_prices."""
    return [
        {
            "open": 150.0,
            "close": 151.0,
            "high": 152.0,
            "low": 149.0,
            "volume": 1000000,
            "time": "2024-01-02",
        }
    ]


def _make_metrics_data():
    """Create mock financial metrics data."""
    return [
        {
            "ticker": "AAPL",
            "report_period": "2024-01-01",
            "period": "ttm",
            "currency": "USD",
            "market_cap": 2500000000000.0,
        }
    ]


def _make_trades_data():
    """Create mock insider trades data."""
    return [
        {
            "ticker": "AAPL",
            "issuer": "Apple Inc.",
            "name": "Tim Cook",
            "title": "CEO",
            "is_board_director": True,
            "transaction_date": "2024-01-15",
            "transaction_shares": 10000.0,
            "transaction_price_per_share": 185.0,
            "transaction_value": 1850000.0,
            "shares_owned_before_transaction": 500000.0,
            "shares_owned_after_transaction": 510000.0,
            "security_title": "Common Stock",
            "filing_date": "2024-01-17",
        }
    ]


def _make_news_data():
    """Create mock company news data."""
    return [
        {
            "ticker": "AAPL",
            "title": "Apple Reports Record Q1 Revenue",
            "author": "Jane Doe",
            "source": "TechCrunch",
            "date": "2024-01-25",
            "url": "https://example.com/apple-q1",
            "sentiment": "positive",
        }
    ]


def _mock_model_objects(data_list):
    """Create mock objects with model_dump() method from list of dicts.

    This simulates Pydantic model instances without actually importing
    the real models (which would trigger numpy/pandas import).
    """
    mocks = []
    for item in data_list:
        mock_obj = MagicMock()
        mock_obj.model_dump.return_value = item
        mocks.append(mock_obj)
    return mocks


class TestDataToolsRegistration:
    """Verify all 4 data tools are registered."""

    def test_data_tools_registered(self, mcp_server):
        """Verify all 4 data tools are registered on the FastMCP instance."""
        tool_names = list(mcp_server._tool_manager._tools.keys())
        assert "get_prices" in tool_names
        assert "get_financial_metrics" in tool_names
        assert "get_insider_trades" in tool_names
        assert "get_company_news" in tool_names

    def test_four_tools_registered(self, mcp_server):
        """Verify exactly 4 data tools are registered."""
        tool_names = list(mcp_server._tool_manager._tools.keys())
        assert len(tool_names) == 4


class TestGetPrices:
    """DATA-01: get_prices tool."""

    @pytest.mark.asyncio
    async def test_get_prices_returns_price_data(self):
        """Verify get_prices wraps src.tools.api.get_prices and returns PriceDataResult."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        mock_objects = _mock_model_objects(_make_price_data())

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_prices.return_value = mock_objects
            tool_fn = server._tool_manager._tools["get_prices"].fn
            result = await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")

            assert isinstance(result, PriceDataResult)
            assert result.count == 1
            assert result.ticker == "AAPL"
            assert len(result.data) == 1
            assert result.data[0]["open"] == 150.0
            assert result.data[0]["close"] == 151.0

    @pytest.mark.asyncio
    async def test_get_prices_empty_result(self):
        """Verify get_prices returns empty result when no data."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_prices.return_value = []
            tool_fn = server._tool_manager._tools["get_prices"].fn
            result = await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")

            assert isinstance(result, PriceDataResult)
            assert result.count == 0
            assert result.data == []


class TestGetFinancialMetrics:
    """DATA-02: get_financial_metrics tool."""

    @pytest.mark.asyncio
    async def test_get_financial_metrics_returns_metrics_data(self):
        """Verify get_financial_metrics returns MetricsDataResult."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        mock_objects = _mock_model_objects(_make_metrics_data())

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_financial_metrics.return_value = mock_objects
            tool_fn = server._tool_manager._tools["get_financial_metrics"].fn
            result = await tool_fn(ticker="AAPL", end_date="2024-01-01")

            assert isinstance(result, MetricsDataResult)
            assert result.count == 1
            assert result.ticker == "AAPL"
            assert result.data[0]["ticker"] == "AAPL"
            assert result.data[0]["market_cap"] == 2500000000000.0


class TestGetInsiderTrades:
    """DATA-03: get_insider_trades tool."""

    @pytest.mark.asyncio
    async def test_get_insider_trades_returns_trades_data(self):
        """Verify get_insider_trades returns InsiderTradesDataResult."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        mock_objects = _mock_model_objects(_make_trades_data())

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_insider_trades.return_value = mock_objects
            tool_fn = server._tool_manager._tools["get_insider_trades"].fn
            result = await tool_fn(ticker="AAPL", end_date="2024-01-20")

            assert isinstance(result, InsiderTradesDataResult)
            assert result.count == 1
            assert result.ticker == "AAPL"
            assert result.data[0]["name"] == "Tim Cook"


class TestGetCompanyNews:
    """DATA-04: get_company_news tool."""

    @pytest.mark.asyncio
    async def test_get_company_news_returns_news_data(self):
        """Verify get_company_news returns CompanyNewsDataResult."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        mock_objects = _mock_model_objects(_make_news_data())

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_company_news.return_value = mock_objects
            tool_fn = server._tool_manager._tools["get_company_news"].fn
            result = await tool_fn(ticker="AAPL", end_date="2024-01-30")

            assert isinstance(result, CompanyNewsDataResult)
            assert result.count == 1
            assert result.ticker == "AAPL"
            assert result.data[0]["title"] == "Apple Reports Record Q1 Revenue"


class TestMissingApiKey:
    """ERR-01, ERR-02: Missing API key error handling."""

    @pytest.mark.asyncio
    async def test_missing_api_key_returns_error(self):
        """Verify ToolError is raised when resolve_api_key returns None."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            tool_fn = server._tool_manager._tools["get_prices"].fn
            with pytest.raises(ToolError, match="No API key found"):
                await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")

    @pytest.mark.asyncio
    async def test_missing_api_key_all_tools(self):
        """Verify all data tools raise ToolError when API key is missing."""
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            for tool_name in ["get_prices", "get_financial_metrics", "get_insider_trades", "get_company_news"]:
                tool_fn = server._tool_manager._tools[tool_name].fn
                with pytest.raises(ToolError, match="No API key found"):
                    if tool_name == "get_prices":
                        await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")
                    elif tool_name == "get_financial_metrics":
                        await tool_fn(ticker="AAPL", end_date="2024-01-01")
                    elif tool_name == "get_insider_trades":
                        await tool_fn(ticker="AAPL", end_date="2024-01-20")
                    elif tool_name == "get_company_news":
                        await tool_fn(ticker="AAPL", end_date="2024-01-30")


class TestDataToolTimeout:
    """ERR-03: Tool timeout handling."""

    @pytest.mark.asyncio
    async def test_data_tool_timeout(self):
        """Verify tool raises ToolError when operation times out."""
        import src.mcp_server.tools.data as data_module

        # Save original timeout
        original_timeout = data_module.DEFAULT_TOOL_TIMEOUT
        data_module.DEFAULT_TOOL_TIMEOUT = 0.1  # Very short timeout for testing

        try:
            server = FastMCP("Test", stateless_http=True, json_response=True)
            from src.mcp_server.tools.data import register_data_tools
            register_data_tools(server)

            def slow_func(*args, **kwargs):
                time.sleep(5)  # Much longer than timeout
                return []

            with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
                _src_tools_api_mock.get_prices.side_effect = slow_func
                tool_fn = server._tool_manager._tools["get_prices"].fn
                with pytest.raises(ToolError, match="timed out"):
                    await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")
                _src_tools_api_mock.get_prices.side_effect = None
        finally:
            data_module.DEFAULT_TOOL_TIMEOUT = original_timeout
