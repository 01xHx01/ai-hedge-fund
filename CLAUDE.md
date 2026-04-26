# CLAUDE.md

回答只能使用中文。

本文件为 Claude Code (claude.ai/code) 在此代码仓库中工作时提供指导。

## 项目概述

AI 驱动的对冲基金概念验证项目，正在改造为 Docker 容器化的 MCP (Model Context Protocol) 服务器。多个基于 LLM 的分析师智能体（巴菲特、布瑞、伍德等）分析股票并产生交易信号，通过 MCP 协议暴露给外部 agent 调用。仅用于教育目的，不执行真实交易。

架构：Python 核心引擎（`src/`）+ MCP 服务器层（`src/mcp_server/`）+ FastAPI 后端（`app/backend/`）+ React + React Flow 前端（`app/frontend/`）。单容器部署，Docker Compose 编排开发环境。

## 常用命令

**安装依赖：**
```bash
poetry install                          # Python 依赖（根目录）
cd app/frontend && npm install          # 前端依赖
```

**运行 CLI：**
```bash
poetry run python src/main.py --ticker AAPL,MSFT,NVDA
poetry run python src/main.py --ticker AAPL --ollama              # 使用本地 LLM
poetry run python src/main.py --ticker AAPL --start-date 2024-01-01 --end-date 2024-03-01
```

**运行回测器：**
```bash
poetry run python src/backtester.py --ticker AAPL,MSFT,NVDA
poetry run backtester                   # 入口别名
```

**运行 Web 应用：**
```bash
cd app/backend && poetry run uvicorn main:app --reload    # 后端 :8000
cd app/frontend && npm run dev                             # 前端 :5173
./run.sh                                                  # 或 Windows 下的 run.bat
```

**运行 MCP 服务器：**
```bash
poetry run python src/mcp_server/__main__.py              # stdio 模式
poetry run python src/mcp_server/__main__.py --transport http  # Streamable HTTP 模式
```

**Docker：**
```bash
docker compose up                                        # 启动完整开发环境
docker compose up mcp-server                             # 仅启动 MCP 服务器
```

**测试：**
```bash
pytest                                  # 运行所有测试
pytest tests/backtesting/               # 运行指定目录的测试
pytest tests/test_cache.py              # 运行单个测试文件
pytest -x                               # 遇到第一个失败即停止
```

**格式化/代码检查：**
```bash
black .                                 # 格式化（行长度 420，目标 Python 3.11）
isort .                                 # 导入排序（profile: black）
flake8                                  # Python 代码检查
cd app/frontend && npm run lint         # ESLint 前端检查
```

## 架构

**智能体状态**（`src/graph/state.py`）：`AgentState` TypedDict 包含三个键——`messages`（只追加列表）、`data`（合并字典，包含 tickers、portfolio、analyst_signals）、`metadata`（模型配置）。所有智能体函数读写此状态。

**智能体模式**：每个智能体是一个普通函数 `(state: AgentState, agent_id: str) -> dict`。它遍历股票代码，获取金融数据，调用 LLM 生成信号，存储到 `state["data"]["analyst_signals"][agent_id]`。信号格式：`{"signal": "bullish"|"bearish"|"neutral", "confidence": 0-100, "reasoning": str}`。

**智能体注册表**（`src/utils/analysts.py`）：`ANALYST_CONFIG` 将智能体 ID 映射到显示名称、描述和智能体函数。添加新分析师只需：创建 `src/agents/{name}.py` 并实现智能体函数，然后在 `ANALYST_CONFIG` 中添加条目。无需修改后端或前端代码——自动发现。

**MCP 服务器层**（`src/mcp_server/`）：使用官方 `mcp[cli]>=1.25,<2` SDK 的 `FastMCP` 类。通过 Starlette `Mount("/mcp")` 挂载在 FastAPI 上，单 uvicorn 进程同时服务 MCP 和 REST API。工具适配器模式：MCP tool 函数导入并调用 `src/` 核心引擎，不重新实现逻辑。

**LLM 工厂**（`src/llm/models.py`）：`get_model()` 返回支持 12+ 提供商的 LangChain 聊天模型（OpenAI、Anthropic、Google、DeepSeek、Groq、xAI、Ollama 等）。模型配置位于 `src/llm/api_models.json` 和 `src/llm/ollama_models.json`。

**LangGraph 编排**（`src/graph/`）：`StateGraph` 并行分发分析师智能体，然后依次流入 `risk_management_agent` 和 `portfolio_management_agent`。MCP 工具调用时每请求编译新 StateGraph 保证线程安全。

**Web 数据流**：前端 React Flow 画布 → 序列化节点和边 → POST `/hedge-fund/run`（SSE）→ 后端通过 `app/backend/services/graph.py:create_graph()` 编译为 LangGraph `StateGraph` → 流式返回进度事件。

**MCP 数据流**：外部 agent → MCP 客户端 → stdio 或 Streamable HTTP → FastMCP tool handler → `asyncio.to_thread()` 调用核心引擎 → 返回结构化结果。

**后端持久化**：SQLAlchemy + SQLite，数据库文件位于 `app/backend/hedge_fund.db`。存储流程配置、运行历史、API 密钥。Alembic 数据库迁移位于 `app/backend/alembic/`。

**v2 版本**（`v2/`）：正在开发的重构版本，用量化分析管道替代人设智能体（基于 Protocol 的数据抽象）。目前多为框架代码，尚未集成到主流程中。

## 关键配置

- 环境变量通过 `.env` 文件配置（启动时由 `python-dotenv` 加载）
- API 密钥：`.env` 文件、SQLite `api_keys` 表、或每次请求传入
- `pyproject.toml` — Python 工具配置（black 行长度 420、isort profile black、pytest 设置）
- `app/frontend/package.json` — 前端依赖和脚本
- `.planning/` — 项目规划文档（PROJECT.md、ROADMAP.md、REQUIREMENTS.md）

## 金融数据来源

所有市场数据来自 Financial Datasets API（通过 `src/tools/` 封装）。没有本地市场数据库——所有数据按需获取。

## GSD 工作流

本项目使用 GSD (Get Shit Done) 规划工作流。规划文件在 `.planning/` 目录。

- 查看进度：`/gsd-progress`
- 规划阶段：`/gsd-plan-phase [n]`
- 执行阶段：`/gsd-execute-phase [n]`
- 讨论阶段：`/gsd-discuss-phase [n]`
