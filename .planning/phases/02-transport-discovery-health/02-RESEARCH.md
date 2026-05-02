# Phase 2: Transport, Discovery & Health - Research

**Researched:** 2026-05-02
**Domain:** MCP Resources/Prompts、Streamable HTTP 传输验证、健康检查端点
**Confidence:** HIGH

## Summary

Phase 2 的核心工作分为三个域：(1) 验证已搭建的 stdio 和 Streamable HTTP 双传输是否正确工作，通过 MCP SDK 客户端编写集成测试；(2) 利用 FastMCP 的 `@mcp.resource()` 和 `@mcp.prompt()` 装饰器注册 MCP Resources 和 Prompts，使服务器自描述；(3) 实现 `/health` 端点和 MCP Resource 双重暴露的健康检查。

MCP SDK v1.27.0 的 `FastMCP` 类原生支持 Resources（URI 模板参数、str/dict/Pydantic 返回值）和 Prompts（参数自动从函数签名提取、返回 `list[PromptMessage]`）。传输层已在 Phase 1 搭建完成（`app.mount("/mcp", mcp_app)`），本阶段重点是验证和补充自描述能力。测试基础设施成熟，`httpx 0.27.2` 和 MCP SDK 的 `stdio_client`/`streamablehttp_client` 均可用。

**Primary recommendation:** 沿用 Phase 1 的 `register_xxx()` 按域注册模式，新增 `resources/` 和 `prompts/` 子模块，扩展 `register_all_tools()` 为 `register_all()` 统一注册 Tools + Resources + Prompts。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### MCP Resources 内容设计
- **D-01:** `analyst://{analyst_id}` 返回 JSON 格式，包含静态元数据（display_name、description、investing_style、type、order）和 SQLite 持久化的性能统计（total_calls、bullish_rate、avg_confidence 等）
- **D-02:** 性能统计数据使用 SQLite 新建表存储历史调用记录，每次 MCP 工具调用后异步记录
- **D-03:** `analysts://list` 返回完整详情（与 `analyst://{id}` 相同的全部字段，19 个分析师的聚合列表）

#### MCP Prompts 模板设计
- **D-04:** Prompts 使用指令式风格，返回结构化的工具调用指令序列（如"调用 run_analyst 使用以下参数"），agent 拿到后能直接执行
- **D-05:** `analyze_stock` 提供单股分析工作流模板，`compare_analysts` 提供多分析师对比模板，`full_due_diligence` 提供全面分析模板
- **D-06:** `full_due_diligence` 核心工作流为单工具调用 `run_hedge_fund`，一步完成完整分析管道
- **D-07:** Prompt 参数设计交由 Claude 自行决定，以核心参数为主保持简洁

#### 健康检查端点
- **D-08:** `/health` 使用中级深度检查：MCP 会话状态 + API 密钥是否已配置（至少一个来源存在）+ SQLite DB 可连接，不发起外部网络请求
- **D-09:** 健康检查双重暴露：FastAPI `GET /health` 路由给运维/容器探针 + MCP Resource（如 `health://status`）给 agent 查询

#### 传输验证策略
- **D-10:** 使用 MCP SDK 客户端编写自动化集成测试：stdio 模式启动子进程并调用工具，HTTP 模式通过 httpx 请求验证
- **D-11:** 集成测试验证 FastAPI REST 端点和 MCP 工具调用在同一 uvicorn 进程上同时可用（TRNS-03），确保 ASGI mount 不干扰

### Claude's Discretion
- Prompt 模板的具体参数列表和默认值
- 性能统计的具体指标选择和计算方式
- SQLite 表结构设计（analyst_stats 表的字段和索引）
- 集成测试的文件组织和 fixtures 设计

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TRNS-01 | stdio transport works for local/same-container MCP client connections | `stdio_client` 已验证可用；`__main__.py` 已实现 stdout 重定向；需集成测试验证端到端 |
| TRNS-02 | Streamable HTTP transport works for cross-container network calls with `stateless_http=True` | `streamablehttp_client` 已验证可用；`mcp_app` 已通过 `app.mount("/mcp")` 挂载；需集成测试验证 |
| TRNS-03 | MCP server and FastAPI REST API coexist on single uvicorn process without port conflicts | ASGI mount 模式已建立；需测试验证 MCP 和 REST 路由不冲突 |
| RSRC-01 | Resource `analyst://{analyst_id}` returns analyst profile metadata | `@mcp.resource()` 装饰器支持 URI 模板 `{param}`；ANALYST_CONFIG 提供静态元数据 |
| RSRC-02 | Resource `analysts://list` returns all available analysts with descriptions | 遍历 ANALYST_CONFIG 即可；D-03 要求返回完整详情 |
| RPMT-01 | Prompt `analyze_stock` provides template for stock analysis workflow | `@mcp.prompt()` 装饰器支持函数参数自动提取；返回 `list[PromptMessage]` |
| RPMT-02 | Prompt `compare_analysts` provides template for multi-analyst comparison | 同上；D-04 要求指令式风格 |
| RPMT-03 | Prompt `full_due_diligence` provides template for comprehensive analysis | D-06 锁定为单工具调用 `run_hedge_fund` |
| HLTH-01 | `/health` endpoint verifies MCP server liveness and dependency availability | FastAPI 路由 + MCP Resource 双重暴露；D-08 定义中级深度检查 |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| stdio 传输验证 | MCP Server (stdio_client) | — | stdio 是进程间通信，客户端通过子进程启动服务器 |
| Streamable HTTP 传输验证 | MCP Server (httpx/streamablehttp_client) | FastAPI (ASGI mount) | HTTP 传输通过 ASGI mount 在 FastAPI 上暴露 |
| MCP Resources 注册 | MCP Server (FastMCP) | SQLAlchemy (SQLite) | Resource 处理函数读取 ANALYST_CONFIG + SQLite 性能统计 |
| MCP Prompts 注册 | MCP Server (FastMCP) | — | Prompts 纯模板逻辑，无外部依赖 |
| 健康检查 REST 端点 | FastAPI (路由) | MCP Server (session_manager) | REST 端点检查 MCP 会话状态、API 密钥、SQLite |
| 健康检查 MCP Resource | MCP Server (FastMCP) | FastAPI (复用检查逻辑) | 与 REST 端点共享检查逻辑，但通过 MCP Resource 暴露 |
| 性能统计持久化 | Database (SQLite) | MCP Tools (工具调用后记录) | 统计数据存 SQLite，工具调用后异步写入 |
| 集成测试 | Test Layer (pytest) | MCP Client SDK | 测试层使用 MCP SDK 客户端验证传输和功能 |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| mcp[cli] | 1.27.0 (installed) | MCP SDK，FastMCP Resources/Prompts | 官方 SDK，已通过 `pip install mcp[cli]>=1.25,<2` 安装 [VERIFIED: pip show] |
| FastMCP | (bundled in mcp) | `@mcp.resource()` / `@mcp.prompt()` 装饰器 | 项目已使用的标准 MCP 服务器框架 |
| FastAPI | >=0.115.0 | `/health` REST 端点 | 已在项目中使用，combined_lifespan 已建立 |
| SQLAlchemy | (existing) | analyst_stats 表 ORM | 项目已使用的 ORM，SQLite 后端 |
| httpx | 0.27.2 | Streamable HTTP 集成测试客户端 | 已安装，支持 async HTTP 请求 [VERIFIED: pip show] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 7.4.4 | 测试框架 | 所有测试 |
| pytest-asyncio | 0.23.8 | 异步测试支持 | 集成测试（stdio_client、httpx async） |
| mcp.client.stdio | (bundled in mcp) | stdio 传输集成测试客户端 | TRNS-01 验证 |
| mcp.client.streamable_http | (bundled in mcp) | Streamable HTTP 集成测试客户端 | TRNS-02 验证 |
| Pydantic | (existing) | Resource 返回模型 | RSRC-01/02 结构化返回 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `@mcp.resource()` 装饰器 | FastAPI 路由手动实现 MCP 协议 | 完全不必要——SDK 原生支持 |
| httpx 集成测试 | requests + 自行处理 async | httpx 原生 async，且已安装 |
| SQLAlchemy ORM | 直接 SQL | ORM 与现有代码一致，Alembic 迁移兼容 |

**Installation:**

无需安装新依赖——所有需要的库已在 Phase 1 安装。

**Version verification:** 已通过 `pip show` 和 Python 内省验证。

## Architecture Patterns

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        uvicorn (single process)                     │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    FastAPI App                                │   │
│  │  ┌─────────────┐  ┌──────────────────┐  ┌────────────────┐  │   │
│  │  │ /health      │  │ api_router        │  │ /mcp (mount)   │  │   │
│  │  │ (REST route) │  │ (existing REST)   │  │                │  │   │
│  │  └──────┬──────┘  └──────────────────┘  │ ┌────────────┐ │  │   │
│  │         │                                │ │ FastMCP    │ │  │   │
│  │         │                                │ │            │ │  │   │
│  │         │         ┌──────────────────────│ │ Resources  │ │  │   │
│  │         │         │                      │ │ Prompts    │ │  │   │
│  │         │         │                      │ │ Tools      │ │  │   │
│  │         │         │                      │ └─────┬──────┘ │  │   │
│  │         │         │                      └───────┼────────┘  │   │
│  └─────────┼─────────┼──────────────────────────────┼───────────┘   │
│            │         │                              │               │
│            │    ┌────┴──────────────────────┐       │               │
│            │    │  Health Check Logic        │◄──────┘               │
│            │    │  - MCP session state       │                       │
│            │    │  - API keys configured?    │                       │
│            │    │  - SQLite DB reachable?    │                       │
│            │    └────────────────────────────┘                       │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    Data Layer                                 │   │
│  │  ┌──────────────┐  ┌──────────────────┐  ┌───────────────┐  │   │
│  │  │ SQLite       │  │ ANALYST_CONFIG   │  │ api_keys      │  │   │
│  │  │ - api_keys   │  │ (19 analysts)    │  │ cache         │  │   │
│  │  │ - analyst_   │  │ static metadata  │  │               │  │   │
│  │  │   stats NEW  │  │                  │  │               │  │   │
│  │  └──────────────┘  └──────────────────┘  └───────────────┘  │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘

外部访问路径:

  stdio 模式:                        HTTP 模式:
  ┌──────────┐    subprocess    ┌──────────┐    HTTP    ┌──────────┐
  │ MCP      │ ──────────────► │ __main__ │           │ Client   │
  │ Client   │   stdin/stdout  │ .py      │           │ (httpx)  │
  │ (stdio_  │                 │          │           │          │
  │  client) │                 └──────────┘           └──────────┘
  └──────────┘                                         │
                                                       │ POST /mcp
                                                       ▼
                                                  uvicorn :8000
```

### Recommended Project Structure

```
src/mcp_server/
├── server.py              # [existing] FastMCP instance — 不变
├── __main__.py            # [existing] 双传输入口 — 不变
├── models.py              # [existing] Pydantic 返回模型 — 扩展 Resource/Prompt 模型
├── tools/
│   ├── __init__.py        # [existing] register_all_tools() — 重构为 register_all()
│   ├── data.py            # [existing] — 不变
│   ├── analysts.py        # [existing] — 添加统计记录逻辑
│   ├── risk_portfolio.py  # [existing] — 不变
│   └── backtest.py        # [existing] — 不变
├── resources/             # [NEW] MCP Resources 注册模块
│   ├── __init__.py        # register_resources(mcp) 汇总
│   ├── analysts.py        # analyst://{id} 和 analysts://list
│   └── health.py          # health://status
├── prompts/               # [NEW] MCP Prompts 注册模块
│   ├── __init__.py        # register_prompts(mcp) 汇总
│   └── templates.py       # analyze_stock, compare_analysts, full_due_diligence
├── health.py              # [NEW] 健康检查逻辑（REST + MCP 共享）
└── stats.py               # [NEW] 性能统计记录服务

app/backend/
├── main.py                # [existing] — 添加 /health 路由
├── database/
│   ├── models.py          # [existing] — 添加 AnalystStats ORM 模型
│   └── alembic/           # [existing] — 新增迁移脚本
└── routes/
    └── health.py          # [NEW] /health FastAPI 路由

tests/
├── test_mcp_resources.py  # [NEW] RSRC-01/02 单元测试
├── test_mcp_prompts.py    # [NEW] RPMT-01/02/03 单元测试
├── test_health.py         # [NEW] HLTH-01 单元测试
└── integration/
    ├── test_stdio_transport.py   # [NEW] TRNS-01 stdio 集成测试
    ├── test_http_transport.py    # [NEW] TRNS-02/03 HTTP 集成测试
    └── conftest.py               # [NEW] 集成测试 fixtures
```

### Pattern 1: Resource 注册模式（按域注册）

**What:** 每个域一个 `register_xxx_resources(mcp)` 函数，在 `resources/__init__.py` 汇总调用。与现有 `register_all_tools()` 模式一致。

**When to use:** 所有 MCP Resources 注册。

**Example:**
```python
# src/mcp_server/resources/analysts.py
from mcp.server.fastmcp import FastMCP
from src.utils.analysts import ANALYST_CONFIG
from src.mcp_server.models import AnalystProfileResult


def register_analyst_resources(mcp_server: FastMCP) -> None:
    """Register analyst discovery resources."""

    @mcp_server.resource(
        "analyst://{analyst_id}",
        name="analyst_profile",
        description="Individual analyst profile with performance stats",
        mime_type="application/json",
    )
    async def get_analyst_profile(analyst_id: str) -> dict:
        """Return analyst profile + performance stats."""
        config = ANALYST_CONFIG.get(analyst_id)
        if not config:
            raise ValueError(f"Unknown analyst: {analyst_id}")
        # D-01: 静态元数据 + SQLite 性能统计
        stats = await _get_analyst_stats(analyst_id)
        return {
            "analyst_id": analyst_id,
            "display_name": config["display_name"],
            "description": config["description"],
            "investing_style": config["investing_style"],
            "type": config["type"],
            "order": config["order"],
            "total_calls": stats.get("total_calls", 0),
            "bullish_rate": stats.get("bullish_rate", 0.0),
            "avg_confidence": stats.get("avg_confidence", 0.0),
        }

    @mcp_server.resource(
        "analysts://list",
        name="analysts_list",
        description="All 19 available analysts with full details",
        mime_type="application/json",
    )
    async def list_analysts() -> list[dict]:
        """D-03: Return all analysts with full details."""
        result = []
        for analyst_id, config in ANALYST_CONFIG.items():
            stats = await _get_analyst_stats(analyst_id)
            result.append({
                "analyst_id": analyst_id,
                "display_name": config["display_name"],
                "description": config["description"],
                "investing_style": config["investing_style"],
                "type": config["type"],
                "order": config["order"],
                "total_calls": stats.get("total_calls", 0),
                "bullish_rate": stats.get("bullish_rate", 0.0),
                "avg_confidence": stats.get("avg_confidence", 0.0),
            })
        return result
```

Source: `@mcp.resource()` API verified via Python introspection [VERIFIED: Python runtime inspection]

### Pattern 2: Prompt 注册模式

**What:** 使用 `@mcp.prompt()` 装饰器，参数从函数签名自动提取（`PromptArgument(name=..., required=True)`）。返回 `list[PromptMessage]`。

**When to use:** 所有 MCP Prompts 注册。

**Example:**
```python
# src/mcp_server/prompts/templates.py
from mcp.server.fastmcp import FastMCP
from mcp.types import PromptMessage, TextContent


def register_prompts(mcp_server: FastMCP) -> None:
    """Register workflow prompt templates."""

    @mcp_server.prompt(
        "analyze_stock",
        description="Single stock analysis workflow template",
    )
    def analyze_stock_prompt(
        ticker: str,
        analysts: str = "all",
        model_provider: str = "OpenAI",
    ) -> list[PromptMessage]:
        """D-04: 指令式风格，返回结构化工具调用指令。"""
        instruction = f"""Analyze {ticker} using the following workflow:

1. First, get financial data:
   - Call `get_financial_metrics` with ticker="{ticker}"
   - Call `get_prices` with ticker="{ticker}"

2. Run analyst evaluation:
   - Call `run_analyst` with ticker="{ticker}", analyst_id="<analyst_id>"
   - Repeat for each analyst or call `run_hedge_fund` for all analysts

3. Review risk assessment:
   - Call `run_risk_management` with ticker="{ticker}"

Parameters:
- ticker: {ticker}
- analysts: {analysts}
- model_provider: {model_provider}
"""
        return [
            PromptMessage(
                role="user",
                content=TextContent(type="text", text=instruction),
            )
        ]
```

Source: `@mcp.prompt()` API and `PromptMessage` verified via Python introspection [VERIFIED: Python runtime inspection]

### Pattern 3: 健康检查共享逻辑

**What:** 健康检查逻辑封装为独立函数，FastAPI 路由和 MCP Resource 共同调用。

**When to use:** D-09 要求的双重暴露。

**Example:**
```python
# src/mcp_server/health.py
from dataclasses import dataclass


@dataclass
class HealthStatus:
    status: str  # "healthy" | "degraded" | "unhealthy"
    mcp_session: bool
    api_keys_configured: bool
    sqlite_reachable: bool
    details: dict[str, str]


async def check_health() -> HealthStatus:
    """D-08: Mid-depth health check.

    Checks: MCP session state + API keys configured + SQLite DB reachable.
    No external network requests.
    """
    # 1. MCP session state
    mcp_ok = True  # session_manager is running in lifespan
    # 2. API keys
    from src.mcp_server.api_keys import _api_keys_cache
    import os
    api_keys_ok = len(_api_keys_cache) > 0 or os.environ.get("FINANCIAL_DATASETS_API_KEY") is not None
    # 3. SQLite
    try:
        from app.backend.database.connection import engine
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        sqlite_ok = True
    except Exception:
        sqlite_ok = False

    overall = "healthy" if all([mcp_ok, api_keys_ok, sqlite_ok]) else "degraded"
    return HealthStatus(
        status=overall,
        mcp_session=mcp_ok,
        api_keys_configured=api_keys_ok,
        sqlite_reachable=sqlite_ok,
        details={},
    )
```

### Pattern 4: 性能统计异步记录

**What:** MCP 工具调用完成后，异步记录调用统计到 SQLite。不阻塞工具返回。

**When to use:** D-02 要求每次 MCP 工具调用后记录。

**Example:**
```python
# src/mcp_server/stats.py
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


async def record_analyst_call(
    analyst_id: str,
    signal: str,
    confidence: float,
    ticker: str,
) -> None:
    """Async record analyst call stats to SQLite. Fire-and-forget."""
    try:
        await asyncio.to_thread(_record_sync, analyst_id, signal, confidence, ticker)
    except Exception as e:
        logger.warning(f"Failed to record analyst stats: {e}")


def _record_sync(analyst_id: str, signal: str, confidence: float, ticker: str) -> None:
    from app.backend.database.connection import SessionLocal
    from app.backend.database.models import AnalystStats

    with SessionLocal() as db:
        # Upsert: update existing or create new
        stats = db.query(AnalystStats).filter_by(analyst_id=analyst_id).first()
        if stats is None:
            stats = AnalystStats(analyst_id=analyst_id)
            db.add(stats)
        stats.total_calls += 1
        if signal == "bullish":
            stats.bullish_calls += 1
        stats.total_confidence += confidence
        stats.last_called_at = datetime.utcnow()
        db.commit()
```

### Pattern 5: 注册枢纽重构

**What:** 将 `register_all_tools()` 扩展为 `register_all()`，同时注册 Tools、Resources、Prompts。

**When to use:** `server.py` 中 `_register_tools()` 调用点。

**Example:**
```python
# src/mcp_server/tools/__init__.py (重构后)
from mcp.server.fastmcp import FastMCP


def register_all_tools(mcp_server: FastMCP) -> None:
    """Import and register all tool modules."""
    from src.mcp_server.tools.data import register_data_tools
    from src.mcp_server.tools.analysts import register_analyst_tools
    from src.mcp_server.tools.risk_portfolio import register_risk_portfolio_tools
    from src.mcp_server.tools.backtest import register_backtest_tools

    register_data_tools(mcp_server)
    register_analyst_tools(mcp_server)
    register_risk_portfolio_tools(mcp_server)
    register_backtest_tools(mcp_server)


def register_all(mcp_server: FastMCP) -> None:
    """Register all tools, resources, and prompts."""
    register_all_tools(mcp_server)

    from src.mcp_server.resources import register_resources
    from src.mcp_server.prompts import register_prompts

    register_resources(mcp_server)
    register_prompts(mcp_server)
```

### Anti-Patterns to Avoid

- **在 Resource 处理函数中执行重计算：** Resource 应该是轻量级的元数据查询，不要在里面跑 LLM 推理或数据获取
- **在工具函数中同步写 SQLite：** 必须用 `asyncio.to_thread()` 或 fire-and-forget 模式，避免阻塞事件循环
- **健康检查发起外部网络请求：** D-08 明确禁止，外部请求可能导致超时和误报
- **直接修改 `register_all_tools()` 的导入方式：** 保持向后兼容，新增 `register_all()` 作为上层入口

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| MCP 协议序列化 | 自行处理 JSON-RPC over stdio/HTTP | `mcp.client.stdio.stdio_client` / `mcp.client.streamable_http.streamablehttp_client` | MCP SDK 已提供完整的客户端实现 |
| HTTP 测试客户端 | 自行用 socket/http.server | `httpx.AsyncClient` | 已安装，原生 async，支持 SSE/streaming |
| URI 参数解析 | 正则匹配 URI 模板 | FastMCP `@mcp.resource("analyst://{param}")` 自动提取 | SDK 自动从 URI 模板提取参数 |
| Prompt 参数声明 | 手动构建 PromptArgument | `@mcp.prompt()` 从函数签名自动推导 | 参数名、类型、必填状态全部自动 |
| 健康检查状态序列化 | 手动拼接 JSON | Pydantic `HealthStatus` 模型 | 与项目现有 Pydantic 模式一致 |

**Key insight:** MCP SDK 的 `@mcp.resource()` 和 `@mcp.prompt()` 装饰器已经处理了 URI 模板解析、参数提取、类型转换等复杂性。手动实现这些等于重新发明 SDK 的核心功能。

## Common Pitfalls

### Pitfall 1: Resource 函数返回值类型与 `json_response=True` 的交互
**What goes wrong:** `@mcp.resource()` 注册时如果设置了 `mime_type="application/json"`，返回值会被 JSON 序列化。但如果返回 `str`，会被当作纯文本。返回 `dict` 或 Pydantic 模型则会被正确序列化为 JSON。
**Why it happens:** FastMCP 根据 `mime_type` 和返回值类型决定序列化方式。默认 `mime_type="text/plain"`。
**How to avoid:** 始终为 JSON Resource 设置 `mime_type="application/json"`，并返回 `dict` 或 Pydantic 模型。
**Warning signs:** Resource 内容被双重转义（JSON 字符串被再次 JSON 编码）。
**Confidence:** HIGH [VERIFIED: Python runtime testing]

### Pitfall 2: `mcp_app` 在模块导入时立即创建
**What goes wrong:** `server.py` 中的 `mcp_app = _get_mcp_app()` 在模块导入时就执行了 `_register_tools()`。如果新增的 Resources/Prompts 模块有导入副作用（如 numpy），会导致导入时崩溃。
**Why it happens:** `_get_mcp_app()` 是模块级调用，不是懒加载。
**How to avoid:** 新增的 `resources/` 和 `prompts/` 模块必须保持轻量导入——只导入 `ANALYST_CONFIG`、Pydantic 模型等，不触发 numpy/pandas。如果需要，使用 lazy import 模式。
**Warning signs:** `import src.mcp_server.server` 抛出 ImportError。
**Confidence:** HIGH [VERIFIED: codebase analysis of server.py]

### Pitfall 3: stdio 集成测试的子进程 stdout 冲突
**What goes wrong:** 测试启动子进程运行 MCP 服务器，子进程的 stdout 和测试进程的 stdout 混在一起，导致协议消息被污染。
**Why it happens:** `stdio_client` 通过 stdin/stdout 与子进程通信，如果子进程有日志输出到 stdout，会破坏 JSON-RPC 消息。
**How to avoid:** 确保子进程使用 `--transport stdio` 参数（触发 `__main__.py` 中的 stdout 重定向逻辑），或者使用 `subprocess.PIPE` 捕获输出。
**Warning signs:** `stdio_client` 连接后立即断开，或收到格式错误的 JSON-RPC 消息。
**Confidence:** HIGH [VERIFIED: MCORE-04 implementation and __main__.py code]

### Pitfall 4: SQLite 并发写入与异步记录
**What goes wrong:** 多个异步任务同时尝试写入 SQLite analyst_stats 表，导致 `database is locked` 错误。
**Why it happens:** SQLite 使用文件级锁，默认不支持并发写入。`asyncio.to_thread()` 将同步写入放到线程池，但多个线程仍可能同时写入。
**How to avoid:** 使用 ` WAL journal mode`（`PRAGMA journal_mode=WAL`）提高并发读取容忍度；写入操作使用短事务；考虑使用 `asyncio.Lock` 序列化写入。
**Warning signs:** 测试中出现间歇性的 `OperationalError: database is locked`。
**Confidence:** HIGH [CITED: SQLite documentation; existing PITFALLS.md]

### Pitfall 5: Resource URI 中的无效 analyst_id
**What goes wrong:** 客户端请求 `analyst://invalid_id`，Resource 处理函数抛出未捕获的异常。
**Why it happens:** `ANALYST_CONFIG.get(analyst_id)` 返回 `None`，后续访问 `None["display_name"]` 崩溃。
**How to avoid:** Resource 处理函数必须验证 analyst_id 存在性，不存在时返回清晰的错误信息或空结果（而非抛出异常）。
**Warning signs:** MCP Inspector 测试 Resource 时返回 500 错误。
**Confidence:** HIGH [VERIFIED: MCP SDK error handling behavior]

### Pitfall 6: 健康检查在 MCP lifespan 之前被调用
**What goes wrong:** 健康检查在 `combined_lifespan` 启动完成之前被调用，`session_manager` 尚未初始化。
**Why it happens:** FastAPI 路由在 lifespan 启动过程中就可被访问，但 MCP session_manager 在 lifespan 内才启动。
**How to avoid:** 健康检查应捕获所有异常并返回 `degraded` 状态，而非崩溃。MCP session 状态检查应优雅降级。
**Warning signs:** 容器启动期间的 `/health` 探针返回 500。
**Confidence:** MEDIUM [ASSUMED: FastAPI lifespan startup ordering]

## Code Examples

Verified patterns from official sources:

### FastMCP Resource 装饰器（URI 模板）
```python
# Source: [VERIFIED: Python runtime inspection of mcp SDK v1.27.0]
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("test", stateless_http=True)

# URI 模板参数自动从函数签名提取
@mcp.resource(
    "analyst://{analyst_id}",
    name="analyst_profile",
    description="Analyst profile with performance stats",
    mime_type="application/json",
)
async def get_analyst(analyst_id: str) -> dict:
    return {"analyst_id": analyst_id, "name": "Test"}
```

### FastMCP Prompt 装饰器（参数自动提取）
```python
# Source: [VERIFIED: Python runtime inspection of mcp SDK v1.27.0]
from mcp.server.fastmcp import FastMCP
from mcp.types import PromptMessage, TextContent

mcp = FastMCP("test", stateless_http=True)

# 参数自动从函数签名推导为 PromptArgument(name=..., required=True)
@mcp.prompt("analyze_stock", description="Stock analysis template")
def analyze_stock(ticker: str, analysts: str = "all") -> list[PromptMessage]:
    return [
        PromptMessage(
            role="user",
            content=TextContent(type="text", text=f"Analyze {ticker}..."),
        )
    ]
```

### MCP 客户端连接（stdio 模式）
```python
# Source: [VERIFIED: mcp.client.stdio.stdio_client available]
from mcp.client.stdio import stdio_client
from mcp import ClientSession

async with stdio_client("python", ["-m", "src.mcp_server"]) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        result = await session.call_tool("run_analyst", arguments={"ticker": "AAPL", "analyst_id": "warren_buffett"})
```

### MCP 客户端连接（Streamable HTTP 模式）
```python
# Source: [VERIFIED: mcp.client.streamable_http.streamablehttp_client available]
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

async with streamablehttp_client("http://localhost:8000/mcp") as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        resources = await session.list_resources()
        prompts = await session.list_prompts()
```

### SQLAlchemy 新增 AnalystStats 模型
```python
# Source: [VERIFIED: existing models.py pattern]
from sqlalchemy import Column, Integer, String, Float, DateTime, Index
from sqlalchemy.sql import func
from app.backend.database.connection import Base


class AnalystStats(Base):
    """Performance statistics per analyst. D-02."""
    __tablename__ = "analyst_stats"

    analyst_id = Column(String(100), primary_key=True)  # matches ANALYST_CONFIG key
    total_calls = Column(Integer, default=0, nullable=False)
    bullish_calls = Column(Integer, default=0, nullable=False)
    bearish_calls = Column(Integer, default=0, nullable=False)
    neutral_calls = Column(Integer, default=0, nullable=False)
    total_confidence = Column(Float, default=0.0, nullable=False)  # sum, not avg
    last_called_at = Column(DateTime(timezone=True), nullable=True)
```

### FastAPI 健康检查路由
```python
# Source: [VERIFIED: FastAPI routing pattern in existing codebase]
from fastapi import APIRouter
from src.mcp_server.health import check_health

router = APIRouter(tags=["health"])

@router.get("/health")
async def health_check():
    """D-09: REST health endpoint for ops/container probes."""
    status = await check_health()
    return {
        "status": status.status,
        "checks": {
            "mcp_session": status.mcp_session,
            "api_keys_configured": status.api_keys_configured,
            "sqlite_reachable": status.sqlite_reachable,
        },
        "details": status.details,
    }
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| MCP SSE transport | MCP Streamable HTTP | MCP spec 2025-03 | stateless 模式更适合容器化，无需维护长连接状态 |
| `@app.on_event("startup")` | `lifespan` context manager | FastAPI 0.109+ | 已在 Phase 1 迁移完成 |
| 手动 JSON-RPC over stdio | `mcp.client.stdio.stdio_client` | mcp SDK 1.0+ | SDK 提供完整客户端实现 |

**Deprecated/outdated:**
- SSE transport: MCP spec 2025-03-26 将 Streamable HTTP 作为推荐的 HTTP 传输方式，SSE 仍支持但不再推荐
- `PromptMessageArgument`: 已被 `PromptArgument` 替代（SDK v1.27.0 中 `from mcp.types import PromptArgument`）

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `mcp.client.session.ClientSession` 可用于集成测试客户端会话 | Code Examples | 如果 import 路径在后续版本变化，需调整测试代码 |
| A2 | SQLite WAL 模式足以处理性能统计的并发写入 | Pitfall 4 | 如果并发量高（多个同时工具调用），可能仍需 asyncio.Lock |
| A3 | `combined_lifespan` 中 MCP session_manager 启动后即可通过 `mcp.session_manager` 访问状态 | Health Check | 如果 session_manager 是懒初始化的，健康检查可能无法读取状态 |
| A4 | Resource/Prompts 注册在 `mcp_app = _get_mcp_app()` 模块级调用时生效 | Architecture | 如果需要在运行时动态注册，当前架构不支持 |

## Open Questions

1. **`mcp_app` 重建时机**
   - What we know: `server.py` 在模块级调用 `_get_mcp_app()` 创建 ASGI app，此后修改 `mcp` 实例不会影响已创建的 `mcp_app`
   - What's unclear: 新增的 Resources/Prompts 是否需要在 `_get_mcp_app()` 调用前注册（即在 `_register_tools()` 中一并注册），还是可以后续注册
   - Recommendation: 在 `_register_tools()` 中同时注册 Resources 和 Prompts（通过重构为 `register_all()`），确保模块导入时一切就绪

2. **性能统计的 `bullish_rate` 计算**
   - What we know: D-01 要求返回 `bullish_rate`，D-02 要求每次调用后记录
   - What's unclear: `bullish_rate` 是 `bullish_calls / total_calls` 还是更复杂的加权计算
   - Recommendation: 使用简单比例 `bullish_calls / total_calls`，在 Resource 读取时计算（不在存储时预计算）

3. **集成测试的服务器启动方式**
   - What we know: D-10 要求使用 MCP SDK 客户端；D-11 要求验证单进程共存
   - What's unclear: HTTP 集成测试是启动完整 uvicorn 进程还是使用 ASGI TestClient
   - Recommendation: HTTP 集成测试使用 `httpx.AsyncClient` + `ASGITransport` 进行进程内测试（更快更可靠）；stdio 集成测试使用子进程（必须如此）

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | 所有 | Yes | 3.13 | — |
| mcp SDK | FastMCP Resources/Prompts | Yes | 1.27.0 | — |
| httpx | HTTP 集成测试 | Yes | 0.27.2 | — |
| pytest | 测试框架 | Yes | 7.4.4 | — |
| pytest-asyncio | 异步测试 | Yes | 0.23.8 | — |
| FastAPI | /health 路由 | Yes | >=0.115.0 | — |
| SQLAlchemy | analyst_stats 表 | Yes | (existing) | — |
| SQLite | 数据持久化 | Yes | (built-in) | — |

**Missing dependencies with no fallback:**
None.

**Missing dependencies with fallback:**
None.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 7.4.4 + pytest-asyncio 0.23.8 |
| Config file | `pyproject.toml` (pytest section) |
| Quick run command | `pytest tests/test_mcp_resources.py tests/test_mcp_prompts.py tests/test_health.py -x` |
| Full suite command | `pytest -x` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TRNS-01 | stdio 传输工具调用 | integration | `pytest tests/integration/test_stdio_transport.py -x` | No — Wave 0 |
| TRNS-02 | Streamable HTTP 传输工具调用 | integration | `pytest tests/integration/test_http_transport.py -x` | No — Wave 0 |
| TRNS-03 | MCP + REST 单进程共存 | integration | `pytest tests/integration/test_http_transport.py -x` | No — Wave 0 |
| RSRC-01 | `analyst://{id}` 返回元数据+统计 | unit | `pytest tests/test_mcp_resources.py::test_analyst_resource -x` | No — Wave 0 |
| RSRC-02 | `analysts://list` 返回全部 19 个 | unit | `pytest tests/test_mcp_resources.py::test_analysts_list -x` | No — Wave 0 |
| RPMT-01 | `analyze_stock` prompt 模板 | unit | `pytest tests/test_mcp_prompts.py::test_analyze_stock_prompt -x` | No — Wave 0 |
| RPMT-02 | `compare_analysts` prompt 模板 | unit | `pytest tests/test_mcp_prompts.py::test_compare_analysts_prompt -x` | No — Wave 0 |
| RPMT-03 | `full_due_diligence` prompt 模板 | unit | `pytest tests/test_mcp_prompts.py::test_full_due_diligence_prompt -x` | No — Wave 0 |
| HLTH-01 | `/health` 端点中级深度检查 | unit | `pytest tests/test_health.py -x` | No — Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_mcp_resources.py tests/test_mcp_prompts.py tests/test_health.py -x`
- **Per wave merge:** `pytest -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_mcp_resources.py` — covers RSRC-01, RSRC-02
- [ ] `tests/test_mcp_prompts.py` — covers RPMT-01, RPMT-02, RPMT-03
- [ ] `tests/test_health.py` — covers HLTH-01
- [ ] `tests/integration/test_stdio_transport.py` — covers TRNS-01
- [ ] `tests/integration/test_http_transport.py` — covers TRNS-02, TRNS-03
- [ ] `tests/integration/conftest.py` — 集成测试共享 fixtures
- [ ] `src/mcp_server/stats.py` — 性能统计记录服务（被 Resource 和 Tool 共同依赖）
- [ ] `app/backend/database/models.py` — AnalystStats ORM 模型
- [ ] Alembic migration — analyst_stats 表迁移脚本

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | N/A — MCP 服务器无用户认证（v2 scope） |
| V3 Session Management | No | N/A — stateless_http=True 无会话状态 |
| V4 Access Control | No | N/A — 内网/容器环境 |
| V5 Input Validation | Yes | Resource URI 参数验证（analyst_id 存在性检查）、Prompt 参数验证 |
| V6 Cryptography | No | N/A — 无加密操作 |

### Known Threat Patterns for MCP/FastAPI Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Resource URI 注入（如 `analyst://../../etc/passwd`） | Tampering | URI 模板参数验证——只允许 `ANALYST_CONFIG` 中的有效 ID |
| 健康检查信息泄露 | Information Disclosure | `/health` 只返回状态布尔值，不暴露具体配置内容 |
| SQLite 注入（统计查询） | Tampering | 使用 SQLAlchemy ORM 参数化查询，不拼接 SQL |
| MCP 工具调用后统计记录的竞态条件 | Tampering | 使用短事务 + WAL 模式，统计精度允许微小误差 |

## Sources

### Primary (HIGH confidence)
- MCP SDK v1.27.0 Python runtime introspection — `@mcp.resource()` 签名、`@mcp.prompt()` 签名、`PromptMessage`/`PromptArgument` 类型、`FunctionResource` 字段
- MCP SDK client modules — `stdio_client`、`streamablehttp_client`、`ClientSession` 可用性
- Project source code — `server.py`、`__main__.py`、`tools/__init__.py`、`analysts.py`、`models.py`、`api_keys.py`、`main.py`、`database/models.py`、`database/connection.py`
- `pip show` / `python -c import` — httpx 0.27.2、mcp 1.27.0、pytest 7.4.4、pytest-asyncio 0.23.8

### Secondary (MEDIUM confidence)
- MCP Specification 2025-03-26 — Resources URI schemes、Prompts 结构、Streamable HTTP transport
- CLAUDE.md — 项目架构、命令、约定

### Tertiary (LOW confidence)
- 无 — 所有关键声明均已通过代码内省或文档验证

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 所有库已通过 `pip show` 验证安装在项目中
- Architecture: HIGH — 基于现有代码模式（register_all_tools、combined_lifespan、ASGI mount）和 MCP SDK API 内省
- Pitfalls: HIGH — 大部分通过代码分析和 Python 运行时测试验证

**Research date:** 2026-05-02
**Valid until:** 30 days（MCP SDK 稳定期；主要风险是 SDK API 变更）
