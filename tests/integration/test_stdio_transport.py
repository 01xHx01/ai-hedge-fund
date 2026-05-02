"""Integration tests for stdio transport. Covers TRNS-01."""
import pytest
from mcp.client.stdio import stdio_client
from mcp import ClientSession


class TestStdioTransport:
    """TRNS-01: stdio transport works for local MCP client connections."""

    @pytest.mark.asyncio
    async def test_list_tools_via_stdio(self):
        """stdio client connects and lists all 9 tools."""
        async with stdio_client(
            "python", ["-m", "src.mcp_server", "--transport", "stdio"]
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                tool_names = [t.name for t in tools.tools]
                assert len(tool_names) >= 9
                assert "run_analyst" in tool_names
                assert "run_hedge_fund" in tool_names

    @pytest.mark.asyncio
    async def test_list_resources_via_stdio(self):
        """stdio client lists analyst and health resources."""
        async with stdio_client(
            "python", ["-m", "src.mcp_server", "--transport", "stdio"]
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                resources = await session.list_resources()
                resource_uris = [r.uri for r in resources.resources]
                assert "analysts://list" in resource_uris
                assert "health://status" in resource_uris

    @pytest.mark.asyncio
    async def test_list_prompts_via_stdio(self):
        """stdio client lists workflow prompts."""
        async with stdio_client(
            "python", ["-m", "src.mcp_server", "--transport", "stdio"]
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                prompts = await session.list_prompts()
                prompt_names = [p.name for p in prompts.prompts]
                assert "analyze_stock" in prompt_names
                assert "compare_analysts" in prompt_names
                assert "full_due_diligence" in prompt_names
