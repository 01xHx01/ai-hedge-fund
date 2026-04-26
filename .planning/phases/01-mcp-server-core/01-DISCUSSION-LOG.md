# Phase 1: MCP Server Core & Tool Adapters - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-26
**Phase:** 01-mcp-server-core
**Areas discussed:** MCP 代码结构, API 密钥策略, 工具返回格式, stdout 抑制策略

---

## MCP 代码结构

| Option | Description | Selected |
|--------|-------------|----------|
| 按域拆分模块 | server.py + tools/目录（analysts.py, data.py, risk_portfolio.py, backtest.py） | ✓ |
| 扁平结构 + 单 server | server.py 包含所有工具定义，集中但单文件长 | |
| 适配器层 + 工具注册 | server.py + adapters/目录，更清晰但增加间接层 | |

**User's choice:** 按域拆分模块（推荐）
**Notes:** 清晰分离关注点，每个工具模块注册自己的工具到 FastMCP 实例

---

## API 密钥策略

| Option | Description | Selected |
|--------|-------------|----------|
| 分层加载 | 调用参数 > SQLite DB 缓存 > 环境变量(.env)，启动时加载 | ✓ |
| 仅环境变量 | 最简单，但容器化后改密钥需重启 | |
| 仅调用参数 | 最灵活但调用方每次都要传 | |

**User's choice:** 分层加载（推荐）
**Notes:** 优先级：调用参数 > DB缓存 > 环境变量。密钥缺失时返回结构化错误而非静默空数据

---

## 工具返回格式

| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic 模型 | 显式模型定义，防止 SDK 自动包装 | ✓ |
| 原始 dict + JSON Schema | 灵活但不强制类型安全 | |
| 文本报告 | 人类可读但机器解析困难 | |

**User's choice:** Pydantic 模型（推荐）
**Notes:** 所有工具使用显式 Pydantic 返回类型。run_hedge_fund 返回单个聚合结果

---

## 多 ticker 结果组织

| Option | Description | Selected |
|--------|-------------|----------|
| 单个聚合结果 | HedgeFundResult 包含按 ticker 分组的所有结果 | ✓ |
| 扁平列表 | 每个元素是一个 ticker 结果，客户端自行聚合 | |

**User's choice:** 单个聚合结果（推荐）
**Notes:** 结构清晰，一次调用拿到全部结果

---

## stdout 抑制策略

| Option | Description | Selected |
|--------|-------------|----------|
| 进程级重定向 | stdio 模式下 sys.stdout = sys.stderr，零侵入 | ✓ |
| 全局标志位 + 条件 print | 精确控制但需修改多个现有文件 | |
| monkey-patch print() | 无需修改现有代码但 fragile | |

**User's choice:** 进程级重定向（推荐）
**Notes:** 仅 stdio 模式重定向，HTTP 模式不抑制。不修改现有代码

---

## Claude's Discretion

- FastMCP 实例的具体配置参数
- 工具模块间的依赖注入方式
- 内部缓存刷新策略
- 错误响应中包含多少内部细节

## Deferred Ideas

None — discussion stayed within phase scope
