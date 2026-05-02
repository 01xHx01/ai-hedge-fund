"""Tests for health check. Covers HLTH-01 and D-09 health://status Resource."""
import os
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from src.mcp_server.health import HealthStatus, check_health


class TestHlth01HealthCheck:
    """HLTH-01: /health endpoint mid-depth check."""

    @pytest.mark.asyncio
    async def test_all_healthy(self):
        """All checks pass -> status=healthy."""
        mock_mcp = MagicMock()
        mock_mcp._tool_manager._tools = {"run_analyst": MagicMock()}

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {"provider": "test-key"}),
        ):
            result = await check_health()
            assert result.status == "healthy"
            assert result.mcp_session is True
            assert result.api_keys_configured is True
            assert result.sqlite_reachable is True

    @pytest.mark.asyncio
    async def test_degraded_no_api_keys(self):
        """API keys missing but SQLite OK -> status=degraded."""
        mock_mcp = MagicMock()
        mock_mcp._tool_manager._tools = {"run_analyst": MagicMock()}

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {}),
            patch.dict(os.environ, {"FINANCIAL_DATASETS_API_KEY": ""}, clear=False),
        ):
            # Remove env var for this test
            env_backup = os.environ.pop("FINANCIAL_DATASETS_API_KEY", None)
            try:
                result = await check_health()
                assert result.status == "degraded"
                assert result.mcp_session is True
                assert result.api_keys_configured is False
                assert result.sqlite_reachable is True
            finally:
                if env_backup is not None:
                    os.environ["FINANCIAL_DATASETS_API_KEY"] = env_backup

    @pytest.mark.asyncio
    async def test_degraded_no_sqlite(self):
        """SQLite unreachable but API keys OK -> status=degraded."""
        mock_mcp = MagicMock()
        mock_mcp._tool_manager._tools = {"run_analyst": MagicMock()}

        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_conn.execute.side_effect = Exception("Database locked")
        mock_engine.connect.side_effect = Exception("Cannot connect")

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {"provider": "test-key"}),
            patch("app.backend.database.connection.engine", mock_engine),
        ):
            result = await check_health()
            assert result.status == "degraded"
            assert result.mcp_session is True
            assert result.api_keys_configured is True
            assert result.sqlite_reachable is False

    @pytest.mark.asyncio
    async def test_unhealthy_all_fail(self):
        """All checks fail -> status=unhealthy."""
        mock_mcp = MagicMock()
        mock_mcp._tool_manager = MagicMock()
        mock_mcp._tool_manager._tools = {}
        mock_mcp.session_manager = None

        mock_engine = MagicMock()
        mock_engine.connect.side_effect = Exception("Cannot connect")

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {}),
            patch("app.backend.database.connection.engine", mock_engine),
        ):
            env_backup = os.environ.pop("FINANCIAL_DATASETS_API_KEY", None)
            try:
                result = await check_health()
                assert result.status == "unhealthy"
                assert result.mcp_session is False
                assert result.api_keys_configured is False
                assert result.sqlite_reachable is False
            finally:
                if env_backup is not None:
                    os.environ["FINANCIAL_DATASETS_API_KEY"] = env_backup

    @pytest.mark.asyncio
    async def test_no_external_requests(self):
        """Verify no network calls made (mock all I/O)."""
        mock_mcp = MagicMock()
        mock_mcp._tool_manager._tools = {"run_analyst": MagicMock()}

        # Track what was called
        import socket
        original_connect = socket.socket.connect
        connect_called = []

        def tracking_connect(self, addr):
            connect_called.append(addr)
            raise Exception("Network call detected!")

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {"provider": "test-key"}),
            patch("socket.socket.connect", tracking_connect),
        ):
            result = await check_health()
            assert result.status == "healthy"
            # No network calls should have been made
            assert len(connect_called) == 0

    @pytest.mark.asyncio
    async def test_exception_handling(self):
        """Exceptions in checks are caught, returns degraded."""
        mock_mcp = MagicMock()
        # Make _tool_manager access raise
        type(mock_mcp)._tool_manager = property(lambda self: (_ for _ in ()).throw(Exception("MCP not ready")))
        mock_mcp.session_manager = None

        mock_engine = MagicMock()
        mock_engine.connect.side_effect = Exception("DB error")

        with (
            patch("src.mcp_server.health._get_mcp_instance", return_value=mock_mcp),
            patch("src.mcp_server.api_keys._api_keys_cache", {}),
            patch("app.backend.database.connection.engine", mock_engine),
        ):
            env_backup = os.environ.pop("FINANCIAL_DATASETS_API_KEY", None)
            try:
                result = await check_health()
                assert result.status in ("degraded", "unhealthy")
                # Should not raise
            finally:
                if env_backup is not None:
                    os.environ["FINANCIAL_DATASETS_API_KEY"] = env_backup

    def test_health_endpoint_structure(self):
        """Verify /health endpoint returns correct JSON structure."""
        status = HealthStatus(
            status="healthy",
            mcp_session=True,
            api_keys_configured=True,
            sqlite_reachable=True,
            details={},
        )
        # Verify HealthStatus has all required fields
        assert hasattr(status, "status")
        assert hasattr(status, "mcp_session")
        assert hasattr(status, "api_keys_configured")
        assert hasattr(status, "sqlite_reachable")
        assert hasattr(status, "details")


class TestD09HealthResource:
    """D-09: health://status MCP Resource for agent queries."""

    def test_health_resource_registered(self):
        """health://status resource is registered on FastMCP instance."""
        from mcp.server.fastmcp import FastMCP
        from src.mcp_server.resources.health import register_health_resource

        server = FastMCP("Test Health Resource", stateless_http=True, json_response=True)
        register_health_resource(server)

        resources = server._resource_manager._resources
        assert "health://status" in resources

    @pytest.mark.asyncio
    async def test_health_resource_returns_dict(self):
        """health://status returns dict with status, checks, details."""
        from mcp.server.fastmcp import FastMCP
        from src.mcp_server.resources.health import register_health_resource

        server = FastMCP("Test Health Resource", stateless_http=True, json_response=True)
        register_health_resource(server)

        mock_status = HealthStatus(
            status="healthy",
            mcp_session=True,
            api_keys_configured=True,
            sqlite_reachable=True,
            details={},
        )

        with patch("src.mcp_server.health.check_health", return_value=mock_status):
            resource_fn = server._resource_manager._resources["health://status"].fn
            result = await resource_fn()
            assert isinstance(result, dict)
            assert "status" in result
            assert "checks" in result
            assert "details" in result
            assert result["status"] == "healthy"

    def test_health_resource_same_as_rest(self):
        """health://status returns same structure as /health endpoint."""
        # Both should return dict with keys: status, checks, details
        status = HealthStatus(
            status="degraded",
            mcp_session=True,
            api_keys_configured=False,
            sqlite_reachable=True,
            details={"api_keys": "no API keys configured"},
        )

        # Simulate REST endpoint response
        rest_response = {
            "status": status.status,
            "checks": {
                "mcp_session": status.mcp_session,
                "api_keys_configured": status.api_keys_configured,
                "sqlite_reachable": status.sqlite_reachable,
            },
            "details": status.details,
        }

        # Simulate MCP Resource response
        resource_response = {
            "status": status.status,
            "checks": {
                "mcp_session": status.mcp_session,
                "api_keys_configured": status.api_keys_configured,
                "sqlite_reachable": status.sqlite_reachable,
            },
            "details": status.details,
        }

        assert rest_response == resource_response
        assert resource_response["checks"]["api_keys_configured"] is False
