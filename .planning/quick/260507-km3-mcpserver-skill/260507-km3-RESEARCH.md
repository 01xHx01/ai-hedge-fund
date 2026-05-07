# Quick Task 260507-km3: MCP Server Skill 设计 - Research

**Researched:** 2026-05-07
**Domain:** Claude Code Skill 文件格式 + MCP HTTP 客户端调用
**Confidence:** HIGH

## Summary

为 AI Hedge Fund MCP 服务器设计一个 Claude Code skill，使用户能通过 `/ai-hedge-fund` slash command 在 Claude Code 中调用服务器的完整分析能力。Claude Code skill 使用 `.claude/skills/<name>/SKILL.md` 格式，支持 YAML frontmatter 配置（description、allowed-tools、arguments 等）和 Markdown 指令内容。Skill 可以通过 `allowed-tools: Bash(curl *)` 授权使用 curl 调用 MCP 服务器的 Streamable HTTP 端点（`http://localhost:8000/mcp`），使用 JSON-RPC 2.0 协议。结合 `` !`command` `` 动态上下文注入，skill 可以在加载时检查服务器健康状态和分析师列表。

**Primary recommendation:** 创建 `.claude/skills/ai-hedge-fund/SKILL.md`，使用 `disable-model-invocation: true`（手动触发），通过 Bash+curl 调用 MCP HTTP 端点，支持子命令路由（analyze、backtest、analysts 等），并包含辅助脚本简化 JSON-RPC 调用。

## User Constraints (from CONTEXT.md)

### Locked Decisions
- 设计为 Claude Code skill，用户通过 `/ai-hedge-fund` slash command 使用
- 完整管道：覆盖全部 9 个 MCP 工具 + 资源查询 + Prompt 模板
- 通过 MCP HTTP 协议与服务器交互（http://localhost:8000/mcp）
- 从 .env 文件读取 FINANCIAL_DATASETS_API_KEY
- skill 所有指令和说明使用中文
- skill 启动时检查 API key 配置

### Claude's Discretion
- skill 的具体文件结构和命令参数设计
- 错误处理和提示信息的措辞
- 是否需要子命令来分组不同功能

### Deferred Ideas (OUT OF SCOPE)
- 无

## 核心发现

### 1. Claude Code Skill 格式 [VERIFIED: code.claude.com/docs/en/skills]

每个 skill 是一个目录，包含必需的 `SKILL.md` 文件：

```
.claude/skills/ai-hedge-fund/
├── SKILL.md           # 主指令文件（必需）
├── scripts/           # 辅助脚本（可选）
│   └── mcp-call.sh    # MCP JSON-RPC 调用封装
└── reference.md       # 详细 API 参考（可选）
```

**SKILL.md 格式：**
```yaml
---
name: ai-hedge-fund
description: AI 对冲基金股票分析工具。通过 MCP 服务器调用多智能体分析管道。
  Use when 用户要求分析股票、运行回测、查看分析师信号、或提到"对冲基金"、"股票分析"。
argument-hint: [子命令] [股票代码]
disable-model-invocation: true
allowed-tools: Bash(curl *) Bash(python *)
---
```

**关键 frontmatter 字段：**

| 字段 | 用途 | 本 skill 设置 |
|------|------|--------------|
| `name` | 显示名称 | `ai-hedge-fund` |
| `description` | 自动触发条件描述 | 包含中文触发词 |
| `disable-model-invocation` | 禁止自动触发 | `true`（手动 `/ai-hedge-fund`） |
| `allowed-tools` | 免确认工具 | `Bash(curl *)` `Bash(python *)` |
| `argument-hint` | 自动补全提示 | `[子命令] [股票代码]` |
| `arguments` | 命名参数 | 可选 |

### 2. Skill 调用 MCP 服务器的方式 [VERIFIED: code.claude.com/docs/en/skills + WebSearch]

**确认可行：** Claude Code skill 通过 `allowed-tools: Bash(curl *)` 授权后，可使用 curl 调用任何 HTTP 端点，包括 MCP Streamable HTTP 服务器。

**MCP Streamable HTTP 协议（JSON-RPC 2.0）：**

调用 MCP tool 的 curl 命令格式：

```bash
# 初始化会话
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"claude-code-skill","version":"1.0"}}}'

# 调用 tool
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"run_hedge_fund","arguments":{"tickers":["600519"]}}}'
```

**注意：** MCP Streamable HTTP 可能需要先 initialize，然后在同一个 session 中调用 tools。skill 应使用辅助脚本来管理 session。

### 3. 动态上下文注入 [VERIFIED: code.claude.com/docs/en/skills]

Skill 支持在加载时执行 shell 命令并将输出注入到 prompt 中：

```markdown
## 服务器状态检查

!`curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/mcp 2>/dev/null || echo "offline"`
```

这可用于：
- 检查 MCP 服务器是否在线
- 获取当前分析师列表
- 验证 API key 配置状态

### 4. Skill 内容生命周期 [CITED: code.claude.com/docs/en/skills]

- Skill 被调用后，其内容作为单条消息进入对话，在会话期间一直保留
- 自动压缩时，最近调用的 skill 保留前 5,000 tokens
- 多个 skill 共享 25,000 tokens 的压缩后预算
- **结论：** 保持 SKILL.md 精简（<500 行），将详细参考移到独立文件

### 5. 子命令设计建议 [ASSUMED]

基于 MCP 服务器的工具集，建议以下子命令路由：

| 子命令 | 对应 MCP 操作 | 示例 |
|--------|--------------|------|
| (无参数/股票代码) | `run_hedge_fund` 完整管道 | `/ai-hedge-fund 600519` |
| `analyze` | 单分析师分析 | `/ai-hedge-fund analyze warren_buffett 600519` |
| `backtest` | 回测 | `/ai-hedge-fund backtest 600519 2024-01-01 2024-12-31` |
| `data` | 获取价格/财务数据 | `/ai-hedge-fund data prices 600519` |
| `analysts` | 查看分析师列表 | `/ai-hedge-fund analysts` |
| `risk` | 风险评估 | `/ai-hedge-fund risk 600519` |
| `portfolio` | 组合决策 | `/ai-hedge-fund portfolio 600519` |
| `health` | 服务器健康检查 | `/ai-hedge-fund health` |

## MCP 服务器工具清单

以下是 skill 需要覆盖的全部 MCP 工具接口（从源码确认）：

### Tools（9 个）

| 工具 | 参数 | 超时 |
|------|------|------|
| `get_prices` | ticker, start_date, end_date | 300s |
| `get_financial_metrics` | ticker, end_date, period?, limit? | 300s |
| `get_insider_trades` | ticker, end_date, start_date?, limit? | 300s |
| `get_company_news` | ticker, end_date, start_date?, limit? | 300s |
| `run_analyst` | analyst_id, ticker, start_date?, end_date?, model_provider?, model_name? | 300s |
| `run_hedge_fund` | tickers, start_date?, end_date?, portfolio?, analysts?, model_provider?, model_name?, show_reasoning? | 300s |
| `run_risk_management` | tickers, start_date?, end_date?, portfolio?, model_provider?, model_name? | 300s |
| `run_portfolio_management` | tickers, start_date?, end_date?, portfolio?, analyst_signals?, risk_analysis?, model_provider?, model_name? | 300s |
| `run_backtest` | tickers, start_date, end_date, initial_capital?, margin_requirement?, analysts?, model_provider?, model_name? | 600s |

### Resources（3 个）

| URI | 内容 |
|-----|------|
| `analyst://{analyst_id}` | 单个分析师详情 + 统计 |
| `analysts://list` | 全部 19 个分析师列表 |
| `health://status` | 服务器健康状态 |

### Prompts（3 个模板）

| Prompt | 用途 |
|--------|------|
| `analyze_stock` | 单股分析工作流 |
| `compare_analysts` | 多分析师对比 |
| `full_due_diligence` | 完整尽调管道 |

## 辅助脚本方案

为简化 JSON-RPC 调用，建议创建一个 Python 辅助脚本 `${CLAUDE_SKILL_DIR}/scripts/mcp-client.py`，封装 MCP HTTP 客户端逻辑：

**核心功能：**
- 管理 MCP session（initialize + tool call）
- 封装 JSON-RPC 2.0 请求格式
- 处理 SSE 流式响应（解析 JSON）
- 统一错误处理

**为什么用 Python 而不是纯 curl：**
1. MCP Streamable HTTP 可能需要 session 管理
2. SSE 响应解析在 bash 中困难
3. 项目已有 `mcp[cli]>=1.25,<2` 依赖，可使用 MCP Python SDK 的客户端功能
4. Python 可以直接 `import` 项目的 `mcp` 包作为客户端

## 常见陷阱

### 1. MCP Session 管理
**问题：** MCP Streamable HTTP 的 stateless_http=True 模式下，每次请求是否需要 initialize
**方案：** 创建辅助脚本封装完整的 client 生命周期

### 2. curl 权限审批
**问题：** Claude Code 对 Bash 工具有安全扫描，`curl` 命令可能被拦截
**方案：** 在 `allowed-tools` 中精确声明 `Bash(curl *)` 和 `Bash(python *)`

### 3. 中文描述截断
**问题：** Skill description + when_to_use 合计上限 1,536 字符，中文字符消耗更多 token
**方案：** description 简洁，详细内容放在 SKILL.md 正文中

### 4. Skill 体量控制
**问题：** SKILL.md 加载后在会话期间一直占用 context
**方案：** 主 SKILL.md < 200 行，只包含子命令路由和核心参数；详细参考移到 reference.md

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | MCP Streamable HTTP 端点可通过 curl/Python 直接调用 JSON-RPC | Skill 调用方式 | 需要验证 session 生命周期 |
| A2 | 子命令路由是最佳 UX 设计 | 子命令设计 | 可能简单的参数解析就够 |
| A3 | MCP Python SDK 可作为客户端使用 | 辅助脚本方案 | 需确认 SDK 版本支持客户端模式 |

## Sources

### Primary (HIGH confidence)
- [code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills) - Skill 文件格式、frontmatter、allowed-tools、动态注入
- 项目源码 `src/mcp_server/tools/`、`src/mcp_server/server.py` - MCP 工具接口确认

### Secondary (MEDIUM confidence)
- [Reddit: PullMD - bash skill calling wget/curl](https://www.reddit.com/r/ClaudeAI/comments/1sxzlh6/pullmd_gave_claude_code_an_mcp_server_so_it_stops/) - Skill + curl 可行性确认
- [Hacker News: I still prefer MCP over skills](https://news.ycombinator.com/item?id=47712718) - curl 调用 HTTP 端点模式
- [GitHub Gist: Claude Code Skills Structure and Usage Guide](https://gist.github.com/mellanon/50816550ecb5f3b239aa77eef7b8ed8d) - 激活率统计、最佳实践

## Metadata

**Confidence breakdown:**
- Skill 格式和配置: HIGH - 官方文档验证
- MCP HTTP 调用可行性: HIGH - 社区验证 + 协议标准
- 子命令设计: MEDIUM - 基于经验的推荐，需用户确认
- 辅助脚本方案: MEDIUM - 依赖 MCP SDK 客户端能力确认

**Research date:** 2026-05-07
**Valid until:** 2026-06-07
