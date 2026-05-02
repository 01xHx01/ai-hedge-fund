"""MCP server entry point.

Supports:
  - stdio transport: python -m src.mcp_server
  - HTTP transport:  python -m src.mcp_server --transport http

Per D-11: Logging and print() redirect to stderr in stdio mode
Per D-12: Only redirect in stdio mode, not HTTP
Per D-13: No modifications to existing print() calls
Per MCORE-04: stdout suppression prevents protocol corruption
"""
import sys
import argparse
import logging
import builtins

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

    # Per D-11: Redirect logging and print() to stderr in stdio mode
    # Per D-12: Only redirect in stdio mode
    # Per D-13: No modifications to existing print() calls
    # Per MCORE-04: Keep sys.stdout.buffer intact for MCP protocol
    # NOTE: We cannot do sys.stdout = sys.stderr because the MCP SDK
    # writes protocol messages to sys.stdout.buffer. Redirecting sys.stdout
    # would redirect protocol output to stderr, breaking the transport.
    # Instead, we redirect logging handlers and builtins.print to stderr.
    if args.transport == "stdio":
        _original_print = builtins.print

        def _redirected_print(*args, **kwargs):
            kwargs.setdefault("file", sys.stderr)
            _original_print(*args, **kwargs)

        builtins.print = _redirected_print

        # Configure root logger to write to stderr
        logging.basicConfig(
            level=logging.INFO,
            stream=sys.stderr,
            force=True,
        )
        logger.info("stdout redirect active for stdio transport (D-11)")

    from src.mcp_server.server import mcp

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="streamable-http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
