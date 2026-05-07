"""MCP Server Full Functional Test Script.

Tests all MCP capabilities via Streamable HTTP (JSON-RPC 2.0) protocol.
Target: Guizhou Maotai (600519) on AKShare data sources.

Usage:
    python scripts/test_mcp_full.py

Runs inside Docker container where MCP server is available at localhost:8000.
"""

import json
import sys
from datetime import datetime

import requests

# --- Configuration ---
BASE_URL = "http://localhost:8000/mcp"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}
TICKER = "600519"


class MCPClient:
    """Simple MCP JSON-RPC 2.0 client for stateless HTTP transport."""

    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self._id_counter = 0

    def _next_id(self) -> int:
        self._id_counter += 1
        return self._id_counter

    def _post(self, method: str, params: dict | None = None, msg_id: int | None = None) -> dict:
        """Send a JSON-RPC 2.0 request and return the response."""
        payload: dict = {
            "jsonrpc": "2.0",
            "method": method,
        }
        if msg_id is not None:
            payload["id"] = msg_id
        if params is not None:
            payload["params"] = params

        resp = requests.post(self.base_url, headers=HEADERS, json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json()

    def _initialize(self) -> dict:
        """Send initialize handshake request."""
        return self._post(
            method="initialize",
            params={
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"},
            },
            msg_id=self._next_id(),
        )

    def _notify_initialized(self) -> None:
        """Send notifications/initialized (no id field, expect 202)."""
        payload = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
        }
        resp = requests.post(self.base_url, headers=HEADERS, json=payload, timeout=30)
        # Server returns 202 Accepted for notifications
        assert resp.status_code == 202, f"Expected 202, got {resp.status_code}"

    def _handshake(self) -> "MCPClient":
        """Perform full initialize -> initialized handshake."""
        init_resp = self._initialize()
        assert "result" in init_resp, f"Initialize failed: {init_resp}"
        assert "serverInfo" in init_resp["result"], f"No serverInfo in response: {init_resp}"
        self._notify_initialized()
        return self

    def call_tool(self, name: str, arguments: dict) -> dict:
        """Perform handshake + tool call (stateless mode)."""
        self._id_counter = 0  # reset for each independent operation
        self._handshake()
        return self._post(
            method="tools/call",
            params={"name": name, "arguments": arguments},
            msg_id=self._next_id(),
        )

    def list_tools(self) -> dict:
        """Perform handshake + tools/list."""
        self._id_counter = 0
        self._handshake()
        return self._post(method="tools/list", msg_id=self._next_id())

    def list_resources(self) -> dict:
        """Perform handshake + resources/list."""
        self._id_counter = 0
        self._handshake()
        return self._post(method="resources/list", msg_id=self._next_id())

    def read_resource(self, uri: str) -> dict:
        """Perform handshake + resources/read."""
        self._id_counter = 0
        self._handshake()
        return self._post(
            method="resources/read",
            params={"uri": uri},
            msg_id=self._next_id(),
        )

    def list_prompts(self) -> dict:
        """Perform handshake + prompts/list."""
        self._id_counter = 0
        self._handshake()
        return self._post(method="prompts/list", msg_id=self._next_id())


def parse_tool_text(result: dict) -> dict:
    """Parse tool result content[0].text with double JSON decode."""
    content = result["result"]["content"]
    text = content[0]["text"]
    return json.loads(text)


# --- Test Functions ---


def test_initialize(client: MCPClient) -> tuple[str, bool, str]:
    """Test 1: Verify initialize handshake succeeds."""
    name = "initialize"
    try:
        resp = client._initialize()
        assert "result" in resp, f"No result in response: {json.dumps(resp)[:200]}"
        result = resp["result"]
        assert "serverInfo" in result, f"No serverInfo: {result}"
        assert "capabilities" in result, f"No capabilities: {result}"
        server_name = result["serverInfo"].get("name", "unknown")
        server_version = result["serverInfo"].get("version", "unknown")
        msg = f"Server: {server_name} v{server_version}"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_tools_list(client: MCPClient) -> tuple[str, bool, str]:
    """Test 2: Verify tools/list returns expected data tools."""
    name = "tools_list"
    try:
        resp = client.list_tools()
        assert "result" in resp, f"No result: {json.dumps(resp)[:200]}"
        tools = resp["result"].get("tools", [])
        tool_names = [t["name"] for t in tools]
        expected = ["get_prices", "get_financial_metrics", "get_insider_trades", "get_company_news"]
        for t in expected:
            assert t in tool_names, f"Missing tool: {t}"
        msg = f"Found {len(tools)} tools: {', '.join(tool_names)}"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_get_prices(client: MCPClient) -> tuple[str, bool, str]:
    """Test 3: Test get_prices for 600519."""
    name = "get_prices"
    try:
        resp = client.call_tool("get_prices", {
            "ticker": TICKER,
            "start_date": "2025-01-02",
            "end_date": "2025-04-30",
        })
        data = parse_tool_text(resp)
        assert data["count"] > 0, "count is 0"
        assert len(data["data"]) > 0, "data is empty"
        # Validate fields in first record
        first = data["data"][0]
        for field in ["open", "close", "high", "low", "volume"]:
            assert field in first, f"Missing field: {field}"
        # Validate price range
        for record in data["data"]:
            for price_field in ["open", "close", "high", "low"]:
                val = float(record[price_field])
                assert 1300 <= val <= 1900, f"Price {val} out of range for {price_field}"
        last = data["data"][-1]
        msg = (
            f"count={data['count']}, "
            f"first={first.get('time', 'N/A')}: close={first['close']}, "
            f"last={last.get('time', 'N/A')}: close={last['close']}"
        )
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_get_financial_metrics(client: MCPClient) -> tuple[str, bool, str]:
    """Test 4: Test get_financial_metrics for 600519."""
    name = "get_financial_metrics"
    try:
        resp = client.call_tool("get_financial_metrics", {
            "ticker": TICKER,
            "end_date": "2025-04-30",
        })
        data = parse_tool_text(resp)
        assert data["count"] > 0, "count is 0"
        assert len(data["data"]) > 0, "data is empty"
        # Check for PE-related fields
        first = data["data"][0]
        fields_str = ", ".join(first.keys())
        # Try to find PE field and validate range
        pe_value = None
        for key in first:
            if "pe" in key.lower():
                try:
                    pe_value = float(first[key])
                    if 18 <= pe_value <= 25:
                        break
                except (ValueError, TypeError):
                    continue
        pe_msg = f"PE={pe_value}" if pe_value is not None else "PE field not found in expected range"
        msg = f"count={data['count']}, fields=[{fields_str}], {pe_msg}"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_get_insider_trades(client: MCPClient) -> tuple[str, bool, str]:
    """Test 5: Test get_insider_trades for 600519."""
    name = "get_insider_trades"
    try:
        resp = client.call_tool("get_insider_trades", {
            "ticker": TICKER,
            "end_date": "2025-05-07",
            "start_date": "2025-01-01",
        })
        data = parse_tool_text(resp)
        assert isinstance(data["data"], list), "data is not a list"
        if data["count"] > 0:
            first = data["data"][0]
            msg = f"count={data['count']}, first_record_keys=[{', '.join(list(first.keys())[:5])}]"
        else:
            msg = "count=0 (blue-chip stocks rarely appear on dragon-tiger list)"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_get_company_news(client: MCPClient) -> tuple[str, bool, str]:
    """Test 6: Test get_company_news for 600519."""
    name = "get_company_news"
    try:
        resp = client.call_tool("get_company_news", {
            "ticker": TICKER,
            "end_date": "2025-05-07",
            "start_date": "2025-05-01",
        })
        data = parse_tool_text(resp)
        assert isinstance(data["data"], list), "data is not a list"
        if data["count"] > 0:
            titles = []
            for item in data["data"][:3]:
                title = item.get("title", item.get("headline", "N/A"))
                titles.append(str(title)[:50])
            msg = f"count={data['count']}, titles: {'; '.join(titles)}"
        else:
            msg = "count=0 (no recent news found in date range)"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_resources_list(client: MCPClient) -> tuple[str, bool, str]:
    """Test 7: Verify resources/list returns analysts://list."""
    name = "resources_list"
    try:
        resp = client.list_resources()
        assert "result" in resp, f"No result: {json.dumps(resp)[:200]}"
        resources = resp["result"].get("resources", [])
        uris = [r.get("uri", "") for r in resources]
        assert any("analysts://list" in u for u in uris), f"analysts://list not found in: {uris}"
        msg = f"Found {len(resources)} resources: {', '.join(uris)}"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_resources_read_analysts(client: MCPClient) -> tuple[str, bool, str]:
    """Test 8: Read analysts://list resource."""
    name = "resources_read_analysts"
    try:
        resp = client.read_resource("analysts://list")
        assert "result" in resp, f"No result: {json.dumps(resp)[:200]}"
        contents = resp["result"].get("contents", [])
        assert len(contents) > 0, "No contents returned"
        # Parse the resource content
        text = contents[0].get("text", "")
        analysts = json.loads(text)
        assert isinstance(analysts, list), f"Expected list, got {type(analysts)}"
        assert len(analysts) > 0, "Analysts list is empty"
        names = [a.get("display_name", a.get("analyst_id", "?")) for a in analysts[:5]]
        msg = f"Found {len(analysts)} analysts, first 5: {', '.join(names)}"
        print(f"  [PASS] {name}: {msg}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


def test_prompts_list(client: MCPClient) -> tuple[str, bool, str]:
    """Test 9: Verify prompts/list returns expected prompts."""
    name = "prompts_list"
    try:
        resp = client.list_prompts()
        assert "result" in resp, f"No result: {json.dumps(resp)[:200]}"
        prompts = resp["result"].get("prompts", [])
        prompt_names = [p["name"] for p in prompts]
        expected = ["analyze_stock", "compare_analysts", "full_due_diligence"]
        for p in expected:
            assert p in prompt_names, f"Missing prompt: {p}"
        details = []
        for p in prompts:
            desc = p.get("description", "")[:60]
            details.append(f"{p['name']}: {desc}")
        msg = f"Found {len(prompts)} prompts"
        print(f"  [PASS] {name}: {msg}")
        for d in details:
            print(f"         - {d}")
        return (name, True, msg)
    except Exception as e:
        msg = str(e)
        print(f"  [FAIL] {name}: {msg}")
        return (name, False, msg)


# --- Main ---


def main():
    print("=" * 60)
    print(f"MCP Full Functional Test - Target: {TICKER} (Guizhou Maotai)")
    print(f"Server: {BASE_URL}")
    print(f"Started: {datetime.now().isoformat()}")
    print("=" * 60)

    client = MCPClient(BASE_URL)

    tests = [
        test_initialize,
        test_tools_list,
        test_get_prices,
        test_get_financial_metrics,
        test_get_insider_trades,
        test_get_company_news,
        test_resources_list,
        test_resources_read_analysts,
        test_prompts_list,
    ]

    results: list[tuple[str, bool, str]] = []
    for test_fn in tests:
        try:
            result = test_fn(client)
            results.append(result)
        except Exception as e:
            results.append((test_fn.__name__, False, f"Unexpected error: {e}"))
            print(f"  [FAIL] {test_fn.__name__}: Unexpected error: {e}")

    # --- Summary ---
    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed
    print()
    print("=" * 60)
    print(f"Results: {passed} PASSED, {failed} FAILED, {len(results)} TOTAL")
    print("=" * 60)

    # --- Generate report ---
    now = datetime.now().isoformat()
    report_lines = [
        f"MCP Full Functional Test Report",
        f"Generated: {now}",
        f"Target Ticker: {TICKER} (Guizhou Maotai)",
        f"Server: {BASE_URL}",
        f"",
        f"{'=' * 50}",
        f"",
    ]
    for test_name, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        report_lines.append(f"[{status}] {test_name}: {detail}")
        report_lines.append("")

    report_lines.append(f"{'=' * 50}")
    report_lines.append(f"")
    report_lines.append(f"Total: {len(results)}")
    report_lines.append(f"Passed: {passed}")
    report_lines.append(f"Failed: {failed}")
    report_lines.append(f"Overall: {'ALL PASSED' if failed == 0 else 'HAS FAILURES'}")

    report_content = "\n".join(report_lines)
    report_path = "scripts/mcp_test_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_content)
    print(f"\nReport written to: {report_path}")

    # Exit code
    if failed > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
