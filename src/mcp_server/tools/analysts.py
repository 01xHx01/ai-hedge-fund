"""MCP analyst tools.

Implements run_analyst (ANLY-01) and run_hedge_fund (ANLY-02).
Uses asyncio.to_thread() per MCORE-03.
Compiles fresh StateGraph per request per MCORE-05.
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
    AnalystSignalResult,
    HedgeFundResult,
    PortfolioDecisionResult,
    TickerRiskAnalysis,
)

logger = logging.getLogger(__name__)

DEFAULT_TOOL_TIMEOUT = 300


def _build_minimal_agent_state(
    ticker: str,
    start_date: str,
    end_date: str,
    model_provider: str | None = None,
    model_name: str | None = None,
    portfolio: dict | None = None,
) -> dict:
    """Build minimal AgentState for a single analyst call per ANLY-01."""
    if portfolio is None:
        portfolio = {
            "cash": 100000.0,
            "margin_requirement": 0.5,
            "margin_used": 0.0,
            "positions": {
                ticker: {
                    "long": 0,
                    "short": 0,
                    "long_cost_basis": 0.0,
                    "short_cost_basis": 0.0,
                    "short_margin_used": 0.0,
                }
            },
            "realized_gains": {ticker: {"long": 0.0, "short": 0.0}},
        }

    return {
        "messages": [
            HumanMessage(
                content="Make trading decisions based on the provided data."
            )
        ],
        "data": {
            "tickers": [ticker],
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


def register_analyst_tools(mcp: FastMCP) -> None:
    """Register analyst tools per D-02."""

    @mcp.tool()
    async def run_analyst(
        analyst_id: str,
        ticker: str,
        start_date: str | None = None,
        end_date: str | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        api_keys: dict[str, str] | None = None,
    ) -> AnalystSignalResult:
        """Run a single analyst agent and return its trading signal.

        Args:
            analyst_id: Analyst identifier (e.g., warren_buffett, michael_burry). Use one of the 19 available analysts.
            ticker: Stock ticker symbol to analyze
            start_date: Start date for analysis (YYYY-MM-DD). Defaults to 3 months before end_date.
            end_date: End date for analysis (YYYY-MM-DD). Defaults to today.
            model_provider: LLM provider (e.g., OpenAI, Anthropic, Ollama)
            model_name: LLM model name (e.g., gpt-4.1, claude-3-opus)
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key
        from src.utils.analysts import ANALYST_CONFIG

        # Validate analyst_id per ANLY-03
        if analyst_id not in ANALYST_CONFIG:
            available = list(ANALYST_CONFIG.keys())
            raise ToolError(
                f"Unknown analyst: {analyst_id}. Available analysts: {available}"
            )

        # API key check per D-06
        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        # Default date range
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - relativedelta(months=3)).strftime(
                "%Y-%m-%d"
            )

        # Build minimal AgentState
        state = _build_minimal_agent_state(
            ticker, start_date, end_date, model_provider, model_name
        )

        # Run sync agent function in thread per MCORE-03
        agent_func = ANALYST_CONFIG[analyst_id]["agent_func"]
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(agent_func, state, analyst_id),
                timeout=DEFAULT_TOOL_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise ToolError(
                f"Analyst {analyst_id} timed out after {DEFAULT_TOOL_TIMEOUT} seconds."
            )

        # Extract signal per D-08
        signals = (
            result.get("data", {})
            .get("analyst_signals", {})
            .get(analyst_id, {})
        )
        ticker_signal = signals.get(ticker, {})

        if not ticker_signal:
            # Agent may not have returned a signal (e.g., API error)
            return AnalystSignalResult(
                signal="neutral",
                confidence=0,
                reasoning=f"No signal returned by {analyst_id} for {ticker}",
                agent_id=analyst_id,
                ticker=ticker,
            )

        # Record stats fire-and-forget per D-02
        from src.mcp_server.stats import record_analyst_call

        signal_value = ticker_signal.get("signal", "neutral")
        confidence_value = ticker_signal.get("confidence", 0)
        asyncio.create_task(record_analyst_call(analyst_id, signal_value, confidence_value, ticker))

        return AnalystSignalResult(
            signal=signal_value,
            confidence=confidence_value,
            reasoning=ticker_signal.get("reasoning", ""),
            agent_id=analyst_id,
            ticker=ticker,
        )

    @mcp.tool()
    async def run_hedge_fund(
        tickers: list[str],
        start_date: str | None = None,
        end_date: str | None = None,
        portfolio: dict | None = None,
        analysts: list[str] | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        show_reasoning: bool = False,
        api_keys: dict[str, str] | None = None,
    ) -> HedgeFundResult:
        """Run the full hedge fund pipeline: all analysts parallel -> risk management -> portfolio decisions.

        Args:
            tickers: List of stock ticker symbols to analyze
            start_date: Start date for analysis (YYYY-MM-DD). Defaults to 3 months before end_date.
            end_date: End date for analysis (YYYY-MM-DD). Defaults to today.
            portfolio: Portfolio state dict with cash, positions, margin_requirement. Defaults to $100k empty portfolio.
            analysts: Subset of analyst IDs to use. Defaults to all 19 analysts.
            model_provider: LLM provider
            model_name: LLM model name
            show_reasoning: Whether to show detailed agent reasoning
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key
        from src.main import create_workflow

        # API key check per D-06
        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        # Default dates
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - relativedelta(months=3)).strftime(
                "%Y-%m-%d"
            )

        # Default portfolio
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

        # Compile fresh StateGraph per MCORE-05
        workflow = create_workflow(selected_analysts=analysts)
        agent = workflow.compile()

        initial_state = {
            "messages": [
                HumanMessage(
                    content="Make trading decisions based on the provided data."
                )
            ],
            "data": {
                "tickers": tickers,
                "portfolio": portfolio,
                "start_date": start_date,
                "end_date": end_date,
                "analyst_signals": {},
            },
            "metadata": {
                "show_reasoning": show_reasoning,
                "model_name": model_name or "gpt-4.1",
                "model_provider": model_provider or "OpenAI",
            },
        }

        try:
            final_state = await asyncio.wait_for(
                asyncio.to_thread(agent.invoke, initial_state),
                timeout=DEFAULT_TOOL_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise ToolError(
                f"Hedge fund pipeline timed out after {DEFAULT_TOOL_TIMEOUT} seconds."
            )

        # Parse results per D-09
        analyst_signals_raw = final_state.get("data", {}).get(
            "analyst_signals", {}
        )

        # Group analyst signals by ticker
        analyst_signals: dict[str, list[AnalystSignalResult]] = {}
        for agent_id, agent_data in analyst_signals_raw.items():
            if agent_id.startswith("risk_management") or agent_id == "portfolio_manager":
                continue
            for ticker_key, sig_data in agent_data.items():
                if isinstance(sig_data, dict) and "signal" in sig_data:
                    if ticker_key not in analyst_signals:
                        analyst_signals[ticker_key] = []
                    analyst_signals[ticker_key].append(
                        AnalystSignalResult(
                            signal=sig_data.get("signal", "neutral"),
                            confidence=sig_data.get("confidence", 0),
                            reasoning=sig_data.get("reasoning", ""),
                            agent_id=agent_id,
                            ticker=ticker_key,
                        )
                    )

        # Extract risk analysis
        risk_analysis = {}
        for agent_id, agent_data in analyst_signals_raw.items():
            if agent_id.startswith("risk_management"):
                for ticker_key, risk_data in agent_data.items():
                    if isinstance(risk_data, dict):
                        risk_analysis[ticker_key] = TickerRiskAnalysis(
                            remaining_position_limit=risk_data.get(
                                "remaining_position_limit", 0
                            ),
                            current_price=risk_data.get("current_price", 0),
                            volatility_metrics=risk_data.get("volatility_metrics"),
                            correlation_metrics=risk_data.get("correlation_metrics"),
                            reasoning=risk_data.get("reasoning"),
                        )

        # Extract portfolio decisions
        portfolio_decisions = {}
        last_message = (
            final_state.get("messages", [])[-1].content
            if final_state.get("messages")
            else "{}"
        )
        try:
            decisions = (
                json.loads(last_message)
                if isinstance(last_message, str)
                else {}
            )
        except json.JSONDecodeError:
            decisions = {}

        for ticker_key, dec_data in decisions.items():
            if isinstance(dec_data, dict):
                portfolio_decisions[ticker_key] = PortfolioDecisionResult(
                    ticker=ticker_key,
                    action=dec_data.get("action", "hold"),
                    quantity=dec_data.get("quantity", 0),
                    confidence=dec_data.get("confidence", 0),
                    reasoning=dec_data.get("reasoning", ""),
                )

        # Record stats for all analysts fire-and-forget per D-02
        from src.mcp_server.stats import record_analyst_call

        for ticker_key, sig_list in analyst_signals.items():
            for sig in sig_list:
                asyncio.create_task(record_analyst_call(sig.agent_id, sig.signal, sig.confidence, sig.ticker))

        return HedgeFundResult(
            analyst_signals=analyst_signals,
            risk_analysis=risk_analysis,
            portfolio_decisions=portfolio_decisions,
        )
