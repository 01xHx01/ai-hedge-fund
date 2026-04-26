# Phase 1: MCP Server Core & Tool Adapters - Context

**Gathered:** 2026-04-26
**Status:** Ready for planning

<domain>
## Phase Boundary

将所有核心交易分析能力暴露为 MCP tools，返回结构化结果。包括：19个分析师智能体、风险管理、投资组合管理、回测引擎、数据获取。MCP 服务器使用 FastMCP，作为 ASGI sub-app 挂载在现有 FastAPI 上。保留现有 REST API 和前端功能不变。

</domain>

<decisions>
## Implementation Decisions

### MCP 代码结构
- **D-01:** `src/mcp_server/` 目录按域拆分模块：`server.py`（FastMCP 实例 + 生命周期管理 + stdio 抑制）+ `tools/` 目录按域拆分（`analysts.py`、`data.py`、`risk_portfolio.py`、`backtest.py`）
- **D-02:** 每个工具模块注册自己的工具到 FastMCP 实例，通过导入和调用模式保持关注点分离

### API 密钥策略
- **D-03:** 分层加载策略：优先级为 调用参数 > SQLite DB 缓存 > 环境变量(.env)
- **D-04:** MCP 服务器启动时从 SQLite `api_keys` 表加载密钥到内存缓存，工具调用时优先使用缓存
- **D-05:** 工具参数支持可选的 `api_keys` 字典覆盖（与前端 POST 接口一致）
- **D-06:** 如果所有来源都没有密钥，工具返回结构化错误响应（而非静默返回空数据）

### 工具返回格式
- **D-07:** 所有 MCP 工具使用显式 Pydantic 模型作为返回类型，防止 SDK 自动包装
- **D-08:** `run_analyst` 返回 `AnalystSignalResult(signal, confidence, reasoning, agent_id, ticker)`
- **D-09:** `run_hedge_fund` 返回单个聚合结果 `HedgeFundResult`，包含按 ticker 分组的分析师信号、风险分析和组合决策
- **D-10:** 数据获取工具（get_prices 等）返回 Pydantic 模型的列表，保持与 `src/data/models.py` 一致的类型

### stdout 抑制策略
- **D-11:** MCP stdio 模式启动时进程级重定向：`sys.stdout = sys.stderr`，所有 print() 输出自动进入 stderr
- **D-12:** 仅在 stdio 传输模式下重定向，Streamable HTTP 模式不抑制 stdout
- **D-13:** 不修改现有代码中的 print() 调用，通过进程级重定向实现零侵入

### Claude's Discretion
- FastMCP 实例的具体配置参数（stateless_http=True 等）
- 工具模块间的依赖注入方式
- 内部缓存刷新策略
- 错误响应中包含多少内部细节

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规划
- `.planning/PROJECT.md` — 项目愿景、约束、关键决策表
- `.planning/REQUIREMENTS.md` — Phase 1 的 21 项需求（MCORE/DATA/ANLY/RISK/BACK/ERR）
- `.planning/ROADMAP.md` — Phase 1 定义、成功标准、需求映射

### 研究和代码分析
- `.planning/research/PITFALLS.md` — 16 个领域陷阱，Phase 1 相关的 6 个关键陷阱（#1-5, #12）
- `.planning/codebase/ARCHITECTURE.md` — 系统架构、数据流、关键抽象
- `.planning/codebase/CONCERNS.md` — 技术债务、已知 bug、性能瓶颈
- `.planning/codebase/CONVENTIONS.md` — 编码约定、命名模式、智能体输出规范

### 核心引擎代码（工具适配器需要对接）
- `src/utils/analysts.py` — ANALYST_CONFIG 注册表（19 个分析师的自动发现机制）
- `src/graph/state.py` — AgentState TypedDict（messages/data/metadata 三通道状态）
- `src/tools/api.py` — 数据获取层（get_prices, get_financial_metrics, get_insider_trades, get_company_news）
- `src/agents/risk_manager.py` — 风险管理智能体
- `src/agents/portfolio_manager.py` — 投资组合管理智能体 + PortfolioDecision 模型
- `src/utils/llm.py` — call_llm() 重试逻辑 + 结构化输出
- `src/data/models.py` — Pydantic 数据模型（Price, FinancialMetrics 等）
- `src/data/cache.py` — 内存缓存单例
- `src/backtester.py` — CLI 回测入口
- `src/backtesting/engine.py` — BacktestEngine 核心

### 后端集成代码
- `app/backend/main.py` — FastAPI 应用（需迁移 @app.on_event → lifespan）
- `app/backend/services/graph.py` — create_graph() LangGraph 编译逻辑
- `app/backend/services/api_key_service.py` — API 密钥管理服务（SQLite 查询）
- `app/backend/database/models.py` — SQLAlchemy ORM 模型（api_keys 表）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ANALYST_CONFIG`（src/utils/analysts.py）: 19 个分析师的注册表，已有 `get_agents_list()` 和 `get_analyst_nodes()` 辅助函数，MCP 工具可直接遍历注册表暴露分析师工具
- `src/tools/api.py` 数据获取函数: get_prices, get_financial_metrics, get_insider_trades, get_company_news — MCP data 工具只需包装这些函数
- `src/data/models.py` Pydantic 模型: Price, FinancialMetrics, InsiderTrade, CompanyNews — MCP 工具可复用这些类型
- `src/agents/risk_manager.py` 和 `src/agents/portfolio_manager.py`: 已有完整的分析和决策逻辑
- `src/backtesting/engine.py` BacktestEngine: 完整的按日回测引擎
- `app/backend/services/api_key_service.py`: SQLite API 密钥查询逻辑

### Established Patterns
- 智能体输出规范: `{"signal": "bullish"|"bearish"|"neutral", "confidence": 0-100, "reasoning": str}` — 所有 MCP 工具的返回模型应与此对齐
- AgentState 三通道: messages（只追加）、data（合并字典，含 tickers/portfolio/analyst_signals）、metadata（模型配置）— MCP 工具需要构造最小可用的 AgentState 来调用智能体
- API 密钥解析链: 请求级 > DB > 环境变量 — MCP 工具需复制此模式
- `call_llm()` 重试+降级: 默认响应工厂模式（如 `create_default_warren_buffett_signal`）— MCP 工具的错误处理应与此一致

### Integration Points
- `app/backend/main.py`: FastAPI 应用实例 — MCP ASGI sub-app 需要挂载到此应用
- `app/backend/services/graph.py` `create_graph()`: LangGraph 编译逻辑 — `run_hedge_fund` 工具可能需要复用或简化此逻辑
- `src/main.py` `run_hedge_fund()`: CLI 入口的完整管道编排 — MCP 工具可参考此流程
- `src/data/cache.py`: 全局缓存单例 `_cache` — MCP 工具调用数据函数时自动利用缓存

</code_context>

<specifics>
## Specific Ideas

- 工具模块按域拆分的文件命名：analysts.py 对应 ANLY 需求，data.py 对应 DATA 需求，risk_portfolio.py 对应 RISK 需求，backtest.py 对应 BACK 需求
- API 密钥分层加载可以参考 `app/backend/services/api_key_service.py` 的现有查询逻辑，在 MCP 服务器启动时调用
- 进程级 stdout 重定向只需在 `__main__.py`（stdio 模式入口）中执行，HTTP 模式不需要

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-mcp-server-core*
*Context gathered: 2026-04-26*
