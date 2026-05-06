# AI Hedge Fund MCP Server

## What This Is

Docker 容器化的 MCP (Model Context Protocol) 服务器，将多智能体 AI 对冲基金分析引擎的所有核心交易分析能力暴露给外部 LLM Agent 调用。19 个基于 LLM 的分析师智能体（巴菲特、布瑞、伍德等）通过 MCP 协议生成交易信号，支持 stdio 和 Streamable HTTP 双传输。同时保留现有的 FastAPI REST API + React Flow 前端作为可视化界面。

## Core Value

MCP 服务器可靠地暴露所有核心交易分析能力，外部 agent 能通过标准 MCP 协议（stdio + Streamable HTTP）调用分析师、风险管理、回测、数据获取等全部功能。

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

**Pre-existing (existing codebase):**
- ✓ 多人设分析师智能体（巴菲特、布瑞、伍德等）生成交易信号 — existing
- ✓ 风险管理智能体计算波动率调整的持仓限制 — existing
- ✓ 投资组合管理智能体生成买卖持有决策 — existing
- ✓ 回测引擎（按日回测，Sharpe/Sortino/最大回撤指标） — existing
- ✓ Financial Datasets API 数据获取层 — existing
- ✓ FastAPI 后端 REST API + SSE 流式推送 — existing
- ✓ React Flow 可视化工作流编辑器 — existing
- ✓ LangGraph 多智能体并行编排 — existing
- ✓ 多 LLM 提供商支持（OpenAI、Anthropic、Google、DeepSeek 等 12+） — existing
- ✓ CLI 入口（headless 运行 + 交互式选择） — existing
- ✓ SQLAlchemy + SQLite 持久化（流程配置、运行历史、API 密钥） — existing

**v1.0 MVP shipped:**
- ✓ MCP 服务器实现（暴露分析师、风险/组合、回测、数据获取能力为 MCP tools） — v1.0
- ✓ MCP stdio 传输支持（同容器/本地调用） — v1.0
- ✓ MCP Streamable HTTP 传输支持（跨容器网络调用） — v1.0
- ✓ MCP Resources (analyst://, analysts://list, health://status) — v1.0
- ✓ MCP Prompts (analyze_stock, compare_analysts, full_due_diligence) — v1.0
- ✓ Docker 单容器打包（MCP server + FastAPI + 前端 + 核心引擎） — v1.0
- ✓ Docker Compose 编排（开发用，含 volume 挂载代码热更新） — v1.0
- ✓ 外部 agent 容器可通过 Docker 网络调用 MCP server — v1.0
- ✓ VSCode 远程容器开发支持（Compose + 挂载模式） — v1.0
- ✓ Docker HEALTHCHECK + Alembic 自动迁移 — v1.0

### Active

<!-- Next milestone scope. -->

(None — use `/gsd-new-milestone` to define v2.0 requirements)

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- 实时市场数据流 — 按需架构，流式需要完全不同的数据层
- 订单执行/交易下单 — 教育项目，执行由消费者负责
- 多容器微服务拆分 — 用户明确选择单容器方案，避免运维复杂度
- MCP Sampling（服务端 LLM 回调） — 服务器已有自己的 LangChain LLM 集成
- MCP Elicitation（交互式用户提示） — 容器中的无头服务器，无交互用户
- v2 Protocol 重构集成 — 尚未完成且未集成到主流程
- 自定义 MCP 客户端 SDK — 标准 MCP SDK 客户端足够，文档示例即可

## Context

- v1.0 MVP 已交付：37/37 requirements shipped, 4 phases, 13 plans
- 技术栈：Python 3.11+, MCP Python SDK (mcp[cli]>=1.25,<2), FastMCP, FastAPI, React, Docker
- ~38,179 LOC (24,010 Python + 14,169 TypeScript)
- 数据来源全靠 Financial Datasets API，无本地数据库存储行情
- Windows 开发环境存在 numpy MINGW segfault 限制，影响部分运行时验证
- Docker (Linux) 环境下所有功能正常

## Constraints

- **技术栈**: Python 3.11+（现有项目约束），MCP Python SDK
- **容器**: Docker 单容器，Docker Compose 编排
- **兼容性**: 保留现有 FastAPI REST API 和前端，不破坏已有功能
- **MCP 传输**: 必须同时支持 stdio 和 Streamable HTTP
- **开发流程**: Docker Compose + volume 挂载，支持 VSCode 远程容器开发

## Key Decisions

<!-- Decisions that constrain future work. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 单容器打包 | 用户选择，降低跨容器通信和运维复杂度 | ✓ Good — v1.0 |
| MCP + FastAPI 共存 | 保留现有 REST API 兼容性，MCP 作为新接入层 | ✓ Good — v1.0 |
| stdio + Streamable HTTP 双传输 | stdio 用于本地/同容器，HTTP 用于跨容器网络调用 | ✓ Good — v1.0 |
| Compose + 挂载开发模式 | 用户选择，相比 devcontainer 更灵活 | ✓ Good — v1.0 |
| FastAPI >=0.115.0 | anyio>=4.5 兼容 mcp SDK 需要 | ✓ Good — v1.0 |
| Lazy ANALYST_CONFIG import | 避免 numpy crash at module load time (Windows) | ✓ Good — v1.0 |
| sys.modules mock pattern | Windows numpy 兼容的测试隔离方案 | ⚠ Revisit — 非 Windows CI 后可简化 |
| node:18-slim over alpine | npm/cli bug #7666/#8974 导致 npm ci crash | ✓ Good — v1.0 |
| Dockerfile.dev 单独镜像 | 生产镜像无 Node.js，开发需要 Vite 热更新 | ✓ Good — v1.0 |
| builtins.print redirect | sys.stdout=sys.stderr 破坏 MCP stdio 协议 | ✓ Good — v1.0 |

## Evolution

**v1.0 Milestone Review (2026-05-06):**
- "What This Is" 更新：从"改造"变为"已交付"，增加 Resources/Prompts/Docker HEALTHCHECK 等新能力描述
- Core Value 验证：MCP 服务器可靠暴露全部能力 — 已实现，核心价值正确
- 11 项 pre-existing 需求 + 11 项 v1.0 新需求全部移入 Validated
- Out of Scope 更新：措辞更精确，增加 MCP Sampling/Elicitation 排除原因
- Context 更新：添加 v1.0 交付状态、LOC 统计、Windows 限制说明
- Key Decisions：新增 7 项 v1.0 决策记录

---
*Last updated: 2026-05-06 after v1.0 milestone*
