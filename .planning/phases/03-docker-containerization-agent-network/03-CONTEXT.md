# Phase 3: Docker Containerization & Agent Network - Context

**Gathered:** 2026-05-03
**Status:** Ready for planning

<domain>
## Phase Boundary

将整个系统打包到单个 Docker 容器中（MCP server + FastAPI + React 前端），通过 Docker Compose 编排开发环境，并验证外部 agent 容器能通过 Docker 网络调用 MCP 工具。现有 `docker/Dockerfile` 和 `docker/docker-compose.yml` 仅支持 CLI 模式，需要重写/新建。

</domain>

<decisions>
## Implementation Decisions

### Dockerfile 多阶段构建
- **D-01:** 两阶段构建：Stage 1 用 Node.js 构建 React 前端（npm install + npm run build），Stage 2 用 python:3.11-slim 安装 Python 依赖并复制前端 dist/
- **D-02:** 容器内 Python 版本使用 3.11（与现有 Dockerfile 一致，pyproject.toml 要求 ^3.11）
- **D-03:** 前端静态文件由 FastAPI StaticFiles 托管，与后端和 MCP 共享同一端口，无需 Nginx
- **D-04:** 容器以非 root 用户运行（DOCK-03）

### Docker Compose 开发环境
- **D-05:** 新建 `docker/docker-compose.dev.yml` 作为开发用 Compose 文件，保留现有 `docker/docker-compose.yml`（向后兼容 CLI 模式）
- **D-06:** 开发模式双热更新：Python 端 volume 挂载 src/ + app/ 配合 uvicorn --reload，React 端 volume 挂载 app/frontend/ 容器内跑 Vite dev server（:5173）
- **D-07:** 端口暴露：MCP Streamable HTTP 和 FastAPI REST 共用 :8000（已挂载 /mcp），前端 Vite dev server :5173
- **D-08:** Docker Compose 暴露 MCP（Streamable HTTP :8000/mcp）、FastAPI REST（:8000）、前端（:5173）三个端口（DOCK-05）

### 外部 Agent 容器网络
- **D-09:** 示例外部 agent 使用 Python 脚本 + MCP SDK 客户端，作为 docker-compose.dev.yml 中的另一个服务
- **D-10:** 示例 agent 为完整示例（含发现流程）：先列出可用工具和分析师，再选择调用，最后展示完整结果
- **D-11:** 外部 agent 容器与 MCP server 在同一 Docker 网络中，通过服务名（如 http://mcp-server:8000/mcp）连接
- **D-12:** Docker Compose 网络配置使跨容器 MCP 调用可用（DOCK-07）

### VSCode 远程容器支持
- **D-13:** 创建 `.devcontainer/devcontainer.json` 配置，指向 docker-compose.dev.yml
- **D-14:** devcontainer 包含 VSCode 扩展推荐（Python Pylance/Black/isort、ESLint、GitLens）
- **D-15:** 容器内安装开发依赖（dev group：pytest、black、isort、flake8），确保可在容器内运行测试和格式化
- **D-16:** postCreateCommand 自动执行 poetry install 和 npm install，确保容器启动即可用

### Claude's Discretion
- Dockerfile 具体的 layer caching 策略（COPY pyproject.toml 先于 COPY src/）
- 非 root 用户的用户名和 UID/GID
- docker-compose.dev.yml 的具体环境变量配置（哪些通过 .env，哪些直接声明）
- 示例 agent 容器的基础镜像选择（slim vs alpine）
- devcontainer.json 中 VSCode 扩展的具体版本锁定
- Ollama 服务是否包含在 docker-compose.dev.yml 中（可用 profile 控制）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规划
- `.planning/PROJECT.md` — 项目愿景、约束、关键决策表（单容器方案、MCP + FastAPI 共存）
- `.planning/REQUIREMENTS.md` — Phase 3 的 7 项需求（DOCK-01 到 DOCK-07）
- `.planning/ROADMAP.md` — Phase 3 定义、成功标准、需求映射

### Phase 1 & 2 上下文
- `.planning/phases/01-mcp-server-core/01-CONTEXT.md` — Phase 1 的全部决策（MCP 代码结构、API 密钥策略、工具返回格式、stdout 抑制）
- `.planning/phases/02-transport-discovery-health/02-CONTEXT.md` — Phase 2 的全部决策（传输验证、Resources/Prompts、健康检查）

### 现有 Docker 基础设施
- `docker/Dockerfile` — 现有 Dockerfile（仅 Python CLI 模式，需要重写为多阶段）
- `docker/docker-compose.yml` — 现有 Compose（CLI 模式服务，需要保留并新建 dev 文件）
- `docker/README.md` — 现有 Docker 使用文档（CLI 运行说明）
- `.dockerignore` — 根目录 dockerignore

### 核心服务代码（容器内需要运行的）
- `src/mcp_server/server.py` — FastMCP 实例配置（stateless_http=True）
- `src/mcp_server/__main__.py` — MCP 服务器入口（stdio/http 传输切换）
- `app/backend/main.py` — FastAPI 应用（combined_lifespan + MCP ASGI mount）
- `app/frontend/` — React + Vite 前端（npm run dev / npm run build）

### 依赖和构建配置
- `pyproject.toml` — Python 依赖（Poetry）、工具配置
- `app/frontend/package.json` — 前端依赖和脚本（dev/build/preview）
- `app/frontend/vite.config.ts` — Vite 配置（React 插件、路径别名）

### 研究和代码分析
- `.planning/codebase/ARCHITECTURE.md` — 系统架构、数据流
- `.planning/codebase/STACK.md` — 技术栈详情
- `.planning/codebase/CONVENTIONS.md` — 编码约定

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `docker/Dockerfile`: 现有 Python 3.11-slim 基础 Dockerfile，包含 Poetry 安装和依赖缓存模式，可作为 Stage 2 的参考
- `docker/docker-compose.yml`: 现有 Compose 定义了 Ollama 服务（可选 profile）、volume 挂载 .env 的模式，可复用到 dev Compose
- `app/backend/main.py` 的 `combined_lifespan`: 已包含 MCP session_manager、DB 初始化、API keys 加载、Ollama 检查，容器启动时这些全部自动执行
- `app/frontend/package.json` 的 `dev` 脚本: `vite` 开发服务器，支持 HMR 热更新
- `app/frontend/package.json` 的 `build` 脚本: `tsc && vite build`，输出到 `app/frontend/dist/`（Vite 默认）

### Established Patterns
- 现有 Docker Compose 使用 `profiles` 控制 Ollama 服务是否启动（`embedded-ollama` profile）
- 现有 Docker Compose 服务共享 `.env` 文件通过 volume 挂载 `../.env:/app/.env`
- Python 依赖使用 Poetry 管理，`poetry.lock` 存在（472KB）
- 前端使用 Vite + React，TypeScript，路径别名 `@` → `./src`
- FastAPI 和 MCP 通过 ASGI mount 共享 uvicorn 进程（`app.mount("/mcp", mcp_app)`）

### Integration Points
- `app/backend/main.py` 的 FastAPI app: 需要添加 StaticFiles 挂载来服务前端 dist/
- `src/mcp_server/__main__.py` 的 HTTP 模式: 容器内运行时默认使用 `--transport http`
- Vite dev server 的代理配置: 开发模式下前端 API 请求需要代理到 FastAPI 后端
- Docker 网络: 外部 agent 容器通过 Docker 内部 DNS（服务名）访问 MCP server

</code_context>

<specifics>
## Specific Ideas

- 开发模式下 Vite dev server 运行在容器内 :5173，需要配置 Vite proxy 将 `/api` 和 `/mcp` 请求代理到 FastAPI :8000
- docker-compose.dev.yml 应包含 web 服务（MCP + FastAPI + Vite）、agent 示例服务、可选 Ollama 服务
- 示例 agent 的 Dockerfile 可以复用 Phase 2 构建的 MCP server 镜像的 Python 基础环境，只安装 mcp SDK 客户端

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---
*Phase: 03-docker-containerization-agent-network*
*Context gathered: 2026-05-03*
