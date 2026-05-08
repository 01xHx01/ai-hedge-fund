"""数据获取层 — AKShare 实现（中国 A 股）。

所有函数签名和返回类型保持不变，调用方（agents、backtesting、MCP tools）零改动。
内部从 Financial Datasets API（美股）替换为 AKShare（免费开源，覆盖沪深全市场）。
"""
import datetime
import logging
import pandas as pd

import akshare as ak

logger = logging.getLogger(__name__)

from src.data.cache import get_cache
from src.data.models import (
    CompanyNews,
    FinancialMetrics,
    InsiderTrade,
    LineItem,
    Price,
)

_cache = get_cache()


def _normalize_ticker(ticker: str) -> tuple[str, str]:
    """将 ticker 转换为 (6位纯数字, 交易所前缀) 格式。

    '600519' -> ('600519', 'SH')
    '600519.SH' -> ('600519', 'SH')
    '000001.SZ' -> ('000001', 'SZ')
    '300750' -> ('300750', 'SZ')
    """
    ticker = ticker.strip().upper()
    if "." in ticker:
        code, suffix = ticker.split(".", 1)
        prefix = "SH" if suffix.startswith("S") else "SZ"
        return code, prefix
    code = ticker
    if code.startswith("6"):
        prefix = "SH"
    else:
        prefix = "SZ"
    return code, prefix


def get_prices(ticker: str, start_date: str, end_date: str, api_key: str = None) -> list[Price]:
    """获取 A 股历史行情（前复权日 K 线）。

    主数据源: 东方财富 (ak.stock_zh_a_hist)，备用: 腾讯 (ak.stock_zh_a_hist_tx)。
    """
    cache_key = f"{ticker}_{start_date}_{end_date}"
    if cached_data := _cache.get_prices(cache_key):
        return [Price(**price) for price in cached_data]

    code, prefix = _normalize_ticker(ticker)
    ak_start = start_date.replace("-", "")
    ak_end = end_date.replace("-", "")

    prices = _get_prices_em(code, ak_start, ak_end)
    if not prices:
        prices = _get_prices_tx(prefix, code, start_date, end_date)
    if not prices:
        return []

    _cache.set_prices(cache_key, [p.model_dump() for p in prices])
    return prices


def _get_prices_em(code: str, ak_start: str, ak_end: str) -> list[Price]:
    """东方财富数据源（有成交量，字段: 日期/开盘/收盘/最高/最低/成交量）。"""
    try:
        df = ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=ak_start,
            end_date=ak_end,
            adjust="qfq",
        )
    except Exception as e:
        logger.warning("东方财富 stock_zh_a_hist failed for %s: %s", code, e)
        return []
    if df is None or df.empty:
        return []
    return [
        Price(
            open=float(row["开盘"]),
            close=float(row["收盘"]),
            high=float(row["最高"]),
            low=float(row["最低"]),
            volume=int(row["成交量"]) * 100,
            time=str(row["日期"])[:10],
        )
        for _, row in df.iterrows()
    ]


def _get_prices_tx(prefix: str, code: str, start_date: str, end_date: str) -> list[Price]:
    """腾讯数据源备用（无成交量，字段: date/open/close/high/low/amount）。

    ticker 格式: sh600519 / sz000001
    成交量设为 0（腾讯不提供）。
    """
    tx_symbol = f"{prefix.lower()}{code}"
    try:
        df = ak.stock_zh_a_hist_tx(
            symbol=tx_symbol,
            start_date=start_date,
            end_date=end_date,
        )
    except Exception as e:
        logger.warning("腾讯 stock_zh_a_hist_tx failed for %s: %s", tx_symbol, e)
        return []
    if df is None or df.empty:
        return []
    return [
        Price(
            open=float(row["open"]),
            close=float(row["close"]),
            high=float(row["high"]),
            low=float(row["low"]),
            volume=0,  # 腾讯不提供成交量
            time=str(row["date"])[:10],
        )
        for _, row in df.iterrows()
    ]


def get_financial_metrics(
    ticker: str,
    end_date: str,
    period: str = "ttm",
    limit: int = 10,
    api_key: str = None,
) -> list[FinancialMetrics]:
    """获取 A 股财务指标。

    数据源:
    - 雪球 ak.stock_individual_spot_xq — 实时估值（PE/PB/市值），返回 item/value 键值对
    - 同花顺 ak.stock_financial_abstract_ths — 历史报表摘要
    """
    cache_key = f"{ticker}_{period}_{end_date}_{limit}"
    if cached_data := _cache.get_financial_metrics(cache_key):
        return [FinancialMetrics(**metric) for metric in cached_data]

    code, prefix = _normalize_ticker(ticker)
    xq_symbol = f"{prefix}{code}"

    metrics_list = []

    # 来源1: 雪球实时估值（item/value 键值对格式）
    try:
        spot_df = ak.stock_individual_spot_xq(symbol=xq_symbol)
        if spot_df is not None and not spot_df.empty:
            kv = dict(zip(spot_df["item"], spot_df["value"]))
            m = FinancialMetrics(
                ticker=ticker,
                report_period=end_date,
                period=period,
                currency="CNY",
                market_cap=_parse_num(kv.get("资产净值/总市值")),
                enterprise_value=_parse_num(kv.get("资产净值/总市值")),
                price_to_earnings_ratio=_parse_num(kv.get("市盈率(TTM)")),
                price_to_book_ratio=_parse_num(kv.get("市净率")),
                price_to_sales_ratio=_parse_num(kv.get("市销率")),
                return_on_equity=_parse_num(kv.get("净资产收益率")),
                earnings_per_share=_parse_num(kv.get("每股收益")),
                book_value_per_share=_parse_num(kv.get("每股净资产")),
            )
            metrics_list.append(m)
    except Exception as e:
        logger.warning("AKShare stock_individual_spot_xq failed for %s: %s", ticker, e)

    # 来源2: 同花顺历史财务摘要
    try:
        fin_df = ak.stock_financial_abstract_ths(
            symbol=code,
            indicator="按报告期",
        )
        if fin_df is not None and not fin_df.empty:
            fin_df = fin_df.head(limit)
            for _, row in fin_df.iterrows():
                report_period = str(row.get("报告期", ""))
                m = FinancialMetrics(
                    ticker=ticker,
                    report_period=report_period,
                    period=period,
                    currency="CNY",
                    gross_margin=_safe_pct(row, "销售毛利率"),
                    operating_margin=_safe_pct(row, "销售净利率"),
                    net_margin=_safe_pct(row, "销售净利率"),
                    return_on_equity=_safe_pct(row, "加权净资产收益率"),
                    earnings_per_share=_safe_float(row, "每股收益"),
                    revenue_growth=_safe_pct(row, "营业总收入同比增长率"),
                    earnings_growth=_safe_pct(row, "净利润同比增长率"),
                )
                metrics_list.append(m)
    except Exception as e:
        logger.warning("AKShare stock_financial_abstract_ths failed for %s: %s", ticker, e)

    if not metrics_list:
        return []

    _cache.set_financial_metrics(cache_key, [m.model_dump() for m in metrics_list])
    return metrics_list


def search_line_items(
    ticker: str,
    line_items: list[str],
    end_date: str,
    period: str = "ttm",
    limit: int = 10,
    api_key: str = None,
) -> list:
    """获取财务报表明细数据。

    数据源: AKShare 新浪财经 — 利润表 + 资产负债表 + 现金流量表，按报告期合并。
    """
    code, prefix = _normalize_ticker(ticker)

    try:
        income_df = ak.stock_financial_report_sina(stock=code, symbol="利润表")
    except Exception as e:
        logger.warning("新浪利润表获取失败 %s: %s", ticker, e)
        income_df = None

    try:
        balance_df = ak.stock_financial_report_sina(stock=code, symbol="资产负债表")
    except Exception as e:
        logger.warning("新浪资产负债表获取失败 %s: %s", ticker, e)
        balance_df = None

    try:
        cashflow_df = ak.stock_financial_report_sina(stock=code, symbol="现金流量表")
    except Exception as e:
        logger.warning("新浪现金流量表获取失败 %s: %s", ticker, e)
        cashflow_df = None

    if income_df is None and balance_df is None and cashflow_df is None:
        return []

    def _to_dict(df):
        if df is None or df.empty:
            return {}
        result = {}
        for _, row in df.iterrows():
            rp = str(row.get("报告日", ""))
            if not rp:
                continue
            result[rp] = row.to_dict()
        return result

    income_by_period = _to_dict(income_df)
    balance_by_period = _to_dict(balance_df)
    cashflow_by_period = cashflow_df if cashflow_df is not None and not cashflow_df.empty else None
    cashflow_by_period = _to_dict(cashflow_df) if cashflow_df is not None else {}

    all_periods = sorted(
        set(income_by_period.keys()) | set(balance_by_period.keys()) | set(cashflow_by_period.keys()),
        reverse=True,
    )

    # 获取前一期资产负债表数据用于计算折旧变化
    sorted_balance_periods = sorted(balance_by_period.keys(), reverse=True)

    results = []
    for rp in all_periods[:limit]:
        inc = income_by_period.get(rp, {})
        bal = balance_by_period.get(rp, {})
        cf = cashflow_by_period.get(rp, {})

        revenue = _parse_num(inc.get("营业收入"))
        cost = _parse_num(inc.get("营业成本"))
        net_income = _parse_num(inc.get("净利润"))
        operating_income = _parse_num(inc.get("营业利润"))
        eps = _parse_num(inc.get("基本每股收益"))
        rd = _parse_num(inc.get("研发费用"))
        selling = _parse_num(inc.get("销售费用"))
        admin = _parse_num(inc.get("管理费用"))

        total_assets = _parse_num(bal.get("资产总计"))
        total_liabilities = _parse_num(bal.get("负债合计"))
        equity = _parse_num(bal.get("所有者权益(或股东权益)合计"))
        current_assets = _parse_num(bal.get("流动资产合计"))
        current_liabilities = _parse_num(bal.get("流动负债合计"))
        cash = _parse_num(bal.get("货币资金"))
        intangible = _parse_num(bal.get("无形资产"))
        goodwill = _parse_num(bal.get("商誉"))
        shares = _parse_num(bal.get("实收资本(或股本)"))
        accumulated_depreciation = _parse_num(bal.get("累计折旧"))

        capex_raw = _parse_num(cf.get("购建固定资产、无形资产和其他长期资产所支付的现金"))
        ocf = _parse_num(cf.get("经营活动产生的现金流量净额"))
        dividends = _parse_num(cf.get("分配股利、利润或偿付利息所支付的现金"))

        # 计算派生字段
        gross_margin = (revenue - cost) / revenue if revenue and cost and revenue > 0 else None
        operating_margin = operating_income / revenue if operating_income and revenue and revenue > 0 else None
        debt_to_equity = total_liabilities / equity if total_liabilities and equity and equity > 0 else None
        total_debt = total_liabilities
        capital_expenditure = -capex_raw if capex_raw is not None else None
        free_cash_flow = (ocf + capital_expenditure) if ocf is not None and capital_expenditure is not None else None

        invested_capital = (total_assets or 0) - (current_liabilities or 0)
        roic = net_income / invested_capital if net_income and invested_capital and invested_capital > 0 else None

        book_value_per_share = equity / shares if equity and shares and shares > 0 else None

        # 折旧摊销：用累计折旧当期变化近似
        depreciation_and_amortization = None
        idx = sorted_balance_periods.index(rp) if rp in sorted_balance_periods else -1
        if idx >= 0 and idx + 1 < len(sorted_balance_periods):
            prev_rp = sorted_balance_periods[idx + 1]
            prev_depr = _parse_num(balance_by_period.get(prev_rp, {}).get("累计折旧"))
            if accumulated_depreciation is not None and prev_depr is not None:
                depreciation_and_amortization = accumulated_depreciation - prev_depr

        item = LineItem(
            ticker=ticker,
            report_period=rp,
            period=period,
            currency="CNY",
            revenue=revenue,
            cost_of_goods_sold=cost,
            net_income=net_income,
            operating_income=operating_income,
            earnings_per_share=eps,
            research_and_development=rd,
            selling_expense=selling,
            operating_expense=admin,
            gross_margin=gross_margin,
            operating_margin=operating_margin,
            total_assets=total_assets,
            total_liabilities=total_liabilities,
            total_debt=total_debt,
            debt_to_equity=debt_to_equity,
            shareholders_equity=equity,
            current_assets=current_assets,
            current_liabilities=current_liabilities,
            cash_and_equivalents=cash,
            intangible_assets=intangible,
            goodwill_and_intangible_assets=goodwill,
            outstanding_shares=shares,
            capital_expenditure=capital_expenditure,
            free_cash_flow=free_cash_flow,
            operating_cash_flow=ocf,
            dividends_and_other_cash_distributions=dividends,
            return_on_invested_capital=roic,
            book_value_per_share=book_value_per_share,
            depreciation_and_amortization=depreciation_and_amortization,
        )
        results.append(item)

    return results


def get_insider_trades(
    ticker: str,
    end_date: str,
    start_date: str | None = None,
    limit: int = 1000,
    api_key: str = None,
) -> list[InsiderTrade]:
    """获取龙虎榜数据（A 股无 Form 4 内幕交易）。

    AKShare: ak.stock_lhb_detail_em(start_date, end_date)
    返回指定日期范围内所有上榜股票，按 ticker 过滤。
    """
    cache_key = f"{ticker}_{start_date or 'none'}_{end_date}_{limit}"
    if cached_data := _cache.get_insider_trades(cache_key):
        return [InsiderTrade(**trade) for trade in cached_data]

    code, _ = _normalize_ticker(ticker)
    ak_start = (start_date or end_date).replace("-", "")
    ak_end = end_date.replace("-", "")

    all_trades = []
    try:
        lhb_df = ak.stock_lhb_detail_em(
            start_date=ak_start,
            end_date=ak_end,
        )
        if lhb_df is not None and not lhb_df.empty:
            # 按代码过滤
            filtered = lhb_df[lhb_df["代码"].astype(str) == code]
            for _, row in filtered.head(limit).iterrows():
                trade = InsiderTrade(
                    ticker=code,
                    issuer=None,
                    name=str(row.get("营业部名称", "")),
                    title=None,
                    is_board_director=None,
                    transaction_date=str(row.get("上榜日", ""))[:10],
                    transaction_shares=None,
                    transaction_price_per_share=None,
                    transaction_value=_safe_float(row, "龙虎榜买入额"),
                    shares_owned_before_transaction=None,
                    shares_owned_after_transaction=None,
                    security_title=None,
                    filing_date=str(row.get("上榜日", ""))[:10],
                )
                all_trades.append(trade)
    except Exception as e:
        logger.warning("AKShare stock_lhb_detail_em failed for %s: %s", ticker, e)

    if not all_trades:
        return []

    _cache.set_insider_trades(cache_key, [t.model_dump() for t in all_trades])
    return all_trades


def get_company_news(
    ticker: str,
    end_date: str,
    start_date: str | None = None,
    limit: int = 1000,
    api_key: str = None,
) -> list[CompanyNews]:
    """获取个股新闻。

    AKShare: ak.stock_news_em(symbol) — 返回最近 100 条新闻。
    start_date/end_date 参数保留签名兼容，仅做客户端过滤。
    """
    cache_key = f"{ticker}_{start_date or 'none'}_{end_date}_{limit}"
    if cached_data := _cache.get_company_news(cache_key):
        return [CompanyNews(**news) for news in cached_data]

    code, _ = _normalize_ticker(ticker)
    all_news = []

    try:
        news_df = ak.stock_news_em(symbol=code)
        if news_df is not None and not news_df.empty:
            for _, row in news_df.iterrows():
                news = CompanyNews(
                    ticker=code,
                    title=str(row.get("新闻标题", "")),
                    author=None,
                    source=str(row.get("文章来源", "")),
                    date=str(row.get("发布时间", ""))[:19],
                    url=str(row.get("新闻链接", "")),
                    sentiment=None,
                )
                all_news.append(news)
    except Exception as e:
        logger.warning("AKShare stock_news_em failed for %s: %s", ticker, e)

    if not all_news:
        return []

    # 客户端日期过滤
    if start_date:
        all_news = [n for n in all_news if n.date >= start_date]
    if end_date:
        all_news = [n for n in all_news if n.date <= end_date]

    all_news = all_news[:limit]

    # 客户端日期过滤（AKShare 仅返回最近新闻，日期过滤可能过滤掉全部）
    if start_date or end_date:
        filtered = all_news
        if start_date:
            filtered = [n for n in filtered if n.date[:10] >= start_date]
        if end_date:
            filtered = [n for n in filtered if n.date[:10] <= end_date]
        if filtered:
            all_news = filtered

    _cache.set_company_news(cache_key, [n.model_dump() for n in all_news])
    return all_news


def get_market_cap(
    ticker: str,
    end_date: str,
    api_key: str = None,
) -> float | None:
    """获取总市值。

    AKShare: ak.stock_individual_spot_xq(symbol) -> 总市值
    """
    code, prefix = _normalize_ticker(ticker)
    xq_symbol = f"{prefix}{code}"

    try:
        spot_df = ak.stock_individual_spot_xq(symbol=xq_symbol)
        if spot_df is not None and not spot_df.empty:
            kv = dict(zip(spot_df["item"], spot_df["value"]))
            val = _parse_num(kv.get("资产净值/总市值"))
            if val is not None:
                return val
    except Exception as e:
        logger.warning("AKShare stock_individual_spot_xq failed for %s: %s", ticker, e)

    # 回退到 get_financial_metrics
    financial_metrics = get_financial_metrics(ticker, end_date, api_key=api_key)
    if not financial_metrics:
        return None
    return financial_metrics[0].market_cap


def prices_to_df(prices: list[Price]) -> pd.DataFrame:
    """Convert prices to a DataFrame."""
    df = pd.DataFrame([p.model_dump() for p in prices])
    df["Date"] = pd.to_datetime(df["time"])
    df.set_index("Date", inplace=True)
    numeric_cols = ["open", "close", "high", "low", "volume"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.sort_index(inplace=True)
    return df


def get_price_data(ticker: str, start_date: str, end_date: str, api_key: str = None) -> pd.DataFrame:
    prices = get_prices(ticker, start_date, end_date, api_key=api_key)
    return prices_to_df(prices)


def _safe_float(row, col: str) -> float | None:
    """安全提取浮点数，处理异常值和缺失值。"""
    try:
        val = float(row[col])
        if pd.isna(val) or val == 0:
            return None
        return val
    except (KeyError, TypeError, ValueError):
        return None


def _safe_pct(row, col: str) -> float | None:
    """安全提取百分比字段，将 '12.34%' 格式转为浮点数。"""
    try:
        val = row[col]
        if pd.isna(val):
            return None
        s = str(val).strip().rstrip("%")
        return float(s) / 100 if s else None
    except (KeyError, TypeError, ValueError):
        return None


def _parse_num(val) -> float | None:
    """将字符串/数字值解析为浮点数，处理 '亿'/'万' 单位和异常值。"""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    if not s or s == "False" or s == "-":
        return None
    try:
        if s.endswith("亿"):
            return float(s[:-1]) * 1e8
        if s.endswith("万"):
            return float(s[:-1]) * 1e4
        return float(s)
    except ValueError:
        return None
