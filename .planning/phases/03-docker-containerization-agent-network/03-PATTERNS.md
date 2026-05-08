# Phase 3: Docker Containerization & Agent Network - Pattern Map

**Mapped:** 2026-05-04
**Files analyzed:** 9 (new/modified)
**Analogs found:** 7 / 9

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `docker/Dockerfile` | config | build (multi-stage) | `docker/Dockerfile` (existing) | exact (rewrite) |
| `docker/docker-compose.dev.yml` | config | request-response | `docker/docker-compose.yml` | exact (same role) |
| `app/backend/main.py` | controller | request-response | `app/backend/main.py` (existing) | exact (modify) |
| `app/frontend/vite.config.ts` | config | request-response | `app/frontend/vite.config.ts` (existing) | exact (modify) |
| `.dockerignore` | config | build | `.dockerignore` (existing) | exact (modify) |
| `docker/agents/sample_agent.py` | service | request-response (MCP client) | `src/mcp_server/tools/data.py` | partial (reverse direction) |
| `docker/agents/Dockerfile.agent` | config | build | `docker/Dockerfile` (existing) | role-match |
| `.devcontainer/devcontainer.json` | config | N/A | 无现有 devcontainer | no analog |
| `docker/README.md` | docs | N/A | `docker/README.md` (existing) | exact (update) |

## Pattern Assignments

### `docker/Dockerfile` (config, multi-stage build)

**Analog:** `docker/Dockerfile` (现有文件，需重写为多阶段构建)

**现有基础模式** (lines 1-22):
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Set PYTHONPATH to include the app directory
ENV PYTHONPATH=/app

# Install Poetry
RUN pip install poetry==1.7.1

# Copy only dependency files first for better caching
COPY pyproject.toml poetry.lock* /app/

# Configure Poetry to not use a virtual environment
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi

# Copy rest of the source code
COPY . /app/

# Default command (will be overridden by Docker Compose)
CMD ["python", "src/main.py"]
```

**重写要点:**
- 复用 Poetry 1.7.1 版本和 `virtualenvs.create false` 模式
- 保留 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUNBUFFERED=1`、`PYTHONPATH=/app` 环境变量
- 新增 Stage 1: `FROM node:18-alpine AS frontend-builder` 构建前端
- 新增 non-root user 创建 (`adduser` 模式)
- 新增 `COPY --from=frontend-builder` 跨阶段复制
- CMD 改为 `uvicorn app.backend.main:app --host 0.0.0.0 --port 8000`

---

### `docker/docker-compose.dev.yml` (config, 多容器编排)

**Analog:** `docker/docker-compose.yml` (现有 Compose 文件)

**现有模式** (lines 1-94):
```yaml
services:
  ollama:
    profiles:
      - embedded-ollama
    image: ollama/ollama:latest
    container_name: ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
      - METAL_DEVICE=on
      - METAL_DEVICE_INDEX=0
    volumes:
      - ollama_data:/root/.ollama
    ports:
      - "11434:11434"
    restart: unless-stopped

  hedge-fund:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    image: ai-hedge-fund
    volumes:
      - ../.env:/app/.env
    command: python src/main.py --ticker AAPL,MSFT,NVDA
    environment:
      PYTHONUNBUFFERED: "1"
      OLLAMA_BASE_URL: ${OLLAMA_BASE_URL:-http://ollama:11434}
      PYTHONPATH: /app
    tty: true
    stdin_open: true

volumes:
  ollama_data:
```

**新建要点:**
- 复用 `build.context: ..` + `build.dockerfile: docker/Dockerfile` 模式
- 复用 `.env` volume 挂载模式 `../.env:/app/.env`
- 复用 `profiles` 控制可选服务（Ollama）
- 新增 mcp-server 服务（双进程：uvicorn + vite）
- 新增 sample-agent 服务（依赖 mcp-server，使用 `profiles: [demo]`）
- 新增 `networks: hedge-fund-net` 显式定义网络
- 开发模式 volume 挂载: `../src:/app/src`、`../app:/app/app`
- 匿名 volume 防止 node_modules 被覆盖: `/app/app/frontend/node_modules`

---

### `app/backend/main.py` (controller, request-response) -- 修改

**Analog:** `app/backend/main.py` (现有文件，需添加 StaticFiles 挂载)

**现有关键结构** (lines 1-86):
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import contextlib

from app.backend.routes import api_router
from app.backend.database.connection import engine
from app.backend.database.models import Base
from app.backend.services.ollama_service import ollama_service

# ... (lifespan 省略) ...

app = FastAPI(
    title="AI Hedge Fund API",
    description="Backend API for AI Hedge Fund",
    version="0.1.0",
    lifespan=combined_lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(api_router)

# Mount MCP sub-app per MCORE-01
from src.mcp_server.server import mcp_app
app.mount("/mcp", mcp_app)
```

**修改要点:**
- 在 `app.mount("/mcp", mcp_app)` 之后添加 StaticFiles 挂载
- 新增 import: `from fastapi.staticfiles import StaticFiles`、`from fastapi.responses import FileResponse`、`import os`
- 检测 `app/frontend/dist/` 目录是否存在，仅生产模式挂载
- SPA fallback: catch-all route `@app.get("/{full_path:path}")` 返回 `index.html`
- StaticFiles mount 必须在所有 API 路由和 MCP mount 之后（避免拦截 API 请求）
- CORS `allow_origins` 需要考虑容器化场景（可能需要添加 Docker 网络来源）

---

### `app/frontend/vite.config.ts` (config, 开发代理) -- 修改

**Analog:** `app/frontend/vite.config.ts` (现有文件，需添加 server 配置)

**现有配置** (lines 1-13):
```typescript
import react from '@vitejs/plugin-react'
import path from 'path'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
})
```

**修改要点:**
- 新增 `server` 配置块
- `host: "0.0.0.0"` -- 必须，Docker 容器内需要监听所有接口
- `port: 5173`
- `proxy` 配置: `/mcp`、`/hedge-fund`、`/health`、`/ping` 代理到 `http://localhost:8000`
- 保持现有 `plugins` 和 `resolve` 配置不变

---

### `.dockerignore` (config, build) -- 修改

**Analog:** `.dockerignore` (现有文件，需扩展)

**现有内容** (lines 1-24):
```
# Git
.git
.gitignore

# Poetry
.venv
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/

# Environment
.env

# IDEs and editors
.idea/
.vscode/
*.swp
*.swo

# Logs and data
logs/
data/
*.log

# OS specific
.DS_Store
Thumbs.db
```

**修改要点:**
- 新增排除 `.planning/` (规划文档不需要进入镜像)
- 新增排除 `app/frontend/node_modules/` (构建阶段会重新安装)
- 新增排除 `*.md` 除必要文档外（可选，减小镜像体积）
- 新增排除 `.claude/`、`.devcontainer/` (开发工具配置)
- 新增排除 `.dockerignore` 自身
- 确保 `.env` 已排除（已存在，确认保留）

---

### `docker/agents/sample_agent.py` (service, MCP 客户端 request-response)

**Analog:** `src/mcp_server/tools/data.py` (MCP 工具注册，反向模式：服务端工具 -> 客户端调用)

**MCP SDK 服务端工具模式参考** (data.py lines 1-80):
```python
"""MCP data fetching tools.

Wraps src/tools/api.py functions as MCP tools per DATA-01~04.
Uses asyncio.to_thread() for sync->async per MCORE-03.
Returns typed results per D-10.
"""
import asyncio
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.models import (
    CompanyNewsDataResult,
    InsiderTradesDataResult,
    MetricsDataResult,
    PriceDataResult,
)
```

**示例 agent 客户端要点:**
- 使用 `from mcp import ClientSession` + `from mcp.client.streamable_http import streamable_http_client`
- URL 从环境变量读取: `os.environ.get("MCP_SERVER_URL", "http://mcp-server:8000/mcp/")`
- 完整发现流程: `session.initialize()` -> `session.list_tools()` -> `session.list_resources()` -> `session.list_prompts()` -> `session.call_tool()`
- MCP URL 尾部斜杠 `/mcp/` 以避免 307 重定向（参考 main.py line 85 注释）
- 使用 `asyncio.run(main())` 作为入口

---

### `docker/agents/Dockerfile.agent` (config, 独立 agent 容器构建)

**Analog:** `docker/Dockerfile` (现有 Dockerfile)

**可复用模式:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app
```

**构建要点:**
- 仅安装 MCP SDK 客户端依赖，不需要完整项目依赖
- 可使用 `pip install "mcp[cli]>=1.25,<2"` 最小化安装
- 非 root 用户模式（与主 Dockerfile 一致）
- COPY 仅 sample_agent.py 文件
- CMD 运行 `python sample_agent.py`

---

### `.devcontainer/devcontainer.json` (config, IDE 集成)

**Analog:** 无现有 devcontainer

**参考模式:** VSCode 官方 devcontainer + Docker Compose 模式

**创建要点:**
- `dockerComposeFile` 指向 `"../docker/docker-compose.dev.yml"`
- `service` 指向 `"mcp-server"` 服务
- `workspaceFolder`: `"/app"`
- `remoteUser`: 与 Dockerfile 中创建的非 root 用户名一致
- `postCreateCommand`: `"poetry install && cd app/frontend && npm install"`
- `forwardPorts`: `[8000, 5173]`
- VSCode 扩展: Python、Pylance、Black Formatter、isort、ESLint、GitLens
- `shutdownAction`: `"stopCompose"`

---

## Shared Patterns

### Docker Compose 服务定义模式
**Source:** `docker/docker-compose.yml` lines 18-30
**Apply to:** `docker/docker-compose.dev.yml` 中所有服务定义
```yaml
  hedge-fund:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    image: ai-hedge-fund
    volumes:
      - ../.env:/app/.env
    environment:
      PYTHONUNBUFFERED: "1"
      OLLAMA_BASE_URL: ${OLLAMA_BASE_URL:-http://ollama:11434}
      PYTHONPATH: /app
    tty: true
    stdin_open: true
```

### Poetry 安装模式 (virtualenvs.create false)
**Source:** `docker/Dockerfile` lines 14-16
**Apply to:** `docker/Dockerfile` 和 `docker/agents/Dockerfile.agent`
```dockerfile
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi
```

### FastAPI 路由注册顺序
**Source:** `app/backend/main.py` lines 80-85
**Apply to:** 添加 StaticFiles 挂载时的路由顺序
```python
# Include all routes
app.include_router(api_router)

# Mount MCP sub-app per MCORE-01
from src.mcp_server.server import mcp_app
app.mount("/mcp", mcp_app)
# StaticFiles 和 SPA fallback 必须在 MCP mount 之后添加
```

### 非 root 用户创建模式
**Source:** Docker 官方最佳实践
**Apply to:** `docker/Dockerfile` 和 `docker/agents/Dockerfile.agent`
```dockerfile
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser
```

### Ollama 可选 profile 模式
**Source:** `docker/docker-compose.yml` lines 2-4
**Apply to:** `docker/docker-compose.dev.yml` 中 Ollama 服务
```yaml
  ollama:
    profiles:
      - embedded-ollama
    image: ollama/ollama:latest
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `.devcontainer/devcontainer.json` | config | N/A | 项目中无任何 devcontainer 配置存在，需参照 VSCode 官方文档模式创建 |

**Planner 应使用 RESEARCH.md 中 Pattern 6 的完整示例作为创建模板。**

## Metadata

**Analog search scope:** `docker/`, `app/backend/`, `app/frontend/`, `src/mcp_server/`, `pyproject.toml`, `.dockerignore`
**Files scanned:** 12
**Pattern extraction date:** 2026-05-04
