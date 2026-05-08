"""FastMCP server instance and configuration.

Per D-01: FastMCP instance with stateless_http=True and json_response=True
Per MCORE-01: Uses official mcp[cli]>=1.25,<2 SDK
"""
import os
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

# Transport security: allow Docker service names and common dev hosts
_allowed_hosts = [
    "localhost",
    "localhost:8000",
    "127.0.0.1",
    "127.0.0.1:8000",
    "mcp-server",
    "mcp-server:8000",
    "ai-hedge-fund-dev",
    "ai-hedge-fund-dev:8000",
]
_security = TransportSecuritySettings(
    allowed_hosts=_allowed_hosts,
)

# Per D-01, MCORE-01: Create FastMCP instance
# stateless_http=True: stateless mode, avoids memory leaks
# json_response=True: JSON response mode
mcp = FastMCP(
    name="AI Hedge Fund",
    stateless_http=True,
    json_response=True,
    transport_security=_security,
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
