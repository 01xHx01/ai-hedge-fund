# Quick Task 260507-km3: 为这个mcpserver 的使用设计skill - Context

**Gathered:** 2026-05-07
**Status:** Ready for planning

<domain>
## Task Boundary

为 AI Hedge Fund MCP 服务器设计一个 Claude Code skill，让 Claude Code 用户能通过 `/ai-hedge-fund` slash command 调用服务器的完整分析能力。

</domain>

<decisions>
## Implementation Decisions

### 目标用户和用途
- 设计为 Claude Code skill（OpenClaw 使用），不是外部 MCP 客户端配置指南
- 用户通过 `/ai-hedge-fund` slash command 在 Claude Code 中直接使用

### 功能范围
- 完整管道：覆盖全部 MCP 工具
  - 数据获取（4个）：get_prices, get_financial_metrics, get_insider_trades, get_company_news
  - 分析师工具（2个）：run_analyst, run_hedge_fund
  - 风险/组合管理（2个）：run_risk_management, run_portfolio_management
  - 回测（1个）：run_backtest
  - 资源查询：analyst://{id}, analysts://list, health://status
  - Prompt 模板：analyze_stock, compare_analysts, full_due_diligence

### 交互方式
- 通过 MCP HTTP 协议与服务器交互（需要先启动服务器）
- 服务器地址：http://localhost:8000/mcp
- skill 指导用户先启动服务器，然后通过 HTTP 调用

### API Key 处理
- 从 .env 文件读取 FINANCIAL_DATASETS_API_KEY
- skill 启动时检查 API key 配置，未配置则提示用户

### 语言
- skill 所有指令和说明使用中文
- 代码注释也使用中文

### Claude's Discretion
- skill 的具体文件结构和命令参数设计
- 错误处理和提示信息的措辞
- 是否需要子命令来分组不同功能（如 /ai-hedge-fund analyze, /ai-hedge-fund backtest 等）

</decisions>

<specifics>
## Specific Ideas

- MCP 服务器支持 Streamable HTTP transport，地址为 http://localhost:8000/mcp
- 19 个分析师可通过 analysts://list 资源发现
- run_hedge_fund 是核心工具，一次调用完成全部管道（分析师并行→风险管理→组合决策）
- 回测超时 600s，其他工具超时 300s

</specifics>

<canonical_refs>
## Canonical References

- MCP 服务器源码：src/mcp_server/
- 工具注册：src/mcp_server/tools/（data.py, analysts.py, risk_portfolio.py, backtest.py）
- 资源定义：src/mcp_server/resources/（analysts.py, health.py）
- Prompt 模板：src/mcp_server/prompts/templates.py
- 模型定义：src/mcp_server/models.py
- 服务器入口：src/mcp_server/__main__.py
- 项目说明：CLAUDE.md

</canonical_refs>
