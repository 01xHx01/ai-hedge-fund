---
name: ai-hedge-fund
description: AI 对冲基金股票分析工具。通过 MCP 服务器调用多智能体分析管道。Use when 用户要求分析股票、运行回测、查看分析师信号、或提到"对冲基金"、"股票分析"。
argument-hint: "[子命令] [股票代码]"
disable-model-invocation: true
allowed-tools: Bash(curl *) Bash(python *)
---

# AI 对冲基金 Skill

通过 MCP Streamable HTTP 协议与 AI Hedge Fund 服务器交互，提供多智能体股票分析能力。

## 前置检查

在执行任何分析命令前，先检查服务器状态和配置：

```bash
# 检查 MCP 服务器是否在线
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py health
```

如果服务器离线，提示用户先启动 Docker 容器：
```bash
docker compose up mcp-server
```
服务器地址：`http://localhost:8000/mcp`

检查 API key 配置：
```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py check-env
```

## 子命令路由

| 子命令 | 用途 | MCP 调用 |
|--------|------|----------|
| `analyze <ticker>` | 完整管道分析 | run_hedge_fund |
| `analyst <id> <ticker>` | 单分析师分析 | run_analyst |
| `backtest <ticker> <start> <end>` | 策略回测 | run_backtest |
| `data prices <ticker>` | 价格数据 | get_prices |
| `data metrics <ticker>` | 财务指标 | get_financial_metrics |
| `data trades <ticker>` | 内部人交易 | get_insider_trades |
| `data news <ticker>` | 公司新闻 | get_company_news |
| `analysts` | 分析师列表 | resource analysts://list |
| `analyst-info <id>` | 分析师详情 | resource analyst://{id} |
| `risk <ticker>` | 风险评估 | run_risk_management |
| `portfolio <ticker>` | 组合决策 | run_portfolio_management |
| `health` | 服务器健康 | resource health://status |

## 默认参数

- **日期范围**: start_date = 3 个月前, end_date = 今天
- **模型**: model_provider = "OpenAI", model_name = "gpt-4.1"
- **组合**: cash = $100,000 空组合
- **分析师**: 全部 19 个分析师

## 子命令详情

### analyze - 完整管道分析

运行全部分析师并行分析 -> 风险管理 -> 组合决策。

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call run_hedge_fund '{"tickers": ["<TICKER>"]}'
```

可选参数：start_date, end_date, portfolio, analysts, model_provider, model_name, show_reasoning

**输出格式**: analyst_signals(每分析师 signal/confidence/reasoning) + risk_analysis(仓位限制/波动率) + portfolio_decisions(买/卖/持有)

### analyst - 单分析师分析

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call run_analyst '{"analyst_id": "<ID>", "ticker": "<TICKER>"}'
```

可选参数：start_date, end_date, model_provider, model_name

**输出**: signal(bullish/bearish/neutral) + confidence(0-100) + reasoning

### backtest - 策略回测

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call run_backtest '{"tickers": ["<TICKER>"], "start_date": "2024-01-01", "end_date": "2024-12-31"}'
```

可选参数：initial_capital(默认100000), margin_requirement(默认0.5), analysts, model_provider, model_name

**输出**: performance_metrics(Sharpe/Sortino/最大回撤) + portfolio_values(时间序列) + trade_log

### data - 数据查询

```bash
# 价格数据
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call get_prices '{"ticker": "<TICKER>", "start_date": "2024-01-01", "end_date": "2024-12-31"}'

# 财务指标
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call get_financial_metrics '{"ticker": "<TICKER>", "end_date": "2024-12-31"}'

# 内部人交易（龙虎榜）
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call get_insider_trades '{"ticker": "<TICKER>", "end_date": "2024-12-31"}'

# 公司新闻
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call get_company_news '{"ticker": "<TICKER>", "end_date": "2024-12-31"}'
```

### analysts - 分析师信息

```bash
# 全部分析师列表
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py resource analysts://list

# 单个分析师详情
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py resource analyst://<analyst_id>
```

### risk - 风险评估

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call run_risk_management '{"tickers": ["<TICKER>"]}'
```

**输出**: remaining_position_limit + current_price + volatility_metrics + reasoning

### portfolio - 组合决策

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py call run_portfolio_management '{"tickers": ["<TICKER>"]}'
```

可选参数：analyst_signals, risk_analysis（预计算的信号和风险数据）

**输出**: action(buy/sell/hold/short/cover) + quantity + confidence + reasoning

### health - 服务器状态

```bash
python .claude/skills/ai-hedge-fund/scripts/mcp-client.py health
```

**输出**: mcp_session + api_keys_configured + sqlite_reachable

## 输出解读指南

分析结果以 JSON 返回，按以下方式解读：

1. **分析师信号**: signal 为 bullish(看涨)/bearish(看跌)/neutral(中性)，confidence 为置信度 0-100
2. **风险分析**: remaining_position_limit 为剩余仓位限额，current_price 为当前价格
3. **组合决策**: action 为建议操作，quantity 为数量，confidence 为决策置信度
4. **回测指标**: Sharpe Ratio > 1 为良好，Sortino Ratio 关注下行风险，max_drawdown 为最大回撤

## 注意事项

- 服务器必须先启动（`docker compose up mcp-server`），Docker 容器名 `ai-hedge-fund-dev`
- 分析耗时：单分析师约 30 秒，完整管道 2-5 分钟，回测最长 10 分钟
- 支持 A 股代码（如 600519 茅台、000001 平安、300750 宁德时代）
- 详细 API 参数说明见 reference.md
