# AI Hedge Fund MCP API 参考文档

完整参数说明，供 Claude 需要详细参数时查阅。

---

## MCP 工具 (Tools)

### get_prices

获取股票历史价格数据。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| ticker | str | 是 | - | 股票代码（如 AAPL, 600519） |
| start_date | str | 是 | - | 开始日期 YYYY-MM-DD |
| end_date | str | 是 | - | 结束日期 YYYY-MM-DD |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `PriceDataResult`
- data: 价格记录列表（open, close, high, low, volume, time）
- count: 记录数量
- ticker: 查询的股票代码

### get_financial_metrics

获取财务指标数据。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| ticker | str | 是 | - | 股票代码 |
| end_date | str | 是 | - | 报告期截止日期 YYYY-MM-DD |
| period | str | 否 | "ttm" | 报告期类型：ttm(滚动12月)/annual(年度)/quarterly(季度) |
| limit | int | 否 | 10 | 最大返回记录数 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `MetricsDataResult`
- data: 财务指标记录列表
- count: 记录数量
- ticker: 查询的股票代码

### get_insider_trades

获取内部人交易（龙虎榜）数据。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| ticker | str | 是 | - | 股票代码 |
| end_date | str | 是 | - | 截止日期 YYYY-MM-DD |
| start_date | str | 否 | None | 开始日期 |
| limit | int | 否 | 1000 | 最大返回记录数 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `InsiderTradesDataResult`
- data: 内部人交易记录列表
- count: 记录数量
- ticker: 查询的股票代码

### get_company_news

获取公司新闻数据。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| ticker | str | 是 | - | 股票代码 |
| end_date | str | 是 | - | 截止日期 YYYY-MM-DD |
| start_date | str | 否 | None | 开始日期 |
| limit | int | 否 | 1000 | 最大返回记录数 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `CompanyNewsDataResult`
- data: 公司新闻记录列表
- count: 记录数量
- ticker: 查询的股票代码

### run_analyst

运行单个分析师智能体，返回交易信号。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| analyst_id | str | 是 | - | 分析师 ID（如 warren_buffett, michael_burry） |
| ticker | str | 是 | - | 股票代码 |
| start_date | str | 否 | 3个月前 | 分析开始日期 YYYY-MM-DD |
| end_date | str | 否 | 今天 | 分析结束日期 YYYY-MM-DD |
| model_provider | str | 否 | "OpenAI" | LLM 提供商 |
| model_name | str | 否 | "gpt-4.1" | LLM 模型名称 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `AnalystSignalResult`
- signal: "bullish"(看涨) / "bearish"(看跌) / "neutral"(中性)
- confidence: 置信度 0-100
- reasoning: 分析师推理说明
- agent_id: 分析师标识符
- ticker: 分析的股票代码

**可用分析师 ID（共 19 个）**:
warren_buffett, charlie_munger, michael_burry, peter_lynch, phil_fisher, ben_graham, bill_ackman, david_teper, stanley_druckenmiller, andrea_wood, cathie_wood, george_soros, aswath_damodaran, benjamin_cowen, jim_simons, john_templeton, jesse_livermore, technical_analyst, fundamental_analyst

### run_hedge_fund

运行完整的对冲基金分析管道：全部分析师并行分析 -> 风险管理 -> 组合决策。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| tickers | list[str] | 是 | - | 股票代码列表 |
| start_date | str | 否 | 3个月前 | 分析开始日期 |
| end_date | str | 否 | 今天 | 分析结束日期 |
| portfolio | dict | 否 | $100k空组合 | 组合状态（cash, positions, margin_requirement） |
| analysts | list[str] | 否 | 全部19个 | 指定使用的分析师子集 |
| model_provider | str | 否 | "OpenAI" | LLM 提供商 |
| model_name | str | 否 | "gpt-4.1" | LLM 模型名称 |
| show_reasoning | bool | 否 | false | 是否显示详细推理 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `HedgeFundResult`
- analyst_signals: 按股票代码分组的分析师信号
  - 每个信号包含: signal, confidence, reasoning, agent_id, ticker
- risk_analysis: 按股票代码分组的风险分析
  - remaining_position_limit: 剩余仓位限额
  - current_price: 当前价格
  - volatility_metrics: 波动率指标
  - correlation_metrics: 相关性指标
  - reasoning: 风险推理
- portfolio_decisions: 按股票代码分组的组合决策
  - action: "buy"/"sell"/"hold"/"short"/"cover"
  - quantity: 数量
  - confidence: 置信度
  - reasoning: 决策推理

### run_risk_management

运行风险管理智能体，评估仓位限制和风险指标。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| tickers | list[str] | 是 | - | 股票代码列表 |
| start_date | str | 否 | 3个月前 | 数据开始日期 |
| end_date | str | 否 | 今天 | 数据结束日期 |
| portfolio | dict | 否 | $100k空组合 | 组合状态 |
| model_provider | str | 否 | "OpenAI" | LLM 提供商 |
| model_name | str | 否 | "gpt-4.1" | LLM 模型名称 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `RiskManagementResult`
- risk_analysis: 按股票代码分组的风险分析
  - remaining_position_limit: 剩余可开仓限额
  - current_price: 当前价格
  - volatility_metrics: 波动率指标（可选）
  - correlation_metrics: 相关性指标（可选）
  - reasoning: 风险推理（可选）

### run_portfolio_management

运行组合管理智能体，生成买卖决策。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| tickers | list[str] | 是 | - | 股票代码列表 |
| start_date | str | 否 | 3个月前 | 数据开始日期 |
| end_date | str | 否 | 今天 | 数据结束日期 |
| portfolio | dict | 否 | $100k空组合 | 组合状态 |
| analyst_signals | dict | 否 | None | 预计算的分析师信号 |
| risk_analysis | dict | 否 | None | 预计算的风险分析 |
| model_provider | str | 否 | "OpenAI" | LLM 提供商 |
| model_name | str | 否 | "gpt-4.1" | LLM 模型名称 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `PortfolioManagementResult`
- decisions: 按股票代码分组的决策
  - ticker: 股票代码
  - action: "buy"/"sell"/"hold"/"short"/"cover"
  - quantity: 建议数量
  - confidence: 置信度 0-100
  - reasoning: 决策推理

### run_backtest

运行策略回测，返回历史表现指标。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| tickers | list[str] | 是 | - | 股票代码列表 |
| start_date | str | 是 | - | 回测开始日期 YYYY-MM-DD |
| end_date | str | 是 | - | 回测结束日期 YYYY-MM-DD |
| initial_capital | float | 否 | 100000.0 | 初始资金 |
| margin_requirement | float | 否 | 0.5 | 保证金要求比例 |
| analysts | list[str] | 否 | 全部 | 指定使用的分析师子集 |
| model_provider | str | 否 | "OpenAI" | LLM 提供商 |
| model_name | str | 否 | "gpt-4.1" | LLM 模型名称 |
| api_keys | dict | 否 | None | API 密钥覆盖 |

**返回**: `BacktestResult`
- performance_metrics: 表现指标（Sharpe Ratio, Sortino Ratio, 最大回撤等）
- portfolio_values: 组合价值时间序列
- trade_log: 交易执行日志

---

## MCP 资源 (Resources)

### analysts://list

获取全部 19 个分析师的详细信息列表。

**返回**: 分析师对象数组，每个包含:
- analyst_id: 分析师标识符
- display_name: 显示名称（如 "Warren Buffett"）
- description: 分析师描述
- investing_style: 投资风格
- type: 分析师类型
- order: 排序权重
- total_calls: 总调用次数
- bullish_rate: 看涨比率
- avg_confidence: 平均置信度
- last_called_at: 最后调用时间

### analyst://{analyst_id}

获取单个分析师的详细信息和统计。

**参数**: analyst_id 为路径参数（如 warren_buffett）

**返回**: 与 analysts://list 中单个条目结构相同。

### health://status

获取 MCP 服务器健康状态。

**返回**:
- status: 健康状态
- checks:
  - mcp_session: MCP 会话状态
  - api_keys_configured: API 密钥是否已配置
  - sqlite_reachable: SQLite 数据库是否可达
- details: 详细状态信息

---

## MCP Prompt 模板 (Prompts)

服务器提供 3 个工作流 Prompt 模板，描述推荐的分析步骤：

### analyze_stock

单股分析工作流模板。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| ticker | str | (必填) | 股票代码 |
| analysts | str | "all" | 分析师列表（"all" 或逗号分隔 ID） |
| model_provider | str | "OpenAI" | LLM 提供商 |
| model_name | str | "gpt-4.1" | LLM 模型 |

**工作流**: 获取数据 -> 运行分析师 -> 风险评估 -> 组合决策

### compare_analysts

多分析师对比工作流模板。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| ticker | str | (必填) | 股票代码 |
| analysts | str | "all" | 分析师列表 |
| model_provider | str | "OpenAI" | LLM 提供商 |

**工作流**: 运行所有分析师 -> 编制对比表 -> 识别共识与分歧 -> 风险上下文

### full_due_diligence

完整尽调管道模板，单次 run_hedge_fund 调用。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| tickers | str | "AAPL" | 股票代码（字符串形式） |
| model_provider | str | "OpenAI" | LLM 提供商 |
| model_name | str | "gpt-4.1" | LLM 模型 |

**工作流**: 执行完整管道 -> 审查分析师信号 -> 审查风险分析 -> 审查组合决策 -> 综合建议

---

## 通用说明

### JSON-RPC 请求格式

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "<tool_name>",
    "arguments": { ... }
  }
}
```

### 服务器配置

- 地址: `http://localhost:8000/mcp`
- stateless_http: True（无需 initialize，每次请求独立）
- json_response: True（返回 JSON 而非 SSE）
- 超时: 数据工具 300 秒，回测 600 秒

### 错误处理

所有错误返回 JSON-RPC error 对象：
```json
{
  "error": {
    "code": -32600,
    "message": "错误描述"
  }
}
```
