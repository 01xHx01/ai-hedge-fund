"""MCP health resource. Per D-09: health://status for agent queries."""
import logging
from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)


def register_health_resource(mcp_server: FastMCP) -> None:
    """Register health://status resource per D-09."""

    @mcp_server.resource(
        "health://status",
        name="health_status",
        description="Server health status: MCP session, API keys, SQLite reachability",
        mime_type="application/json",
    )
    async def get_health_status() -> dict:
        """Return health status for agent queries. Per D-09."""
        from src.mcp_server.health import check_health

        status = await check_health()
        return {
            "status": status.status,
            "checks": {
                "mcp_session": status.mcp_session,
                "api_keys_configured": status.api_keys_configured,
                "sqlite_reachable": status.sqlite_reachable,
            },
            "details": status.details,
        }
