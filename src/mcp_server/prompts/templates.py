"""MCP workflow prompt templates. Per D-04/D-05/D-06/D-07.

Prompts:
  - analyze_stock: Single stock analysis workflow (RPMT-01)
  - compare_analysts: Multi-analyst comparison (RPMT-02)
  - full_due_diligence: Comprehensive analysis via run_hedge_fund (RPMT-03)
"""
import logging
from mcp.server.fastmcp import FastMCP
from mcp.types import PromptMessage, TextContent

logger = logging.getLogger(__name__)


def register_workflow_prompts(mcp_server: FastMCP) -> None:
    """Register workflow prompt templates per D-04/D-05."""

    @mcp_server.prompt(
        "analyze_stock",
        description="Single stock analysis workflow: fetch data, run analysts, assess risk",
    )
    def analyze_stock(
        ticker: str,
        analysts: str = "all",
        model_provider: str = "OpenAI",
        model_name: str = "gpt-4.1",
    ) -> list[PromptMessage]:
        """Generate stock analysis workflow instructions. Per D-04 (imperative style)."""
        analyst_hint = (
            f'Or call `run_hedge_fund` with tickers=[\'{ticker}\']'
            if analysts == "all"
            else f"- Use only these analysts: {analysts}"
        )
        instruction = f"""Analyze {ticker} using the following step-by-step workflow:

## Step 1: Gather Financial Data
- Call `get_financial_metrics` with ticker="{ticker}"
- Call `get_prices` with ticker="{ticker}", start_date="<YYYY-MM-DD>", end_date="<YYYY-MM-DD>"
- Call `get_company_news` with ticker="{ticker}"

## Step 2: Run Analyst Evaluation
- Call `run_analyst` with ticker="{ticker}", analyst_id="<analyst_id>" for each analyst
  {analyst_hint}
- Note: set model_provider="{model_provider}", model_name="{model_name}" if custom model desired

## Step 3: Review Risk Assessment
- Call `run_risk_management` with ticker="{ticker}"

## Step 4: Get Portfolio Decision
- Call `run_portfolio_management` with ticker="{ticker}"

Synthesize all results into a final recommendation with confidence score."""
        return [
            PromptMessage(
                role="user",
                content=TextContent(type="text", text=instruction),
            )
        ]

    @mcp_server.prompt(
        "compare_analysts",
        description="Compare multiple analysts' signals for a stock to find consensus and divergence",
    )
    def compare_analysts(
        ticker: str,
        analysts: str = "all",
        model_provider: str = "OpenAI",
    ) -> list[PromptMessage]:
        """Generate multi-analyst comparison workflow. Per D-04."""
        analyst_hint = (
            "- Use all 19 analysts for comprehensive comparison"
            if analysts == "all"
            else f"- Compare these specific analysts: {analysts}"
        )
        instruction = f"""Compare analyst opinions for {ticker}:

## Step 1: Run All Relevant Analysts
- Call `run_analyst` with ticker="{ticker}" for each analyst you want to compare
  {analyst_hint}
- Set model_provider="{model_provider}" for consistency

## Step 2: Compile Comparison Table
For each analyst, extract:
- Signal (bullish/bearish/neutral)
- Confidence score (0-100)
- Key reasoning points

## Step 3: Identify Consensus and Divergence
- Which analysts agree? What is the majority signal?
- Which analysts disagree? What are the opposing arguments?
- What is the average confidence across all analysts?

## Step 4: Risk Context
- Call `run_risk_management` with ticker="{ticker}" to understand position limits

Provide a structured comparison summary."""
        return [
            PromptMessage(
                role="user",
                content=TextContent(type="text", text=instruction),
            )
        ]

    @mcp_server.prompt(
        "full_due_diligence",
        description="Comprehensive stock analysis using the full hedge fund pipeline (all analysts, risk, portfolio)",
    )
    def full_due_diligence(
        tickers: str = "AAPL",
        model_provider: str = "OpenAI",
        model_name: str = "gpt-4.1",
    ) -> list[PromptMessage]:
        """Generate full due diligence workflow. Per D-06 (single run_hedge_fund call)."""
        instruction = f"""Perform full due diligence on {tickers}:

## Execute Full Pipeline
Call `run_hedge_fund` with the following parameters:
- tickers: [{tickers}]
- model_provider: "{model_provider}"
- model_name: "{model_name}"

This runs the complete analysis pipeline:
1. All 19 analysts evaluate the stock(s) in parallel
2. Risk management assesses position limits and volatility
3. Portfolio management generates buy/sell/hold decisions

## Review Results
After the pipeline completes, analyze:
- **Analyst Signals**: Which analysts are bullish/bearish? What is the consensus?
- **Risk Analysis**: What are the position limits and volatility metrics?
- **Portfolio Decisions**: What are the recommended actions (buy/sell/hold)?
- **Confidence**: How confident is the overall recommendation?

Provide a comprehensive investment recommendation based on all signals."""
        return [
            PromptMessage(
                role="user",
                content=TextContent(type="text", text=instruction),
            )
        ]
