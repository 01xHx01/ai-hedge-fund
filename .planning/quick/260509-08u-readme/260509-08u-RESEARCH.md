# Quick Task 260509-08u: README 中文化与更新 - Research

**Researched:** 2026-05-09
**Domain:** Technical writing / Documentation
**Confidence:** HIGH

## Summary

当前 README.md 是英文原文（来自上游 virattt/ai-hedge-fund），内容已严重落后于本项目的实际状态。README 缺少 MCP 服务器、Docker 容器化、多 LLM 提供商（14 个提供商）、回测器详细说明等核心新特性。需要全文翻译为中文，并在保持原有结构的基础上补充缺失内容。

**Primary recommendation:** 翻译现有内容为中文，新增 MCP 服务器、Docker 部署、多 LLM 提供商三个章节，扩写回测器和 API 密钥配置部分。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- 全文翻译为中文，包括目录、安装步骤、运行说明、免责声明等所有文本部分
- 代码块和命令保持原样
- 补充 MCP/Docker 架构相关内容（Docker 容器化、MCP 服务器、多传输协议等新架构特性）
- 补充新功能和工具（回测器、多 LLM 提供商支持、阿里云千问等）
- 不补充智能体架构细节
- 全汉化 + 英文注释：尽量全部使用中文，专有名词（LangGraph、MCP、StateGraph、FastMCP 等）附上英文注释
- 代码块和命令保持英文原样
- 翻译后的 README 替换原英文 README.md（非创建新文件）

### Claude's Discretion
- 补充内容的组织结构和详细程度由 Claude 决定
- 图片链接和徽章保持原样

### Out of Scope
- 无（快速任务）
</user_constraints>

## Current README Gap Analysis

### What the current README covers (to be translated)
- 项目简介和免责声明
- 19 个智能体列表
- 安装步骤（clone + API keys + poetry install）
- CLI 运行方式（main.py、backtester.py）
- Web 应用简介（链接到 app/ 目录）
- 贡献指南、许可证

### What the current README is MISSING (to be added)

| Missing Content | Source of Truth | Importance |
|----------------|-----------------|------------|
| MCP 服务器说明（MCP tools, resources, prompts） | `src/mcp_server/` | HIGH - 核心新特性 |
| Docker 部署方式（生产镜像 + 开发 Compose） | `docker/Dockerfile`, `docker/docker-compose.dev.yml` | HIGH - 核心新特性 |
| 多 LLM 提供商完整列表（14 个提供商） | `src/llm/api_models.json`, `.env.example` | HIGH - 功能差异大 |
| API 密钥完整配置列表 | `.env.example` | HIGH - 当前仅列 OpenAI 和 Financial Datasets |
| 回测器详细说明 | CLI 部分已有提及，可扩展 | MEDIUM |
| MCP 服务器直接运行方式 | `CLAUDE.md` 常用命令 | MEDIUM |
| 架构概览 | `CLAUDE.md` 架构部分 | LOW - 用户说不补充智能体架构细节 |

## Translation Style Reference

CLAUDE.md 已建立的中文术语规范 [VERIFIED: CLAUDE.md]:

| English | Chinese | Note |
|---------|---------|------|
| Agent | 智能体 | |
| MCP server | MCP 服务器 | 不翻译 MCP |
| Transport | 传输（协议） | |
| Tool | 工具 | MCP 语境下 |
| Resource | 资源 | MCP 语境下 |
| Prompt | 提示模板 | MCP 语境下 |
| Backtester | 回测器 | |
| Hedge fund | 对冲基金 | |
| Ticker | 股票代码 | |
| Signal | 信号 | 交易信号 |
| Portfolio | 投资组合 | |
| Risk management | 风险管理 | |
| Docker containerization | Docker 容器化 | 不翻译 Docker |
| Proof of concept | 概念验证 | |

## Content Structure Recommendation

建议的翻译+补充后 README 结构：

```
1. 项目标题 + 简介（翻译 + 补充 MCP/Docker 定位）
2. 免责声明（翻译）
3. 目录（翻译 + 新增章节）
4. 系统要求（新增）
5. 安装方式（翻译 + 扩写）
   5.1 克隆仓库
   5.2 配置 API 密钥（扩写：完整的 14 个提供商密钥列表）
   5.3 安装依赖
6. 运行方式（翻译 + 新增章节）
   6.1 命令行界面（翻译，保持原样）
   6.2 MCP 服务器（新增）
   6.3 Docker 部署（新增）
   6.4 Web 应用（翻译，保持原样）
7. MCP 服务器详情（新增，可选独立章节）
   - 支持的 MCP 工具
   - MCP 资源和提示模板
   - 传输协议（stdio / Streamable HTTP）
8. 支持的 LLM 提供商（新增或扩写）
9. 智能体列表（翻译，保持原表格）
10. 贡献指南（翻译）
11. 许可证（翻译）
```

## Key Technical Facts for New Content

### MCP 服务器 [VERIFIED: src/mcp_server/]

- **MCP 工具（Tools）：**
  - `get_financial_metrics` — 获取财务指标
  - `get_prices` — 获取价格数据
  - `get_company_news` — 获取公司新闻
  - `get_insider_trades` — 获取内部人交易
  - `run_analyst` — 运行单个分析师
  - `run_hedge_fund` — 运行完整对冲基金分析
  - `run_backtest` — 运行回测
  - 风险/组合管理工具

- **MCP 资源（Resources）：**
  - `analyst://{analyst_id}` — 单个分析师档案
  - `analysts://list` — 全部分析师列表
  - `health://status` — 健康状态

- **MCP 提示模板（Prompts）：**
  - `analyze_stock` — 单股分析工作流
  - `compare_analysts` — 多分析师比较
  - `full_due_diligence` — 完整尽调分析

- **传输协议：** stdio（本地/同容器）+ Streamable HTTP（跨容器网络）
- **运行命令：**
  ```bash
  poetry run python src/mcp_server/__main__.py              # stdio 模式
  poetry run python src/mcp_server/__main__.py --transport http  # HTTP 模式
  ```

### Docker 部署 [VERIFIED: docker/]

- **生产镜像：** `docker/Dockerfile` — 多阶段构建（Node.js 编译前端 + Python 运行时），非 root 用户，HEALTHCHECK
- **开发 Compose：** `docker/docker-compose.dev.yml` — `mcp-server` 服务（端口 8000 MCP+API, 5173 Vite），volume 挂载代码热更新，`sample-agent` 演示容器
- **生产 Compose：** `docker/docker-compose.yml` — 多服务（hedge-fund, backtester, ollama 等）
- **开发启动：** `docker compose -f docker/docker-compose.dev.yml up`

### 支持的 LLM 提供商 [VERIFIED: src/llm/api_models.json, src/llm/models.py]

共 14 个提供商：OpenAI, Anthropic, DeepSeek, Google, xAI, Groq, Kimi (Moonshot), OpenRouter, Alibaba (千问), GigaChat, Azure OpenAI, Ollama (本地), Meta, Mistral

### API 密钥 [VERIFIED: .env.example]

当前 README 仅列出 `OPENAI_API_KEY` 和 `FINANCIAL_DATASETS_API_KEY`，实际支持：`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `GROQ_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `MOONSHOT_API_KEY`, `GIGACHAT_API_KEY`, `OPENROUTER_API_KEY`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT_NAME`

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | 翻译替换原 README.md 不会影响 GitHub 上的图片链接 | Structure | LOW - 图片使用 GitHub user-attachments URL |

## Sources

### Primary (HIGH confidence)
- `README.md` — 当前英文原文
- `CLAUDE.md` — 中文术语规范和架构描述
- `.env.example` — API 密钥完整列表
- `src/llm/api_models.json` — LLM 模型配置
- `src/llm/models.py` — 提供商枚举
- `src/mcp_server/` — MCP 服务器实现（tools, resources, prompts）
- `docker/` — Docker 配置文件
- `.planning/PROJECT.md` — 项目需求和技术栈

## Metadata

**Confidence:** HIGH — 所有事实均从代码库文件直接验证
**Research date:** 2026-05-09
