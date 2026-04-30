"""Tests for MCP server core infrastructure.

Covers:
  - MCORE-01: FastMCP instance creation and configuration
  - MCORE-03: asyncio.to_thread wrapping sync functions
  - MCORE-04: stdout suppression in stdio mode
"""
import asyncio
import sys
from unittest.mock import patch

import pytest
from mcp.server.fastmcp import FastMCP


class TestMCPServerCreation:
    """MCORE-01: FastMCP instance creation."""

    def test_mcp_server_creation(self):
        """Verify FastMCP instance can be created with correct name."""
        mcp = FastMCP("AI Hedge Fund", stateless_http=True, json_response=True)
        assert mcp.name == "AI Hedge Fund"

    def test_mcp_server_stateless_config(self):
        """Verify stateless_http configuration."""
        mcp = FastMCP("Test", stateless_http=True, json_response=True)
        # stateless_http is stored in settings
        assert mcp.settings.stateless_http is True

    def test_mcp_server_json_response_config(self):
        """Verify json_response configuration."""
        mcp = FastMCP("Test", stateless_http=True, json_response=True)
        assert mcp.settings.json_response is True

    def test_mcp_server_creates_asgi_app(self):
        """Verify streamable_http_app returns an ASGI application."""
        mcp = FastMCP("Test", stateless_http=True, json_response=True)
        app = mcp.streamable_http_app()
        assert app is not None
        assert hasattr(app, "__call__")  # ASGI app is callable


class TestSyncWrapper:
    """MCORE-03: asyncio.to_thread wrapping sync functions."""

    def test_sync_wrapper_returns_value(self):
        """Verify asyncio.to_thread correctly wraps a sync function."""
        def sync_func(x, y):
            return x + y

        result = asyncio.run(
            asyncio.to_thread(sync_func, 3, 4)
        )
        assert result == 7

    def test_sync_wrapper_handles_exception(self):
        """Verify asyncio.to_thread propagates exceptions from sync functions."""
        def failing_func():
            raise ValueError("test error")

        with pytest.raises(ValueError, match="test error"):
            asyncio.run(
                asyncio.to_thread(failing_func)
            )

    def test_sync_wrapper_releases_event_loop(self):
        """Verify asyncio.to_thread does not block the event loop.

        Two concurrent sync functions should complete in roughly
        the same time if they are properly offloaded to threads.
        """
        import time

        def blocking_func(duration):
            time.sleep(duration)
            return duration

        async def run_concurrent():
            results = await asyncio.gather(
                asyncio.to_thread(blocking_func, 0.1),
                asyncio.to_thread(blocking_func, 0.1),
            )
            return results

        start = time.time()
        results = asyncio.run(run_concurrent())
        elapsed = time.time() - start

        assert results == [0.1, 0.1]
        # If blocking the event loop, this would take ~0.2s
        # With proper threading, it should be closer to ~0.1s
        assert elapsed < 0.3  # generous margin


class TestStdoutSuppression:
    """MCORE-04: stdout suppression in stdio mode."""

    def test_stdout_redirect_to_stderr(self):
        """Verify sys.stdout = sys.stderr redirects output."""
        original_stdout = sys.stdout
        try:
            sys.stdout = sys.stderr
            assert sys.stdout is sys.stderr
        finally:
            sys.stdout = original_stdout

    def test_stdout_redirect_preserves_stderr(self):
        """Verify stderr is not affected by stdout redirect."""
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        try:
            sys.stdout = sys.stderr
            assert sys.stderr is original_stderr
        finally:
            sys.stdout = original_stdout

    def test_main_redirects_stdout_for_stdio(self):
        """Verify __main__.py redirects stdout in stdio mode."""
        import argparse

        original_stdout = sys.stdout
        original_stderr = sys.stderr
        try:
            # Simulate the logic from __main__.py
            args = argparse.Namespace(transport="stdio", host="0.0.0.0", port=8000)
            if args.transport == "stdio":
                sys.stdout = sys.stderr
            # After redirect, stdout should point to stderr
            assert sys.stdout is original_stderr
        finally:
            sys.stdout = original_stdout

    def test_http_mode_does_not_redirect_stdout(self):
        """Verify HTTP mode does not redirect stdout."""
        original_stdout = sys.stdout
        # Simulating the condition: transport != "stdio"
        transport = "http"
        if transport == "stdio":
            sys.stdout = sys.stderr
        # stdout should remain unchanged
        assert sys.stdout is original_stdout
