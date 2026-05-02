"""Tests for MCP prompt templates.

Covers:
  - RPMT-01: analyze_stock prompt
  - RPMT-02: compare_analysts prompt
  - RPMT-03: full_due_diligence prompt
"""
import pytest
from mcp.server.fastmcp import FastMCP
from mcp.types import PromptMessage, TextContent


@pytest.fixture
def mcp_with_prompts():
    """Create a FastMCP instance with workflow prompts registered."""
    server = FastMCP("Test Prompts", stateless_http=True, json_response=True)
    from src.mcp_server.prompts.templates import register_workflow_prompts
    register_workflow_prompts(server)
    return server


class TestRprt01AnalyzeStock:
    """RPMT-01: analyze_stock prompt tests."""

    def test_returns_prompt_message_list(self, mcp_with_prompts):
        """analyze_stock prompt returns list[PromptMessage]."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], PromptMessage)

    def test_role_is_user(self, mcp_with_prompts):
        """analyze_stock prompt returns role='user'."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        assert result[0].role == "user"

    def test_content_is_text_content(self, mcp_with_prompts):
        """analyze_stock prompt returns TextContent."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        assert isinstance(result[0].content, TextContent)

    def test_text_contains_ticker(self, mcp_with_prompts):
        """analyze_stock prompt text includes the ticker value."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        text = result[0].content.text
        assert "AAPL" in text

    def test_text_contains_workflow_steps(self, mcp_with_prompts):
        """analyze_stock prompt contains step-by-step workflow instructions."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        text = result[0].content.text
        assert "get_financial_metrics" in text
        assert "get_prices" in text
        assert "run_analyst" in text
        assert "run_risk_management" in text
        assert "run_portfolio_management" in text

    def test_text_uses_imperative_style(self, mcp_with_prompts):
        """analyze_stock prompt uses imperative style (Call X with Y)."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["analyze_stock"]
        result = prompt_fn.fn(ticker="AAPL")
        text = result[0].content.text
        assert "Call" in text or "call" in text


class TestRprt02CompareAnalysts:
    """RPMT-02: compare_analysts prompt tests."""

    def test_returns_prompt_message_list(self, mcp_with_prompts):
        """compare_analysts prompt returns list[PromptMessage]."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["compare_analysts"]
        result = prompt_fn.fn(ticker="AAPL")
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], PromptMessage)

    def test_text_contains_ticker(self, mcp_with_prompts):
        """compare_analysts prompt text includes the ticker value."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["compare_analysts"]
        result = prompt_fn.fn(ticker="TSLA")
        text = result[0].content.text
        assert "TSLA" in text

    def test_text_contains_multi_analyst_workflow(self, mcp_with_prompts):
        """compare_analysts prompt contains multi-analyst comparison workflow."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["compare_analysts"]
        result = prompt_fn.fn(ticker="AAPL")
        text = result[0].content.text
        assert "run_analyst" in text
        assert "compare" in text.lower() or "comparison" in text.lower()

    def test_analysts_parameter_accepted(self, mcp_with_prompts):
        """compare_analysts prompt accepts optional analysts parameter."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["compare_analysts"]
        result = prompt_fn.fn(ticker="AAPL", analysts="warren_buffett,cathie_wood")
        text = result[0].content.text
        assert "warren_buffett" in text or "cathie_wood" in text


class TestRprt03FullDueDiligence:
    """RPMT-03: full_due_diligence prompt tests."""

    def test_returns_prompt_message_list(self, mcp_with_prompts):
        """full_due_diligence prompt returns list[PromptMessage]."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["full_due_diligence"]
        result = prompt_fn.fn(tickers="AAPL")
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], PromptMessage)

    def test_uses_single_run_hedge_fund_call(self, mcp_with_prompts):
        """full_due_diligence prompt uses single run_hedge_fund call per D-06."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["full_due_diligence"]
        result = prompt_fn.fn(tickers="AAPL,MSFT")
        text = result[0].content.text
        assert "run_hedge_fund" in text
        # Verify it does NOT contain step-by-step individual analyst calls
        assert "run_analyst" not in text

    def test_tickers_parameter_accepted(self, mcp_with_prompts):
        """full_due_diligence prompt accepts tickers parameter."""
        prompt_fn = mcp_with_prompts._prompt_manager._prompts["full_due_diligence"]
        result = prompt_fn.fn(tickers="NVDA")
        text = result[0].content.text
        assert "NVDA" in text


class TestPromptRegistration:
    """Verify all 3 prompts are registered on FastMCP instance."""

    def test_all_prompts_registered(self, mcp_with_prompts):
        """All 3 prompts are registered with names and descriptions."""
        prompts = mcp_with_prompts._prompt_manager._prompts
        assert "analyze_stock" in prompts
        assert "compare_analysts" in prompts
        assert "full_due_diligence" in prompts

    def test_prompt_descriptions_exist(self, mcp_with_prompts):
        """Each prompt has a non-empty description."""
        prompts = mcp_with_prompts._prompt_manager._prompts
        for name in ["analyze_stock", "compare_analysts", "full_due_diligence"]:
            assert prompts[name].description
            assert len(prompts[name].description) > 0
