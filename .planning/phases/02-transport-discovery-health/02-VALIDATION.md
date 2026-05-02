---
phase: 2
slug: transport-discovery-health
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-05-02
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.4.4 + pytest-asyncio 0.23.8 |
| **Config file** | `pyproject.toml` (pytest section) |
| **Quick run command** | `pytest tests/test_mcp_resources.py tests/test_mcp_prompts.py tests/test_health.py -x` |
| **Full suite command** | `pytest -x` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_mcp_resources.py tests/test_mcp_prompts.py tests/test_health.py -x`
- **After every plan wave:** Run `pytest -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | RSRC-01, RSRC-02 | T-01 / — | analyst_id 验证只允许 ANALYST_CONFIG 中的有效 ID | unit (TDD) | `pytest tests/test_mcp_resources.py::TestAnalystStats -x` | TDD | ⬜ pending |
| 02-01-02 | 01 | 1 | RSRC-01, RSRC-02 | — | N/A | unit (TDD) | `pytest tests/test_mcp_resources.py -x` | TDD | ⬜ pending |
| 02-02-01 | 02 | 1 | RPMT-01, RPMT-02, RPMT-03 | — | N/A | unit (TDD) | `pytest tests/test_mcp_prompts.py -x` | TDD | ⬜ pending |
| 02-02-02 | 02 | 1 | HLTH-01 | T-02 | /health 只返回状态布尔值，不暴露配置内容 | unit (TDD) | `pytest tests/test_health.py -x` | TDD | ⬜ pending |
| 02-03-01 | 03 | 2 | HLTH-01 | T-02 | /health 只返回状态布尔值，不暴露配置内容 | unit (TDD) | `pytest tests/test_health.py -x` | TDD | ⬜ pending |
| 02-03-02 | 03 | 2 | TRNS-01 | — | N/A | integration (TDD) | `pytest tests/integration/test_stdio_transport.py -x` | TDD | ⬜ pending |
| 02-03-03 | 03 | 2 | TRNS-02, TRNS-03 | — | N/A | integration (TDD) | `pytest tests/integration/test_http_transport.py -x` | TDD | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

All Wave 0 test stubs are created inline by TDD tasks (behavior-before-action pattern). Each task with `tdd="true"` writes its own test file as part of the RED phase. No separate Wave 0 scaffold plan is needed.

Additional Wave 0 scaffolding covered by Plan 01 Task 1:
- [ ] `src/mcp_server/stats.py` — 性能统计记录服务
- [ ] `app/backend/database/models.py` — AnalystStats ORM 模型扩展
- [ ] Alembic migration — analyst_stats 表迁移脚本

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| MCP Inspector 中查看 Resources 列表 | RSRC-01/02 | Inspector 是外部 UI 工具 | 启动 MCP 服务器，打开 Inspector，验证 Resources 列表显示 19 个分析师 |
| MCP Inspector 中查看 Prompts 列表 | RPMT-01/02/03 | Inspector 是外部 UI 工具 | 启动 MCP 服务器，打开 Inspector，验证 Prompts 列表显示 3 个模板 |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or TDD behavior-before-action
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (TDD inline creation)
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
