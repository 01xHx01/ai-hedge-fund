# Phase 2: Transport, Discovery & Health - Context

**Gathered:** 2026-05-02
**Status:** Ready for planning

<domain>
## Phase Boundary

让 MCP 服务器通过 stdio 和 Streamable HTTP 双传输可用，通过 Resources 和 Prompts 自描述（分析师发现和工作流模板），并提供健康检查端点。传输基础设施在 Phase 1 已搭建，本阶段重点是验证传输正确性、添加 MCP Resources/Prompts、实现 Health 端点。

</domain>

<decisions>
## Implementation Decisions

### MCP Resources 内容设计
- **D-01:** `analyst://{analyst_id}` 返回 JSON 格式，包含静态元数据（display_name、description、investing_style、type、order）和 SQLite 持久化的性能统计（total_calls、bullish_rate、avg_confidence 等）
- **D-02:** 性能统计数据使用 SQLite 新建表存储历史调用记录，每次 MCP 工具调用后异步记录
- **D-03:** `analysts://list` 返回完整详情（与 `analyst://{id}` 相同的全部字段，19 个分析师的聚合列表）

### MCP Prompts 模板设计
- **D-04:** Prompts 使用指令式风格，返回结构化的工具调用指令序列（如"调用 run_analyst 使用以下参数"），agent 拿到后能直接执行
- **D-05:** `analyze_stock` 提供单股分析工作流模板，`compare_analysts` 提供多分析师对比模板，`full_due_diligence` 提供全面分析模板
- **D-06:** `full_due_diligence` 核心工作流为单工具调用 `run_hedge_fund`，一步完成完整分析管道
- **D-07:** Prompt 参数设计交由 Claude 自行决定，以核心参数为主保持简洁

### 健康检查端点
- **D-08:** `/health` 使用中级深度检查：MCP 会话状态 + API 密钥是否已配置（至少一个来源存在）+ SQLite DB 可连接，不发起外部网络请求
- **D-09:** 健康检查双重暴露：FastAPI `GET /health` 路由给运维/容器探针 + MCP Resource（如 `health://status`）给 agent 查询

### 传输验证策略
- **D-10:** 使用 MCP SDK 客户端编写自动化集成测试：stdio 模式启动子进程并调用工具，HTTP 模式通过 httpx 请求验证
- **D-11:** 集成测试验证 FastAPI REST 端点和 MCP 工具调用在同一 uvicorn 进程上同时可用（TRNS-03），确保 ASGI mount 不干扰

### Claude's Discretion
- Prompt 模板的具体参数列表和默认值
- 性能统计的具体指标选择和计算方式
- SQLite 表结构设计（analyst_stats 表的字段和索引）
- 集成测试的文件组织和 fixtures 设计

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规划
- `.planning/PROJECT.md` — 项目愿景、约束、关键决策表
- `.planning/REQUIREMENTS.md` — Phase 2 的 9 项需求（TRNS/RSRC/RPMT/HLTH）
- `.planning/ROADMAP.md` — Phase 2 定义、成功标准、需求映射

### Phase 1 上下文
- `.planning/phases/01-mcp-server-core/01-CONTEXT.md` — Phase 1 的全部决策，特别是 D-01 到 D-13

### 核心代码（Phase 2 需要扩展）
- `src/mcp_server/server.py` — FastMCP 实例配置（stateless_http=True）和 ASGI app 生成
- `src/mcp_server/__main__.py` — 双传输入口（stdio/http 切换 + stdout 重定向）
- `src/mcp_server/tools/__init__.py` — 工具注册枢纽（register_all_tools 模式）
- `src/mcp_server/tools/analysts.py` — 分析师工具实现（ANALYST_CONFIG 使用模式）
- `src/utils/analysts.py` — ANALYST_CONFIG 注册表（19 个分析师元数据）
- `src/mcp_server/models.py` — Pydantic 返回模型
- `src/mcp_server/api_keys.py` — API 密钥解析逻辑

### 后端集成代码
- `app/backend/main.py` — FastAPI 应用（combined_lifespan + MCP ASGI mount）
- `app/backend/database/connection.py` — SQLAlchemy engine 和 Session
- `app/backend/database/models.py` — SQLAlchemy ORM 模型

### 研究和代码分析
- `.planning/research/PITFALLS.md` — 16 个领域陷阱
- `.planning/codebase/ARCHITECTURE.md` — 系统架构、数据流
- `.planning/codebase/CONVENTIONS.md` — 编码约定

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `FastMCP` 实例（server.py）: 已配置 stateless_http=True，支持 `@mcp.resource()` 和 `@mcp.prompt()` 装饰器注册 Resources/Prompts
- `ANALYST_CONFIG`（src/utils/analysts.py）: 19 个分析师的元数据（display_name、description、investing_style），Resources 可直接遍历此注册表
- `combined_lifespan`（app/backend/main.py）: 已包含 MCP session_manager 启动，健康检查可在此生命周期内读取会话状态
- `api_keys.py` 的 `resolve_api_key()` 和 `load_api_keys_cache()`: 健康检查可复用此逻辑验证 API 密钥配置状态
- `app/backend/database/` 的 SQLAlchemy 基础设施: 新增 analyst_stats 表可直接使用现有 engine 和 Session

### Established Patterns
- 工具注册模式: 每个域一个 `register_xxx_tools(mcp)` 函数在 tools/ 子模块中，然后由 `register_all_tools()` 汇总调用 — Resources/Prompts 应使用相同的按域注册模式
- Pydantic 模型返回: 所有 MCP 输出使用 Pydantic 模型 — Resource 返回也应遵循此模式
- `asyncio.to_thread()` 包装同步调用: 如有需要
- ANALYST_CONFIG 的 lazy-import 模式: 避免 numpy 在模块加载时崩溃

### Integration Points
- `src/mcp_server/server.py` 的 `mcp` 实例: 新 Resources/Prompts 注册到同一个 FastMCP 实例
- `src/mcp_server/tools/__init__.py` 的 `register_all_tools()`: 可能需要扩展为 `register_all()` 同时注册 Tools + Resources + Prompts
- `app/backend/main.py` 的 `app.mount("/mcp", mcp_app)`: Streamable HTTP 传输已挂载，传输测试的目标
- `app/backend/database/models.py`: 新增 analyst_stats 表的 ORM 模型

</code_context>

<specifics>
## Specific Ideas

- Resources/Prompts 注册可参考 FastMCP SDK 的 `@mcp.resource()` 和 `@mcp.prompt()` 装饰器文档
- 性能统计的 SQLite 表可以考虑在 `app/backend/alembic/` 中添加迁移脚本
- 集成测试可以放在 `tests/integration/` 目录下，使用 pytest fixtures 管理服务器生命周期

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---
*Phase: 02-transport-discovery-health*
*Context gathered: 2026-05-02*
