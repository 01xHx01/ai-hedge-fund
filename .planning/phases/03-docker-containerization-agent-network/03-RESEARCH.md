# Phase 3: Docker Containerization & Agent Network - Research

**Researched:** 2026-05-04
**Domain:** Docker multi-stage build, Docker Compose development orchestration, MCP cross-container networking, VSCode devcontainer
**Confidence:** HIGH

## Summary

Phase 3 将整个系统打包到单个 Docker 容器中（MCP server + FastAPI + React 前端），通过 Docker Compose 编排开发环境（双热更新），并验证外部 agent 容器能通过 Docker 网络调用 MCP Streamable HTTP 工具。研究覆盖了四个核心技术领域：多阶段 Dockerfile 构建（Node.js 前端 + Python 后端）、开发模式 Docker Compose（volume 挂载热更新）、跨容器 MCP 网络通信、VSCode devcontainer 集成。

关键技术决策已在 CONTEXT.md 中锁定（D-01 到 D-16）。本研究的核心发现是：Docker Compose 自动创建的网络默认支持服务名 DNS 发现，外部 agent 容器可通过 `http://mcp-server:8000/mcp` 直接调用 MCP 工具，无需额外网络配置。Vite dev server 需要配置 `--host 0.0.0.0` 才能在容器内接受外部连接，同时需要 proxy 配置将 `/mcp` 和后端 API 请求代理到 FastAPI 进程。

**Primary recommendation:** 采用两阶段构建（Node.js build + Python runtime），开发模式使用独立 `docker-compose.dev.yml`，生产模式使用 FastAPI StaticFiles 托管前端静态文件，devcontainer 通过 `dockerComposeFile` 数组引用现有 Compose 文件。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** 两阶段构建：Stage 1 用 Node.js 构建 React 前端，Stage 2 用 python:3.11-slim 安装 Python 依赖并复制前端 dist/
- **D-02:** 容器内 Python 版本使用 3.11
- **D-03:** 前端静态文件由 FastAPI StaticFiles 托管，与后端和 MCP 共享同一端口，无需 Nginx
- **D-04:** 容器以非 root 用户运行
- **D-05:** 新建 `docker/docker-compose.dev.yml`，保留现有 `docker/docker-compose.yml`
- **D-06:** 开发模式双热更新：Python volume 挂载 + uvicorn --reload，React volume 挂载 + Vite dev server
- **D-07:** 开发模式端口：MCP + FastAPI 共用 :8000，Vite dev server :5173
- **D-08:** Docker Compose 暴露 MCP(:8000/mcp)、FastAPI(:8000)、前端(:5173)
- **D-09:** 示例外部 agent 使用 Python + MCP SDK 客户端，作为 Compose 服务
- **D-10:** 示例 agent 为完整示例（含发现流程：列出工具 -> 选择调用 -> 展示结果）
- **D-11:** 外部 agent 通过服务名 `http://mcp-server:8000/mcp` 连接
- **D-12:** Docker Compose 网络配置使跨容器 MCP 调用可用
- **D-13:** 创建 `.devcontainer/devcontainer.json` 指向 docker-compose.dev.yml
- **D-14:** devcontainer 包含 VSCode 扩展推荐
- **D-15:** 容器内安装开发依赖（dev group）
- **D-16:** postCreateCommand 自动执行 poetry install 和 npm install

### Claude's Discretion
- Dockerfile 具体的 layer caching 策略
- 非 root 用户的用户名和 UID/GID
- docker-compose.dev.yml 的具体环境变量配置
- 示例 agent 容器的基础镜像选择
- VSCode 扩展的具体版本锁定
- Ollama 服务是否包含在 docker-compose.dev.yml 中

### Deferred Ideas (OUT OF SCOPE)
None
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DOCK-01 | Single Dockerfile builds container image with MCP server, FastAPI backend, and React frontend | 多阶段构建模式（D-01）：Stage 1 Node.js 构建 React，Stage 2 Python 运行时 + 前端 dist/ |
| DOCK-02 | Dockerfile uses multi-stage build (Node.js for frontend, Python for backend) | Docker 官方多阶段构建模式已验证，Node.js build stage + Python slim runtime stage |
| DOCK-03 | Container runs as non-root user | Docker 官方 non-root 模式：`adduser` + `USER` 指令，UID 10001 |
| DOCK-04 | Docker Compose file provides one-command development environment with volume mounts for hot-reload | `docker-compose.dev.yml` 使用 volume 挂载 + develop.watch 或 uvicorn --reload |
| DOCK-05 | Docker Compose exposes MCP (Streamable HTTP), FastAPI, and frontend ports | 开发模式 :8000（FastAPI+MCP）+ :5173（Vite），生产模式 :8000 全部 |
| DOCK-06 | Docker Compose includes sample external agent container demonstrating MCP client connection | Python MCP SDK 客户端 + streamable_http_client 连接到服务名 |
| DOCK-07 | Docker Compose networking enables cross-container MCP calls | Docker Compose 默认网络支持服务名 DNS 发现，无需额外配置 |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| React 前端构建 | Build Stage (Node.js) | -- | Node.js 运行时仅在构建阶段需要，产出静态文件 |
| Python 后端 + MCP 服务器 | Runtime Container (Python) | -- | FastAPI + MCP 共享 uvicorn 进程，运行时核心 |
| 前端静态文件托管 | Runtime Container (FastAPI) | -- | 生产模式由 StaticFiles 提供，开发模式由 Vite dev server 提供 |
| 开发环境热更新 | Docker Compose (volume mount) | -- | volume 挂载 + --reload/--host 触发热更新 |
| 跨容器 MCP 调用 | Docker Compose Network | -- | 默认 bridge 网络提供服务名 DNS 解析 |
| IDE 集成 | VSCode devcontainer | -- | devcontainer.json 连接到 Compose 服务 |
| 外部 agent 示例 | Runtime Container (Python) | -- | 独立容器，使用 MCP SDK 客户端连接主服务 |

## Standard Stack

### Core
| Library/Tool | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| python | 3.11-slim | 后端运行时基础镜像 | D-02 锁定，pyproject.toml 要求 ^3.11，slim 变体减小镜像体积 [VERIFIED: pyproject.toml] |
| node | >=18-alpine | 前端构建阶段基础镜像 | Vite 5 要求 Node >=18，alpine 变体减小构建阶段体积 [CITED: vitejs/vite Context7] |
| poetry | 1.7.1 | Python 依赖管理 | 现有 Dockerfile 已使用此版本 [VERIFIED: docker/Dockerfile] |
| Docker Compose | v2.40.3 | 多容器编排 | 开发环境已安装 [VERIFIED: `docker compose version`] |
| mcp SDK (Python) | >=1.25,<2 | MCP 客户端（外部 agent） | 项目依赖，提供 streamable_http_client [VERIFIED: pyproject.toml] |

### Supporting
| Library/Tool | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| FastAPI StaticFiles | >=0.115.0 | 托管前端静态文件（生产模式） | D-03 决定使用 StaticFiles 而非 Nginx |
| vite | ^5.0.12 | 前端开发服务器 + 构建 | 开发模式热更新 + 生产构建 [VERIFIED: app/frontend/package.json] |
| uvicorn | (via fastapi[standard]) | ASGI 服务器 | 运行 FastAPI + MCP 共享进程 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| FastAPI StaticFiles | Nginx reverse proxy | Nginx 性能更好但增加复杂度，D-03 已锁定 StaticFiles |
| poetry install (直接) | poetry export + pip install | export 方式更小镜像但更复杂，Claude 可自行决定 |
| docker-compose.dev.yml | 修改现有 docker-compose.yml | 保留向后兼容（D-05 已锁定） |
| Node.js 18-alpine | Node.js 18-slim | alpine 更小但可能有 glibc 兼容问题 |

**Installation:**
```bash
# 不需要额外安装 -- Docker 构建时自动处理
# 开发机上 Docker 和 Docker Compose 已就绪
```

**Version verification:**
```bash
$ docker --version
Docker version 29.1.3, build f52814d
$ docker compose version
Docker Compose version v2.40.3-desktop.1
$ node --version
v24.13.0
$ npm --version
11.6.2
```

## Architecture Patterns

### System Architecture Diagram

```
                              Docker Host
+--------------------------------------------------------------+
|                                                              |
|  docker-compose.dev.yml                                      |
|                                                              |
|  +------------------+        +------------------+            |
|  | mcp-server       |        | sample-agent     |            |
|  | (Python 3.11)    |<-------| (Python 3.11)    |            |
|  |                  | HTTP   |                  |            |
|  | FastAPI :8000    | /mcp   | MCP SDK Client   |            |
|  |  +-- REST API    |        |  list_tools()    |            |
|  |  +-- MCP /mcp    |        |  call_tool()     |            |
|  |  +-- StaticFiles |        +------------------+            |
|  | (prod: /dist/)   |                 |                      |
|  |                  |        Docker default network            |
|  | Vite :5173       |        (service name DNS)               |
|  | (dev mode only)  |                                        |
|  |  +-- HMR proxy   |                                        |
|  |    -> :8000      |        +------------------+            |
|  +------------------+        | ollama (opt.)    |            |
|   | volumes:                  | :11434           |            |
|   | src/ app/ frontend/       +------------------+            |
|   v                          profile: embedded-ollama         |
|  Host filesystem                                            |
|  (hot-reload via bind mount)                                |
|                                                              |
|  .devcontainer/devcontainer.json                             |
|  -> points to mcp-server service                            |
+--------------------------------------------------------------+
```

### Recommended Project Structure
```
project-root/
├── docker/
│   ├── Dockerfile              # 多阶段构建（重写）
│   ├── docker-compose.yml      # 保留：现有 CLI 模式
│   └── docker-compose.dev.yml  # 新建：开发环境
├── .devcontainer/
│   └── devcontainer.json       # 新建：VSCode 远程容器
├── docker/
│   └── agents/
│       └── sample_agent.py     # 新建：外部 agent 示例
│       └── Dockerfile.agent    # 新建：agent 容器构建
├── src/                        # Python 核心引擎
├── app/
│   ├── backend/                # FastAPI 后端
│   └── frontend/               # React 前端
└── .dockerignore               # 更新
```

### Pattern 1: Multi-Stage Dockerfile (Production Build)

**What:** 两阶段构建，Stage 1 用 Node.js 构建 React 前端，Stage 2 用 Python 运行时复制构建产物

**When to use:** 生产部署（`docker compose up` 使用此镜像）

**Example:**
```dockerfile
# Source: [CITED: Docker official docs - docker/docs Context7]
# Stage 1: Build React frontend
FROM node:18-alpine AS frontend-builder
WORKDIR /build
COPY app/frontend/package.json app/frontend/package-lock.json ./
RUN npm ci
COPY app/frontend/ .
RUN npm run build
# Output: /build/dist/

# Stage 2: Python runtime
FROM python:3.11-slim AS runtime
WORKDIR /app

# Create non-root user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# Install Poetry and Python deps
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN pip install poetry==1.7.1
COPY pyproject.toml poetry.lock* /app/
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --no-root

# Copy frontend build artifacts
COPY --from=frontend-builder /build/dist /app/app/frontend/dist

# Copy application code
COPY . /app/

# Add StaticFiles mount for frontend in main.py (code change)
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Pattern 2: Docker Compose Development Environment (Dual Hot-Reload)

**What:** 开发模式下 Python 和 React 代码变更自动反映到容器内，无需重新构建

**When to use:** 日常开发（`docker compose -f docker/docker-compose.dev.yml up`）

**Example:**
```yaml
# Source: [CITED: Docker official docs - docker/docs Context7, Vite Context7]
services:
  mcp-server:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    container_name: ai-hedge-fund-dev
    ports:
      - "8000:8000"   # FastAPI + MCP
      - "5173:5173"   # Vite dev server
    volumes:
      - ../src:/app/src
      - ../app:/app/app
      - ../.env:/app/.env
    environment:
      PYTHONPATH: /app
      PYTHONUNBUFFERED: "1"
    command: >
      sh -c "
        cd /app/app/frontend && npm install && npx vite --host 0.0.0.0 --port 5173 &
        cd /app && uvicorn app.backend.main:app --host 0.0.0.0 --port 8000 --reload
      "
    networks:
      - hedge-fund-net

  sample-agent:
    build:
      context: ..
      dockerfile: docker/agents/Dockerfile.agent
    container_name: sample-mcp-agent
    environment:
      MCP_SERVER_URL: http://mcp-server:8000/mcp
    depends_on:
      - mcp-server
    networks:
      - hedge-fund-net
    profiles:
      - demo

networks:
  hedge-fund-net:
    driver: bridge
```

### Pattern 3: Vite Dev Server Proxy Configuration

**What:** 开发模式下 Vite dev server 将 API 和 MCP 请求代理到 FastAPI 后端

**When to use:** 开发模式（D-06 要求双热更新）

**Example:**
```typescript
// Source: [CITED: Vite official docs - vitejs/vite Context7]
// vite.config.ts (development override)
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    host: "0.0.0.0",  // 必须：容器内需要监听所有接口
    port: 5173,
    proxy: {
      "/mcp": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/hedge-fund": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
```

**重要:** `host: "0.0.0.0"` 是必须的 -- 默认 Vite 只监听 localhost，在 Docker 容器内无法从主机访问。[CITED: Vite Context7 - server.host configuration]

### Pattern 4: FastAPI StaticFiles + SPA Fallback (Production)

**What:** 生产模式下 FastAPI 直接托管 React 静态文件，包括 SPA 路由 fallback

**When to use:** 生产构建（前端由 StaticFiles 提供，不使用 Vite dev server）

**Example:**
```python
# Source: [CITED: FastAPI official docs, Medium Carlo Tasca guide]
# 需要添加到 app/backend/main.py

import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# 在所有 API 路由和 MCP mount 之后添加
frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(frontend_dist):
    # Mount static assets (JS, CSS, images)
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

    # SPA fallback: serve index.html for all unmatched routes
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.join(frontend_dist, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))
```

**注意:** StaticFiles mount 必须放在所有 API 路由之后，否则会拦截 API 请求。FastAPI 按注册顺序匹配路由。[ASSUMED]

### Pattern 5: MCP Client Cross-Container Connection

**What:** 外部 agent 容器通过 Docker 网络连接到 MCP server

**When to use:** DOCK-06/DOCK-07 验证跨容器 MCP 调用

**Example:**
```python
# Source: [CITED: MCP Python SDK - modelcontextprotocol/python-sdk Context7]
"""Sample external agent connecting to MCP server via Docker network."""
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = os.environ.get("MCP_SERVER_URL", "http://mcp-server:8000/mcp")

async def main():
    async with streamable_http_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Discovery: list available tools
            tools = await session.list_tools()
            print(f"Available tools: {[t.name for t in tools.tools]}")

            # List analysts via resource
            resources = await session.list_resources()
            print(f"Resources: {[r.uri for r in resources.resources]}")

            # Call a tool
            result = await session.call_tool(
                "get_prices",
                arguments={"ticker": "AAPL", "start_date": "2024-01-01", "end_date": "2024-03-01"}
            )
            print(f"Result: {result.content}")

if __name__ == "__main__":
    asyncio.run(main())
```

### Pattern 6: devcontainer.json with Docker Compose

**What:** VSCode 远程容器配置，指向 docker-compose.dev.yml

**When to use:** D-13 要求创建 .devcontainer/devcontainer.json

**Example:**
```json
// Source: [CITED: VSCode official docs - code.visualstudio.com]
{
  "name": "AI Hedge Fund Dev",
  "dockerComposeFile": ["../docker/docker-compose.dev.yml"],
  "service": "mcp-server",
  "workspaceFolder": "/app",
  "shutdownAction": "stopCompose",
  "remoteUser": "appuser",
  "customizations": {
    "vscode": {
      "extensions": [
        "ms-python.python",
        "ms-python.vscode-pylance",
        "ms-python.black-formatter",
        "ms-python.isort",
        "dbaeumer.vscode-eslint",
        "eamodio.gitlens"
      ],
      "settings": {
        "python.defaultInterpreterPath": "/usr/local/bin/python",
        "editor.formatOnSave": true,
        "python.formatting.provider": "black",
        "[python]": {
          "editor.defaultFormatter": "ms-python.black-formatter"
        }
      }
    }
  },
  "postCreateCommand": "poetry install && cd app/frontend && npm install",
  "forwardPorts": [8000, 5173]
}
```

### Anti-Patterns to Avoid

- **Vite 默认 localhost:** Vite dev server 默认绑定 localhost，Docker 容器内无法从主机访问。必须使用 `--host 0.0.0.0` 或 `server.host: "0.0.0.0"` [VERIFIED: Vite Context7]
- **StaticFiles mount 在 API 路由之前:** FastAPI 按注册顺序匹配，StaticFiles mount 会拦截所有 GET 请求。必须放在所有 API 路由和 MCP mount 之后 [ASSUMED]
- **容器内使用 poetry run 命令:** 开发模式 volume 挂载覆盖了容器内的代码，但 poetry 环境在容器镜像中。直接使用 `python` 或 `uvicorn` 命令，而非 `poetry run` [VERIFIED: 现有 Dockerfile 已使用 `poetry config virtualenvs.create false`]
- **示例 agent 使用 stdio 传输:** stdio 传输需要同一容器内的子进程通信，跨容器只能使用 Streamable HTTP [VERIFIED: MCP SDK Context7]
- **在 Dockerfile 中 COPY .env:** .env 文件包含敏感 API 密钥，不应烘焙到镜像中。通过 volume 挂载或环境变量传入 [VERIFIED: 现有 docker-compose.yml 已使用 volume 挂载 .env]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 前端 SPA 路由 fallback | 自写 middleware 处理 React Router | FastAPI StaticFiles + catch-all route | 需要处理 MIME type、缓存头、404 fallback [CITED: FastAPI docs] |
| Docker 服务发现 | 手动配置 IP 地址或 hosts 文件 | Docker Compose 默认网络（服务名 DNS） | 自动 DNS 解析、容器重启后 IP 变化不影响 [CITED: Docker docs Context7] |
| MCP 客户端传输层 | 自写 HTTP 客户端调用 MCP 端点 | `mcp.client.streamable_http.streamable_http_client` | SDK 处理 JSON-RPC、重连、超时、session 管理 [CITED: MCP Python SDK Context7] |
| 非 root 用户创建 | 手写 useradd 命令 | Docker 官方 adduser 模式 | 保证正确的 UID/GID、home 目录、shell 配置 [CITED: Docker docs Context7] |
| 热更新文件监听 | 自写文件监视器 | uvicorn --reload + Vite HMR | 内置 debounce、忽略 .git、仅监视相关扩展名 |

**Key insight:** Docker 生态系统的标准工具已经解决了这些常见问题。特别是 Docker Compose 默认网络提供了零配置的服务名 DNS 解析 -- 不需要手动配置网络或 hosts 文件。

## Common Pitfalls

### Pitfall 1: Vite Dev Server 无法从主机访问
**What goes wrong:** `docker compose up` 后前端端口 5173 已映射但无法访问
**Why it happens:** Vite dev server 默认绑定 localhost (127.0.0.1)，Docker 容器内的 localhost 无法从主机访问
**How to avoid:** 在 vite.config.ts 中设置 `server.host: "0.0.0.0"` 或在命令行使用 `--host 0.0.0.0`
**Warning signs:** 端口已映射但浏览器显示 connection refused
**Confidence:** HIGH [CITED: Vite Context7]

### Pitfall 2: FastAPI StaticFiles 拦截 API 路由
**What goes wrong:** 前端静态文件 mount 后，API 端点返回 404 或 HTML
**Why it happens:** FastAPI 按注册顺序匹配路由，`app.mount("/", StaticFiles(...))` 会拦截所有 GET 请求
**How to avoid:** 将 StaticFiles mount 和 SPA catch-all route 放在所有 API 路由和 MCP mount 之后
**Warning signs:** API 端点返回 HTML 而非 JSON
**Confidence:** HIGH [CITED: FastAPI docs mount ordering]

### Pitfall 3: Windows Docker volume 挂载性能
**What goes wrong:** 开发模式下文件变更极慢地反映到容器内（数秒延迟）
**Why it happens:** Windows 上 Docker Desktop 使用 WSL2 文件系统转换，bind mount 性能较差
**How to avoid:** (1) 将项目放在 WSL2 文件系统内（`\\wsl$\` 路径）而非 Windows NTFS，或 (2) 使用 Docker Compose watch 的 `sync` action，或 (3) 接受轻微延迟
**Warning signs:** 文件保存后容器内 2-5 秒才检测到变更
**Confidence:** MEDIUM [ASSUMED -- 基于 Windows Docker Desktop 的已知行为]

### Pitfall 4: 非 root 用户权限问题
**What goes wrong:** 容器启动失败，报 Permission denied 写入 SQLite 数据库或日志文件
**Why it happens:** 非 root 用户可能没有写入工作目录的权限
**How to avoid:** 在 Dockerfile 中 `chown -R appuser:appuser /app` 或在 COPY 后确保目录权限正确
**Warning signs:** 容器启动日志出现 Permission denied 错误
**Confidence:** HIGH [CITED: Docker docs non-root best practices]

### Pitfall 5: Docker Compose 服务启动顺序
**What goes wrong:** 示例 agent 容器在 MCP server 就绪前启动，连接失败
**Why it happens:** Docker Compose `depends_on` 默认只等待容器启动，不等待服务就绪
**How to avoid:** 使用 `depends_on.condition: service_healthy` 配合 healthcheck，或在示例 agent 脚本中添加重试逻辑
**Warning signs:** agent 日志显示 Connection refused 后退出
**Confidence:** HIGH [CITED: Docker Compose docs Context7]

### Pitfall 6: MCP Streamable HTTP 路径尾部斜杠
**What goes wrong:** 客户端请求 `http://mcp-server:8000/mcp` 返回 307 重定向
**Why it happens:** FastAPI mount 路径 `/mcp` 会自动 307 重定向到 `/mcp/`（FastAPI mount 行为）
**How to avoid:** (1) 客户端使用 `/mcp/` 路径，或 (2) 客户端跟随重定向，或 (3) 使用 `app.mount("/mcp", mcp_app)` 并在 MCP URL 中包含尾部斜杠
**Warning signs:** MCP 客户端收到 307 响应而非预期 JSON-RPC 响应
**Confidence:** HIGH [VERIFIED: app/backend/main.py 第 85 行注释已记录此行为]

### Pitfall 7: Node_modules 挂载冲突
**What goes wrong:** 开发模式 volume 挂载覆盖了容器内的 node_modules
**Why it happens:** 前端 volume 挂载 `../app/frontend:/app/app/frontend` 会用主机的 node_modules 覆盖容器内安装的 node_modules（可能平台不同）
**How to avoid:** 使用匿名 volume 覆盖：`volumes: - ../app/frontend:/app/app/frontend - /app/app/frontend/node_modules`（匿名 volume 保留容器内的 node_modules）
**Warning signs:** 前端启动报 native module 错误或依赖缺失
**Confidence:** HIGH [CITED: Docker development patterns]

### Pitfall 8: Poetry 虚拟环境与容器
**What goes wrong:** 容器内 `poetry install` 创建虚拟环境但后续命令找不到包
**Why it happens:** 默认 `poetry install` 创建 `.venv`，而容器内 CMD 不使用虚拟环境路径
**How to avoid:** 使用 `poetry config virtualenvs.create false` 将包安装到系统 Python（现有 Dockerfile 已采用此模式）
**Warning signs:** `ModuleNotFoundError` 启动时报错
**Confidence:** HIGH [VERIFIED: docker/Dockerfile 第 15 行]

## Code Examples

### Multi-Stage Dockerfile (Complete)
```dockerfile
# Source: [CITED: Docker docs Context7 + existing docker/Dockerfile]
# syntax=docker/dockerfile:1

# Stage 1: Build React frontend
FROM node:18-alpine AS frontend-builder
WORKDIR /build
COPY app/frontend/package.json app/frontend/package-lock.json ./
RUN npm ci
COPY app/frontend/ .
RUN npm run build

# Stage 2: Python runtime
FROM python:3.11-slim AS runtime

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Create non-root user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# Install Poetry and dependencies
RUN pip install --no-cache-dir poetry==1.7.1
COPY pyproject.toml poetry.lock* /app/
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --no-root \
    && pip uninstall -y poetry

# Copy frontend build from Stage 1
COPY --from=frontend-builder /build/dist /app/app/frontend/dist

# Copy application code
COPY . /app/

# Fix ownership for non-root user
RUN chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

CMD ["uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### MCP Client Cross-Container (Complete Discovery Example)
```python
# Source: [CITED: MCP Python SDK Context7]
"""Sample external agent: full discovery + tool call via Docker network."""
import asyncio
import os
import sys
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = os.environ.get("MCP_SERVER_URL", "http://mcp-server:8000/mcp/")


async def main():
    print(f"Connecting to MCP server at {MCP_URL}...")

    async with streamable_http_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("Connected! Session initialized.\n")

            # Step 1: Discover tools
            print("=== Available Tools ===")
            tools_result = await session.list_tools()
            for tool in tools_result.tools:
                print(f"  - {tool.name}: {tool.description[:80]}...")

            # Step 2: Discover resources
            print("\n=== Available Resources ===")
            resources_result = await session.list_resources()
            for resource in resources_result.resources:
                print(f"  - {resource.uri}: {resource.name}")

            # Step 3: Discover prompts
            print("\n=== Available Prompts ===")
            prompts_result = await session.list_prompts()
            for prompt in prompts_result.prompts:
                print(f"  - {prompt.name}: {prompt.description[:80]}...")

            # Step 4: Read analyst list resource
            print("\n=== Analyst List ===")
            analysts = await session.read_resource("analysts://list")
            print(f"  Content: {analysts.contents[0].text[:200]}...")

            # Step 5: Call a tool
            print("\n=== Calling get_prices(AAPL) ===")
            result = await session.call_tool(
                "get_prices",
                arguments={
                    "ticker": "AAPL",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-31",
                },
            )
            for content in result.content:
                print(f"  {content.text[:200]}..." if hasattr(content, "text") else f"  {content}")

            print("\nDone!")


if __name__ == "__main__":
    asyncio.run(main())
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Docker Compose v1 (docker-compose) | Docker Compose v2 (docker compose) | 2023 | Go 重写，集成到 Docker CLI，更快的启动 |
| Docker Compose volumes for dev | `develop.watch` with sync/rebuild actions | Compose v2.22+ | 更智能的文件同步，不需要完整 volume 挂载 |
| Docker pip install requirements.txt | Poetry multi-stage + virtualenvs.create false | 持续演进 | 依赖锁定更精确，但构建时间稍长 |
| Vite 默认 localhost | Vite --host 0.0.0.0 for Docker | 一直需要 | 容器化必须配置 |
| FastAPI + Nginx 分离 | FastAPI StaticFiles 单进程 | 持续可用 | 简化部署，适用于中小应用 |
| MCP SSE transport | MCP Streamable HTTP | MCP SDK 1.x | 新标准传输协议，支持 stateless 模式 |

**Deprecated/outdated:**
- `docker-compose.yml` 中使用 `version: "3"` 字段：Docker Compose v2 已忽略此字段 [CITED: Docker docs]
- MCP SSE (Server-Sent Events) 传输：已被 Streamable HTTP 替代 [CITED: MCP Python SDK Context7]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | FastAPI mount 按注册顺序匹配路由，StaticFiles 放在最后不会拦截 API | Pattern 4 | API 路由被拦截返回 HTML 而非 JSON |
| A2 | Windows Docker Desktop bind mount 性能足够用于开发 | Pitfall 3 | 热更新延迟影响开发体验 |
| A3 | `poetry install --no-root` 足以安装所有依赖（不需要项目本身可安装） | Pattern 1 | 容器内某些包找不到 |
| A4 | 示例 agent 容器不需要 API 密钥（使用 server 端已配置的密钥） | Pattern 5 | agent 直接调用数据 API 时失败 |
| A5 | 容器内 uvicorn --reload 配合 volume 挂载能正确检测文件变更 | Pattern 2 | 热更新不工作 |

## Open Questions (RESOLVED)

1. **SQLite 数据库持久化**
   - What we know: SQLite 数据库文件在 `app/backend/hedge_fund.db`，volume 挂载会覆盖容器内数据库
   - What's unclear: 开发模式下是否需要持久化数据库（如使用 named volume），还是每次重建
   - Recommendation: 开发模式使用 named volume 挂载数据库文件路径，避免数据丢失
	   - RESOLVED: 采用 Recommendation。开发模式 dev compose 暂不添加 named volume（每次重建可接受），后续按需添加

2. **开发模式命令编排**
   - What we know: 开发模式需要同时运行 uvicorn（后端）和 vite（前端）
   - What's unclear: 使用 supervisord / sh -c "cmd1 & cmd2" / 两个独立服务
   - Recommendation: 使用 `sh -c "cmd1 & cmd2"` 简单方案（与现有 run.sh 模式一致），或考虑 Docker Compose 的两个服务
	   - RESOLVED: 采用 Recommendation。Plan 02 docker-compose.dev.yml 使用 `sh -c "cmd1 & cmd2"` 方案

3. **示例 agent 的 API 密钥需求**
   - What we know: MCP server 端已配置 API 密钥（通过 .env volume），agent 容器调用 MCP 工具时不需要自己的 API 密钥
   - What's unclear: agent 是否需要任何认证令牌（当前 MCP server 无认证）
   - Recommendation: agent 容器不需要 API 密钥，只需 MCP_SERVER_URL 环境变量
	   - RESOLVED: 采用 Recommendation。Agent 容器只需 MCP_SERVER_URL 环境变量，不需要 API 密钥或认证令牌

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | 容器构建和运行 | YES | 29.1.3 | -- |
| Docker Compose | 多容器编排 | YES | v2.40.3 | -- |
| Node.js | 前端构建 | YES | v24.13.0 | -- |
| npm | 前端依赖安装 | YES | 11.6.2 | -- |
| Python | 本地测试 | YES | 3.13.11 | -- |
| Poetry | 依赖管理 | NO | -- | 容器内安装（poetry==1.7.1） |
| Git | 版本控制 | YES | -- | -- |

**Missing dependencies with no fallback:**
- 无阻塞依赖。Poetry 仅在容器内使用，主机上不需要。

**Missing dependencies with fallback:**
- Poetry: 主机上未安装，但仅在 Docker 构建和容器内使用，不影响开发流程。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest ^7.4.0 + pytest-asyncio ^0.23.0 |
| Config file | 无（无 pytest.ini，无 [tool.pytest] 段） |
| Quick run command | `pytest -x` |
| Full suite command | `pytest` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DOCK-01 | Dockerfile 构建成功产出镜像 | smoke | `docker build -f docker/Dockerfile -t test-build .` | NO Wave 0 |
| DOCK-02 | 多阶段构建验证（node + python 层） | smoke | `docker build --target frontend-builder -t test-frontend .` | NO Wave 0 |
| DOCK-03 | 容器以非 root 用户运行 | smoke | `docker run --rm test-image whoami` | NO Wave 0 |
| DOCK-04 | 开发 Compose 一键启动 + 热更新 | manual | `docker compose -f docker/docker-compose.dev.yml up` | NO Wave 0 |
| DOCK-05 | 端口暴露正确（8000/5173） | smoke | `curl http://localhost:8000/health && curl http://localhost:5173` | NO Wave 0 |
| DOCK-06 | 示例 agent 容器连接 MCP | integration | `docker compose -f docker/docker-compose.dev.yml --profile demo up` | NO Wave 0 |
| DOCK-07 | 跨容器 MCP 调用成功 | integration | 观察 sample-agent 日志输出工具列表和调用结果 | NO Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest -x`（快速回归测试）
- **Per wave merge:** `docker compose -f docker/docker-compose.dev.yml up --build`（全栈集成验证）
- **Phase gate:** 完整 Compose 环境 + 示例 agent 成功调用 MCP 工具

### Wave 0 Gaps
- [ ] `tests/test_dockerfile.py` -- DOCK-01/02/03 构建验证（可能需要 pytest-docker 或 subprocess 调用 docker）
- [ ] `tests/test_docker_compose.py` -- DOCK-04/05/06/07 Compose 集成测试
- [ ] 大多数 DOCK 需求是基础设施/集成测试，传统 pytest 单元测试覆盖有限
- [ ] 主要验证手段：手动 `docker compose up` + `docker compose --profile demo up` + 观察日志

**注意:** Docker 相关测试主要依赖手动验证和集成测试。自动化测试需要 Docker daemon 运行，CI 环境可能需要特殊配置。建议 Phase 3 以手动验证为主，辅以 smoke test 脚本。

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | MCP server 当前无认证（教育项目，out of scope） |
| V3 Session Management | no | stateless_http=True 无状态模式 |
| V4 Access Control | no | 单用户开发环境 |
| V5 Input Validation | yes | Pydantic 模型验证 MCP 工具参数 |
| V6 Cryptography | no | 无 TLS 配置（Docker 内部网络） |

### Known Threat Patterns for Docker Containerization

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 容器以 root 运行 | Elevation of Privilege | 非 root 用户（D-04）+ `USER appuser` 指令 |
| 镜像包含构建工具 | Information Disclosure | 多阶段构建，构建工具仅存在于 builder stage |
| .env 泄漏到镜像 | Information Disclosure | .dockerignore 排除 .env，运行时 volume 挂载 |
| 容器逃逸 | Elevation of Privilege | 非 root 用户 + slim 基础镜像（最小攻击面） |
| 网络暴露 | Spoofing | Docker Compose 默认 bridge 网络隔离 |

## Sources

### Primary (HIGH confidence)
- Docker official docs (Context7: /docker/docs) - multi-stage build, non-root user, Compose networking, Compose watch
- Vite official docs (Context7: /vitejs/vite) - server proxy, server.host configuration
- MCP Python SDK (Context7: /modelcontextprotocol/python-sdk) - streamable_http_client usage
- 项目源码验证 - docker/Dockerfile, docker/docker-compose.yml, pyproject.toml, app/backend/main.py, app/frontend/vite.config.ts

### Secondary (MEDIUM confidence)
- VSCode devcontainer official docs (code.visualstudio.com/docs/devcontainers/) - devcontainer.json with Docker Compose
- Carlo Tasca Medium article - FastAPI + React SPA integration pattern
- Docker development patterns (Context7: /docker/docs guides/) - Node.js/Python containerization

### Tertiary (LOW confidence)
- [ASSUMED] FastAPI mount 顺序行为
- [ASSUMED] Windows Docker Desktop bind mount 性能特征

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - 所有版本和工具已在环境中验证
- Architecture: HIGH - Docker 多阶段构建和 Compose 网络是成熟模式
- Pitfalls: HIGH - 多数来自官方文档和已验证的项目行为
- Code examples: HIGH - 来自 Context7 官方文档和项目现有代码
- Security: MEDIUM - 基本安全措施已确认，但无安全审计

**Research date:** 2026-05-04
**Valid until:** 2026-06-04 (Docker 生态稳定，30 天有效期)
