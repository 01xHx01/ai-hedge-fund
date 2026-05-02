"""Integration tests for stdio transport. Covers TRNS-01.

Uses raw subprocess pipes instead of mcp.client.stdio.stdio_client
due to Windows subprocess pipe compatibility issues with the MCP SDK client.
"""
import json
import subprocess
import sys
import threading
import time

import pytest


def _start_stdio_server():
    """Start MCP server in stdio mode, return proc."""
    proc = subprocess.Popen(
        [sys.executable, "-m", "src.mcp_server", "--transport", "stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    # Read stderr in background thread to prevent pipe blocking
    def _read_stderr():
        for _ in proc.stderr:
            pass  # Discard log output
    t = threading.Thread(target=_read_stderr, daemon=True)
    t.start()

    # Wait for subprocess to be ready
    time.sleep(3)

    return proc


def _jsonrpc_request(proc, method, params=None, request_id=1):
    """Send a JSON-RPC request and read the response."""
    req = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
        "params": params or {},
    }
    proc.stdin.write((json.dumps(req) + chr(10)).encode())
    proc.stdin.flush()

    # Read response line (with retry for slow subprocess)
    for _ in range(10):
        line = proc.stdout.readline()
        if line.strip():
            return json.loads(line.decode())
        time.sleep(0.5)

    raise TimeoutError(f"No response for {method} request")


class TestStdioTransport:
    """TRNS-01: stdio transport works for local MCP client connections."""

    @pytest.fixture(autouse=True)
    def _server(self):
        """Start/stop stdio server for each test."""
        proc = _start_stdio_server()
        # Send initialize
        _jsonrpc_request(proc, "initialize", {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1.0"},
        }, request_id=1)
        # Send initialized notification
        notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        proc.stdin.write((notif + chr(10)).encode())
        proc.stdin.flush()
        time.sleep(0.5)
        self.proc = proc
        self._next_id = 2
        yield
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass

    def _jsonrpc_request(self, proc, method, params=None, request_id=None):
        if request_id is None:
            request_id = self._next_id
            self._next_id += 1
        return _jsonrpc_request(proc, method, params, request_id)

    def test_list_tools_via_stdio(self):
        """stdio client connects and lists all 9 tools."""
        result = self._jsonrpc_request(self.proc, "tools/list")
        tools = result["result"]["tools"]
        tool_names = [t["name"] for t in tools]
        assert len(tool_names) >= 9
        assert "run_analyst" in tool_names
        assert "run_hedge_fund" in tool_names

    def test_list_resources_via_stdio(self):
        """stdio client lists analyst and health resources."""
        result = self._jsonrpc_request(self.proc, "resources/list")
        resources = result["result"]["resources"]
        resource_uris = [r["uri"] for r in resources]
        assert "analysts://list" in resource_uris
        assert "health://status" in resource_uris

    def test_list_prompts_via_stdio(self):
        """stdio client lists workflow prompts."""
        result = self._jsonrpc_request(self.proc, "prompts/list")
        prompts = result["result"]["prompts"]
        prompt_names = [p["name"] for p in prompts]
        assert "analyze_stock" in prompt_names
        assert "compare_analysts" in prompt_names
        assert "full_due_diligence" in prompt_names
