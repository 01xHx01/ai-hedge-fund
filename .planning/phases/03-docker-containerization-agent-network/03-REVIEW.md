---
phase: 03-docker-containerization-agent-network
reviewed: 2026-05-04T12:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - docker/Dockerfile.dev
  - docker/entrypoint-dev.sh
  - docker/docker-compose.dev.yml
  - docker/README.md
findings:
  critical: 1
  warning: 4
  info: 1
  total: 6
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-05-04T12:00:00Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

审查了 Docker 容器化开发环境的 4 个文件。本次变更将内联 `command` 重构为独立的 `entrypoint-dev.sh` 脚本（改进了进程管理，使用 `setsid` 隔离 Vite 进程），将 docker-compose 指向新的 `Dockerfile.dev`（含 Node.js 支持），并移除了匿名 volume。

发现 1 个严重问题（匿名 volume 移除导致 Linux/macOS 开发环境 node_modules 跨平台不兼容）、4 个警告（git 执行权限缺失、sample-agent 缺少健康检查等待、容器以 root 运行的安全说明不足、Node.js 版本即将 EOL）、1 个信息项。

## Critical Issues

### CR-01: 移除匿名 volume 导致 Linux/macOS 上 node_modules 平台不兼容

**File:** `docker/docker-compose.dev.yml:11-13`
**Issue:** 原先的 `docker-compose.dev.yml` 包含匿名 volume `- /app/app/frontend/node_modules`（注释说明为 "Pitfall 7" 防护），其作用是防止宿主机的 `node_modules` 覆盖容器内的依赖。本次变更移除了该匿名 volume，同时 `entrypoint-dev.sh` 中 `npm install` 安装的 `node_modules` 会直接出现在 bind mount 路径下。

在 Windows（NTFS）上 bind mount 可以正常工作，因为 Windows Docker 的文件系统行为不同。但在 Linux 和 macOS 上，`../app:/app/app` 这个 bind mount 会使宿主机的 `node_modules` 目录覆盖容器内 `npm install` 安装的内容。如果宿主机没有预先运行过 `npm install`，容器内的 Vite 将因缺少依赖而启动失败；如果宿主机的 `node_modules` 是在不同平台（如 Windows 上 npm install）生成的，二进制原生模块（如 `esbuild`、`node-sass`）将不兼容 Linux 容器，导致运行时崩溃。

**Fix:** 恢复匿名 volume 以确保容器内的 `node_modules` 始终是 Linux 原生构建的：

```yaml
volumes:
  # Hot-reload: bind mount source code (per D-06)
  - ../src:/app/src
  - ../app:/app/app
  - ../.env:/app/.env
  # Anonymous volume prevents host node_modules from overwriting container's (Pitfall 7)
  - /app/app/frontend/node_modules
```

如果移除匿名 volume 是有意为之（例如只在 Windows 开发），应在 README.md 中明确记录此限制，并考虑在 `entrypoint-dev.sh` 中添加平台检测逻辑。

## Warnings

### WR-01: entrypoint-dev.sh 的可执行权限未被 git 追踪

**File:** `docker/entrypoint-dev.sh:1`
**Issue:** `docker-compose.dev.yml` 中 `entrypoint` 指令使用 `/bin/sh` 显式调用脚本，因此当前不会因权限问题直接失败。但 git 追踪的文件模式为 `100644`（无执行权限），而本地文件系统显示为 `rwxr-xr-x`。如果其他协作者 clone 后通过 `./docker/entrypoint-dev.sh` 直接执行（而非通过 `/bin/sh`），将得到 "Permission denied" 错误。更严重的是，如果未来有人将 entrypoint 改为 `["/app/docker/entrypoint-dev.sh"]`（不带 `/bin/sh` 前缀），容器将无法启动。

**Fix:** 使用 `git update-index --chmod=+x docker/entrypoint-dev.sh` 添加可执行权限追踪，或在 `.gitattributes` 中配置自动属性。

### WR-02: sample-agent 使用 service_started 而非 healthcheck 等待 MCP 服务就绪

**File:** `docker/docker-compose.dev.yml:47-49`
**Issue:** `sample-agent` 的 `depends_on` 仅使用 `condition: service_started`，这意味着只要 `mcp-server` 容器进程启动（uvicorn 开始绑定端口），sample-agent 就会立即尝试连接。但 MCP 服务需要时间完成初始化（加载 LangGraph、注册工具等）。sample-agent 很可能在 MCP 服务就绪前发起连接，导致首次运行时出现连接失败或工具发现不完整。

`mcp-server` 服务本身也没有定义 `healthcheck`，因此无法使用 `condition: service_healthy`。

**Fix:** 为 mcp-server 添加健康检查，并让 sample-agent 等待健康状态：

```yaml
mcp-server:
  # ... existing config ...
  healthcheck:
    test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')"]
    interval: 5s
    timeout: 3s
    retries: 10
    start_period: 15s

sample-agent:
  # ... existing config ...
  depends_on:
    mcp-server:
      condition: service_healthy
```

### WR-03: Dockerfile.dev 以 root 运行容器，安全风险文档不足

**File:** `docker/Dockerfile.dev:5-6`
**Issue:** Dockerfile.dev 注释说明 "Runs as root (no USER directive) for bind mount compatibility"，但 bind mount 本身不需要 root 权限 -- 非 root 用户同样可以读写 bind mount 的文件。以 root 运行的真正原因是：bind mount 的宿主机文件可能属于任意 UID，容器内的非 root 用户（UID 10001）可能无权写入这些文件。

然而，以 root 运行开发容器仍有安全风险：如果应用存在远程代码执行漏洞（例如通过 MCP 工具调用或文件上传），攻击者将获得容器内的 root 权限。对于开发环境这是可接受的风险，但 `docker-compose.dev.yml` 中没有任何注释或文档说明这一权衡。

**Fix:** 在 `docker-compose.dev.yml` 中添加注释说明安全权衡：

```yaml
    # SECURITY NOTE: Dev container intentionally runs as root for bind mount
    # write compatibility. Production Dockerfile uses USER appuser (UID 10001).
    # Do NOT use this configuration for production deployments.
```

### WR-04: Node.js 18.x 已于 2025 年 4 月进入 EOL

**File:** `docker/Dockerfile.dev:37`
**Issue:** `Dockerfile.dev` 和 `docker/Dockerfile` 都使用 `setup_18.x` 安装 Node.js 18。Node.js 18 于 2025 年 4 月结束维护（EOL），不再接收安全更新。虽然开发容器风险较低，但使用 EOL 版本意味着无法获得安全补丁，且新版前端依赖可能逐渐放弃对 Node 18 的支持。

**Fix:** 升级到 Node.js 20 LTS（维护至 2026 年 4 月）或 Node.js 22 LTS：

```dockerfile
&& curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
```

同时更新 `docker/Dockerfile` 中的 `node:18-slim` 为 `node:20-slim`。

## Info

### IN-01: README.md 架构描述与 Dockerfile.dev 实际行为不一致

**File:** `docker/README.md:66`
**Issue:** README.md 的 Architecture 部分写道 "Non-root user: Container runs as `appuser` (UID 10001)"，但 `Dockerfile.dev` 明确以 root 运行。该描述仅适用于生产 Dockerfile，对于通过 `docker-compose.dev.yml` 启动开发环境的用户来说具有误导性。

**Fix:** 更新架构描述以区分开发和生产模式：

```markdown
- **Non-root user**: Production container runs as `appuser` (UID 10001).
  Dev container runs as root for bind mount compatibility.
```

---

_Reviewed: 2026-05-04T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
