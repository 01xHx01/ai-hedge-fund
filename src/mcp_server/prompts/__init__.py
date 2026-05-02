"""MCP Prompts registration hub. Per D-04/D-05."""
from mcp.server.fastmcp import FastMCP


def register_prompts(mcp_server: FastMCP) -> None:
    """Import and register all prompt modules."""
    from src.mcp_server.prompts.templates import register_workflow_prompts
    register_workflow_prompts(mcp_server)
