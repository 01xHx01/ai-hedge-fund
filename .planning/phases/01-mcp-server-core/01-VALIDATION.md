---
phase: 1
slug: mcp-server-core
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-29
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ^7.4.0 |
| **Config file** | pyproject.toml (默认配置) |
| **Quick run command** | `pytest tests/test_mcp_*.py -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_mcp_*.py -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | MCORE-01 | — | FastMCP 实例创建并挂载为 ASGI sub-app | unit | `pytest tests/test_mcp_server.py::test_mcp_server_creation -x` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | MCORE-02 | — | FastAPI lifespan 包含 MCP session manager | integration | `pytest tests/test_mcp_server.py::test_lifespan_integration -x` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 1 | MCORE-03 | — | 同步函数通过 asyncio.to_thread 包装 | unit | `pytest tests/test_mcp_server.py::test_sync_wrapper -x` | ❌ W0 | ⬜ pending |
| 01-01-04 | 01 | 1 | MCORE-04 | T-1-03 | stdio 模式 stdout 重定向到 stderr | unit | `pytest tests/test_mcp_server.py::test_stdout_suppression -x` | ❌ W0 | ⬜ pending |
| 01-01-05 | 01 | 1 | MCORE-05 | T-1-05 | 每次请求编译新 StateGraph | unit | `pytest tests/test_mcp_server.py::test_fresh_graph -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | DATA-01~04 | — | 数据获取工具返回正确类型 | unit | `pytest tests/test_mcp_tools_data.py -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 1 | ANLY-01 | — | run_analyst 返回 AnalystSignalResult | unit | `pytest tests/test_mcp_tools_analysts.py::test_run_analyst -x` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 1 | ANLY-02 | — | run_hedge_fund 返回 HedgeFundResult | integration | `pytest tests/test_mcp_tools_analysts.py::test_run_hedge_fund -x` | ❌ W0 | ⬜ pending |
| 01-03-03 | 03 | 1 | ANLY-03 | — | 19 个分析师自动发现 | unit | `pytest tests/test_mcp_tools_analysts.py::test_auto_discovery -x` | ❌ W0 | ⬜ pending |
| 01-03-04 | 03 | 1 | ANLY-04 | — | 指定分析师子集 | unit | `pytest tests/test_mcp_tools_analysts.py::test_selected_analysts -x` | ❌ W0 | ⬜ pending |
| 01-03-05 | 03 | 1 | ANLY-05 | — | 模型提供者配置传递 | unit | `pytest tests/test_mcp_tools_analysts.py::test_model_config -x` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 2 | RISK-01 | — | 风险管理工具 | unit | `pytest tests/test_mcp_tools_risk.py -x` | ❌ W0 | ⬜ pending |
| 01-04-02 | 04 | 2 | RISK-02 | — | 投资组合管理工具 | unit | `pytest tests/test_mcp_tools_risk.py -x` | ❌ W0 | ⬜ pending |
| 01-05-01 | 05 | 2 | BACK-01 | — | 回测工具返回 PerformanceMetrics | integration | `pytest tests/test_mcp_tools_backtest.py::test_run_backtest -x` | ❌ W0 | ⬜ pending |
| 01-05-02 | 05 | 2 | BACK-02 | — | 进度通知 | integration | `pytest tests/test_mcp_tools_backtest.py::test_progress_reporting -x` | ❌ W0 | ⬜ pending |
| 01-06-01 | 06 | 2 | ERR-01 | T-1-01 | 结构化错误响应 | unit | `pytest tests/test_mcp_error_handling.py::test_structured_error -x` | ❌ W0 | ⬜ pending |
| 01-06-02 | 06 | 2 | ERR-02 | T-1-01 | 密钥缺失错误消息 | unit | `pytest tests/test_mcp_error_handling.py::test_missing_api_key -x` | ❌ W0 | ⬜ pending |
| 01-06-03 | 06 | 2 | ERR-03 | T-1-04 | 工具超时 | unit | `pytest tests/test_mcp_error_handling.py::test_timeout -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_mcp_server.py` — stubs for MCORE-01~05
- [ ] `tests/test_mcp_tools_data.py` — stubs for DATA-01~04
- [ ] `tests/test_mcp_tools_analysts.py` — stubs for ANLY-01~05
- [ ] `tests/test_mcp_tools_risk.py` — stubs for RISK-01~02
- [ ] `tests/test_mcp_tools_backtest.py` — stubs for BACK-01~02
- [ ] `tests/test_mcp_error_handling.py` — stubs for ERR-01~03
- [ ] `tests/conftest.py` — shared fixtures (mock API keys, mock agent state, FastMCP test client)
- [ ] `poetry add "mcp[cli]>=1.25,<2" --group dev` — MCP SDK install

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| None | — | — | — |

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
