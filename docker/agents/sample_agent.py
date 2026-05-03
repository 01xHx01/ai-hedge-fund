"""Sample external agent: full MCP discovery + tool call via Docker network.

Per D-09: Uses Python MCP SDK client
Per D-10: Full discovery flow (list tools -> list resources -> list prompts -> call tool)
Per D-11: Connects via service name http://mcp-server:8000/mcp/
Per D-12: Docker Compose networking enables cross-container calls
Per DOCK-06: Sample external agent container demonstrating MCP client connection
Per DOCK-07: Cross-container MCP call verification

Usage:
    # Via Docker Compose:
    docker compose -f docker/docker-compose.dev.yml --profile demo up

    # Or standalone with MCP_SERVER_URL env var:
    MCP_SERVER_URL=http://localhost:8000/mcp/ python docker/agents/sample_agent.py
"""
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

# Per D-11: Use service name DNS within Docker network
# Note: trailing slash /mcp/ to avoid FastAPI 307 redirect
MCP_URL = os.environ.get("MCP_SERVER_URL", "http://mcp-server:8000/mcp/")


async def main():
    print(f"Connecting to MCP server at {MCP_URL}...")

    async with streamable_http_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("Connected! Session initialized.\n")

            # Step 1: Discover tools (per D-10: full discovery)
            print("=== Available Tools ===")
            tools_result = await session.list_tools()
            for tool in tools_result.tools:
                desc = tool.description[:80] if tool.description and len(tool.description) > 80 else tool.description
                print(f"  - {tool.name}: {desc}...")

            # Step 2: Discover resources
            print("\n=== Available Resources ===")
            resources_result = await session.list_resources()
            for resource in resources_result.resources:
                print(f"  - {resource.uri}: {resource.name}")

            # Step 3: Discover prompts
            print("\n=== Available Prompts ===")
            prompts_result = await session.list_prompts()
            for prompt in prompts_result.prompts:
                desc = prompt.description[:80] if prompt.description and len(prompt.description) > 80 else prompt.description
                print(f"  - {prompt.name}: {desc}...")

            # Step 4: Read analyst list resource
            print("\n=== Reading analysts://list resource ===")
            try:
                analysts = await session.read_resource("analysts://list")
                content_text = analysts.contents[0].text if analysts.contents else "No content"
                # Truncate for display
                if len(content_text) > 500:
                    content_text = content_text[:500] + "..."
                print(f"  {content_text}")
            except Exception as e:
                print(f"  (Could not read resource: {e})")

            # Step 5: Call get_prices tool (safe, no LLM needed)
            print("\n=== Calling get_prices(AAPL, 2024-01) ===")
            try:
                result = await session.call_tool(
                    "get_prices",
                    arguments={
                        "ticker": "AAPL",
                        "start_date": "2024-01-01",
                        "end_date": "2024-01-31",
                    },
                )
                for content in result.content:
                    if hasattr(content, "text"):
                        text = content.text
                        if len(text) > 500:
                            text = text[:500] + "..."
                        print(f"  {text}")
                    else:
                        print(f"  {content}")
            except Exception as e:
                print(f"  (Tool call failed: {e})")
                print("  This may be due to missing API keys on the MCP server.")

            print("\nDone! Cross-container MCP communication verified.")


if __name__ == "__main__":
    asyncio.run(main())
