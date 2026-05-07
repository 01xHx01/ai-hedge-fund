# Quick Task: 测试 MCP 服务器完整功能（茅台 600519） - Research

**Researched:** 2026-05-07
**Domain:** MCP Streamable HTTP 协议测试 + AKShare 数据验证
**Confidence:** HIGH

## Summary

MCP 服务器 (v1.27.0 SDK) 以 `stateless_http=True, json_response=True` 模式运行在 `localhost:8000/mcp`。Streamable HTTP 传输使用标准 JSON-RPC 2.0 over HTTP POST。测试需要三步握手：initialize -> notifications/initialized -> 业务调用。本项目的 FastMCP 配置为 stateless 模式，每次 POST 是独立请求，Mcp-Session-Id 由服务端可选返回。

AKShare 数据源（东方财富主 + 腾讯备用）已集成到 `src/tools/api.py`，4 个数据工具（get_prices, get_financial_metrics, get_insider_trades, get_company_news）已注册。茅台 600519 作为沪深主板蓝筹股，数据覆盖完整度高。

**Primary recommendation:** 使用 curl 直接发送 JSON-RPC 请求测试全部 5 类 MCP 操作，配合 Python 脚本解析响应并验证数据合理性。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- 全部功能：4 个数据工具 + 资源发现（analysts://list）+ 提示词发现
- 使用贵州茅台 (600519) 作为测试标的
- 数据完整性验证：数据非空、字段完整、数值合理（PE>0, 价格>0）、无报错
- 不需要与外部数据源交叉验证
- Docker + MCP API：在 Docker 容器内通过 MCP HTTP API 测试
- 模拟真实使用场景

### Claude's Discretion
- 测试脚本的具体实现方式、报告格式

### Deferred Ideas (OUT OF SCOPE)
- 无
</user_constraints>

## MCP Streamable HTTP 协议细节

### 端点

服务器 MCP 端点为 `http://localhost:8000/mcp`（由 `src/mcp_server/server.py` 中 Starlette `Mount("/mcp")` 挂载）。

### JSON-RPC 2.0 消息格式

所有请求都是 HTTP POST 到 `/mcp`，Content-Type 为 `application/json`。

**Headers 必须：**
```
Content-Type: application/json
Accept: application/json, text/event-stream
```

### 步骤 1: Initialize

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-03-26",
    "capabilities": {},
    "clientInfo": {
      "name": "test-client",
      "version": "1.0.0"
    }
  }
}
```

响应包含服务端 capabilities 和可选的 `Mcp-Session-Id` header。本项目使用 `stateless_http=True`，session ID 可能不返回或不强制。

### 步骤 2: notifications/initialized

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/initialized"
}
```

这是一个 notification（无 id 字段）。服务端返回 HTTP 202 Accepted 无 body。

### 步骤 3: 业务调用

#### tools/list

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list"
}
```

#### tools/call（以 get_prices 为例）

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "get_prices",
    "arguments": {
      "ticker": "600519",
      "start_date": "2025-01-02",
      "end_date": "2025-04-30"
    }
  }
}
```

响应格式（json_response=True 模式）：
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"data\": [...], \"count\": N, \"ticker\": \"600519\"}"
      }
    ]
  }
}
```

**注意：** `json_response=True` 模式下，tool 返回的 typed result 被 FastMCP 序列化为 `content[0].text` 字符串，需要二次 JSON 解析。

#### resources/list

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "resources/list"
}
```

#### resources/read

```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "method": "resources/read",
  "params": {
    "uri": "analysts://list"
  }
}
```

#### prompts/list

```json
{
  "jsonrpc": "2.0",
  "id": 6,
  "method": "prompts/list"
}
```

## MCP 服务器已注册能力清单

### Tools（8 个）

| Tool | 来源模块 | 需要 LLM | 说明 |
|------|----------|----------|------|
| get_prices | tools/data.py | No | 历史行情（前复权日 K 线） |
| get_financial_metrics | tools/data.py | No | 财务指标（PE/PB/ROE 等） |
| get_insider_trades | tools/data.py | No | 龙虎榜数据 |
| get_company_news | tools/data.py | No | 个股新闻 |
| run_analyst | tools/analysts.py | Yes | 单分析师信号 |
| run_hedge_fund | tools/analysts.py | Yes | 全管道分析 |
| run_risk_management | tools/risk_portfolio.py | Yes | 风险管理 |
| run_portfolio_management | tools/risk_portfolio.py | Yes | 组合管理 |

**测试策略：** 仅测试 4 个数据工具（不需要 LLM API key），其余 4 个工具需要有效 LLM API key，不在本次测试范围。

### Resources（3 个）

| Resource URI | 说明 |
|-------------|------|
| analyst://{analyst_id} | 单分析师详情 |
| analysts://list | 全部 19 个分析师列表 |
| health://status | 服务器健康状态 |

### Prompts（3 个）

| Prompt Name | 参数 |
|-------------|------|
| analyze_stock | ticker, analysts, model_provider, model_name |
| compare_analysts | ticker, analysts, model_provider |
| full_due_diligence | tickers, model_provider, model_name |

## AKShare 数据验证基准（茅台 600519）

以下数据用于验证测试结果的合理性 [VERIFIED: WebSearch 多源交叉]：

| 指标 | 合理范围 | 说明 |
|------|----------|------|
| 股价 | 1300 ~ 1900 CNY | 2025 年区间，当前约 1500 附近 |
| PE (TTM) | 18 ~ 25 | 当前约 19-21 倍，近 5 年低位 |
| PB | 6 ~ 9 | 高 ROE 溢价 |
| 市值 | 1.5 ~ 2.2 万亿 CNY | A 股市值最大消费股 |
| 毛利率 | 89 ~ 92% | 白酒行业顶级 |
| 净利率 | 48 ~ 52% | 极高盈利能力 |
| ROE | 30 ~ 38% | 行业标杆 |
| 成交量 | > 0（东方财富源） | 腾讯备用源成交量为 0 |

### 数据源注意事项

1. **get_prices**: 东方财富 `stock_zh_a_hist` 返回成交量乘以 100（`volume=int(row["成交量"]) * 100`），这是 AKShare 接口的单位惯例（手 -> 股）。
2. **get_financial_metrics**: 来源1（雪球 `stock_individual_spot_xq`）返回实时估值；来源2（同花顺 `stock_financial_abstract_ths`）返回历史报表摘要。两者字段不同。
3. **get_insider_trades**: 龙虎榜数据依赖上榜日期范围，茅台作为大盘蓝筹不经常上龙虎榜，可能返回空列表（这是正常结果）。
4. **get_company_news**: `stock_news_em` 仅返回最近约 100 条新闻，日期过滤可能导致结果为空（如果 start_date 设得太早）。

## Common Pitfalls

### Pitfall 1: Stateless 模式每次请求独立
**What:** `stateless_http=True` 意味着每次 POST 是独立请求，不需要维持 Mcp-Session-Id。
**How to handle:** 测试脚本中每次请求可以独立发送 initialize + 业务调用，或保持 session header 一致。

### Pitfall 2: content[0].text 是字符串需二次解析
**What:** `json_response=True` 模式下 tool 返回值被包装在 `{"content": [{"type": "text", "text": "...JSON string..."}]}` 中。
**How to handle:** 测试脚本需要 `json.loads(result["result"]["content"][0]["text"])` 二次解析。

### Pitfall 3: 龙虎榜可能为空
**What:** 600519 作为蓝筹大盘股不常上龙虎榜，`get_insider_trades` 返回空列表是正常结果。
**How to handle:** 测试断言应为"返回有效结构（data 字段为列表）"而非"data 非空"。

### Pitfall 4: 新闻日期过滤可能过滤掉全部
**What:** AKShare `stock_news_em` 仅返回最近 ~100 条新闻。如果 end_date 设为较早日期，结果可能为空。
**How to handle:** 使用近期日期（如最近 7 天），或接受空结果为合法。

### Pitfall 5: Initialize 必须在 tools/call 之前
**What:** MCP 协议要求 initialize -> notifications/initialized -> 业务调用 的严格顺序。
**How to handle:** 测试脚本必须先发送 initialize 并收到成功响应，再发送 initialized notification，最后发送业务请求。

## 测试执行 curl 示例

```bash
# 1. Initialize
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"1.0.0"}}}'

# 2. notifications/initialized (expect 202)
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","method":"notifications/initialized"}'

# 3. tools/list
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'

# 4. tools/call: get_prices
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_prices","arguments":{"ticker":"600519","start_date":"2025-01-02","end_date":"2025-04-30"}}}'

# 5. resources/read: analysts://list
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":4,"method":"resources/read","params":{"uri":"analysts://list"}}'

# 6. prompts/list
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":5,"method":"prompts/list"}'
```

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | MCP 容器已运行在 localhost:8000 | CONTEXT.md | 测试无法执行 |
| A2 | AKShare 数据源可达（东方财富/腾讯） | CONTEXT.md | 数据工具返回空 |
| A3 | stateless_http 模式下不需要 Mcp-Session-Id | 协议分析 | 请求被拒绝（需加 header） |

## Sources

### Primary (HIGH confidence)
- [CITED: modelcontextprotocol.io/specification/2025-03-26/basic/transports] - Streamable HTTP 传输协议规范
- [CITED: modelcontextprotocol.io/specification/2025-03-26/basic/lifecycle] - MCP 生命周期（initialize 握手）
- [VERIFIED: 代码审查] - src/mcp_server/server.py, tools/data.py, resources/analysts.py, prompts/templates.py
- [VERIFIED: pip show mcp] - MCP SDK 版本 1.27.0

### Secondary (MEDIUM confidence)
- [VERIFIED: WebSearch 多源交叉] - 茅台 600519 估值数据（理杏仁、亿牛网、价值大师）

## Metadata

**Confidence breakdown:**
- MCP 协议格式: HIGH - 官方规范验证
- 服务器注册能力: HIGH - 代码审查验证
- 数据验证基准: MEDIUM - 网络数据交叉验证
- AKShare 已知问题: HIGH - 代码审查验证

**Research date:** 2026-05-07
**Valid until:** 2026-06-07
