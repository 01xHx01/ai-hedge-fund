"""FastMCP server instance and configuration.

Per D-01: FastMCP instance with stateless_http=True and json_response=True
Per MCORE-01: Uses official mcp[cli]>=1.25,<2 SDK
"""
from mcp.server.fastmcp import FastMCP

# Per D-01, MCORE-01: Create FastMCP instance
# stateless_http=True: stateless mode, avoids memory leaks
# json_response=True: JSON response mode
mcp = FastMCP(
    name="AI Hedge Fund",
    stateless_http=True,
    json_response=True,
)


def _register_tools() -> None:
    """Register all tools, resources, and prompts per D-01/D-04/D-05.

    Called lazily to avoid circular imports at module level.
    """
    from src.mcp_server.tools import register_all
    register_all(mcp)


# ASGI app for mounting on FastAPI
def _get_mcp_app():
    """Get the ASGI application, registering tools first."""
    _register_tools()
    return mcp.streamable_http_app()


mcp_app = _get_mcp_app()
