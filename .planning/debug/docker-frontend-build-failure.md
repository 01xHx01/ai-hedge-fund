---
status: diagnosed
trigger: "诊断 Docker 构建过程中前端 TypeScript 编译错误的根因"
created: 2026-05-04T17:55:00Z
updated: 2026-05-04T18:00:00Z
---

## Current Focus

hypothesis: "Docker 构建失败的根本原因是 npm ci 在 node:18-alpine (npm 10.8.2) 上的已知 bug，导致依赖安装崩溃。UAT 报告的 TS 错误是 npm ci 失败后的连锁错误或误诊——本地相同代码和锁定版本编译通过，代码中已使用下划线前缀处理未使用变量。"
test: "已完成所有验证：(1) 本地 npm run build 通过 (2) Docker --no-cache 构建中 npm ci 崩溃 (3) 代码审查确认三个报告的 TS 错误在当前版本下不存在"
expecting: "根因已确认"
next_action: "输出诊断结果"

## Symptoms

expected: docker compose build 和 docker build 成功完成，frontend-builder 阶段通过 tsc 编译
actual: UAT 报告 frontend-builder 阶段因 TypeScript 错误失败。实际 --no-cache 构建中 npm ci 先失败（Exit handler never called），导致 tsc not found
errors:
  - "sidebar.tsx: ref 类型与 React 19 不兼容"（UAT 报告）
  - "utils.ts: 未使用变量 'provider'"（UAT 报告）
  - "output-node-status.tsx: 未使用变量 'isConnected'"（UAT 报告）
  - "npm error Exit handler never called!"（实际 Docker --no-cache 构建）
  - "sh: tsc: not found"（npm ci 失败后的连锁错误）
reproduction: docker build --no-cache -f docker/Dockerfile --target frontend-builder .
started: UAT 执行期间发现

## Eliminated

- hypothesis: "本地也存在 TS 编译错误"
  evidence: "本地 npm run build 成功完成，tsc 5.3.3 + @types/react 18.2.53 + react 18.2.0 全部通过"
  timestamp: 2026-05-04T17:55:00Z

## Evidence

- timestamp: 2026-05-04T17:55:00Z
  checked: 本地环境依赖版本
  found: react=18.2.0, @types/react=18.2.53, typescript=5.3.3, @radix-ui/react-slot=1.2.2
  implication: 本地版本组合能正常编译

- timestamp: 2026-05-04T17:58:00Z
  checked: Docker --no-cache 构建
  found: npm ci 在 node:18-alpine 上失败（Exit handler never called），导致 tsc 未安装
  implication: 构建失败的直接原因是 npm ci 失败，不是 TS 编译错误

- timestamp: 2026-05-04T17:59:00Z
  checked: package-lock.json 格式
  found: lockfileVersion=3（npm v7+）
  implication: 需要 npm 7+ 才能正确解析

- timestamp: 2026-05-04T18:00:00Z
  checked: .dockerignore
  found: node_modules/ 和 dist/ 被正确排除
  implication: Docker 构建不会使用本地 node_modules

## Resolution

root_cause: "Docker 构建中 npm ci 在 node:18-alpine (npm 10.8.2) 上触发已知 bug ('Exit handler never called')，导致依赖安装失败，进而 tsc 未安装。UAT 报告的三个 TypeScript 错误均为误诊：(1) sidebar.tsx 的 forwardRef 在 React 18 下完全正常 (2) utils.ts 的 _provider 已用下划线前缀标记为有意未使用 (3) output-node-status.tsx 的 _isConnected 同样已用下划线前缀标记。本地 npm run build 使用相同锁定版本全部通过。"
fix: "1. Dockerfile 中将 node:18-alpine 替换为 node:18-slim（避免 Alpine 特有的 npm bug）2. 或者使用 npm install 替代 npm ci（不推荐，会绕过锁定版本）3. 或者在 npm ci 前添加 npm cache clean --force"
verification: "本地 npm run build 通过确认代码无 TS 错误。Docker --no-cache 构建复现了 npm ci 崩溃。"
files_changed: ["docker/Dockerfile"]
