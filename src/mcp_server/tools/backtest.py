"""MCP backtest tool with progress reporting.

Implements run_backtest (BACK-01) with ctx.report_progress (BACK-02).
Uses asyncio.to_thread() per MCORE-03.
"""
import asyncio
import logging
from typing import Any

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import BacktestResult

logger = logging.getLogger(__name__)

DEFAULT_TOOL_TIMEOUT = 600  # Backtest may take longer than other tools


def register_backtest_tools(mcp: FastMCP) -> None:
    """Register backtest tools per D-02."""

    @mcp.tool()
    async def run_backtest(
        tickers: list[str],
        start_date: str,
        end_date: str,
        initial_capital: float = 100000.0,
        margin_requirement: float = 0.5,
        analysts: list[str] | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        api_keys: dict[str, str] | None = None,
        ctx: Context | None = None,
    ) -> BacktestResult:
        """Run a strategy backtest over a date range and return performance metrics.

        Args:
            tickers: List of stock ticker symbols
            start_date: Backtest start date (YYYY-MM-DD)
            end_date: Backtest end date (YYYY-MM-DD)
            initial_capital: Starting capital in USD (default: 100000)
            margin_requirement: Margin requirement ratio (default: 0.5)
            analysts: Subset of analyst IDs to use. Defaults to all.
            model_provider: LLM provider
            model_name: LLM model name
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key
        from src.backtesting.engine import BacktestEngine
        from src.main import create_workflow

        # API key check per D-06
        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        # Progress notification per BACK-02
        if ctx:
            await ctx.info(
                f"Starting backtest for {', '.join(tickers)} from {start_date} to {end_date}"
            )
            await ctx.report_progress(
                progress=0.0, total=1.0, message="Initializing backtest..."
            )

        # Compile fresh StateGraph per MCORE-05
        workflow = create_workflow(selected_analysts=analysts)

        engine = BacktestEngine(
            agent=workflow,
            tickers=tickers,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            model_name=model_name or "gpt-4.1",
            model_provider=model_provider or "OpenAI",
            selected_analysts=analysts,
            initial_margin_requirement=margin_requirement,
        )

        if ctx:
            await ctx.report_progress(
                progress=0.1, total=1.0, message="Running backtest..."
            )

        try:
            metrics = await asyncio.wait_for(
                asyncio.to_thread(engine.run_backtest),
                timeout=DEFAULT_TOOL_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise ToolError(
                f"Backtest timed out after {DEFAULT_TOOL_TIMEOUT} seconds. "
                "Consider narrowing the date range."
            )

        if ctx:
            await ctx.report_progress(
                progress=0.9, total=1.0, message="Computing results..."
            )

        portfolio_values = []
        pv_data = engine.get_portfolio_values()
        for point in pv_data:
            row = {}
            for k, v in point.items():
                if hasattr(v, "isoformat"):
                    row[k] = v.isoformat()
                else:
                    row[k] = v
            portfolio_values.append(row)

        if ctx:
            await ctx.report_progress(
                progress=1.0, total=1.0, message="Backtest complete."
            )

        return BacktestResult(
            performance_metrics=metrics,
            portfolio_values=portfolio_values,
        )
