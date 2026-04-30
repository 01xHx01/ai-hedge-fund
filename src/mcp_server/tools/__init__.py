"""Tool registration hub. Each module registers its own tools per D-02."""
from mcp.server.fastmcp import FastMCP


def register_all_tools(mcp_server: FastMCP) -> None:
    """Import and register all tool modules."""
    from src.mcp_server.tools.data import register_data_tools
    from src.mcp_server.tools.analysts import register_analyst_tools
    from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
    # Future tool modules will be imported here:
    # from src.mcp_server.tools.backtest import register_backtest_tools

    register_data_tools(mcp_server)
    register_analyst_tools(mcp_server)
    register_risk_portfolio_tools(mcp_server)
