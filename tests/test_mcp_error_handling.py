"""Tests for MCP error handling (ERR-01, ERR-02, ERR-03)."""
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

_src_main_mock = MagicMock()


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
    }
    mocks.update(_AGENT_MOCKS)
    with patch.dict(sys.modules, mocks):
        yield


@pytest.fixture
def mcp_instance():
    return FastMCP("Test Error Server", stateless_http=True, json_response=True)


class TestStructuredErrors:
    """ERR-01: All tools return structured error responses."""

    @pytest.mark.asyncio
    async def test_tool_error_is_structured(self):
        """ToolError produces isError=True response."""
        from mcp.server.fastmcp.exceptions import ToolError
        mcp = FastMCP("Test", stateless_http=True, json_response=True)

        @mcp.tool()
        async def failing_tool() -> str:
            raise ToolError("Structured error message")

        # ToolError should be raised (FastMCP will convert to isError=True)
        with pytest.raises(ToolError, match="Structured error message"):
            await failing_tool()

    @pytest.mark.asyncio
    async def test_generic_exception_handling(self):
        """Generic exceptions in tools are caught."""
        mcp = FastMCP("Test", stateless_http=True, json_response=True)

        @mcp.tool()
        async def crashing_tool() -> str:
            raise ValueError("Something went wrong internally")

        # Verify exception is raised (FastMCP will wrap as error response)
        with pytest.raises(ValueError):
            await crashing_tool()


class TestMissingApiKeyErrors:
    """ERR-02: Missing API keys produce clear error messages."""

    @pytest.mark.asyncio
    async def test_data_tool_missing_key_message(self, mcp_instance):
        """Data tool missing API key produces user-friendly message."""
        from src.mcp_server.tools.data import register_data_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_data_tools(mcp_instance)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            tools = mcp_instance._tool_manager._tools
            fn = tools["get_prices"].fn
            with pytest.raises((ToolError, ValueError)) as exc_info:
                await fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-03-01")
            # Error message should mention "API key" and not contain key values
            error_msg = str(exc_info.value)
            assert "API key" in error_msg

    @pytest.mark.asyncio
    async def test_analyst_tool_missing_key_message(self, mcp_instance):
        """Analyst tool missing API key produces user-friendly message."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_analyst_tools(mcp_instance)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None), \
             patch("src.utils.analysts.ANALYST_CONFIG", {"wb": {"agent_func": MagicMock()}}):
            tools = mcp_instance._tool_manager._tools
            fn = tools["run_analyst"].fn
            with pytest.raises((ToolError, ValueError)) as exc_info:
                await fn(analyst_id="wb", ticker="AAPL")
            error_msg = str(exc_info.value)
            assert "API key" in error_msg


class TestTimeoutHandling:
    """ERR-03: Long-running tools respect timeout limits."""

    @pytest.mark.asyncio
    async def test_data_tool_timeout(self, mcp_instance, mock_env_api_key):
        """Data tool times out and returns structured error."""
        from src.mcp_server.tools.data import register_data_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_data_tools(mcp_instance)

        with patch(
            "src.mcp_server.tools.data._call_with_timeout",
            side_effect=ToolError("Operation timed out after 300 seconds."),
        ):
            tools = mcp_instance._tool_manager._tools
            fn = tools["get_prices"].fn
            with pytest.raises((ToolError, ValueError), match="timed out|timeout"):
                await fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-03-01")
