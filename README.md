# AI 对冲基金

这是一个 AI 驱动的对冲基金概念验证（Proof of Concept）项目。本项目的目标是探索如何使用 AI 做出交易决策。本项目**仅用于教育目的**，不适用于真实交易或投资。

本项目已改造为 Docker 容器化的 MCP 服务器（Model Context Protocol Server），多个基于 LLM 的分析师智能体（Agent）分析股票并产生交易信号，通过 MCP 协议暴露给外部 agent 调用。

本系统包含以下智能体协同工作：

1. **Aswath Damodaran 智能体** — 估值学之父，专注于故事、数字和严谨估值
2. **Ben Graham 智能体** — 价值投资教父，只买入具有安全边际的隐藏宝石
3. **Bill Ackman 智能体** — 激进投资者，大胆建仓并推动变革
4. **Cathie Wood 智能体** — 成长投资女王，坚信创新和颠覆的力量
5. **Charlie Munger 智能体** — 沃伦·巴菲特的搭档，只以合理价格买入优秀企业
6. **Michael Burry 智能体** — 《大空头》逆向投资者，猎寻深度价值
7. **Mohnish Pabrai 智能体** — Dhandho 投资者，低风险中寻找翻倍机会
8. **Nassim Taleb 智能体** — 黑天鹅风险分析师，关注尾部风险、反脆弱和不对称收益
9. **Peter Lynch 智能体** — 实用投资者，在日常生活中寻找"十倍股"
10. **Phil Fisher 智能体** — 严谨的成长投资者，使用深入的实地调研（Scuttlebutt）法
11. **Rakesh Jhunjhunwala 智能体** — 印度大牛市
12. **Stanley Druckenmiller 智能体** — 宏观传奇，猎寻具有成长潜力的不对称机会
13. **Warren Buffett 智能体** — 奥马哈先知，以合理价格寻找优秀公司
14. **估值智能体（Valuation Agent）** — 计算股票内在价值并生成交易信号
15. **情绪智能体（Sentiment Agent）** — 分析市场情绪并生成交易信号
16. **基本面智能体（Fundamentals Agent）** — 分析基本面数据并生成交易信号
17. **技术面智能体（Technicals Agent）** — 分析技术指标并生成交易信号
18. **风险管理（Risk Manager）** — 计算风险指标并设定仓位限制
19. **投资组合管理（Portfolio Manager）** — 做出最终交易决策并生成订单

<img width="1042" alt="Screenshot 2025-03-22 at 6 19 07 PM" src="https://github.com/user-attachments/assets/cbae3dcf-b571-490d-b0ad-3f0f035ac0d4" />

注意：本系统不执行任何真实交易。

[![Twitter Follow](https://img.shields.io/twitter/follow/virattt?style=social)](https://twitter.com/virattt)

## 免责声明

本项目**仅用于教育和研究目的**。

- 不适用于真实交易或投资
- 不提供投资建议或收益保证
- 创建者不对任何财务损失承担责任
- 投资决策请咨询专业理财顾问
- 过往表现不代表未来收益

使用本软件即表示您同意仅将其用于学习目的。

## 目录

- [系统要求](#系统要求)
- [安装方式](#安装方式)
  - [克隆仓库](#克隆仓库)
  - [配置 API 密钥](#配置-api-密钥)
  - [安装依赖](#安装依赖)
- [运行方式](#运行方式)
  - [命令行界面](#命令行界面)
  - [MCP 服务器](#mcp-服务器)
  - [Docker 部署](#docker-部署)
  - [Web 应用](#web-应用)
- [支持的 LLM 提供商](#支持的-llm-提供商)
- [智能体列表](#智能体列表)
- [贡献指南](#贡献指南)
- [功能请求](#功能请求)
- [许可证](#许可证)

## 系统要求

- **Python 3.11+** — 核心引擎运行环境
- **Poetry** — Python 依赖管理工具
- **Node.js**（可选）— 运行 Web 应用前端需要
- **Docker**（可选）— 容器化部署需要
- **Ollama**（可选）— 本地运行 LLM 需要

## 安装方式

在运行 AI 对冲基金之前，需要完成安装和 API 密钥配置。以下步骤适用于 Web 应用和命令行界面。

### 克隆仓库

```bash
git clone https://github.com/virattt/ai-hedge-fund.git
cd ai-hedge-fund
```

### 配置 API 密钥

创建 `.env` 文件来存放 API 密钥：

```bash
# 在项目根目录创建 .env 文件
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API 密钥。以下是全部支持的 API 密钥：

```bash
# 金融数据源（必需）
# 获取地址：https://financialdatasets.ai/
FINANCIAL_DATASETS_API_KEY=your-financial-datasets-api-key

# OpenAI（GPT-5 等）
# 获取地址：https://platform.openai.com/
OPENAI_API_KEY=your-openai-api-key

# Anthropic（Claude 4 Sonnet、Claude 4.1 Opus 等）
# 获取地址：https://anthropic.com/
ANTHROPIC_API_KEY=your-anthropic-api-key

# DeepSeek（DeepSeek Chat、DeepSeek Reasoner 等）
# 获取地址：https://deepseek.com/
DEEPSEEK_API_KEY=your-deepseek-api-key

# Groq（DeepSeek、Llama 3 等，高速推理）
# 获取地址：https://groq.com/
GROQ_API_KEY=your-groq-api-key

# Google（Gemini 2.5 Flash、Gemini 2.5 Pro 等）
# 获取地址：https://ai.dev/
GOOGLE_API_KEY=your-google-api-key

# xAI（Grok 4 等）
XAI_API_KEY=your-xai-api-key

# Kimi / Moonshot（Kimi K2、Moonshot V1 等）
# 获取地址：https://platform.moonshot.ai/
# 中国大陆用户请设置：MOONSHOT_BASE_URL=https://api.moonshot.cn/v1
MOONSHOT_API_KEY=your-moonshot-api-key

# GigaChat
GIGACHAT_API_KEY=your-gigachat-api-key

# OpenRouter（聚合多提供商的模型路由）
OPENROUTER_API_KEY=your-openrouter-api-key

# Azure OpenAI（GPT-4o 等，企业部署）
# 获取地址：https://oai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-openai-api-key
AZURE_OPENAI_ENDPOINT=your-azure-openai-endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=your-azure-openai-deployment-name
```

**重要提示：** 至少需要配置一个 LLM API 密钥（如 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`DEEPSEEK_API_KEY` 或 `GROQ_API_KEY`），对冲基金系统才能正常工作。金融数据 API 密钥（`FINANCIAL_DATASETS_API_KEY`）用于获取市场数据。

### 安装依赖

```bash
# 安装 Poetry（如果尚未安装）
curl -sSL https://install.python-poetry.org | python3 -

# 安装 Python 依赖
poetry install
```

## 运行方式

### 命令行界面

你可以通过终端直接运行 AI 对冲基金。命令行方式提供更细粒度的控制，适合自动化、脚本和集成场景。

<img width="992" alt="Screenshot 2025-01-06 at 5 50 17 PM" src="https://github.com/user-attachments/assets/e8ca04bf-9989-4a7d-a8b4-34e04666663b" />

#### 运行对冲基金

```bash
# 分析多只股票
poetry run python src/main.py --ticker AAPL,MSFT,NVDA

# 使用本地 LLM（需要安装 Ollama）
poetry run python src/main.py --ticker AAPL,MSFT,NVDA --ollama

# 指定时间范围
poetry run python src/main.py --ticker AAPL,MSFT,NVDA --start-date 2024-01-01 --end-date 2024-03-01
```

#### 运行回测器

```bash
poetry run python src/backtester.py --ticker AAPL,MSFT,NVDA
```

**示例输出：**
<img width="941" alt="Screenshot 2025-01-06 at 5 47 52 PM" src="https://github.com/user-attachments/assets/00e794ea-8628-44e6-9a84-8f8a31ad3b47" />

注意：`--ollama`、`--start-date` 和 `--end-date` 参数同样适用于回测器。

### MCP 服务器

本项目支持通过 MCP（Model Context Protocol）协议将分析能力暴露给外部 AI agent 调用。MCP 是一种标准化协议，允许 AI 应用程序与外部工具和数据源进行交互。

#### 传输协议

MCP 服务器支持两种传输模式：

| 模式 | 用途 | 运行命令 |
|------|------|----------|
| stdio | 本地进程或同容器内调用 | `poetry run python src/mcp_server/__main__.py` |
| Streamable HTTP | 跨容器网络或远程调用 | `poetry run python src/mcp_server/__main__.py --transport http` |

#### 支持的工具（Tools）

MCP 服务器提供 9 个工具，分为四类：

**数据工具（4 个）：**

| 工具名称 | 说明 |
|----------|------|
| `get_financial_metrics` | 获取股票财务指标 |
| `get_prices` | 获取股票价格数据 |
| `get_company_news` | 获取公司新闻 |
| `get_insider_trades` | 获取内部人交易数据 |

**分析师工具（2 个）：**

| 工具名称 | 说明 |
|----------|------|
| `run_analyst` | 运行单个分析师智能体 |
| `run_hedge_fund` | 运行完整的对冲基金分析流程 |

**风险/组合工具（2 个）：**

| 工具名称 | 说明 |
|----------|------|
| `run_risk_management` | 运行风险管理分析 |
| `run_portfolio_management` | 运行投资组合管理 |

**回测工具（1 个）：**

| 工具名称 | 说明 |
|----------|------|
| `run_backtest` | 运行历史回测 |

#### 支持的资源（Resources）

| 资源 URI | 说明 |
|----------|------|
| `analyst://{analyst_id}` | 获取单个分析师的详细档案 |
| `analysts://list` | 获取全部分析师列表 |
| `health://status` | 获取服务器健康状态 |

#### 支持的提示模板（Prompts）

| 模板名称 | 说明 |
|----------|------|
| `analyze_stock` | 单只股票分析工作流 |
| `compare_analysts` | 多个分析师观点比较 |
| `full_due_diligence` | 完整尽职调查分析 |

### Docker 部署

本项目提供完整的 Docker 容器化支持，包括开发模式和生产构建。

#### 开发模式

使用 Docker Compose 启动开发环境，支持 Python 和 React 双热重载：

```bash
docker compose -f docker/docker-compose.dev.yml up --build
```

开发环境服务端口：
- **8000** — MCP 服务器 + REST API
- **5173** — Vite 前端开发服务器

#### 生产构建

```bash
# 构建生产镜像
docker build -f docker/Dockerfile -t ai-hedge-fund .

# 运行生产容器
docker run -p 8000:8000 --env-file .env ai-hedge-fund
```

生产镜像特性：多阶段构建（Node.js 编译前端 + Python 运行时）、非 root 用户运行、内置健康检查。

#### 示例智能体

开发 Compose 包含一个示例智能体容器，演示跨容器 MCP 调用：

```bash
docker compose -f docker/docker-compose.dev.yml --profile demo up
```

### Web 应用

AI 对冲基金提供基于 React + React Flow 的可视化 Web 界面，适合偏好图形界面的用户。

详细的安装和运行说明请参考 [app 目录](https://github.com/virattt/ai-hedge-fund/tree/main/app)。

<img width="1721" alt="Screenshot 2025-06-28 at 6 41 03 PM" src="https://github.com/user-attachments/assets/b95ab696-c9f4-416c-9ad1-51feb1f5374b" />

## 支持的 LLM 提供商

本项目支持 14 个 LLM 提供商，可通过配置不同的 API 密钥来切换：

| # | 提供商 | 说明 |
|---|--------|------|
| 1 | **OpenAI** | GPT-5、GPT-4o 等模型 |
| 2 | **Anthropic** | Claude 4 Sonnet、Claude 4.1 Opus 等 |
| 3 | **DeepSeek** | DeepSeek Chat、DeepSeek Reasoner 等 |
| 4 | **Google** | Gemini 2.5 Flash、Gemini 2.5 Pro 等 |
| 5 | **Groq** | 高速推理，支持 Llama 3、DeepSeek 等 |
| 6 | **xAI** | Grok 4 等 |
| 7 | **Kimi (Moonshot)** | Kimi K2、Moonshot V1 等 |
| 8 | **OpenRouter** | 聚合多提供商的模型路由平台 |
| 9 | **Alibaba (千问)** | 阿里云通义千问系列模型 |
| 10 | **GigaChat** | Sberbank GigaChat |
| 11 | **Azure OpenAI** | 微软 Azure 托管的 OpenAI 服务 |
| 12 | **Ollama** | 本地运行开源 LLM（Llama 3、Mistral 等） |
| 13 | **Meta** | Meta 开源模型 |
| 14 | **Mistral** | Mistral AI 系列 |

> **提示：** 使用 `--ollama` 参数可在本地运行 LLM，无需 API 密钥。

## 智能体列表

| # | 智能体 | 说明 |
|---|--------|------|
| 1 | Aswath Damodaran | 估值学之父，专注于故事、数字和严谨估值 |
| 2 | Ben Graham | 价值投资教父，只买入具有安全边际的隐藏宝石 |
| 3 | Bill Ackman | 激进投资者，大胆建仓并推动变革 |
| 4 | Cathie Wood | 成长投资女王，坚信创新和颠覆的力量 |
| 5 | Charlie Munger | 沃伦·巴菲特的搭档，只以合理价格买入优秀企业 |
| 6 | Michael Burry | 《大空头》逆向投资者，猎寻深度价值 |
| 7 | Mohnish Pabrai | Dhandho 投资者，低风险中寻找翻倍机会 |
| 8 | Nassim Taleb | 黑天鹅风险分析师，关注尾部风险、反脆弱和不对称收益 |
| 9 | Peter Lynch | 实用投资者，在日常生活中寻找"十倍股" |
| 10 | Phil Fisher | 严谨的成长投资者，使用深入的实地调研（Scuttlebutt）法 |
| 11 | Rakesh Jhunjhunwala | 印度大牛市 |
| 12 | Stanley Druckenmiller | 宏观传奇，猎寻具有成长潜力的不对称机会 |
| 13 | Warren Buffett | 奥马哈先知，以合理价格寻找优秀公司 |
| 14 | 估值智能体 | 计算股票内在价值并生成交易信号 |
| 15 | 情绪智能体 | 分析市场情绪并生成交易信号 |
| 16 | 基本面智能体 | 分析基本面数据并生成交易信号 |
| 17 | 技术面智能体 | 分析技术指标并生成交易信号 |
| 18 | 风险管理 | 计算风险指标并设定仓位限制 |
| 19 | 投资组合管理 | 做出最终交易决策并生成订单 |

## 贡献指南

1. Fork 本仓库
2. 创建功能分支
3. 提交你的修改
4. 推送到分支
5. 创建 Pull Request

**重要提示：** 请保持 Pull Request 小而专注，这样更容易审查和合并。

## 功能请求

如果你有功能建议，请在 [Issues](https://github.com/virattt/ai-hedge-fund/issues) 中提交，并确保添加 `enhancement` 标签。

## 许可证

本项目基于 MIT 许可证发布 — 详情请参阅 LICENSE 文件。
