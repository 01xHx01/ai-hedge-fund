# AI Hedge Fund MCP Server

## What This Is

将现有的 AI 对冲基金项目改造为 Docker 容器化的 MCP (Model Context Protocol) 服务器。所有核心交易分析能力通过 MCP 协议暴露，供运行在其他容器内的 LLM Agent 和自定义 Python Agent 调用。同时保留现有的 FastAPI REST API 和 React Flow 前端作为可视化界面。

## Core Value

MCP 服务器可靠地暴露所有核心交易分析能力，外部 agent 能通过标准 MCP 协议（stdio + Streamable HTTP）调用分析师、风险管理、回测、数据获取等全部功能。

## Requirements

### Validated

<!-- Shipped and confirmed valuable. Inferred from existing codebase. -->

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

### Active

<!-- Current scope. Building toward these. -->

- [x] MCP 服务器实现（暴露分析师、风险/组合、回测、数据获取能力为 MCP tools） — Validated in Phase 1: MCP Server Core
- [x] MCP stdio 传输支持（同容器/本地调用） — Validated in Phase 2: Transport Discovery & Health
- [x] MCP Streamable HTTP 传输支持（跨容器网络调用） — Validated in Phase 2: Transport Discovery & Health
- [x] Docker 单容器打包（MCP server + FastAPI + 前端 + 核心引擎） — Validated in Phase 3: Docker Containerization & Agent Network
- [x] Docker Compose 编排（开发用，含 volume 挂载代码热更新） — Validated in Phase 3: Docker Containerization & Agent Network
- [x] 外部 agent 容器可通过 Docker 网络调用 MCP server — Validated in Phase 3: Docker Containerization & Agent Network
- [x] VSCode 远程容器开发支持（Compose + 挂载模式） — Validated in Phase 3: Docker Containerization & Agent Network

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- 多容器微服务拆分 — 用户明确选择单容器方案，避免运维复杂度
- 用户级认证/授权 — 现有系统是单用户，MCP 调用暂不加认证层
- 生产环境部署配置（K8s、负载均衡等） — 当前目标是开发和测试环境
- v2 Protocol 重构集成 — 尚未完成且未集成到主流程，不在本次改造范围

## Context

- 现有项目已有 `docker/Dockerfile` 和 `docker/docker-compose.yml`，但只支持 CLI 运行模式
- MCP 协议需要选择 Python MCP SDK（官方 `mcp` 包）
- 现有核心引擎在 `src/` 目录，agent 函数模式为 `(state: AgentState, agent_id: str) -> dict`
- LangGraph `StateGraph` 是核心编排方式，需要适配为 MCP tool 调用
- 前端 React Flow 在 `app/frontend/`，FastAPI 在 `app/backend/`
- 数据来源全靠 Financial Datasets API，无本地数据库存储行情

## Constraints

- **技术栈**: Python 3.11+（现有项目约束），MCP Python SDK
- **容器**: Docker 单容器，Docker Compose 编排
- **兼容性**: 保留现有 FastAPI REST API 和前端，不破坏已有功能
- **MCP 传输**: 必须同时支持 stdio 和 Streamable HTTP
- **开发流程**: Docker Compose + volume 挂载，支持 VSCode 远程容器开发

## Key Decisions

<!-- Decisions that constrain future work. Add throughout project lifecycle. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 单容器打包 | 用户选择，降低跨容器通信和运维复杂度 | Done — Phase 3 |
| MCP + FastAPI 共存 | 保留现有 REST API 兼容性，MCP 作为新接入层 | Done — Phase 1 |
| stdio + Streamable HTTP 双传输 | stdio 用于本地/同容器，HTTP 用于跨容器网络调用 | Done — Phase 2 |
| Compose + 挂载开发模式 | 用户选择，相比 devcontainer 更灵活 | Done — Phase 3 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-04 after Phase 3 completion*
