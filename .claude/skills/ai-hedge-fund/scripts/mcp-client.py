#!/usr/bin/env python3
"""AI Hedge Fund MCP HTTP JSON-RPC 2.0 客户端脚本。

通过 Streamable HTTP 协议与 MCP 服务器通信。
服务器配置 stateless_http=True，无需 session 管理，每次请求独立。

用法:
  python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call <tool_name> '<json_args>'
  python .claude/skills/ai-hedge-fund/scripts/mcp-client.py resource <uri>
  python .claude/skills/ai-hedge-fund/scripts/mcp-client.py health
  python .claude/skills/ai-hedge-fund/scripts/mcp-client.py check-env
"""

import json
import os
import sys
import urllib.request
import urllib.error

# MCP 服务器地址
MCP_URL = "http://localhost:8000/mcp"

# 默认超时（秒）：数据/分析工具 30 秒，回测通过 --timeout 参数覆盖
DEFAULT_TIMEOUT = 30
BACKTEST_TIMEOUT = 120

# JSON-RPC 请求 ID 计数器
_rpc_id = 0


def _next_id() -> int:
    """生成下一个 JSON-RPC 请求 ID。"""
    global _rpc_id
    _rpc_id += 1
    return _rpc_id


def _send_request(method: str, params: dict, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """发送 JSON-RPC 2.0 请求到 MCP 服务器。

    Args:
        method: JSON-RPC 方法名（如 "tools/call", "resources/read"）
        params: 方法参数字典
        timeout: HTTP 请求超时秒数

    Returns:
        JSON-RPC 响应的 result 字段内容

    Raises:
        SystemExit: 连接失败、HTTP 错误或 JSON-RPC 错误时退出
    """
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": _next_id(),
        "method": method,
        "params": params,
    }).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }

    req = urllib.request.Request(MCP_URL, data=payload, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.URLError as e:
        print(f"[错误] MCP 服务器未启动或连接失败: {e}", file=sys.stderr)
        print("请先运行: poetry run python src/mcp_server/__main__.py --transport http", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[错误] 请求失败: {e}", file=sys.stderr)
        sys.exit(1)

    # 解析响应：服务器配置了 json_response=True，通常返回 JSON
    try:
        response = json.loads(body)
    except json.JSONDecodeError:
        # 尝试 SSE 格式解析（兼容性回退）
        response = _parse_sse_response(body)

    # 检查 JSON-RPC 错误
    if "error" in response:
        err = response["error"]
        msg = err.get("message", str(err))
        print(f"[JSON-RPC 错误] {msg}", file=sys.stderr)
        sys.exit(1)

    return response.get("result", response)


def _parse_sse_response(body: str) -> dict:
    """从 SSE 格式的响应体中提取 JSON 数据。

    Args:
        body: SSE 格式的响应文本

    Returns:
        解析后的 JSON 数据
    """
    for line in body.split("\n"):
        line = line.strip()
        if line.startswith("data:"):
            data_str = line[len("data:"):].strip()
            try:
                return json.loads(data_str)
            except json.JSONDecodeError:
                continue
    return {"error": "无法解析 SSE 响应", "raw": body}


def cmd_call(args: list[str]) -> None:
    """调用 MCP tool。

    用法: call <tool_name> '<json_args>'
    示例: call get_prices '{"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-12-31"}'
    """
    if len(args) < 2:
        print("用法: call <tool_name> '<json_args>'", file=sys.stderr)
        sys.exit(1)

    tool_name = args[0]
    try:
        tool_args = json.loads(args[1])
    except json.JSONDecodeError as e:
        print(f"[错误] JSON 参数解析失败: {e}", file=sys.stderr)
        sys.exit(1)

    # 回测操作使用更长超时
    timeout = BACKTEST_TIMEOUT if tool_name == "run_backtest" else DEFAULT_TIMEOUT

    params = {"name": tool_name, "arguments": tool_args}
    result = _send_request("tools/call", params, timeout=timeout)

    # tools/call 返回结果在 content 数组中
    if isinstance(result, dict) and "content" in result:
        for item in result["content"]:
            if item.get("type") == "text":
                try:
                    parsed = json.loads(item["text"])
                    print(json.dumps(parsed, ensure_ascii=False, indent=2))
                except json.JSONDecodeError:
                    print(item["text"])
                return
        # 没有文本内容，打印整个 result
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_resource(args: list[str]) -> None:
    """读取 MCP resource。

    用法: resource <uri>
    示例: resource analysts://list
    """
    if len(args) < 1:
        print("用法: resource <uri>", file=sys.stderr)
        sys.exit(1)

    uri = args[0]
    params = {"uri": uri}
    result = _send_request("resources/read", params)

    # resources/read 返回内容在 contents 数组中
    if isinstance(result, dict) and "contents" in result:
        for item in result["contents"]:
            # 每个 content 项可能包含 text 或 blob 字段
            if "text" in item:
                try:
                    parsed = json.loads(item["text"])
                    print(json.dumps(parsed, ensure_ascii=False, indent=2))
                except json.JSONDecodeError:
                    print(item["text"])
            else:
                print(json.dumps(item, ensure_ascii=False, indent=2))
        return

    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_health(args: list[str]) -> None:
    """检查 MCP 服务器健康状态。

    先检查 HTTP 连接，再读取 health://status 资源。
    """
    # 第一步：检查 HTTP 连接
    try:
        req = urllib.request.Request(MCP_URL, method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            http_ok = resp.status == 200 or resp.status == 405  # 405=Method Not Allowed 也是正常的
    except urllib.error.URLError:
        print("[状态] MCP 服务器未启动")
        print("启动命令: poetry run python src/mcp_server/__main__.py --transport http")
        sys.exit(1)
    except Exception as e:
        print(f"[状态] 连接检查失败: {e}")
        sys.exit(1)

    # 第二步：读取 health://status 资源
    print("[状态] MCP 服务器已连接")
    params = {"uri": "health://status"}
    result = _send_request("resources/read", params, timeout=10)

    if isinstance(result, dict) and "contents" in result:
        for item in result["contents"]:
            if "text" in item:
                try:
                    health = json.loads(item["text"])
                    print(json.dumps(health, ensure_ascii=False, indent=2))
                except json.JSONDecodeError:
                    print(item["text"])
            else:
                print(json.dumps(item, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_check_env(args: list[str]) -> None:
    """检查 .env 文件中的 API key 配置状态。

    读取项目根目录的 .env 文件，检查关键 API key 是否配置。
    """
    # 查找项目根目录（向上查找包含 pyproject.toml 的目录）
    project_root = os.getcwd()
    while not os.path.exists(os.path.join(project_root, "pyproject.toml")):
        parent = os.path.dirname(project_root)
        if parent == project_root:
            break
        project_root = parent

    env_path = os.path.join(project_root, ".env")

    # 关键 API key 检查列表
    # LLM 调用需要至少一个 LLM API key
    llm_keys = [
        ("OPENAI_API_KEY", "OpenAI GPT 系列"),
        ("ANTHROPIC_API_KEY", "Anthropic Claude 系列"),
        ("GOOGLE_API_KEY", "Google Gemini 系列"),
        ("DEEPSEEK_API_KEY", "DeepSeek 系列"),
        ("GROQ_API_KEY", "Groq 快速推理"),
        ("XAI_API_KEY", "xAI Grok 系列"),
    ]

    # 金融数据 API key（新版使用 AKShare，但保留兼容性检查）
    data_keys = [
        ("FINANCIAL_DATASETS_API_KEY", "Financial Datasets API"),
    ]

    print("=" * 50)
    print("AI Hedge Fund MCP 服务器 - 配置检查")
    print("=" * 50)

    # 检查 .env 文件是否存在
    if os.path.exists(env_path):
        print(f"\n[.env 文件] 已找到: {env_path}")
    else:
        print(f"\n[.env 文件] 未找到: {env_path}")
        print("  提示: 复制 .env.example 创建 .env 文件")
        # 继续检查环境变量（可能通过其他方式设置）

    # 从 .env 文件和环境变量读取配置
    env_config = {}
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    env_config[key.strip()] = value.strip().strip("'\"")

    # 检查 LLM API keys
    print("\n[LLM API Keys] (至少需要配置一个)")
    llm_configured = False
    for key, description in llm_keys:
        value = os.environ.get(key, env_config.get(key, ""))
        if value and value not in ("", "your-api-key-here", "sk-xxx"):
            masked = value[:8] + "..." + value[-4:] if len(value) > 12 else "***已配置***"
            print(f"  [OK] {key} ({description}): {masked}")
            llm_configured = True
        else:
            print(f"  [--] {key} ({description}): 未配置")

    if not llm_configured:
        print("\n  [警告] 未配置任何 LLM API Key！分析师工具将无法工作。")
        print("  请在 .env 文件中设置 OPENAI_API_KEY 或其他 LLM key。")
    else:
        print("\n  [OK] LLM API Key 已配置，分析师工具可正常使用。")

    # 检查金融数据 API key
    print("\n[金融数据 API Keys]")
    for key, description in data_keys:
        value = os.environ.get(key, env_config.get(key, ""))
        if value and value not in ("", "your-api-key-here"):
            masked = value[:8] + "..." + value[-4:] if len(value) > 12 else "***已配置***"
            print(f"  [OK] {key} ({description}): {masked}")
        else:
            print(f"  [--] {key} ({description}): 未配置（新版已使用 AKShare，非必须）")

    print("\n" + "=" * 50)

    # 返回状态码：0=配置正常，1=缺少关键配置
    if not llm_configured:
        print("[结果] 配置不完整：缺少 LLM API Key")
        sys.exit(1)
    else:
        print("[结果] 基本配置完整")


# 子命令路由
COMMANDS = {
    "call": cmd_call,
    "resource": cmd_resource,
    "health": cmd_health,
    "check-env": cmd_check_env,
}


def main():
    """主入口：解析命令行参数并路由到对应子命令。"""
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        print("\n可用子命令:")
        for name, func in COMMANDS.items():
            doc_first_line = func.__doc__.strip().split("\n")[0] if func.__doc__ else ""
            print(f"  {name:12s} {doc_first_line}")
        sys.exit(0 if len(sys.argv) >= 2 else 1)

    command = sys.argv[1]
    if command not in COMMANDS:
        print(f"未知子命令: {command}", file=sys.stderr)
        print(f"可用子命令: {', '.join(COMMANDS.keys())}", file=sys.stderr)
        sys.exit(1)

    COMMANDS[command](sys.argv[2:])


if __name__ == "__main__":
    main()
