# Phase 2: Transport, Discovery & Health - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-02
**Phase:** 02-transport-discovery-health
**Areas discussed:** Resources 内容设计, Prompts 模板设计, 健康检查深度, 传输验证策略

---

## Resources 内容设计

### analyst://{id} 返回内容

| Option | Description | Selected |
|--------|-------------|----------|
| 纯静态元数据 | 仅返回 ANALYST_CONFIG 中的静态字段（display_name、description、investing_style）。简单可靠。 | |
| 静态 + 最近信号 | 静态元数据 + 最近一次信号摘要。更丰富但需要状态存储。 | |
| 静态 + 性能统计 | 静态元数据 + 历史性能统计（胜率、平均置信度等）。需要额外数据存储和计算。 | ✓ |

**User's choice:** 静态 + 性能统计
**Notes:** 用户选择了最丰富的方案，接受额外的数据存储复杂度。

### 性能统计存储方式

| Option | Description | Selected |
|--------|-------------|----------|
| SQLite 持久化 | 在 SQLite 新建表存储历史调用记录，每次工具调用后异步记录。 | ✓ |
| 纯内存缓存 | 在内存中维护统计，重启后丢失。 | |
| 推迟到后续 phase | Phase 2 先只做静态元数据 + 预留字段。 | |

**User's choice:** SQLite 持久化
**Notes:** 选择持久化方案，数据在重启后保留。

### Resource 返回格式

| Option | Description | Selected |
|--------|-------------|----------|
| JSON | 结构化 JSON，方便 agent 解析。 | ✓ |
| Markdown 文本 | 人类可读的 Markdown 文本。 | |
| Claude's Discretion | 让 Claude 根据使用场景自行决定。 | |

**User's choice:** JSON

### analysts://list 内容级别

| Option | Description | Selected |
|--------|-------------|----------|
| 精简摘要 | 每个条目包含 id + 名称 + 描述 + 最近信号方向。 | |
| 完整详情 | 与 analyst://{id} 完全相同的完整信息。 | ✓ |
| 最精简 | 仅 analyst_id 和 display_name。 | |

**User's choice:** 完整详情
**Notes:** 19 个分析师的完整聚合列表。

---

## Prompts 模板设计

### Prompt 风格

| Option | Description | Selected |
|--------|-------------|----------|
| 指令式（工具调用序列） | prompt 返回结构化的工具调用指令，agent 拿到后能直接执行。 | ✓ |
| 指导式（自然语言） | prompt 返回自然语言指导，更灵活但依赖 agent 理解能力。 | |
| 混合式 | 关键步骤用指令式，可选步骤用自然语言。 | |

**User's choice:** 指令式（工具调用序列）

### Prompt 参数设计

| Option | Description | Selected |
|--------|-------------|----------|
| 精简参数（仅核心） | 每个 prompt 只接受最核心的参数。 | |
| 全参数暴露 | 所有工具参数都可传入 prompt。 | |
| Claude's Discretion | 让 Claude 自行决定。 | ✓ |

**User's choice:** Claude's Discretion

### full_due_diligence 核心工作流

| Option | Description | Selected |
|--------|-------------|----------|
| 单工具调用 (run_hedge_fund) | 一步完成完整分析管道。简单直接。 | ✓ |
| 多步编排 | 分步调用各工具。步骤多但每步可控。 | |
| Claude's Discretion | 让 Claude 自行决定。 | |

**User's choice:** 单工具调用 (run_hedge_fund)

---

## 健康检查深度

### 检查深度

| Option | Description | Selected |
|--------|-------------|----------|
| 中级（本地依赖检查） | MCP 会话状态 + API 密钥配置 + SQLite 连接。不发起外部请求。 | ✓ |
| 浅级（仅存活探针） | 仅返回服务器存活状态。 | |
| 深级（含外部 API 探测） | 中级 + 实际发起 Financial Datasets API 测试请求。 | |

**User's choice:** 中级（本地依赖检查）

### 健康检查暴露方式

| Option | Description | Selected |
|--------|-------------|----------|
| FastAPI 路由 | 加在 app/backend/main.py 上。 | |
| MCP Resource | 仅 MCP 客户端可读。 | |
| 双重暴露 | REST /health + MCP Resource 都提供。 | ✓ |

**User's choice:** 双重暴露
**Notes:** REST /health 给运维/容器探针，MCP Resource 给 agent 查询。

---

## 传输验证策略

### 验证方法

| Option | Description | Selected |
|--------|-------------|----------|
| 自动化集成测试 | MCP SDK 客户端自动化测试，CI 可运行。 | ✓ |
| 手动测试文档 | 提供手动测试步骤和示例脚本。 | |
| 两者兼备 | 自动化 + 手动文档。 | |

**User's choice:** 自动化集成测试

### 共存验证

| Option | Description | Selected |
|--------|-------------|----------|
| 测试 REST + MCP 同时可用 | 验证 ASGI mount 不干扰，FastAPI REST 和 MCP 同时工作。 | ✓ |
| 分别独立测试 | 不需要验证同时运行。 | |
| Claude's Discretion | 让 Claude 自行决定。 | |

**User's choice:** 测试 REST + MCP 同时可用

---

## Claude's Discretion

- Prompt 模板的具体参数列表和默认值
- 性能统计的具体指标选择和计算方式
- SQLite 表结构设计（analyst_stats 表的字段和索引）
- 集成测试的文件组织和 fixtures 设计

## Deferred Ideas

None — discussion stayed within phase scope
