"""Tool registration hub. Each module registers its own tools per D-02."""
from mcp.server.fastmcp import FastMCP


def register_all_tools(mcp_server: FastMCP) -> None:
    """Import and register all tool modules."""
    from src.mcp_server.tools.data import register_data_tools
    from src.mcp_server.tools.analysts import register_analyst_tools
    from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
    from src.mcp_server.tools.backtest import register_backtest_tools

    register_data_tools(mcp_server)
    register_analyst_tools(mcp_server)
    register_risk_portfolio_tools(mcp_server)
    register_backtest_tools(mcp_server)


def register_all(mcp_server: FastMCP) -> None:
    """Register all tools, resources, and prompts."""
    register_all_tools(mcp_server)

    from src.mcp_server.resources import register_resources
    from src.mcp_server.prompts import register_prompts

    register_resources(mcp_server)
    register_prompts(mcp_server)
