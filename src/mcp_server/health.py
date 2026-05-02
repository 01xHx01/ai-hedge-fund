"""Health check logic for MCP server. Per D-08/D-09.

Shared between:
  - FastAPI GET /health REST endpoint (ops/container probes) per D-09
  - MCP Resource health://status (agent queries) per D-09
"""
import logging
import os
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class HealthStatus:
    """Health check result. Per D-08: mid-depth check."""
    status: str  # "healthy" | "degraded" | "unhealthy"
    mcp_session: bool
    api_keys_configured: bool
    sqlite_reachable: bool
    details: dict[str, str] = field(default_factory=dict)


def _get_mcp_instance():
    """Get the MCP server instance. Lazy import to avoid circular deps."""
    from src.mcp_server.server import mcp
    return mcp


async def check_health() -> HealthStatus:
    """Mid-depth health check per D-08.

    Checks (no external network requests):
      1. MCP session state (tool/resource/prompt registration)
      2. API keys configured (at least one source: cache or env var)
      3. SQLite DB reachable (SELECT 1)

    Returns degraded on partial failure, unhealthy on total failure.
    Never raises exceptions (per Pitfall 6).
    """
    checks_passed = 0
    total_checks = 3
    details: dict[str, str] = {}

    # 1. MCP session state
    # NOTE (Assumption A3 from RESEARCH.md): mcp.session_manager is a private
    # FastMCP SDK attribute. It may change across SDK versions. We use a
    # defensive multi-strategy check: first try _tool_manager (more stable
    # public-ish attribute), then fall back to session_manager as secondary.
    mcp_ok = False
    try:
        mcp = _get_mcp_instance()
        # Strategy 1: Check if tools are registered (indicates MCP is initialized)
        if hasattr(mcp, "_tool_manager") and hasattr(mcp._tool_manager, "_tools"):
            if len(mcp._tool_manager._tools) > 0:
                mcp_ok = True
                checks_passed += 1
            else:
                details["mcp_session"] = "tools not registered (startup may be in progress)"
        # Strategy 2: Fall back to session_manager check (A3 assumption)
        elif hasattr(mcp, "session_manager") and mcp.session_manager is not None:
            mcp_ok = True
            checks_passed += 1
        else:
            details["mcp_session"] = "MCP not initialized (no tools, no session_manager)"
    except Exception as e:
        details["mcp_session"] = f"check failed: {e}"

    # 2. API keys configured
    api_keys_ok = False
    try:
        from src.mcp_server.api_keys import _api_keys_cache
        if len(_api_keys_cache) > 0:
            api_keys_ok = True
            checks_passed += 1
        elif os.environ.get("FINANCIAL_DATASETS_API_KEY"):
            api_keys_ok = True
            checks_passed += 1
        else:
            details["api_keys"] = "no API keys configured (cache empty, env var not set)"
    except Exception as e:
        details["api_keys"] = f"check failed: {e}"

    # 3. SQLite reachable
    sqlite_ok = False
    try:
        from app.backend.database.connection import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        sqlite_ok = True
        checks_passed += 1
    except Exception as e:
        details["sqlite"] = f"not reachable: {e}"

    # Determine overall status
    if checks_passed == total_checks:
        status = "healthy"
    elif checks_passed > 0:
        status = "degraded"
    else:
        status = "unhealthy"

    return HealthStatus(
        status=status,
        mcp_session=mcp_ok,
        api_keys_configured=api_keys_ok,
        sqlite_reachable=sqlite_ok,
        details=details,
    )
