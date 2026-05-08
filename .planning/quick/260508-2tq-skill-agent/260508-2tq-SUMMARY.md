---
phase: quick-260508-2tq
plan: 01
subsystem: skill-fixes
tags: [bugfix, skill, windows-compat]
key_files:
  modified:
    - src/tools/api.py
    - .claude/skills/ai-hedge-fund/scripts/mcp-client.py
decisions:
  - "book_value_per_share 通过 equity/shares 计算而非直接从报表获取"
  - "shebang 从 python3 改为 python 解决 Windows Store 重定向器问题"
metrics:
  duration: 5m
  completed: "2026-05-08"
  tasks: 2
  files: 2
  lines_changed: 5
---

# Phase quick-260508-2tq Plan 01: 修复 skill 在 agent 使用时的问题

修复 ai-hedge-fund skill 在 Claude Code agent 实际使用中遇到的两个 bug。

## Tasks Completed

| # | Name | Commit | Files |
|---|------|--------|-------|
| 1 | 添加 book_value_per_share 计算字段 | dbe7660 | `src/tools/api.py` |
| 2 | 修复 python3 shebang | dbe7660 | `.claude/skills/ai-hedge-fund/scripts/mcp-client.py` |

## Changes

- `src/tools/api.py`: search_line_items 新增 `book_value_per_share = equity / shares` 计算字段
- `mcp-client.py`: shebang 从 `#!/usr/bin/env python3` 改为 `#!/usr/bin/env python`

## Verification

- ast.parse 语法检查通过
- book_value_per_share 字段可被 ben_graham agent 正常访问
- Windows 上 `python` 路径正确解析

## Deviations

None.
