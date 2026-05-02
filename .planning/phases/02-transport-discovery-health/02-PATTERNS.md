# Phase 2: Transport, Discovery & Health - Pattern Map

**Mapped:** 2026-05-02
**Files analyzed:** 16
**Analogs found:** 14 / 16

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mcp_server/resources/__init__.py` | config (注册枢纽) | request-response | `src/mcp_server/tools/__init__.py` | exact |
| `src/mcp_server/resources/analysts.py` | service (Resource处理) | request-response | `src/mcp_server/tools/analysts.py` | role-match |
| `src/mcp_server/resources/health.py` | service (Resource处理) | request-response | `src/mcp_server/resources/analysts.py` (同新文件) | role-match |
| `src/mcp_server/prompts/__init__.py` | config (注册枢纽) | request-response | `src/mcp_server/tools/__init__.py` | exact |
| `src/mcp_server/prompts/templates.py` | service (Prompt处理) | request-response | `src/mcp_server/tools/analysts.py` | role-match |
| `src/mcp_server/health.py` | service (健康检查逻辑) | request-response | `src/mcp_server/api_keys.py` | role-match |
| `src/mcp_server/stats.py` | service (统计记录) | CRUD (fire-and-forget) | `src/mcp_server/api_keys.py` | role-match |
| `src/mcp_server/models.py` | model (Pydantic模型) | — | `src/mcp_server/models.py` (扩展) | exact (修改) |
| `src/mcp_server/server.py` | config (FastMCP实例) | — | `src/mcp_server/server.py` (修改) | exact (修改) |
| `src/mcp_server/tools/__init__.py` | config (注册枢纽) | — | `src/mcp_server/tools/__init__.py` (修改) | exact (修改) |
| `src/mcp_server/tools/analysts.py` | service (工具) | — | `src/mcp_server/tools/analysts.py` (修改) | exact (修改) |
| `app/backend/routes/health.py` | route (FastAPI路由) | request-response | `app/backend/routes/flows.py` | role-match |
| `app/backend/database/models.py` | model (ORM模型) | — | `app/backend/database/models.py` (扩展) | exact (修改) |
| `app/backend/alembic/versions/add_analyst_stats_table.py` | migration | — | `app/backend/alembic/versions/add_api_keys_table.py` | exact |
| `tests/test_mcp_resources.py` | test (单元测试) | — | `tests/test_mcp_tools_data.py` | exact |
| `tests/test_mcp_prompts.py` | test (单元测试) | — | `tests/test_mcp_tools_data.py` | exact |
| `tests/test_health.py` | test (单元测试) | — | `tests/test_mcp_server.py` | role-match |
| `tests/integration/conftest.py` | test (fixtures) | — | `tests/conftest.py` | exact |
| `tests/integration/test_stdio_transport.py` | test (集成测试) | event-driven | — | no-analog |
| `tests/integration/test_http_transport.py` | test (集成测试) | event-driven | — | no-analog |

## Pattern Assignments

### `src/mcp_server/resources/__init__.py` (注册枢纽, request-response)

**Analog:** `src/mcp_server/tools/__init__.py` (行 1-15)

**完整模式：**
```python
"""Tool registration hub. Each module registers its own tools per D-02."""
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
```

**复制要点：**
- 文件级 docstring 描述职责
- 函数签名 `def register_xxx(mcp_server: FastMCP) -> None`
- 函数内部 lazy import 各子模块（避免循环导入）
- 逐个调用子模块的 `register_xxx(mcp_server)` 函数

---

### `src/mcp_server/resources/analysts.py` (Resource处理, request-response)

**Analog:** `src/mcp_server/tools/analysts.py` (行 1-25, 76-168)

**导入模式** (行 1-24):
```python
"""MCP analyst tools.

Implements run_analyst (ANLY-01) and run_hedge_fund (ANLY-02).
Uses asyncio.to_thread() per MCORE-03.
Compiles fresh StateGraph per request per MCORE-05.
"""
import asyncio
import json
import logging
from datetime import datetime

from dateutil.relativedelta import relativedelta
from langchain_core.messages import HumanMessage
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    AnalystSignalResult,
    HedgeFundResult,
    PortfolioDecisionResult,
    TickerRiskAnalysis,
)

logger = logging.getLogger(__name__)
```

**注册函数模式** (行 76-78):
```python
def register_analyst_tools(mcp: FastMCP) -> None:
    """Register analyst tools per D-02."""
```

**ANALYST_CONFIG 使用和验证模式** (行 100-108):
```python
from src.utils.analysts import ANALYST_CONFIG

# Validate analyst_id per ANLY-03
if analyst_id not in ANALYST_CONFIG:
    available = list(ANALYST_CONFIG.keys())
    raise ToolError(
        f"Unknown analyst: {analyst_id}. Available analysts: {available}"
    )
```

**复制要点：**
- 模块级 docstring 描述职责和设计决策引用
- `register_xxx(mcp: FastMCP) -> None` 注册函数模式
- 函数内部 lazy import `ANALYST_CONFIG`（避免 numpy 导入问题）
- 验证 analyst_id 是否存在于 ANALYST_CONFIG
- 使用 `logger = logging.getLogger(__name__)` 日志模式

---

### `src/mcp_server/prompts/templates.py` (Prompt处理, request-response)

**Analog:** `src/mcp_server/tools/analysts.py` (注册函数结构)

**复制要点同上 resources/analysts.py**：
- 相同的注册函数签名 `def register_prompts(mcp: FastMCP) -> None`
- 相同的 lazy import 模式
- 不同点：使用 `@mcp.prompt()` 装饰器而非 `@mcp.tool()`
- 返回类型为 `list[PromptMessage]` 而非 Pydantic 模型

---

### `src/mcp_server/health.py` (健康检查逻辑, request-response)

**Analog:** `src/mcp_server/api_keys.py` (行 1-68)

**导入和模块级变量模式** (行 1-15):
```python
"""API key resolution with layered loading strategy.

Per D-03: Priority: caller params > SQLite DB cache > env vars (.env)
Per D-04: MCP startup loads from SQLite api_keys table to memory cache
Per D-05: Tool params support optional api_keys dict override
Per D-06: When no key found from any source, returns None; tool layer returns structured error
"""
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Memory cache per D-04
_api_keys_cache: dict[str, str] = {}
```

**SQLite 访问模式** (行 18-37):
```python
def load_api_keys_cache() -> None:
    """Load API keys from SQLite api_keys table into memory cache.

    Called during MCP server startup (in lifespan).
    If SQLite is unavailable (e.g., standalone stdio mode), silently skip.
    """
    global _api_keys_cache
    try:
        from app.backend.database.connection import engine
        from app.backend.services.api_key_service import ApiKeyService
        from sqlalchemy.orm import Session

        with Session(engine) as db:
            service = ApiKeyService(db)
            _api_keys_cache = service.get_api_keys_dict()
        logger.info(f"Loaded {len(_api_keys_cache)} API keys from database")
    except Exception as e:
        logger.warning(f"Could not load API keys from database: {e}")
        # In stdio mode, database may not be available; use environment variables
        _api_keys_cache = {}
```

**复制要点：**
- 模块级 docstring 引用设计决策编号
- 异常捕获的防御性编程（SQLite 不可用时优雅降级）
- lazy import `app.backend.database.connection` 避免循环导入
- `logger.warning()` 记录非致命性错误
- 环境变量检查 `os.environ.get()` 模式

---

### `src/mcp_server/stats.py` (统计记录服务, CRUD fire-and-forget)

**Analog:** `src/mcp_server/api_keys.py` (行 18-37, SQLite 访问模式) + `src/mcp_server/tools/analysts.py` (行 132-142, asyncio.to_thread 模式)

**asyncio.to_thread 包装模式** (analysts.py 行 132-142):
```python
# Run sync agent function in thread per MCORE-03
agent_func = ANALYST_CONFIG[analyst_id]["agent_func"]
try:
    result = await asyncio.wait_for(
        asyncio.to_thread(agent_func, state, analyst_id),
        timeout=DEFAULT_TOOL_TIMEOUT,
    )
except asyncio.TimeoutError:
    raise ToolError(
        f"Analyst {analyst_id} timed out after {DEFAULT_TOOL_TIMEOUT} seconds."
    )
```

**SQLite Session 使用模式** (api_keys.py 行 27-31):
```python
from app.backend.database.connection import engine
from sqlalchemy.orm import Session

with Session(engine) as db:
    # ... DB operations
```

**复制要点：**
- `asyncio.to_thread()` 包装同步 SQLite 写入
- `Session(engine)` 上下文管理器确保连接释放
- fire-and-forget 模式：异步调用后不等待结果，只记录 warning 级别错误
- lazy import `app.backend.database.connection` 和 ORM 模型

---

### `src/mcp_server/server.py` (修改: 扩展注册)

**Analog:** 自身 (行 18-34)

**当前代码** (行 18-34):
```python
def _register_tools() -> None:
    """Register all tool modules per D-02.

    Called lazily to avoid circular imports at module level.
    """
    from src.mcp_server.tools import register_all_tools
    register_all_tools(mcp)


# ASGI app for mounting on FastAPI
def _get_mcp_app():
    """Get the ASGI application, registering tools first."""
    _register_tools()
    return mcp.streamable_http_app()


mcp_app = _get_mcp_app()
```

**修改要点：**
- `_register_tools()` 中增加 `register_resources()` 和 `register_prompts()` 调用
- 或者新增 `register_all()` 汇总函数，在 `_register_tools()` 中调用
- 保持 lazy import 模式不变

---

### `src/mcp_server/tools/__init__.py` (修改: 扩展为 register_all)

**Analog:** 自身 (行 1-15)

**当前代码** (行 1-15):
```python
"""Tool registration hub. Each module registers its own tools per D-02."""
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
```

**修改要点：**
- 保持 `register_all_tools()` 不变（向后兼容）
- 新增 `register_all()` 函数，调用 `register_all_tools()` + `register_resources()` + `register_prompts()`

---

### `src/mcp_server/tools/analysts.py` (修改: 添加统计记录)

**Analog:** 自身 (行 130-168)

**信号提取模式** (行 144-168):
```python
# Extract signal per D-08
signals = (
    result.get("data", {})
    .get("analyst_signals", {})
    .get(analyst_id, {})
)
ticker_signal = signals.get(ticker, {})

if not ticker_signal:
    return AnalystSignalResult(
        signal="neutral",
        confidence=0,
        reasoning=f"No signal returned by {analyst_id} for {ticker}",
        agent_id=analyst_id,
        ticker=ticker,
    )

return AnalystSignalResult(
    signal=ticker_signal.get("signal", "neutral"),
    confidence=ticker_signal.get("confidence", 0),
    reasoning=ticker_signal.get("reasoning", ""),
    agent_id=analyst_id,
    ticker=ticker,
)
```

**修改要点：**
- 在 `run_analyst` 返回结果前，调用 `record_analyst_call()` 异步记录统计
- 在 `run_hedge_fund` 返回结果前，遍历所有 analyst signals 并逐一记录
- 使用 fire-and-forget 模式：`asyncio.create_task(record_analyst_call(...))`，不阻塞返回

---

### `src/mcp_server/models.py` (修改: 扩展 Resource/Prompt 模型)

**Analog:** 自身 (行 1-121)

**Pydantic 模型定义模式** (行 14-20):
```python
class PriceDataResult(BaseModel):
    """get_prices return type -- wraps Price data."""

    data: list[dict[str, Any]] = Field(description="Price records (open, close, high, low, volume, time)")
    count: int = Field(description="Number of price records returned")
    ticker: str = Field(description="Queried ticker symbol")
```

**修改要点：**
- 新增 `AnalystProfileResult` 和 `AnalystListResult` 用于 Resource 返回
- 新增 `HealthStatusResult` 用于健康检查返回
- 遵循现有模式：每个类有 docstring、使用 `Field(description=...)` 描述字段

---

### `app/backend/routes/health.py` (修改: 替换现有空壳)

**Analog:** `app/backend/routes/flows.py` (行 1-26)

**FastAPI 路由模式** (行 1-16):
```python
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List

from app.backend.database import get_db
from app.backend.repositories.flow_repository import FlowRepository
from app.backend.models.schemas import (
    FlowCreateRequest,
    FlowUpdateRequest,
    FlowResponse,
    FlowSummaryResponse,
    ErrorResponse
)

router = APIRouter(prefix="/flows", tags=["flows"])
```

**路由端点模式** (行 18-42):
```python
@router.post(
    "/",
    response_model=FlowResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def create_flow(request: FlowCreateRequest, db: Session = Depends(get_db)):
    """Create a new hedge fund flow"""
    try:
        repo = FlowRepository(db)
        flow = repo.create_flow(...)
        return FlowResponse.from_orm(flow)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create flow: {str(e)}")
```

**复制要点：**
- `router = APIRouter()` 或 `APIRouter(prefix=..., tags=...)`
- 端点使用 `@router.get(...)` 或 `@router.post(...)`
- 异常处理用 `try/except` + `HTTPException`
- 路由已在 `app/backend/routes/__init__.py` 中注册（`health_router`）

---

### `app/backend/database/models.py` (修改: 添加 AnalystStats)

**Analog:** `app/backend/database/models.py` (行 1-10, 97-113, ApiKey 模型)

**ORM 模型定义模式** (行 1-10):
```python
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON, ForeignKey
from sqlalchemy.sql import func
from .connection import Base
```

**ApiKey 模型** (行 97-113):
```python
class ApiKey(Base):
    """Table to store API keys for various services"""
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # API key details
    provider = Column(String(100), nullable=False, unique=True, index=True)
    key_value = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)

    # Optional metadata
    description = Column(Text, nullable=True)
    last_used = Column(DateTime(timezone=True), nullable=True)
```

**复制要点：**
- 从 `.connection import Base`
- 使用 `Column()` 声明字段
- `__tablename__` 类变量
- `primary_key=True`, `index=True`, `nullable=False` 约束
- `server_default=func.now()` 用于时间戳

---

### `app/backend/alembic/versions/add_analyst_stats_table.py` (migration)

**Analog:** `app/backend/alembic/versions/add_api_keys_table.py` (行 1-43)

**完整迁移模式** (行 1-43):
```python
"""add_api_keys_table

Revision ID: d5e78f9a1b2c
Revises: 3f9a6b7c8d2e
Create Date: 2025-07-27 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5e78f9a1b2c'
down_revision: Union[str, None] = '3f9a6b7c8d2e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('api_keys',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        # ... more columns
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('provider')
    )
    op.create_index(op.f('ix_api_keys_id'), 'api_keys', ['id'], unique=False)
    op.create_index(op.f('ix_api_keys_provider'), 'api_keys', ['provider'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_api_keys_provider'), table_name='api_keys')
    op.drop_index(op.f('ix_api_keys_id'), table_name='api_keys')
    op.drop_table('api_keys')
```

**复制要点：**
- 顶层 docstring 包含迁移名称、revision ID、依赖链、创建日期
- `revision` 和 `down_revision` 标识链式迁移
- `upgrade()` 使用 `op.create_table()` + `op.create_index()`
- `downgrade()` 逆序 `drop_index()` + `drop_table()`
- `down_revision` 指向当前最新迁移 `d5e78f9a1b2c`

---

### `tests/test_mcp_resources.py` (单元测试)

**Analog:** `tests/test_mcp_tools_data.py` (行 1-50, 129-168)

**测试文件结构和 fixtures** (行 1-50):
```python
"""Tests for MCP data fetching tools.

Covers:
  - DATA-01: get_prices tool
  - DATA-02: get_financial_metrics tool
  ...
"""
import asyncio
import sys
import time
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    PriceDataResult,
    MetricsDataResult,
    InsiderTradesDataResult,
    CompanyNewsDataResult,
)


@pytest.fixture
def mcp_server():
    """Create a FastMCP instance with data tools registered."""
    server = FastMCP("Test Data Server", stateless_http=True, json_response=True)
    from src.mcp_server.tools.data import register_data_tools
    register_data_tools(server)
    return server
```

**注册验证测试模式** (行 129-143):
```python
class TestDataToolsRegistration:
    """Verify all 4 data tools are registered."""

    def test_data_tools_registered(self, mcp_server):
        """Verify all 4 data tools are registered on the FastMCP instance."""
        tool_names = list(mcp_server._tool_manager._tools.keys())
        assert "get_prices" in tool_names
        assert "get_financial_metrics" in tool_names
        assert "get_insider_trades" in tool_names
        assert "get_company_news" in tool_names
```

**异步工具调用测试模式** (行 146-168):
```python
class TestGetPrices:
    """DATA-01: get_prices tool."""

    @pytest.mark.asyncio
    async def test_get_prices_returns_price_data(self):
        server = FastMCP("Test", stateless_http=True, json_response=True)
        from src.mcp_server.tools.data import register_data_tools
        register_data_tools(server)

        mock_objects = _mock_model_objects(_make_price_data())

        with patch("src.mcp_server.api_keys.resolve_api_key", return_value="test-key"):
            _src_tools_api_mock.get_prices.return_value = mock_objects
            tool_fn = server._tool_manager._tools["get_prices"].fn
            result = await tool_fn(ticker="AAPL", start_date="2024-01-01", end_date="2024-01-03")

            assert isinstance(result, PriceDataResult)
            assert result.count == 1
```

**复制要点：**
- 文件级 docstring 列出覆盖的需求 ID
- `mcp_server` fixture 创建独立的 FastMCP 实例并注册待测模块
- 通过 `server._tool_manager._tools["name"].fn` 访问底层函数进行直接调用
- `@pytest.mark.asyncio` 标记异步测试
- `patch()` mock 外部依赖（API keys、数据库等）
- 按需求 ID 组织测试类：`class TestRsrc01...`

**Resource 测试需注意：** Resource 注册在 `_resource_manager` 而非 `_tool_manager`，需调整访问路径为 `server._resource_manager._resources`。

---

### `tests/test_mcp_prompts.py` (单元测试)

**Analog:** `tests/test_mcp_tools_data.py` (同上)

**复制要点完全相同**，区别是：
- 注册 `register_prompts()` 而非 `register_data_tools()`
- 访问 `server._prompt_manager._prompts` 获取注册的 prompt 函数
- 验证返回值为 `list[PromptMessage]` 类型

---

### `tests/test_health.py` (单元测试)

**Analog:** `tests/test_mcp_server.py` (行 1-42)

**MCP 实例测试模式** (行 16-41):
```python
class TestMCPServerCreation:
    """MCORE-01: FastMCP instance creation."""

    def test_mcp_server_creation(self):
        """Verify FastMCP instance can be created with correct name."""
        mcp = FastMCP("AI Hedge Fund", stateless_http=True, json_response=True)
        assert mcp.name == "AI Hedge Fund"

    def test_mcp_server_stateless_config(self):
        """Verify stateless_http configuration."""
        mcp = FastMCP("Test", stateless_http=True, json_response=True)
        assert mcp.settings.stateless_http is True
```

**复制要点：**
- 按需求 ID 组织测试类：`class TestHlth01...`
- 直接调用 `check_health()` 函数测试逻辑
- 使用 `patch()` mock SQLite 连接和 API keys 状态
- 测试各检查项的独立通过/失败场景

---

### `tests/integration/conftest.py` (集成测试 fixtures)

**Analog:** `tests/conftest.py` (行 1-46)

**现有 fixture 模式** (行 1-46):
```python
"""Shared test fixtures for MCP server tests."""
import os

import pytest
from unittest.mock import patch
from mcp.server.fastmcp import FastMCP


@pytest.fixture
def mock_api_key():
    """Provide a mock API key for testing."""
    return "test-financial-api-key-12345"


@pytest.fixture
def mock_env_api_key(mock_api_key):
    """Set FINANCIAL_DATASETS_API_KEY in environment."""
    with patch.dict(os.environ, {"FINANCIAL_DATASETS_API_KEY": mock_api_key}):
        yield mock_api_key


@pytest.fixture
def mcp_instance():
    """Create a fresh FastMCP instance for testing."""
    return FastMCP("Test Server", stateless_http=True, json_response=True)


@pytest.fixture
def mock_agent_state():
    """Create a minimal AgentState for testing."""
    return {
        "messages": [],
        "data": {
            "tickers": ["AAPL"],
            "portfolio": {"cash": 100000.0, "positions": {}},
            ...
        },
        "metadata": {
            "show_reasoning": False,
            ...
        },
    }
```

**复制要点：**
- 每个 fixture 有清晰的 docstring
- `mock_api_key` 和 `mock_env_api_key` 可复用
- `mcp_instance` fixture 可扩展为注册了完整 tools/resources/prompts 的实例

---

## Shared Patterns

### 注册函数签名
**Source:** `src/mcp_server/tools/__init__.py` 行 5-15
**Apply to:** 所有 `register_xxx()` 函数
```python
from mcp.server.fastmcp import FastMCP

def register_xxx(mcp_server: FastMCP) -> None:
    """Register xxx per D-XX."""
    # lazy imports
    from src.mcp_server.xxx import register_yyy
    register_yyy(mcp_server)
```

### Lazy Import 避免循环依赖
**Source:** `src/mcp_server/tools/analysts.py` 行 100-101
**Apply to:** 所有 Resource/Prompt/Service 文件
```python
# 在函数内部 import，不在模块顶部
def some_function():
    from src.utils.analysts import ANALYST_CONFIG
    from app.backend.database.connection import engine
```

### 错误处理 - ToolError
**Source:** `src/mcp_server/tools/analysts.py` 行 106-108
**Apply to:** 所有 MCP 工具/Resource 处理函数
```python
from mcp.server.fastmcp.exceptions import ToolError

raise ToolError(f"Unknown analyst: {analyst_id}. Available analysts: {available}")
```

### asyncio.to_thread 包装同步调用
**Source:** `src/mcp_server/tools/analysts.py` 行 132-142
**Apply to:** 所有需要调用同步核心引擎的 MCP 函数
```python
try:
    result = await asyncio.wait_for(
        asyncio.to_thread(sync_func, arg1, arg2),
        timeout=DEFAULT_TOOL_TIMEOUT,
    )
except asyncio.TimeoutError:
    raise ToolError(f"Operation timed out after {DEFAULT_TOOL_TIMEOUT} seconds.")
```

### SQLite 防御性访问
**Source:** `src/mcp_server/api_keys.py` 行 18-37
**Apply to:** 健康检查、统计记录等 SQLite 访问
```python
try:
    from app.backend.database.connection import engine
    with Session(engine) as db:
        # DB operations
except Exception as e:
    logger.warning(f"Could not access database: {e}")
    # Graceful degradation
```

### Pydantic 模型定义
**Source:** `src/mcp_server/models.py` 行 14-20
**Apply to:** 所有 MCP 返回类型
```python
from pydantic import BaseModel, Field

class XxxResult(BaseModel):
    """Description of what this model represents."""

    field_name: str = Field(description="Human-readable field description")
```

### 日志模式
**Source:** `src/mcp_server/tools/data.py` 行 22; `src/mcp_server/api_keys.py` 行 12
**Apply to:** 所有新增模块
```python
import logging
logger = logging.getLogger(__name__)
```

### 测试文件结构
**Source:** `tests/test_mcp_tools_data.py` 行 1-12, 129-143
**Apply to:** 所有新测试文件
```python
"""Tests for xxx.

Covers:
  - REQ-01: Description
  - REQ-02: Description
"""
import pytest
from mcp.server.fastmcp import FastMCP

class TestReq01:
    """REQ-01: Description."""

    def test_xxx(self, mcp_server):
        """Verify xxx behavior."""
        assert True
```

## No Analog Found

Files with no close match in the codebase (planner should use RESEARCH.md patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `tests/integration/test_stdio_transport.py` | test (集成) | event-driven | 项目中无 stdio 集成测试先例；RESEARCH.md 提供了 `mcp.client.stdio.stdio_client` 使用示例 |
| `tests/integration/test_http_transport.py` | test (集成) | event-driven | 项目中无 HTTP 传输集成测试先例；RESEARCH.md 提供了 `httpx.AsyncClient` + `streamablehttp_client` 使用示例 |

## Metadata

**Analog search scope:** `src/mcp_server/`, `app/backend/`, `tests/`
**Files scanned:** 18 (8 source + 6 test + 4 config/routes)
**Pattern extraction date:** 2026-05-02
