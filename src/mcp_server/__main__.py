"""MCP server entry point.

Supports:
  - stdio transport: python -m src.mcp_server
  - HTTP transport:  python -m src.mcp_server --transport http

Per D-11: Process-level stdout redirect in stdio mode
Per D-12: Only redirect in stdio mode, not HTTP
Per D-13: No modifications to existing print() calls
Per MCORE-04: stdout suppression prevents protocol corruption
"""
import sys
import argparse
import logging

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="AI Hedge Fund MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default="stdio",
        help="Transport mode (default: stdio)",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="HTTP host (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="HTTP port (default: 8000)",
    )
    args = parser.parse_args()

    # Per D-11: Process-level stdout redirect for stdio mode
    # Per D-12: Only redirect in stdio mode
    # Per D-13: No modifications to existing print() calls
    if args.transport == "stdio":
        sys.stdout = sys.stderr
        logger.info("stdout redirected to stderr for stdio transport (D-11)")

    from src.mcp_server.server import mcp

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="streamable-http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
