"""Tests for MCP analyst tools (ANLY-01~05)."""
import sys
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from langchain_core.messages import HumanMessage

from mcp.server.fastmcp import FastMCP


# Stub out src.tools.api to avoid importing numpy/pandas which
# cause access violations in this test environment (Python 3.14).
# Must be created before any test imports trigger the chain.
_src_tools_api_mock = MagicMock()

# Also need to mock src.agents.* modules that import src.tools.api at load time.
# Since src.utils.analysts imports all 19 agent modules at module level,
# we need these stubs in place before src.utils.analysts is ever imported.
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
    "src.agents.portfolio_manager",
]:
    _AGENT_MOCKS[_mod_name] = MagicMock()


# Create a dedicated mock for src.main with a controllable create_workflow
_src_main_mock = MagicMock()


@pytest.fixture(autouse=True)
def _mock_heavy_deps():
    """Auto-mock heavy dependencies to prevent numpy/pandas import crashes."""
    mocks = {
        "src.tools.api": _src_tools_api_mock,
        # src.main imports agents.risk_manager which imports numpy/pandas
        "src.agents.risk_manager": MagicMock(),
        # src.main imports progress, display, visualize which may trigger heavy deps
        "src.utils.progress": MagicMock(),
        "src.utils.display": MagicMock(),
        "src.utils.visualize": MagicMock(),
        "src.cli.input": MagicMock(),
        # Mock src.main itself -- create_workflow will be a MagicMock attribute
        "src.main": _src_main_mock,
    }
    mocks.update(_AGENT_MOCKS)
    with patch.dict(sys.modules, mocks):
        yield


@pytest.fixture
def mcp_instance():
    return FastMCP("Test Analyst Server", stateless_http=True, json_response=True)


# Create a minimal mock ANALYST_CONFIG for testing
def _make_mock_analyst_config(agent_func=None):
    """Create a minimal ANALYST_CONFIG with one analyst for testing."""
    if agent_func is None:
        agent_func = MagicMock(return_value={
            "messages": [HumanMessage(content="test")],
            "data": {
                "tickers": ["AAPL"],
                "portfolio": {},
                "start_date": "2024-01-01",
                "end_date": "2024-03-01",
                "analyst_signals": {
                    "warren_buffett": {
                        "AAPL": {
                            "signal": "bullish",
                            "confidence": 85,
                            "reasoning": "Strong fundamentals and competitive advantages.",
                        }
                    }
                },
            },
            "metadata": {},
        })
    return {
        "warren_buffett": {
            "display_name": "Warren Buffett",
            "agent_func": agent_func,
        }
    }


class TestRunAnalyst:
    """ANLY-01: run_analyst runs a single analyst agent."""

    @pytest.mark.asyncio
    async def test_run_analyst_returns_signal(self, mcp_instance, mock_env_api_key):
        """run_analyst returns AnalystSignalResult with signal, confidence, reasoning."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        register_analyst_tools(mcp_instance)

        mock_agent_func = MagicMock(return_value={
            "messages": [HumanMessage(content="test")],
            "data": {
                "tickers": ["AAPL"],
                "portfolio": {},
                "start_date": "2024-01-01",
                "end_date": "2024-03-01",
                "analyst_signals": {
                    "warren_buffett": {
                        "AAPL": {
                            "signal": "bullish",
                            "confidence": 85,
                            "reasoning": "Strong fundamentals.",
                        }
                    }
                },
            },
            "metadata": {},
        })

        with patch("src.utils.analysts.ANALYST_CONFIG", _make_mock_analyst_config(mock_agent_func)):
            tools = mcp_instance._tool_manager._tools
            run_analyst_fn = tools["run_analyst"].fn
            result = await run_analyst_fn(
                analyst_id="warren_buffett",
                ticker="AAPL",
                start_date="2024-01-01",
                end_date="2024-03-01",
            )
            assert result.signal == "bullish"
            assert result.confidence == 85
            assert result.agent_id == "warren_buffett"
            assert result.ticker == "AAPL"

    @pytest.mark.asyncio
    async def test_run_analyst_unknown_analyst(self, mcp_instance, mock_env_api_key):
        """Unknown analyst_id raises ToolError."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_analyst_tools(mcp_instance)

        # Use empty config so any analyst_id is "unknown"
        with patch("src.utils.analysts.ANALYST_CONFIG", {}):
            tools = mcp_instance._tool_manager._tools
            run_analyst_fn = tools["run_analyst"].fn
            with pytest.raises((ToolError, ValueError)):
                await run_analyst_fn(
                    analyst_id="nonexistent_analyst",
                    ticker="AAPL",
                    start_date="2024-01-01",
                    end_date="2024-03-01",
                )

    @pytest.mark.asyncio
    async def test_run_analyst_missing_api_key(self, mcp_instance):
        """Missing API key raises ToolError with clear message."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        from mcp.server.fastmcp.exceptions import ToolError
        register_analyst_tools(mcp_instance)

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value=None):
            tools = mcp_instance._tool_manager._tools
            run_analyst_fn = tools["run_analyst"].fn
            with pytest.raises((ToolError, ValueError)):
                await run_analyst_fn(
                    analyst_id="warren_buffett",
                    ticker="AAPL",
                )


class TestRunHedgeFund:
    """ANLY-02: run_hedge_fund runs full pipeline."""

    @pytest.mark.asyncio
    async def test_run_hedge_fund_returns_result(self, mcp_instance, mock_env_api_key):
        """run_hedge_fund returns HedgeFundResult."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        register_analyst_tools(mcp_instance)

        mock_final_state = {
            "messages": [HumanMessage(content='{"AAPL": {"action": "buy", "quantity": 10}}')],
            "data": {
                "tickers": ["AAPL"],
                "portfolio": {"cash": 100000.0},
                "start_date": "2024-01-01",
                "end_date": "2024-03-01",
                "analyst_signals": {
                    "warren_buffett": {
                        "AAPL": {"signal": "bullish", "confidence": 85, "reasoning": "test"}
                    },
                    "risk_management_agent": {
                        "AAPL": {"remaining_position_limit": 20000.0, "current_price": 150.0}
                    },
                },
            },
            "metadata": {},
        }

        mock_graph = MagicMock()
        mock_graph.invoke.return_value = mock_final_state
        mock_workflow = MagicMock()
        mock_workflow.compile.return_value = mock_graph

        # Configure the mocked src.main.create_workflow
        _src_main_mock.create_workflow.return_value = mock_workflow

        tools = mcp_instance._tool_manager._tools
        run_hf_fn = tools["run_hedge_fund"].fn
        result = await run_hf_fn(
            tickers=["AAPL"],
            start_date="2024-01-01",
            end_date="2024-03-01",
        )
        assert hasattr(result, "analyst_signals") or hasattr(result, "portfolio_decisions")


class TestAnalystDiscovery:
    """ANLY-03: Auto-discovery from ANALYST_CONFIG.

    NOTE: These tests rely on src.utils.analysts being importable.
    The autouse _mock_heavy_deps fixture stubs agent modules so
    ANALYST_CONFIG loads without numpy/pandas crash. We verify the
    config dict structure directly.
    """

    def test_analyst_config_has_19_analysts(self):
        """ANALYST_CONFIG contains exactly 19 analysts."""
        from src.utils.analysts import ANALYST_CONFIG
        assert len(ANALYST_CONFIG) == 19

    def test_all_analysts_have_agent_func(self):
        """Every analyst in ANALYST_CONFIG has an agent_func."""
        from src.utils.analysts import ANALYST_CONFIG
        for key, config in ANALYST_CONFIG.items():
            assert "agent_func" in config, f"Missing agent_func for {key}"
            assert callable(config["agent_func"]), f"agent_func not callable for {key}"


class TestSelectedAnalysts:
    """ANLY-04: Caller can specify analyst subset."""

    @pytest.mark.asyncio
    async def test_selected_analysts_passed_to_workflow(self, mcp_instance, mock_env_api_key):
        """analysts parameter is passed to create_workflow."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        register_analyst_tools(mcp_instance)

        mock_graph = MagicMock()
        mock_graph.invoke.return_value = {
            "messages": [HumanMessage(content='{}')],
            "data": {"tickers": ["AAPL"], "analyst_signals": {}, "portfolio": {}, "start_date": "", "end_date": ""},
            "metadata": {},
        }
        mock_workflow = MagicMock()
        mock_workflow.compile.return_value = mock_graph

        # Configure the mocked src.main.create_workflow and track calls
        mock_cw = MagicMock(return_value=mock_workflow)
        _src_main_mock.create_workflow = mock_cw

        tools = mcp_instance._tool_manager._tools
        run_hf_fn = tools["run_hedge_fund"].fn
        await run_hf_fn(
            tickers=["AAPL"],
            start_date="2024-01-01",
            end_date="2024-03-01",
            analysts=["warren_buffett", "michael_burry"],
        )
        # Verify create_workflow was called with selected_analysts
        mock_cw.assert_called_once()
        call_args = mock_cw.call_args
        # create_workflow(selected_analysts=analysts) uses keyword arg
        assert call_args.kwargs.get("selected_analysts") == ["warren_buffett", "michael_burry"]


class TestModelConfig:
    """ANLY-05: Model provider configuration."""

    @pytest.mark.asyncio
    async def test_model_config_passed_to_state(self, mcp_instance, mock_env_api_key):
        """model_provider and model_name are passed to AgentState metadata."""
        from src.mcp_server.tools.analysts import register_analyst_tools
        register_analyst_tools(mcp_instance)

        mock_agent_func = MagicMock(return_value={
            "messages": [], "data": {
                "tickers": ["AAPL"], "portfolio": {},
                "start_date": "2024-01-01", "end_date": "2024-03-01",
                "analyst_signals": {"warren_buffett": {"AAPL": {"signal": "neutral", "confidence": 50, "reasoning": "test"}}},
            }, "metadata": {},
        })

        with patch("src.utils.analysts.ANALYST_CONFIG", _make_mock_analyst_config(mock_agent_func)):
            tools = mcp_instance._tool_manager._tools
            run_analyst_fn = tools["run_analyst"].fn
            await run_analyst_fn(
                analyst_id="warren_buffett",
                ticker="AAPL",
                model_provider="Anthropic",
                model_name="claude-3-opus",
            )
            # Verify agent_func was called and state.metadata contains model config
            call_state = mock_agent_func.call_args[0][0]
            assert call_state["metadata"]["model_provider"] == "Anthropic"
            assert call_state["metadata"]["model_name"] == "claude-3-opus"
