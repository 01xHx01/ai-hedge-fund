"""MCP data fetching tools.

Wraps src/tools/api.py functions as MCP tools per DATA-01~04.
Uses asyncio.to_thread() for sync->async per MCORE-03.
Returns typed results per D-10.
"""
import asyncio
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    CompanyNewsDataResult,
    InsiderTradesDataResult,
    MetricsDataResult,
    PriceDataResult,
)

logger = logging.getLogger(__name__)

# Default timeout in seconds per ERR-03
DEFAULT_TOOL_TIMEOUT = 300


async def _call_with_timeout(sync_func, *args, **kwargs):
    """Wrap a sync function call with timeout control per ERR-03."""
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(sync_func, *args, **kwargs),
            timeout=DEFAULT_TOOL_TIMEOUT,
        )
    except asyncio.TimeoutError:
        raise ToolError(
            f"Operation timed out after {DEFAULT_TOOL_TIMEOUT} seconds. "
            "Consider narrowing your date range or reducing the number of tickers."
        )


def register_data_tools(mcp_server: FastMCP) -> None:
    """Register data fetching tools to FastMCP instance per D-02."""

    @mcp_server.tool()
    async def get_prices(
        ticker: str,
        start_date: str,
        end_date: str,
        api_keys: dict[str, str] | None = None,
    ) -> PriceDataResult:
        """Fetch historical price data for a ticker and date range.

        Args:
            ticker: Stock ticker symbol (e.g., AAPL, MSFT)
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            api_keys: Optional API keys dict for authentication override
        """
        from src.mcp_server.api_keys import resolve_api_key

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        from src.tools.api import get_prices as _get_prices

        prices = await _call_with_timeout(_get_prices, ticker, start_date, end_date, api_key=api_key)

        if not prices:
            return PriceDataResult(data=[], count=0, ticker=ticker)

        return PriceDataResult(
            data=[p.model_dump() for p in prices],
            count=len(prices),
            ticker=ticker,
        )

    @mcp_server.tool()
    async def get_financial_metrics(
        ticker: str,
        end_date: str,
        period: str = "ttm",
        limit: int = 10,
        api_keys: dict[str, str] | None = None,
    ) -> MetricsDataResult:
        """Fetch financial metrics for a ticker.

        Args:
            ticker: Stock ticker symbol
            end_date: End date for report period (YYYY-MM-DD)
            period: Report period type (ttm, annual, quarterly)
            limit: Maximum number of records to return
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        from src.tools.api import get_financial_metrics as _get_metrics

        metrics = await _call_with_timeout(
            _get_metrics, ticker, end_date, period=period, limit=limit, api_key=api_key
        )

        if not metrics:
            return MetricsDataResult(data=[], count=0, ticker=ticker)

        return MetricsDataResult(
            data=[m.model_dump() for m in metrics],
            count=len(metrics),
            ticker=ticker,
        )

    @mcp_server.tool()
    async def get_insider_trades(
        ticker: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
        api_keys: dict[str, str] | None = None,
    ) -> InsiderTradesDataResult:
        """Fetch insider trade data for a ticker.

        Args:
            ticker: Stock ticker symbol
            end_date: End date for filing date filter (YYYY-MM-DD)
            start_date: Optional start date for filing date filter
            limit: Maximum number of records to return
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        from src.tools.api import get_insider_trades as _get_trades

        trades = await _call_with_timeout(
            _get_trades, ticker, end_date, start_date=start_date, limit=limit, api_key=api_key
        )

        if not trades:
            return InsiderTradesDataResult(data=[], count=0, ticker=ticker)

        return InsiderTradesDataResult(
            data=[t.model_dump() for t in trades],
            count=len(trades),
            ticker=ticker,
        )

    @mcp_server.tool()
    async def get_company_news(
        ticker: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
        api_keys: dict[str, str] | None = None,
    ) -> CompanyNewsDataResult:
        """Fetch company news for a ticker.

        Args:
            ticker: Stock ticker symbol
            end_date: End date for news filter (YYYY-MM-DD)
            start_date: Optional start date for news filter
            limit: Maximum number of records to return
            api_keys: Optional API keys dict
        """
        from src.mcp_server.api_keys import resolve_api_key

        api_key = resolve_api_key("financial_datasets", api_keys)
        if not api_key:
            raise ToolError(
                "No API key found for financial_datasets. "
                "Provide via api_keys parameter, configure in the database, "
                "or set FINANCIAL_DATASETS_API_KEY environment variable."
            )

        from src.tools.api import get_company_news as _get_news

        news = await _call_with_timeout(
            _get_news, ticker, end_date, start_date=start_date, limit=limit, api_key=api_key
        )

        if not news:
            return CompanyNewsDataResult(data=[], count=0, ticker=ticker)

        return CompanyNewsDataResult(
            data=[n.model_dump() for n in news],
            count=len(news),
            ticker=ticker,
        )
