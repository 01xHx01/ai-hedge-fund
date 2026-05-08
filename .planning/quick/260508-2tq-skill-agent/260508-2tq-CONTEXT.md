# Quick Task 260508-2tq: 修复 skill 在 agent 使用时的问题 - Context

**Gathered:** 2026-05-08
**Status:** Ready for planning

<domain>
## Task Boundary

修复 ai-hedge-fund skill 在 Claude Code agent 实际使用中遇到的三个问题。

</domain>

<decisions>
## Implementation Decisions

### 问题 1: book_value_per_share 缺失
- `ben_graham.py:220` 访问 `latest.book_value_per_share`，但 `search_line_items` 返回的 LineItem 没有此字段
- 修复: 在 `search_line_items` 中添加计算字段 `book_value_per_share = shareholders_equity / outstanding_shares`

### 问题 2: python3 Windows shebang 问题
- `mcp-client.py` 使用 `#!/usr/bin/env python3`，在 Windows 上被解析为 Microsoft Store 重定向器
- 修复: SKILL.md 中的所有 `python` 调用改为 `python`（不使用 `python3`），因为 Windows 上 `python` 已指向正确的 Python 解释器
- 同时修改 shebang 为 `#!/usr/bin/env python`

### 问题 3: A 股数据质量
- get_financial_metrics 等已有 AKShare 实现，数据质量基本可用
- 当前阶段不改动，记录为已知限制

### Claude's Discretion
- 是否需要在 SKILL.md 中添加已知限制说明
- 是否需要增加 run_hedge_fund 超时提示

</decisions>

<specifics>
## Specific Ideas

- book_value_per_share 需要在 search_line_items 的合并循环中计算
- SKILL.md 中所有 `python .claude/skills/...` 命令保持不变，只需确保不出现 `python3`

</specifics>

<canonical_refs>
## Canonical References

- src/tools/api.py — search_line_items 函数
- src/agents/ben_graham.py:220 — book_value_per_share 访问点
- .claude/skills/ai-hedge-fund/scripts/mcp-client.py — shebang 行
- .claude/skills/ai-hedge-fund/SKILL.md — skill 指令文件

</canonical_refs>
