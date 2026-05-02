"""MCP analyst resources. Per D-01/D-03.

Resources:
  - analyst://{analyst_id}: Individual analyst profile with performance stats (RSRC-01)
  - analysts://list: All 19 analysts with full details (RSRC-02)
"""
import logging
from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)


def register_analyst_resources(mcp_server: FastMCP) -> None:
    """Register analyst discovery resources per D-01/D-03."""

    @mcp_server.resource(
        "analyst://{analyst_id}",
        name="analyst_profile",
        description="Individual analyst profile with performance statistics",
        mime_type="application/json",
    )
    async def get_analyst_profile(analyst_id: str) -> dict:
        """Return analyst profile + performance stats. Per D-01."""
        from src.utils.analysts import ANALYST_CONFIG
        from src.mcp_server.stats import get_analyst_stats

        config = ANALYST_CONFIG.get(analyst_id)
        if not config:
            available = list(ANALYST_CONFIG.keys())
            return {"error": f"Unknown analyst: {analyst_id}", "available_analysts": available}

        stats = get_analyst_stats(analyst_id)
        return {
            "analyst_id": analyst_id,
            "display_name": config["display_name"],
            "description": config["description"],
            "investing_style": config["investing_style"],
            "type": config["type"],
            "order": config["order"],
            "total_calls": stats["total_calls"],
            "bullish_rate": stats["bullish_rate"],
            "avg_confidence": stats["avg_confidence"],
            "last_called_at": stats["last_called_at"],
        }

    @mcp_server.resource(
        "analysts://list",
        name="analysts_list",
        description="All 19 available analysts with full details including performance stats",
        mime_type="application/json",
    )
    async def list_analysts() -> list[dict]:
        """Return all analysts with full details. Per D-03."""
        from src.utils.analysts import ANALYST_CONFIG
        from src.mcp_server.stats import get_analyst_stats

        result = []
        for analyst_id, config in ANALYST_CONFIG.items():
            stats = get_analyst_stats(analyst_id)
            result.append({
                "analyst_id": analyst_id,
                "display_name": config["display_name"],
                "description": config["description"],
                "investing_style": config["investing_style"],
                "type": config["type"],
                "order": config["order"],
                "total_calls": stats["total_calls"],
                "bullish_rate": stats["bullish_rate"],
                "avg_confidence": stats["avg_confidence"],
                "last_called_at": stats["last_called_at"],
            })
        return result
