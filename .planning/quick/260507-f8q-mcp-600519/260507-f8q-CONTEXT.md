# Quick Task 260507-f8q: 测试mcp服务器的完整功能，分析茅台股票 600519 - Context

**Gathered:** 2026-05-07
**Status:** Ready for planning

<domain>
## Task Boundary

在 Docker 容器内通过 MCP HTTP API 测试 MCP 服务器的完整功能，以贵州茅台 (600519) 为测试标的。验证 AKShare 数据源迁移后所有功能的正确性。

</domain>

<decisions>
## Implementation Decisions

### 测试范围
- 全部功能：4 个数据工具 + 资源发现（analysts://list）+ 提示词发现
- 使用贵州茅台 (600519) 作为测试标的

### 验证标准
- 数据完整性：数据非空、字段完整、数值合理（PE>0, 价格>0）、无报错
- 不需要与外部数据源交叉验证

### 执行方式
- Docker + MCP API：在 Docker 容器内通过 MCP HTTP API 测试
- 模拟真实使用场景

### Claude's Discretion
- 测试脚本的具体实现方式、报告格式

</decisions>

<specifics>
## Specific Ideas

- MCP 容器已启动在 localhost:8000
- AKShare 数据源已就绪（东方财富主 + 腾讯备用）
- 前次手动测试已验证 4 个数据工具返回数据正常

</specifics>

<canonical_refs>
## Canonical References

- MCP 协议: tools/list, tools/call, resources/list, resources/read, prompts/list
- AKShare 数据源: 东方财富 + 腾讯备用

</canonical_refs>
