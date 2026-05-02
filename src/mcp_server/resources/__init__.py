"""MCP Resources registration hub. Each module registers its own resources per D-01/D-03/D-09."""
from mcp.server.fastmcp import FastMCP


def register_resources(mcp_server: FastMCP) -> None:
    """Import and register all resource modules."""
    from src.mcp_server.resources.analysts import register_analyst_resources
    from src.mcp_server.resources.health import register_health_resource
    register_analyst_resources(mcp_server)
    register_health_resource(mcp_server)
