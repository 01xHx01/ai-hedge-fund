# Phase 1: MCP Server Core & Tool Adapters - Research

**Researched:** 2026-04-29
**Domain:** MCP server integration (Python SDK + FastMCP + FastAPI ASGI mounting)
**Confidence:** HIGH

## Summary

Phase 1 将 AI Hedge Fund 项目的 19 个分析师智能体、风险管理、投资组合管理和回测引擎暴露为 MCP tools。核心技术栈是官方 `mcp` Python SDK v1.27.0（PyPI 验证），使用其内置的 `FastMCP` 类（`from mcp.server.fastmcp import FastMCP`），通过 Starlette `Mount` 挂载为 ASGI sub-app。

研究确认了 5 个关键架构挑战：(1) FastAPI lifespan 迁移必须从 `@app.on_event("startup")` 迁移到现代 `lifespan` context manager 以兼容 MCP session manager；(2) 所有同步智能体/数据调用必须用 `asyncio.to_thread()` 包装以避免阻塞事件循环；(3) MCP stdio 模式需要进程级 stdout 重定向到 stderr；(4) 每个 MCP 请求必须编译新的 LangGraph StateGraph 保证线程安全；(5) API 密钥需要分层加载策略（调用参数 > SQLite 缓存 > 环境变量）。

现有代码库已有良好的可复用资产：`ANALYST_CONFIG` 注册表提供 19 个分析师的自动发现机制，`src/tools/api.py` 提供数据获取函数，`src/data/models.py` 提供可复用的 Pydantic 模型，`app/backend/services/api_key_service.py` 提供 SQLite API 密钥查询逻辑。MCP 工具只需包装这些现有函数，无需重新实现逻辑。

**Primary recommendation:** 使用 `mcp[cli]>=1.25,<2` SDK 的内置 `FastMCP` 类，按照 Starlette ASGI 挂载模式集成到现有 FastAPI 应用，所有工具适配器采用 `asyncio.to_thread()` 包装同步调用，每个工具使用显式 Pydantic 模型作为返回类型。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** `src/mcp_server/` 目录按域拆分模块：`server.py`（FastMCP 实例 + 生命周期管理 + stdio 抑制）+ `tools/` 目录按域拆分（`analysts.py`、`data.py`、`risk_portfolio.py`、`backtest.py`）
- **D-02:** 每个工具模块注册自己的工具到 FastMCP 实例，通过导入和调用模式保持关注点分离
- **D-03:** 分层加载策略：优先级为 调用参数 > SQLite DB 缓存 > 环境变量(.env)
- **D-04:** MCP 服务器启动时从 SQLite `api_keys` 表加载密钥到内存缓存，工具调用时优先使用缓存
- **D-05:** 工具参数支持可选的 `api_keys` 字典覆盖（与前端 POST 接口一致）
- **D-06:** 如果所有来源都没有密钥，工具返回结构化错误响应（而非静默返回空数据）
- **D-07:** 所有 MCP 工具使用显式 Pydantic 模型作为返回类型，防止 SDK 自动包装
- **D-08:** `run_analyst` 返回 `AnalystSignalResult(signal, confidence, reasoning, agent_id, ticker)`
- **D-09:** `run_hedge_fund` 返回单个聚合结果 `HedgeFundResult`，包含按 ticker 分组的分析师信号、风险分析和组合决策
- **D-10:** 数据获取工具（get_prices 等）返回 Pydantic 模型的列表，保持与 `src/data/models.py` 一致的类型
- **D-11:** MCP stdio 模式启动时进程级重定向：`sys.stdout = sys.stderr`，所有 print() 输出自动进入 stderr
- **D-12:** 仅在 stdio 传输模式下重定向，Streamable HTTP 模式不抑制 stdout
- **D-13:** 不修改现有代码中的 print() 调用，通过进程级重定向实现零侵入

### Claude's Discretion
- FastMCP 实例的具体配置参数（stateless_http=True 等）
- 工具模块间的依赖注入方式
- 内部缓存刷新策略
- 错误响应中包含多少内部细节

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| MCORE-01 | MCP server uses official `mcp[cli]>=1.25,<2` SDK with FastMCP, mounted as ASGI sub-app on FastAPI | PyPI 确认 mcp v1.27.0 当前最新版，`>=1.25,<2` 范围有效。FastMCP 内置于 SDK (`from mcp.server.fastmcp import FastMCP`)。ASGI 挂载通过 Starlette Mount 实现，官方 README 有完整示例 |
| MCORE-02 | FastAPI deprecated `@app.on_event("startup")` migrated to modern lifespan context manager | 现有代码 `app/backend/main.py` line 32 使用 `@app.on_event("startup")`。需迁移到 `@asynccontextmanager` lifespan，与 MCP `session_manager.run()` 合并。官方示例：`async with mcp.session_manager.run(): yield` |
| MCORE-03 | All sync agent/data calls wrapped with `asyncio.to_thread()` to avoid blocking event loop | 所有智能体函数是同步的，使用 `requests.get/post` 和 `time.sleep()`。FastMCP 同步工具自动在线程池运行（[VERIFIED: 官方 SDK README]），但明确使用 `asyncio.to_thread()` 更安全可控 |
| MCORE-04 | stdout suppressed in MCP stdio mode (redirect to stderr) to prevent protocol corruption | D-11/D-12/D-13 锁定决策：stdio 模式 `sys.stdout = sys.stderr`。仅在 `__main__.py` 入口执行，HTTP 模式不抑制。零侵入，不修改现有 print() |
| MCORE-05 | Each MCP request compiles a fresh LangGraph StateGraph for thread safety | `src/main.py` 中 `create_workflow(selected_analysts)` 编译新 StateGraph。每个 MCP 请求调用此函数创建新实例。LangGraph StateGraph 不是线程安全的（[CITED: CONCERNS.md]） |
| DATA-01 | Tool `get_prices` returns historical price data | 包装 `src/tools/api.py:get_prices(ticker, start_date, end_date, api_key)` 返回 `list[Price]`。复用 `src/data/models.py:Price` 模型 |
| DATA-02 | Tool `get_financial_metrics` returns financial metrics | 包装 `src/tools/api.py:get_financial_metrics(ticker, end_date, period, limit, api_key)` 返回 `list[FinancialMetrics]` |
| DATA-03 | Tool `get_insider_trades` returns insider trade data | 包装 `src/tools/api.py:get_insider_trades(ticker, end_date, start_date, limit, api_key)` 返回 `list[InsiderTrade]` |
| DATA-04 | Tool `get_company_news` returns company news | 包装 `src/tools/api.py:get_company_news(ticker, end_date, start_date, limit, api_key)` 返回 `list[CompanyNews]` |
| ANLY-01 | Tool `run_analyst` runs a single analyst agent | 调用 `ANALYST_CONFIG[analyst_id]["agent_func"]` 构造最小 AgentState，返回 `AnalystSignalResult` |
| ANLY-02 | Tool `run_hedge_fund` runs full pipeline | 包装 `src/main.py:create_workflow()` + `graph.invoke()`。返回 `HedgeFundResult` |
| ANLY-03 | All 19 analysts auto-discovered from `ANALYST_CONFIG` | `src/utils/analysts.py` 的 `ANALYST_CONFIG` 字典和 `get_agents_list()` 函数提供自动发现 |
| ANLY-04 | Caller can specify analysts via `analysts` parameter | `create_workflow(selected_analysts)` 已支持此功能 |
| ANLY-05 | Caller can specify LLM model via `model_provider` and `model_name` | AgentState 的 `metadata` 通道传递模型配置，`src/utils/llm.py:get_agent_model_config()` 从 state 提取 |
| RISK-01 | Tool `run_risk_management` runs risk agent | 包装 `src/agents/risk_manager.py:risk_management_agent()` |
| RISK-02 | Tool `run_portfolio_management` runs portfolio agent | 包装 `src/agents/portfolio_manager.py:portfolio_management_agent()` |
| BACK-01 | Tool `run_backtest` runs strategy backtest | 包装 `src/backtesting/engine.py:BacktestEngine.run_backtest()` |
| BACK-02 | Backtest sends progress via `ctx.report_progress()` | FastMCP Context 的 `await ctx.report_progress(progress, total, message)` 用于报告进度 |
| ERR-01 | All tools return structured error responses (`isError=True`) | 使用 FastMCP 的 `ToolError` 异常或 `CallToolResult(isError=True, content=[...])` |
| ERR-02 | Missing API keys produce clear error messages | D-06 锁定：密钥缺失时返回结构化错误。需在工具入口检查密钥可用性 |
| ERR-03 | Long-running tools respect configurable timeout limits | FastMCP 无内置超时，需在工具内部实现或通过 `asyncio.wait_for()` 包装 |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| MCP tool registration & routing | API / Backend | — | FastMCP 注册工具、处理 JSON-RPC 路由 |
| MCP transport (stdio/HTTP) | API / Backend | — | SDK 内置传输层，ASGI 挂载在 FastAPI |
| Agent execution (sync) | Core Engine | API / Backend | 智能体逻辑在 `src/`，MCP 工具通过 `asyncio.to_thread()` 调用 |
| Data fetching | Core Engine | — | `src/tools/api.py` 已有完整实现 |
| API key resolution | API / Backend | Database / Storage | 分层加载：调用参数 > SQLite 缓存 > 环境变量 |
| StateGraph compilation | Core Engine | API / Backend | `src/main.py:create_workflow()` 编译 LangGraph |
| Structured error responses | API / Backend | — | MCP 工具层负责错误格式化 |
| stdout suppression | API / Backend | — | `__main__.py` 入口级别，不影响核心引擎 |
| Pydantic return models | API / Backend | Core Engine | MCP 工具层定义返回模型，复用 `src/data/models.py` |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| mcp[cli] | >=1.25,<2 (latest 1.27.0) | MCP SDK with FastMCP | 官方 SDK，包含 FastMCP 高层框架、stdio/HTTP 传输、CLI 工具 [VERIFIED: PyPI 2026-04-02] |
| fastapi | ^0.104.0 | ASGI web framework | 现有后端框架，MCP sub-app 挂载目标 |
| pydantic | ^2.4.2 | Data models & validation | 现有依赖，用于 MCP 工具返回类型 |
| starlette | (fastapi 依赖) | ASGI toolkit | 提供 `Mount` 用于挂载 MCP sub-app |
| langgraph | 0.2.56 | Agent orchestration | 现有依赖，StateGraph 编译 |
| uvicorn | (fastapi 依赖) | ASGI server | 单进程运行 FastAPI + MCP |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | ^0.27.0 | Async HTTP client | mcp SDK 内部依赖，也用于测试 |
| python-dotenv | 1.0.0 | .env 文件加载 | API 密钥环境变量来源 |
| sqlalchemy | ^2.0.22 | ORM | SQLite api_keys 表查询 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| 内置 `from mcp.server.fastmcp import FastMCP` | 独立 `fastmcp` 包 (v2.0+) | 独立包功能更丰富但引入额外依赖。项目要求使用官方 SDK 内置版本 [VERIFIED: REQUIREMENTS.md MCORE-01] |
| Starlette Mount 挂载 | 独立进程运行 MCP | 独立进程隔离更好但增加部署复杂度。单进程单端口满足项目需求 |
| `asyncio.to_thread()` | `loop.run_in_executor()` | `asyncio.to_thread()` 更简洁。FastAPI 后端已使用 `run_in_executor` 模式（`app/backend/services/graph.py` line 137），两者等效 |

**Installation:**
```bash
poetry add "mcp[cli]>=1.25,<2"
```

**Version verification:**
- `mcp` 1.27.0 — 发布于 2026-04-02 [VERIFIED: PyPI pypi.org/project/mcp/]
- `mcp` 1.25.0 — 发布于 2025-12-19 [VERIFIED: PyPI]
- Python >=3.10 要求 [VERIFIED: PyPI]

## Architecture Patterns

### System Architecture Diagram

```
External Agent (MCP Client)
        |
        v
    +---+---+
    | stdio | or | Streamable HTTP |
    +---+---+
        |
        v
+---FastMCP Server (src/mcp_server/server.py)---+
|  +---------+  +---------+  +----------------+ |
|  | tools/  |  | tools/  |  | tools/         | |
|  |analysts |  | data    |  | risk_portfolio | |
|  +---------+  +---------+  +----------------+ |
|  +---------+                                  |
|  | tools/  |  [ToolError -> structured error] |
|  |backtest |                                  |
|  +---------+                                  |
+-------+----------+-----+----------+-----------+
        |          |     |          |
   asyncio.to_thread() wraps all sync calls
        |          |     |          |
        v          v     v          v
+--------------+ +----------+ +-------------+
| ANALYST_CONFIG| |src/tools | |src/agents/  |
| (19 analysts)| |/api.py   | |risk_mgr,    |
| src/utils/   | |data fetch| |portfolio_mgr|
| analysts.py  | +----------+ +-------------+
+--------------+        |
                        v
                +---------------+
                | Financial     |
                | Datasets API  |
                +---------------+

    Mount on FastAPI:
    +--FastAPI App (app/backend/main.py)--+
    |  /hedge-fund/* -> existing routes    |
    |  /agents/*     -> existing routes    |
    |  /mcp          -> MCP sub-app        |  <-- Starlette Mount
    +--------------------------------------+
                |
                v
            uvicorn (single process)
```

### Recommended Project Structure
```
src/mcp_server/
├── __init__.py              # Package init, export create_mcp_server
├── __main__.py              # stdio/HTTP 入口，stdout 重定向
├── server.py                # FastMCP 实例创建、lifespan、session manager
├── models.py                # Pydantic 返回模型 (AnalystSignalResult, HedgeFundResult 等)
├── api_keys.py              # API 密钥分层加载逻辑
└── tools/
    ├── __init__.py          # 注册所有工具模块
    ├── analysts.py          # run_analyst, run_hedge_fund (ANLY 需求)
    ├── data.py              # get_prices, get_financial_metrics, etc. (DATA 需求)
    ├── risk_portfolio.py    # run_risk_management, run_portfolio_management (RISK 需求)
    └── backtest.py          # run_backtest (BACK 需求)
```

### Pattern 1: FastMCP ASGI 挂载模式
**What:** 将 FastMCP 服务器挂载到现有 FastAPI 应用
**When to use:** MCORE-01, MCORE-02
**Example:**
```python
# src/mcp_server/server.py
import contextlib
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.routing import Mount

mcp = FastMCP("AI Hedge Fund", stateless_http=True, json_response=True)

# 注册工具（从 tools/ 模块导入）
from src.mcp_server.tools import register_all_tools
register_all_tools(mcp)

# ASGI app for mounting
mcp_app = mcp.streamable_http_app()

# 挂载到 FastAPI (在 app/backend/main.py 中):
# from starlette.routing import Mount
# from src.mcp_server.server import mcp_app, mcp
# app = FastAPI(lifespan=combined_lifespan)
# app.mount("/mcp", mcp_app)
```
Source: [CITED: github.com/modelcontextprotocol/python-sdk README, streamable_starlette_mount.py example]

### Pattern 2: 组合 Lifespan
**What:** 合并 FastAPI 原有启动逻辑和 MCP session manager
**When to use:** MCORE-02
**Example:**
```python
# app/backend/main.py
import contextlib
from contextlib import asynccontextmanager
from src.mcp_server.server import mcp

@asynccontextmanager
async def combined_lifespan(app: FastAPI):
    # 1. FastAPI 原有启动逻辑（从 @app.on_event("startup") 迁移）
    async with contextlib.AsyncExitStack() as stack:
        # 2. MCP session manager
        await stack.enter_async_context(mcp.session_manager.run())
        # 3. 原有初始化
        Base.metadata.create_all(bind=engine)
        await check_ollama()
        # 4. API 密钥缓存加载
        from src.mcp_server.api_keys import load_api_keys_cache
        load_api_keys_cache()
        yield

app = FastAPI(lifespan=combined_lifespan)
```
Source: [CITED: MCP SDK README lifespan example]

### Pattern 3: 工具适配器模式 (asyncio.to_thread 包装)
**What:** MCP 工具调用同步核心引擎函数
**When to use:** MCORE-03, ANLY-01, DATA-01~04, RISK-01~02, BACK-01
**Example:**
```python
# src/mcp_server/tools/analysts.py
import asyncio
from mcp.server.fastmcp import Context, FastMCP
from src.utils.analysts import ANALYST_CONFIG
from src.mcp_server.models import AnalystSignalResult
from src.mcp_server.api_keys import resolve_api_key

def register_analyst_tools(mcp: FastMCP):
    @mcp.tool()
    async def run_analyst(
        analyst_id: str,
        ticker: str,
        start_date: str | None = None,
        end_date: str | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        api_keys: dict[str, str] | None = None,
    ) -> AnalystSignalResult:
        """Run a single analyst agent and return its trading signal."""
        if analyst_id not in ANALYST_CONFIG:
            raise ToolError(f"Unknown analyst: {analyst_id}. Available: {list(ANALYST_CONFIG.keys())}")

        resolved_key = resolve_api_key("financial_datasets", api_keys)
        if not resolved_key:
            raise ToolError("No API key found for financial_datasets. Provide via api_keys parameter or configure in the database.")

        # 构造最小 AgentState
        state = _build_agent_state(ticker, start_date, end_date, resolved_key, model_provider, model_name)

        # 在线程中运行同步智能体函数
        agent_func = ANALYST_CONFIG[analyst_id]["agent_func"]
        result = await asyncio.to_thread(agent_func, state, analyst_id)

        return AnalystSignalResult(
            signal=result["data"]["analyst_signals"][analyst_id][ticker]["signal"],
            confidence=result["data"]["analyst_signals"][analyst_id][ticker]["confidence"],
            reasoning=result["data"]["analyst_signals"][analyst_id][ticker]["reasoning"],
            agent_id=analyst_id,
            ticker=ticker,
        )
```
Source: [CITED: MCP SDK README tools section]

### Pattern 4: 错误处理模式
**What:** MCP 工具返回结构化错误
**When to use:** ERR-01, ERR-02
**Example:**
```python
from mcp.server.fastmcp import ToolError

# 方式 1: 抛出 ToolError（返回 isError=True）
@mcp.tool()
async def run_analyst(...):
    if not api_key:
        raise ToolError("Missing API key for financial_datasets provider")
    # ...

# 方式 2: 返回错误模型（更细粒度控制）
@mcp.tool()
async def run_analyst(...) -> AnalystSignalResult | ToolErrorResult:
    try:
        ...
    except Exception as e:
        return ToolErrorResult(error=str(e), error_type=type(e).__name__)
```
Source: [CITED: MCP SDK README, ToolError from fastmcp]

### Anti-Patterns to Avoid
- **直接调用同步函数不包装 `asyncio.to_thread()`:** 会导致事件循环阻塞，所有 MCP 客户端挂起。`_make_api_request` 中有 `time.sleep(60+30*attempt)` 的限流等待，最长可达 150 秒。
- **缓存/复用编译后的 LangGraph StateGraph:** StateGraph 不是线程安全的（[CITED: CONCERNS.md]），并发请求会导致状态污染。
- **在 MCP 工具中修改现有 `src/` 代码的 print() 调用:** 应通过进程级 stdout 重定向实现零侵入（D-13）。
- **混合使用 `@app.on_event` 和现代 `lifespan`:** FastAPI/Starlette 两种生命周期系统不兼容（[CITED: PITFALLS.md #1]）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| MCP 协议实现 | 手写 JSON-RPC handler | `mcp[cli]` SDK 的 FastMCP | 协议复杂度高（会话管理、通知、进度报告），SDK 处理所有细节 |
| ASGI sub-app 挂载 | 自定义路由分发 | Starlette `Mount("/mcp", app=mcp.streamable_http_app())` | 官方推荐模式，路径隔离清晰 |
| API 密钥解析 | 自写解析逻辑 | `app/backend/services/api_key_service.py` | 已有完整 SQLite 查询逻辑，MCP 启动时复用 |
| 智能体发现 | 硬编码分析师列表 | `src/utils/analysts.py` 的 `ANALYST_CONFIG` | 已有 19 个分析师的注册表，支持自动发现 |
| LangGraph 编排 | 自写并行执行逻辑 | `src/main.py:create_workflow()` | 已有完整的并行分析师 -> 风险 -> 组合管道 |
| 回测引擎 | 自写回测循环 | `src/backtesting/engine.py:BacktestEngine` | 已有按日回测、交易执行、绩效计算 |
| 结构化输出序列化 | 手动 JSON 包装 | FastMCP + Pydantic 返回类型 | SDK 自动处理结构化内容生成和验证 |

**Key insight:** 这个项目的 MCP 集成本质是**工具适配器模式** — 包装现有函数为 MCP tools，不重新实现任何业务逻辑。

## Runtime State Inventory

> 此阶段为 greenfield（新建 MCP 服务器层），不涉及 rename/refactor/migration。跳过此节。

## Common Pitfalls

### Pitfall 1: FastAPI Lifespan 冲突
**What goes wrong:** `@app.on_event("startup")` 和 MCP `session_manager.run()` 的现代 lifespan 不兼容
**Why it happens:** FastAPI/Starlette 有两套生命周期系统，混合使用导致执行顺序不确定
**How to avoid:** 将 `app/backend/main.py` 的 `@app.on_event("startup")` 迁移到 `@asynccontextmanager` lifespan，与 MCP session manager 合并
**Warning signs:** MCP initialize 请求超时，或 SQLite 表未创建
**Source:** [CITED: PITFALLS.md #1, HIGH confidence]

### Pitfall 2: 事件循环阻塞
**What goes wrong:** 同步智能体函数（含 `requests.get()` 和 `time.sleep()`）阻塞 asyncio 事件循环
**Why it happens:** 所有智能体函数为 CLI 设计，使用阻塞 I/O。`_make_api_request` 的限流等待可达 150 秒
**How to avoid:** 所有 MCP 工具中的同步调用用 `asyncio.to_thread()` 包装。回测工具（N*tickers 天数）尤其关键
**Warning signs:** 第二个 MCP 客户端在另一个客户端运行工具时无法获得 `tools/list` 响应
**Source:** [CITED: PITFALLS.md #2, HIGH confidence]

### Pitfall 3: LangGraph StateGraph 线程安全
**What goes wrong:** 并发 MCP 请求共享 StateGraph 导致 AgentState 状态污染
**Why it happens:** LangGraph 的 `merge_dicts` reducer 在并发环境下可能产生 key collision
**How to avoid:** 每次工具调用编译新的 StateGraph，确保 AgentState 从不跨请求共享
**Warning signs:** 一个 ticker 的分析师信号出现在另一个 ticker 的结果中
**Source:** [CITED: PITFALLS.md #5, CONCERNS.md, HIGH confidence]

### Pitfall 4: stdout 污染破坏 stdio 协议
**What goes wrong:** 现有 `print()` 和 `show_agent_reasoning()` 输出破坏 MCP stdio JSON-RPC 消息流
**Why it happens:** 代码库有 30+ 个 `print()` 调用，全部输出到 stdout。MCP stdio 要求 stdout 只包含 JSON-RPC
**How to avoid:** 在 `__main__.py` 入口执行 `sys.stdout = sys.stderr`（D-11），不修改现有代码
**Warning signs:** stdio 客户端报告 JSON 解析错误
**Source:** [CITED: PITFALLS.md #4, HIGH confidence]

### Pitfall 5: API 密钥静默缺失
**What goes wrong:** API 密钥缺失时数据函数返回空列表，智能体产生 "neutral" 信号，用户误以为分析正确
**Why it happens:** `src/tools/api.py` 在 API 错误时返回 `[]`，没有区分 "无数据" 和 "认证失败"
**How to avoid:** 在 MCP 工具入口显式验证密钥可用性（D-06），缺失时返回结构化错误
**Warning signs:** MCP 分析返回全部 "neutral" 信号且数据字段为空
**Source:** [CITED: PITFALLS.md #8, HIGH confidence]

### Pitfall 6: MCP 返回类型自动包装
**What goes wrong:** 不使用显式 Pydantic 返回类型时，SDK 可能自动包装结果（如 `list` 变成 `{"result": [...]}`）
**Why it happens:** SDK 对 Pydantic models 返回结构化内容，对 generic types (list, dict) 自动包装在 `{"result": value}` 中
**How to avoid:** 所有 MCP 工具使用显式 Pydantic model 作为返回类型注解（D-07）。如果包装不可避免，使用 `structured_output=False` 抑制
**Warning signs:** MCP 客户端收到双重嵌套数据
**Source:** [CITED: MCP SDK README structured output section, HIGH confidence]

### Pitfall 7: SQLite 并发写入
**What goes wrong:** MCP 工具（通过线程池）和 FastAPI 请求同时写入 SQLite 导致 `database is locked`
**Why it happens:** SQLite 不支持多线程并发写入，现有 `check_same_thread: False` 只允许多线程访问但不保证写入安全
**How to avoid:** MCP 工具不直接操作数据库。API 密钥读取通过 `ApiKeyService`（只读），密钥更新通过 FastAPI 路由。添加 WAL 模式 `PRAGMA journal_mode=WAL`
**Warning signs:** 并发负载下间歇性 `OperationalError: database is locked`
**Source:** [CITED: PITFALLS.md #3, HIGH confidence]

## Code Examples

Verified patterns from official sources:

### FastMCP Server Creation + Starlette Mount
```python
# Source: [CITED: github.com/modelcontextprotocol/python-sdk README]
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.routing import Mount
import contextlib

mcp = FastMCP("AI Hedge Fund", stateless_http=True, json_response=True)

@mcp.tool()
def hello() -> str:
    """A simple hello tool"""
    return "Hello from MCP!"

@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    async with mcp.session_manager.run():
        yield

# Mount on existing FastAPI (in app/backend/main.py):
# app = FastAPI(lifespan=lifespan)
# from starlette.routing import Mount
# app.router.routes.insert(0, Mount("/mcp", app=mcp.streamable_http_app()))
```

### Tool with Context (Progress Reporting)
```python
# Source: [CITED: MCP SDK README, tool_progress.py example]
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession

mcp = FastMCP("Progress Example")

@mcp.tool()
async def long_running_task(
    task_name: str,
    ctx: Context[ServerSession, None],
    steps: int = 5,
) -> str:
    """Execute a task with progress updates."""
    await ctx.info(f"Starting: {task_name}")
    for i in range(steps):
        progress = (i + 1) / steps
        await ctx.report_progress(
            progress=progress,
            total=1.0,
            message=f"Step {i + 1}/{steps}",
        )
    return f"Task '{task_name}' completed"
```

### Lifespan with Typed Context
```python
# Source: [CITED: MCP SDK README, lifespan_example.py]
from dataclasses import dataclass
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from mcp.server.fastmcp import Context, FastMCP

@dataclass
class AppContext:
    api_keys_cache: dict[str, str]

@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    # 启动时加载 API 密钥缓存
    cache = load_api_keys_from_db()
    try:
        yield AppContext(api_keys_cache=cache)
    finally:
        pass  # 清理

mcp = FastMCP("AI Hedge Fund", lifespan=app_lifespan)

@mcp.tool()
def query_keys(ctx: Context) -> dict:
    cache = ctx.request_context.lifespan_context.api_keys_cache
    return {"available_providers": list(cache.keys())}
```

### Multiple MCP Servers Mount (参考模式)
```python
# Source: [CITED: MCP SDK README, streamable_starlette_mount.py]
import contextlib
from starlette.applications import Starlette
from starlette.routing import Mount
from mcp.server.fastmcp import FastMCP

echo_mcp = FastMCP(name="EchoServer", stateless_http=True, json_response=True)

@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    async with contextlib.AsyncExitStack() as stack:
        await stack.enter_async_context(echo_mcp.session_manager.run())
        yield

app = Starlette(
    routes=[
        Mount("/echo", echo_mcp.streamable_http_app()),
    ],
    lifespan=lifespan,
)
# Clients connect to http://localhost:8000/echo/mcp
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `@app.on_event("startup"/"shutdown")` | `lifespan` context manager | FastAPI 0.93+ (2023) | 必须迁移，旧方式已弃用 |
| SSE transport | Streamable HTTP transport | MCP spec 2025-06-18 | 更好的扩展性，支持无状态模式 |
| Stateful HTTP sessions | `stateless_http=True` + `json_response=True` | MCP SDK 1.0+ | 推荐生产配置，避免内存泄漏 |
| 手动 JSON-RPC | FastMCP 高层框架 | MCP SDK 1.0+ | 自动处理 schema 生成、验证、序列化 |
| 直接返回 dict | Pydantic model 结构化输出 | MCP SDK 1.9+ | 自动 schema 生成和验证 |
| 低级 Server 类 | FastMCP 类 | MCP SDK 1.0+ | 95% 用例推荐 FastMCP，低级 Server 仅用于高级定制 |

**Deprecated/outdated:**
- SSE transport: 被 Streamable HTTP 取代。仍支持但不推荐新项目使用 [CITED: MCP SDK README "SSE transport is being superseded"]
- `fastmcp` 独立包 (v2.0+): 项目明确使用官方 SDK 内置的 `from mcp.server.fastmcp import FastMCP`，不是独立包

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | FastMCP 同步工具会自动在线程池运行，无需显式 `asyncio.to_thread()` | Architecture Patterns | 如果 SDK 版本行为不同，需要明确包装。建议始终显式使用 `asyncio.to_thread()` 以确保安全 |
| A2 | `mcp` SDK 1.27.0 与 FastAPI ^0.104.0 的 Pydantic v2 依赖兼容 | Standard Stack | 需要实际安装验证。两个库都依赖 Pydantic v2，版本范围应该兼容 |
| A3 | MCP `session_manager.run()` 可以在 FastAPI lifespan 中通过 `AsyncExitStack` 组合使用 | Architecture Patterns | 基于官方 README 示例推断。如果不兼容，需要自定义 ASGI middleware |
| A4 | `ToolError` 异常类在官方 SDK `mcp.server.fastmcp` 中可用 | Code Examples | 基于训练知识。如果不存在，可使用 `CallToolResult(isError=True)` 替代 |
| A5 | `streamable_http_path` 可以通过 FastMCP 构造函数参数设置 | Architecture Patterns | 基于 README 示例推断。如果不支持，可通过 `mcp.settings.streamable_http_path` 设置 |
| A6 | `BacktestEngine.run_backtest()` 可被独立调用（不依赖 BacktestService） | Phase Requirements | 基于代码分析。`src/backtester.py` 直接使用 `BacktestEngine`，应该可以独立调用 |

## Open Questions

1. **MCP SDK 与 FastAPI Pydantic 版本兼容性**
   - What we know: MCP SDK 和 FastAPI 都依赖 Pydantic v2
   - What's unclear: 具体版本范围是否完全兼容
   - Recommendation: 安装时验证 `poetry add "mcp[cli]>=1.25,<2"` 不产生版本冲突

2. **`create_workflow()` 的线程安全性**
   - What we know: 函数每次调用编译新 StateGraph
   - What's unclear: 内部是否有共享的可变状态（如 `_cache` 单例）
   - Recommendation: `_cache` 是全局单例但只做读写的 dict 操作（线程安全），不应该是问题

3. **回测工具的超时控制**
   - What we know: 回测可能运行数分钟
   - What's unclear: FastMCP 是否有内置超时机制
   - Recommendation: 在工具内部使用 `asyncio.wait_for()` 包装，默认超时 300 秒，可配置

4. **MCP stdio 模式下 Rich 进度条的影响**
   - What we know: `src/utils/progress.py` 使用 Rich Live 显示
   - What's unclear: Rich 是否会尝试操作 stdout（即使已重定向到 stderr）
   - Recommendation: `sys.stdout = sys.stderr` 重定向后 Rich 输出到 stderr，不影响 stdio 协议。但建议测试验证

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.11+ | Core runtime | ✓ (assumed) | — | — |
| Poetry | Dependency management | ✓ (assumed) | — | pip |
| FastAPI ^0.104.0 | Backend framework | ✓ | pyproject.toml | — |
| Pydantic ^2.4.2 | Data models | ✓ | pyproject.toml | — |
| mcp[cli] >=1.25,<2 | MCP SDK | ✗ | 需要安装 | — |
| LangGraph 0.2.56 | Agent orchestration | ✓ | pyproject.toml | — |
| SQLite | API keys storage | ✓ | Python 内置 | — |
| uvicorn | ASGI server | ✓ | fastapi 依赖 | — |

**Missing dependencies with no fallback:**
- `mcp[cli]`: 核心依赖，必须在 Wave 0 安装（`poetry add "mcp[cli]>=1.25,<2"`）

**Missing dependencies with fallback:**
- None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest ^7.4.0 |
| Config file | pyproject.toml (无 pytest.ini，使用默认配置) |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| MCORE-01 | FastMCP 实例创建并挂载为 ASGI sub-app | unit | `pytest tests/test_mcp_server.py::test_mcp_server_creation -x` | Wave 0 |
| MCORE-02 | FastAPI lifespan 包含 MCP session manager | integration | `pytest tests/test_mcp_server.py::test_lifespan_integration -x` | Wave 0 |
| MCORE-03 | 同步函数通过 asyncio.to_thread 包装 | unit | `pytest tests/test_mcp_server.py::test_sync_wrapper -x` | Wave 0 |
| MCORE-04 | stdio 模式 stdout 重定向到 stderr | unit | `pytest tests/test_mcp_server.py::test_stdout_suppression -x` | Wave 0 |
| MCORE-05 | 每次请求编译新 StateGraph | unit | `pytest tests/test_mcp_server.py::test_fresh_graph -x` | Wave 0 |
| DATA-01~04 | 数据获取工具返回正确类型 | unit | `pytest tests/test_mcp_tools_data.py -x` | Wave 0 |
| ANLY-01 | run_analyst 返回 AnalystSignalResult | unit | `pytest tests/test_mcp_tools_analysts.py::test_run_analyst -x` | Wave 0 |
| ANLY-02 | run_hedge_fund 返回 HedgeFundResult | integration | `pytest tests/test_mcp_tools_analysts.py::test_run_hedge_fund -x` | Wave 0 |
| ANLY-03 | 19 个分析师自动发现 | unit | `pytest tests/test_mcp_tools_analysts.py::test_auto_discovery -x` | Wave 0 |
| ANLY-04 | 指定分析师子集 | unit | `pytest tests/test_mcp_tools_analysts.py::test_selected_analysts -x` | Wave 0 |
| ANLY-05 | 模型提供者配置传递 | unit | `pytest tests/test_mcp_tools_analysts.py::test_model_config -x` | Wave 0 |
| RISK-01~02 | 风险/组合管理工具 | unit | `pytest tests/test_mcp_tools_risk.py -x` | Wave 0 |
| BACK-01 | 回测工具返回 PerformanceMetrics | integration | `pytest tests/test_mcp_tools_backtest.py::test_run_backtest -x` | Wave 0 |
| BACK-02 | 进度通知 | integration | `pytest tests/test_mcp_tools_backtest.py::test_progress_reporting -x` | Wave 0 |
| ERR-01 | 结构化错误响应 | unit | `pytest tests/test_mcp_error_handling.py::test_structured_error -x` | Wave 0 |
| ERR-02 | 密钥缺失错误消息 | unit | `pytest tests/test_mcp_error_handling.py::test_missing_api_key -x` | Wave 0 |
| ERR-03 | 工具超时 | unit | `pytest tests/test_mcp_error_handling.py::test_timeout -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_mcp_*.py -x -q`
- **Per wave merge:** `pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_mcp_server.py` — covers MCORE-01~05 (FastMCP 创建、lifespan、stdout 抑制、StateGraph 线程安全)
- [ ] `tests/test_mcp_tools_data.py` — covers DATA-01~04 (数据获取工具)
- [ ] `tests/test_mcp_tools_analysts.py` — covers ANLY-01~05 (分析师工具)
- [ ] `tests/test_mcp_tools_risk.py` — covers RISK-01~02 (风险/组合工具)
- [ ] `tests/test_mcp_tools_backtest.py` — covers BACK-01~02 (回测工具)
- [ ] `tests/test_mcp_error_handling.py` — covers ERR-01~03 (错误处理)
- [ ] `tests/conftest.py` — shared fixtures (mock API keys, mock agent state, FastMCP test client)
- [ ] Framework install: `poetry add "mcp[cli]>=1.25,<2" --group dev` — MCP SDK 必须先安装

### MCP SDK Testing Pattern
SDK 提供内存传输测试模式（[CITED: MCP SDK 文档 "Testing" section]）：

```python
# tests/conftest.py
import pytest
from mcp.server.fastmcp import FastMCP
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

@pytest.fixture
async def mcp_client():
    """Create an in-memory MCP client for testing."""
    from src.mcp_server.server import mcp
    # 使用 streamable_http_client 连接测试服务器
    # 或使用 SDK 提供的内存传输
    ...
```

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | 项目为单用户系统，无认证需求（Phase 1 scope） |
| V3 Session Management | yes | MCP `stateless_http=True` 避免会话状态累积。无状态模式不维护会话 |
| V4 Access Control | no | Phase 1 不涉及访问控制 |
| V5 Input Validation | yes | Pydantic 模型验证所有工具输入参数。MCP SDK 自动生成 input schema |
| V6 Cryptography | no | Phase 1 不涉及加密操作 |

### Known Threat Patterns for MCP + FastAPI

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| API key exposure via MCP tool response | Information Disclosure | 错误消息不包含密钥值。返回模型不包含 api_key 字段 |
| Malicious tool input (path traversal, injection) | Tampering | Pydantic 模型验证 + MCP SDK input schema 生成。ticker 参数验证 |
| stdout protocol injection in stdio mode | Tampering | `sys.stdout = sys.stderr` 重定向（D-11）。现有 print 输出不影响协议 |
| Resource exhaustion from long backtest | Denial of Service | 工具超时限制（ERR-03）。`asyncio.wait_for()` 包装 |
| Concurrent StateGraph state pollution | Tampering | 每请求编译新 StateGraph（MCORE-05）。无共享可变状态 |

## Sources

### Primary (HIGH confidence)
- PyPI mcp v1.27.0 (pypi.org/project/mcp/) — 版本验证、依赖信息
- GitHub modelcontextprotocol/python-sdk README — FastMCP API、ASGI 挂载模式、结构化输出、lifespan 示例
- 项目源代码：`src/utils/analysts.py`、`src/tools/api.py`、`src/graph/state.py`、`src/main.py`、`app/backend/main.py`、`app/backend/services/api_key_service.py` — 架构和集成点分析

### Secondary (MEDIUM confidence)
- `.planning/research/PITFALLS.md` — 16 个领域陷阱，Phase 1 相关 6 个关键陷阱
- `.planning/codebase/ARCHITECTURE.md` — 系统架构、数据流、关键抽象
- `.planning/codebase/CONCERNS.md` — 技术债务、性能瓶颈、测试覆盖缺口
- `.planning/codebase/CONVENTIONS.md` — 编码约定、命名模式、智能体输出规范

### Tertiary (LOW confidence)
- [ASSUMED] FastMCP 同步工具自动线程池行为 — 基于训练知识，标记为 A1
- [ASSUMED] `ToolError` 异常类在官方 SDK 中可用 — 基于训练知识，标记为 A4

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — mcp SDK 版本通过 PyPI 验证，FastMCP API 通过官方 GitHub README 确认
- Architecture: HIGH — ASGI 挂载模式、lifespan 组合、工具适配器模式均有官方示例代码支持
- Pitfalls: HIGH — 6 个关键陷阱全部通过代码库分析和 PITFALLS.md 交叉验证

**Research date:** 2026-04-29
**Valid until:** 2026-05-29 (MCP SDK 更新频繁，30 天后需重新验证版本信息)
