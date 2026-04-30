"""Pydantic models for MCP tool return types.

Per D-07: All tools use explicit Pydantic models as return types
Per D-08: run_analyst -> AnalystSignalResult
Per D-09: run_hedge_fund -> HedgeFundResult
Per D-10: Data tools use typed return models, consistent with src/data/models.py types
"""
from pydantic import BaseModel, Field
from typing import Any


# --- Data tool return models (per D-10: typed, not generic DataToolResult) ---


class PriceDataResult(BaseModel):
    """get_prices return type -- wraps Price data."""

    data: list[dict[str, Any]] = Field(description="Price records (open, close, high, low, volume, time)")
    count: int = Field(description="Number of price records returned")
    ticker: str = Field(description="Queried ticker symbol")


class MetricsDataResult(BaseModel):
    """get_financial_metrics return type -- wraps FinancialMetrics data."""

    data: list[dict[str, Any]] = Field(description="Financial metrics records")
    count: int = Field(description="Number of records returned")
    ticker: str = Field(description="Queried ticker symbol")


class InsiderTradesDataResult(BaseModel):
    """get_insider_trades return type -- wraps InsiderTrade data."""

    data: list[dict[str, Any]] = Field(description="Insider trade records")
    count: int = Field(description="Number of records returned")
    ticker: str = Field(description="Queried ticker symbol")


class CompanyNewsDataResult(BaseModel):
    """get_company_news return type -- wraps CompanyNews data."""

    data: list[dict[str, Any]] = Field(description="Company news records")
    count: int = Field(description="Number of records returned")
    ticker: str = Field(description="Queried ticker symbol")


# --- Analyst tool return models ---


class AnalystSignalResult(BaseModel):
    """Per D-08: run_analyst return type."""

    signal: str = Field(description="bullish, bearish, or neutral")
    confidence: float = Field(description="Confidence score 0-100")
    reasoning: str = Field(description="Analyst reasoning")
    agent_id: str = Field(description="Analyst identifier")
    ticker: str = Field(description="Stock ticker symbol")


class TickerRiskAnalysis(BaseModel):
    """Risk analysis for a single ticker."""

    remaining_position_limit: float
    current_price: float
    volatility_metrics: dict[str, Any] | None = None
    correlation_metrics: dict[str, Any] | None = None
    reasoning: dict[str, Any] | None = None


class RiskManagementResult(BaseModel):
    """Per RISK-01."""

    risk_analysis: dict[str, TickerRiskAnalysis] = Field(description="Per-ticker risk analysis")


class PortfolioDecisionResult(BaseModel):
    """Per RISK-02."""

    ticker: str
    action: str = Field(description="buy, sell, short, cover, or hold")
    quantity: int = Field(description="Number of shares")
    confidence: float = Field(description="Confidence 0-100")
    reasoning: str = Field(description="Decision reasoning")


class PortfolioManagementResult(BaseModel):
    """Per RISK-02."""

    decisions: dict[str, PortfolioDecisionResult] = Field(description="Per-ticker portfolio decisions")


class AnalystSignalsByTicker(BaseModel):
    """Analyst signals grouped by ticker."""

    ticker: str
    signals: dict[str, AnalystSignalResult] = Field(description="agent_id -> signal")


class HedgeFundResult(BaseModel):
    """Per D-09: run_hedge_fund aggregated return type."""

    analyst_signals: dict[str, list[AnalystSignalResult]] = Field(description="Per-ticker analyst signals")
    risk_analysis: dict[str, TickerRiskAnalysis] = Field(description="Per-ticker risk analysis")
    portfolio_decisions: dict[str, PortfolioDecisionResult] = Field(description="Per-ticker decisions")


class BacktestResult(BaseModel):
    """Per BACK-01."""

    performance_metrics: dict[str, Any] = Field(description="Sharpe, Sortino, max drawdown etc.")
    portfolio_values: list[dict[str, Any]] = Field(description="Time series of portfolio values")
    trade_log: list[dict[str, Any]] = Field(default_factory=list, description="Trade execution log")


class ToolErrorResult(BaseModel):
    """Structured error response per ERR-01."""

    error: str = Field(description="Error message")
    error_type: str = Field(description="Exception type name")
    details: dict[str, Any] | None = Field(default=None, description="Additional context")
