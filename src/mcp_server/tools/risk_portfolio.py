"""MCP risk and portfolio management tools.

Implements run_risk_management (RISK-01) and run_portfolio_management (RISK-02).
Uses asyncio.to_thread() per MCORE-03.
"""
import asyncio
import json
import logging
from datetime import datetime

from dateutil.relativedelta import relativedelta
from langchain_core.messages import HumanMessage
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    RiskManagementResult,
    PortfolioManagementResult,
    TickerRiskAnalysis,
    PortfolioDecisionResult,
)

logger = logging.getLogger(__name__)

DEFAULT_TOOL_TIMEOUT = 300


def _build_risk_agent_state(
    tickers: list[str],
    start_date: str,
    end_date: str,
    portfolio: dict | None = None,
    model_provider: str | None = None,
    model_name: str | None = None,
) -> dict:
    """Build minimal AgentState for risk management agent."""
    if portfolio is None:
        portfolio = {
            "cash": 100000.0,
            "margin_requirement": 0.5,
            "margin_used": 0.0,
            "positions": {
                t: {
                    "long": 0,
                    "short": 0,
                    "long_cost_basis": 0.0,
                    "short_cost_basis": 0.0,
                    "short_margin_used": 0.0,
                }
                for t in tickers
            },
            "realized_gains": {t: {"long": 0.0, "short": 0.0} for t in tickers},
        }

    return {
        "messages": [HumanMessage(content="Assess risk for the given tickers.")],
        "data": {
            "tickers": tickers,
            "portfolio": portfolio,
            "start_date": start_date,
            "end_date": end_date,
            "analyst_signals": {},
        },
        "metadata": {
            "show_reasoning": False,
            "model_provider": model_provider or "OpenAI",
            "model_name": model_name or "gpt-4.1",
        },
    }


def register_risk_portfolio_tools(mcp: FastMCP) -> None:
    """Register risk and portfolio management tools per D-02."""

    @mcp.tool()
    async def run_risk_management(
        tickers: list[str],
        start_date: str | None = None,
        end_date: str | None = None,
        portfolio: dict | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        api_keys: dict[str, str] | None = None,
    ) -> RiskManagementResult:
        """Run risk management agent and return position limits for each ticker.

        Args:
            tickers: List of stock ticker symbols
            start_date: Start date for price data (YYYY-MM-DD)
            end_date: End date for price data (YYYY-MM-DD)
            portfolio: Portfolio state dict with cash, positions, margin_requirement
            model_provider: LLM provider
            model_name: LLM model name
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key
        from src.agents.risk_manager import risk_management_agent

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - relativedelta(months=3)).strftime(
                "%Y-%m-%d"
            )

        state = _build_risk_agent_state(
            tickers, start_date, end_date, portfolio, model_provider, model_name
        )

        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    risk_management_agent, state, "risk_management_agent"
                ),
                timeout=DEFAULT_TOOL_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise ToolError(
                f"Risk management agent timed out after {DEFAULT_TOOL_TIMEOUT} seconds."
            )

        risk_data = (
            result.get("data", {})
            .get("analyst_signals", {})
            .get("risk_management_agent", {})
        )
        risk_analysis = {}
        for ticker_key, ticker_data in risk_data.items():
            if isinstance(ticker_data, dict):
                risk_analysis[ticker_key] = TickerRiskAnalysis(
                    remaining_position_limit=ticker_data.get(
                        "remaining_position_limit", 0
                    ),
                    current_price=ticker_data.get("current_price", 0),
                    volatility_metrics=ticker_data.get("volatility_metrics"),
                    correlation_metrics=ticker_data.get("correlation_metrics"),
                    reasoning=ticker_data.get("reasoning"),
                )

        return RiskManagementResult(risk_analysis=risk_analysis)

    @mcp.tool()
    async def run_portfolio_management(
        tickers: list[str],
        start_date: str | None = None,
        end_date: str | None = None,
        portfolio: dict | None = None,
        analyst_signals: dict[str, dict] | None = None,
        risk_analysis: dict[str, dict] | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        api_keys: dict[str, str] | None = None,
    ) -> PortfolioManagementResult:
        """Run portfolio manager agent and return buy/sell/hold decisions.

        Args:
            tickers: List of stock ticker symbols
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            portfolio: Portfolio state dict
            analyst_signals: Pre-computed analyst signals per ticker for portfolio decisions
            risk_analysis: Pre-computed risk analysis per ticker
            model_provider: LLM provider
            model_name: LLM model name
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key
        from src.agents.portfolio_manager import portfolio_management_agent

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - relativedelta(months=3)).strftime(
                "%Y-%m-%d"
            )

        if portfolio is None:
            portfolio = {
                "cash": 100000.0,
                "margin_requirement": 0.5,
                "margin_used": 0.0,
                "positions": {
                    t: {
                        "long": 0,
                        "short": 0,
                        "long_cost_basis": 0.0,
                        "short_cost_basis": 0.0,
                        "short_margin_used": 0.0,
                    }
                    for t in tickers
                },
                "realized_gains": {
                    t: {"long": 0.0, "short": 0.0} for t in tickers
                },
            }

        # Merge analyst signals and risk analysis into AgentState
        signals = dict(analyst_signals) if analyst_signals else {}
        if risk_analysis:
            signals["risk_management_agent"] = risk_analysis

        state = {
            "messages": [HumanMessage(content="Make portfolio decisions.")],
            "data": {
                "tickers": tickers,
                "portfolio": portfolio,
                "start_date": start_date,
                "end_date": end_date,
                "analyst_signals": signals,
            },
            "metadata": {
                "show_reasoning": False,
                "model_provider": model_provider or "OpenAI",
                "model_name": model_name or "gpt-4.1",
            },
        }

        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    portfolio_management_agent, state, "portfolio_manager"
                ),
                timeout=DEFAULT_TOOL_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise ToolError(
                f"Portfolio manager timed out after {DEFAULT_TOOL_TIMEOUT} seconds."
            )

        # Parse decisions from final message
        decisions = {}
        messages = result.get("messages", [])
        if messages:
            last_content = messages[-1].content
            try:
                parsed = (
                    json.loads(last_content)
                    if isinstance(last_content, str)
                    else {}
                )
            except json.JSONDecodeError:
                parsed = {}
            for ticker_key, dec_data in parsed.items():
                if isinstance(dec_data, dict):
                    decisions[ticker_key] = PortfolioDecisionResult(
                        ticker=ticker_key,
                        action=dec_data.get("action", "hold"),
                        quantity=dec_data.get("quantity", 0),
                        confidence=dec_data.get("confidence", 0),
                        reasoning=dec_data.get("reasoning", ""),
                    )

        return PortfolioManagementResult(decisions=decisions)
