"""Integration tests for Streamable HTTP transport. Covers TRNS-02, TRNS-03.

ASGITransport caused Windows access violation with streamablehttp_client.
Using subprocess fallback per plan decision criteria.
"""
import subprocess
import time
import pytest
import httpx
import socket
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession


def _find_free_port() -> int:
    """Find a free port to avoid conflicts."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


class TestHttpTransport:
    """TRNS-02: Streamable HTTP transport works for cross-container calls."""

    @pytest.fixture
    async def running_server(self):
        """Start uvicorn on a free port and yield the base URL."""
        port = _find_free_port()
        proc = subprocess.Popen(
            ["python", "-m", "uvicorn", "app.backend.main:app", "--port", str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        base_url = f"http://localhost:{port}"
        # Wait for uvicorn startup
        for _ in range(15):
            time.sleep(1)
            try:
                async with httpx.AsyncClient() as client:
                    r = await client.get(f"{base_url}/health", timeout=2)
                    if r.status_code == 200:
                        break
            except (httpx.ConnectError, ConnectionError):
                continue
        else:
            proc.terminate()
            proc.wait(timeout=5)
            pytest.fail(f"uvicorn failed to start within 15 seconds on port {port}")
        yield base_url
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    @pytest.mark.asyncio
    async def test_list_tools_via_http(self, running_server):
        """HTTP client connects to /mcp and lists all 9 tools."""
        base_url = running_server
        async with streamablehttp_client(f"{base_url}/mcp") as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                tool_names = [t.name for t in tools.tools]
                assert len(tool_names) >= 9
                assert "run_analyst" in tool_names
                assert "run_hedge_fund" in tool_names

    @pytest.mark.asyncio
    async def test_list_resources_and_prompts_via_http(self, running_server):
        """HTTP client lists resources and prompts via /mcp."""
        base_url = running_server
        async with streamablehttp_client(f"{base_url}/mcp") as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                resources = await session.list_resources()
                resource_uris = [r.uri for r in resources.resources]
                assert "analysts://list" in resource_uris
                assert "health://status" in resource_uris

                prompts = await session.list_prompts()
                prompt_names = [p.name for p in prompts.prompts]
                assert "analyze_stock" in prompt_names
                assert "compare_analysts" in prompt_names

    @pytest.mark.asyncio
    async def test_rest_and_mcp_coexist(self, running_server):
        """TRNS-03: REST and MCP serve on same process without conflicts."""
        base_url = running_server
        async with httpx.AsyncClient() as client:
            # REST endpoint works
            response = await client.get(f"{base_url}/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data

        # MCP mount responds via streamablehttp_client
        async with streamablehttp_client(f"{base_url}/mcp") as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert len(tools.tools) >= 9
