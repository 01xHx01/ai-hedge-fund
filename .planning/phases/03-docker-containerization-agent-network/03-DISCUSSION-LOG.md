# Phase 3: Docker Containerization & Agent Network - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-03
**Phase:** 03-docker-containerization-agent-network
**Areas discussed:** Dockerfile 多阶段构建, Docker Compose 开发环境, 外部 Agent 容器网络, VSCode 远程容器支持

---

## Dockerfile 多阶段构建

| Option | Description | Selected |
|--------|-------------|----------|
| 两阶段：Node + Python | Stage 1 Node.js 构建前端，Stage 2 Python 3.11-slim 安装依赖，复制前端 dist/ | ✓ |
| 三阶段：极致优化 | Stage 1 Node, Stage 2 Python, Stage 3 最终运行镜像 | |
| Claude 决定 | | |

**User's choice:** 两阶段：Node + Python

| Option | Description | Selected |
|--------|-------------|----------|
| FastAPI StaticFiles | FastAPI 托管前端 dist/，与后端和 MCP 共享端口，无需 Nginx | ✓ |
| Nginx + FastAPI | 容器内 Nginx 托管前端，反向代理到 FastAPI | |
| Claude 决定 | | |

**User's choice:** FastAPI StaticFiles

| Option | Description | Selected |
|--------|-------------|----------|
| Python 3.11 (现有) | 与现有 Dockerfile 一致，pyproject.toml 要求 ^3.11 | ✓ |
| Python 3.13 (开发环境) | 与开发环境一致（Poetry 实际安装 3.13） | |
| Claude 决定 | | |

**User's choice:** Python 3.11 (现有)

---

## Docker Compose 开发环境

| Option | Description | Selected |
|--------|-------------|----------|
| 新建 dev Compose 文件 | 新建 docker-compose.dev.yml，保留现有 docker-compose.yml | ✓ |
| 重写现有 Compose | 直接重写 docker-compose.yml | |
| Claude 决定 | | |

**User's choice:** 新建 dev Compose 文件

| Option | Description | Selected |
|--------|-------------|----------|
| 双热更新（uvicorn + Vite） | Python uvicorn --reload + React Vite dev server HMR | ✓ |
| 仅 Python 热更新 | Python 热更新，React 手动 build 或 watch | |
| Claude 决定 | | |

**User's choice:** 双热更新（uvicorn + Vite）

| Option | Description | Selected |
|--------|-------------|----------|
| 8000 + 5173 | MCP/FastAPI :8000，前端 :5173 | ✓ |
| 单一端口 | 所有服务通过单一端口访问 | |
| Claude 决定 | | |

**User's choice:** 8000 + 5173

---

## 外部 Agent 容器网络

| Option | Description | Selected |
|--------|-------------|----------|
| Python 脚本 + MCP SDK | Python MCP SDK 客户端连接 MCP server，调用分析工具 | ✓ |
| Node.js 脚本 + MCP SDK | TypeScript MCP SDK 客户端，跨语言示例 | |
| Claude 决定 | | |

**User's choice:** Python 脚本 + MCP SDK

| Option | Description | Selected |
|--------|-------------|----------|
| 最小验证脚本 | 单次连接 → 调用工具 → 打印结果 → 退出 | |
| 完整示例（含发现） | 列出工具和分析师 → 选择调用 → 展示完整结果 | ✓ |

**User's choice:** 完整示例（含发现）

---

## VSCode 远程容器支持

| Option | Description | Selected |
|--------|-------------|----------|
| 创建 devcontainer.json | .devcontainer/devcontainer.json 指向 docker-compose.dev.yml | ✓ |
| 不配置，手动操作 | 手动 docker compose exec 进入容器 | |
| Claude 决定 | | |

**User's choice:** 创建 devcontainer.json

**开发工具配置（多选）：**
- ✓ VSCode 扩展推荐（Python Pylance/Black/isort、ESLint、GitLens）
- ✓ 开发依赖（dev group：pytest、black、isort、flake8）
- ✓ 自动安装脚本（postCreateCommand: poetry install + npm install）

---

## Claude's Discretion

Areas where user deferred to Claude:
- Dockerfile layer caching 策略
- 非 root 用户配置
- docker-compose.dev.yml 环境变量细节
- 示例 agent 基础镜像选择
- devcontainer VSCode 扩展版本锁定
- Ollama 服务是否包含在 dev Compose

## Deferred Ideas

None — discussion stayed within phase scope
