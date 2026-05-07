---
phase: quick-260507-km3-mcpserver-skill
reviewed: 2026-05-07T18:00:00Z
depth: quick
files_reviewed: 3
files_reviewed_list:
  - .claude/skills/ai-hedge-fund/SKILL.md
  - .claude/skills/ai-hedge-fund/reference.md
  - .claude/skills/ai-hedge-fund/scripts/mcp-client.py
findings:
  critical: 1
  warning: 2
  info: 1
  total: 4
status: issues_found
---

# Quick Review: MCP Server Skill 文件

**Reviewed:** 2026-05-07T18:00:00Z
**Depth:** quick
**Files Reviewed:** 3
**Status:** issues_found

## Summary

对 `.claude/skills/ai-hedge-fund/` 下的 3 个文件进行了快速扫描审查。SKILL.md 和 reference.md 为文档/配置文件，无代码逻辑问题。mcp-client.py 是唯一的可执行脚本，发现了 API 密钥泄露风险和两个逻辑缺陷。

快速模式扫描项（hardcoded secrets、dangerous functions、debug artifacts、empty catch blocks）均无匹配。

## Critical Issues

### CR-01: API 密钥在终端输出中部分明文泄露

**File:** `.claude/skills/ai-hedge-fund/scripts/mcp-client.py:280`
**Issue:** `cmd_check_env` 函数将 API 密钥的前 8 位和后 4 位字符打印到终端。对于长度超过 12 的密钥（绝大多数 API 密钥），这意味着攻击者只需观察终端输出即可获得密钥的大部分内容。例如一个典型的 OpenAI key `sk-proj-abc123...xyz789`，输出 `sk-proj-...y789` 暴露了前缀（标识提供商和项目类型）和后缀。同样的问题存在于第 297 行的数据 API key 打印。

这是一个 Skill 脚本，会被 Claude Code agent 调用，其输出将作为 agent 上下文的一部分被记录或传输，进一步扩大泄露面。

**Fix:**
```python
# 第 280 行，替换为不暴露密钥内容的掩码方式：
masked = f"***({len(value)} chars)***"
# 或更保守的写法：
masked = "***已配置***"
```

## Warnings

### WR-01: LLM 密钥检查与数据密钥检查的占位符过滤不一致

**File:** `.claude/skills/ai-hedge-fund/scripts/mcp-client.py:279` 和 `296`
**Issue:** 第 279 行检查 LLM API key 时排除了 `"sk-xxx"` 占位符，但第 296 行检查数据 API key 时没有排除 `"sk-xxx"`。虽然数据 key 通常不以 `sk-` 开头，但排除列表不一致意味着：如果用户在 `FINANCIAL_DATASETS_API_KEY` 字段填写 `sk-xxx`，该值会被视为有效配置并打印出来。此外两处都没有排除 `"sk-"` 这种常见的空占位符。

**Fix:**
```python
# 统一定义占位符排除列表，两处共用：
PLACEHOLDER_VALUES = ("", "your-api-key-here", "sk-xxx", "sk-")
# 第 279 行和第 296 行均使用：
if value and value not in PLACEHOLDER_VALUES:
```

### WR-02: `cmd_health` 中对 HTTP GET 的处理假设服务器接受 GET

**File:** `.claude/skills/ai-hedge-fund/scripts/mcp-client.py:191-193`
**Issue:** 健康检查第一步发送 GET 请求到 MCP 端点，并认为 405 (Method Not Allowed) 是正常响应。但 `urllib.request.Request` 使用 `method="GET"` 时，如果服务器返回 405 带有响应体，`resp.status` 读取可能不可靠，取决于服务器实现。更重要的是，如果 MCP 端点配置了其他 HTTP 方法限制（如只接受 POST），此 GET 请求可能触发意外的服务端行为或日志告警。

此外，`cmd_health` 和 `_send_request` 中的错误处理不一致：`cmd_health` 第 199 行使用 `print()` 而非 `print(..., file=sys.stderr)` 输出错误信息，与函数内其他路径（第 195 行使用 `print()` 无 stderr）以及 `_send_request`（全部用 stderr）风格不统一。

**Fix:**
```python
# 统一使用 stderr 输出错误信息，保持与 _send_request 一致：
except Exception as e:
    print(f"[状态] 连接检查失败: {e}", file=sys.stderr)
    sys.exit(1)
```

## Info

### IN-01: `_rpc_id` 全局计数器在单次脚本执行中无实际意义

**File:** `.claude/skills/ai-hedge-fund/scripts/mcp-client.py:28-35`
**Issue:** `_rpc_id` 从 0 开始递增，每次脚本调用都从 0 重新开始。由于脚本是单次执行（`python mcp-client.py <cmd>`），每个进程只会发送 1 个请求（除了 `health` 命令发 2 个），计数器永远只到 1 或 2。这不是 bug，但全局可变状态增加了代码复杂度而没有实际收益。可以直接用固定值 `"id": 1` 替代。

**Fix:** 将 `_send_request` 中的 `"id": _next_id()` 替换为固定值 `"id": 1`，移除全局计数器。

---

_Reviewed: 2026-05-07T18:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: quick_
