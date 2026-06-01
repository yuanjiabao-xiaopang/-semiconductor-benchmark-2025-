"""
fetch_semi.py  —  Day 2 任务 2.1
半导体 10 家公司 · 2021-2025 财务三表批量采集 + 多货币换算

【这个脚本做什么】
1. 用 yfinance 批量拉 10 家公司的利润表 / 资产负债表 / 现金流量表
2. 抽取我们 5 维分析需要的核心字段(营收/毛利/净利/研发/存货/应收/应付/资本开支等)
3. 把联发科(新台币)、英飞凌(欧元)按每年平均汇率换算成美元
4. 存成一张干净的长表 CSV: semi_financials_raw.csv
5. 同时输出用到的汇率表 fx_rates_used.csv(可追溯)

【怎么运行】见同目录 README_DAY2.md。一句话:
    pip install -r requirements.txt
    python fetch_semi.py
"""

import time
import sys
import pandas as pd
import yfinance as yf

# ---------------------------------------------------------------------------
# 0. 配置区:10 家公司 + 它们的货币
# ---------------------------------------------------------------------------
COMPANIES = {
    "NVDA":    {"name": "NVIDIA",            "currency": "USD"},
    "AMD":     {"name": "AMD",               "currency": "USD"},
    "AVGO":    {"name": "Broadcom",          "currency": "USD"},
    "QCOM":    {"name": "Qualcomm",          "currency": "USD"},
    "2454.TW": {"name": "MediaTek",          "currency": "TWD"},  # 联发科,新台币
    "TXN":     {"name": "Texas Instruments", "currency": "USD"},
    "ADI":     {"name": "Analog Devices",    "currency": "USD"},
    "IFX.DE":  {"name": "Infineon",          "currency": "EUR"},  # 英飞凌,欧元
    "MU":      {"name": "Micron",            "currency": "USD"},
    "AMAT":    {"name": "Applied Materials", "currency": "USD"},
}

YEARS = [2021, 2022, 2023, 2024, 2025]

# yfinance 财报里各字段可能的名称(不同公司/版本叫法略有差异,按顺序取第一个命中的)
FIELD_ALIASES = {
    "revenue":        ["Total Revenue", "Operating Revenue"],
    "cogs":           ["Cost Of Revenue", "Cost of Revenue", "Reconciled Cost Of Revenue"],
    "gross_profit":   ["Gross Profit"],
    "rd_expense":     ["Research And Development", "Research & Development"],
    "sga_expense":    ["Selling General And Administration", "Selling General & Administrative"],
    "operating_income":["Operating Income", "Total Operating Income As Reported"],
    "net_income":     ["Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operations"],
    # 资产负债表
    "inventory":      ["Inventory"],
    "receivables":    ["Accounts Receivable", "Receivables", "Gross Accounts Receivable"],
    "payables":       ["Accounts Payable", "Payables", "Payables And Accrued Expenses"],
    # 现金流量表
    "capex":          ["Capital Expenditure", "Purchase Of PPE", "Net PPE Purchase And Sale"],
}

INCOME_FIELDS  = ["revenue", "cogs", "gross_profit", "rd_expense", "sga_expense", "operating_income", "net_income"]
BALANCE_FIELDS = ["inventory", "receivables", "payables"]
CASHFLOW_FIELDS= ["capex"]


def pick(df, aliases):
    """从财报 DataFrame 里按别名列表找到第一个存在的行,返回 {年份: 数值}。找不到返回空 dict。"""
    if df is None or df.empty:
        return {}
    for name in aliases:
        if name in df.index:
            row = df.loc[name]
            # yfinance 列是 Timestamp,转成年份
            return {col.year: row[col] for col in df.columns if pd.notna(row[col])}
    return {}


def fetch_statement(ticker_obj, kind, retries=3):
    """拉某张表,带重试。kind: 'income' / 'balance' / 'cashflow'"""
    for attempt in range(retries):
        try:
            if kind == "income":
                df = ticker_obj.income_stmt
            elif kind == "balance":
                df = ticker_obj.balance_sheet
            else:
                df = ticker_obj.cashflow
            if df is not None and not df.empty:
                return df
        except Exception as e:
            print(f"      [重试 {attempt+1}/{retries}] {kind} 表拉取失败: {str(e)[:80]}")
            time.sleep(2)
    return None


# ---------------------------------------------------------------------------
# 1. 汇率:拉每年平均汇率(TWD->USD, EUR->USD),并记录下来
# ---------------------------------------------------------------------------
def get_yearly_fx():
    """
    返回 {('TWD',2021): rate, ...},rate 表示 1 单位外币 = 多少美元。
    用 yfinance 的汇率代码:TWD=X 是 USD/TWD(1 美元换多少台币),所以取倒数。
    EURUSD=X 直接是 1 欧元换多少美元。
    """
    fx = {}
    records = []

    # 欧元:EURUSD=X 直接是 1 EUR = ? USD
    try:
        eur = yf.Ticker("EURUSD=X").history(start="2021-01-01", end="2025-12-31", interval="1mo")
        if not eur.empty:
            eur["year"] = eur.index.year
            for y, avg in eur.groupby("year")["Close"].mean().items():
                if y in YEARS:
                    fx[("EUR", y)] = float(avg)
                    records.append({"currency": "EUR", "year": y, "eur_to_usd": round(float(avg), 4)})
    except Exception as e:
        print("  [警告] 欧元汇率拉取失败:", str(e)[:80])

    # 新台币:TWD=X 是 1 USD = ? TWD,要取倒数得到 1 TWD = ? USD
    try:
        twd = yf.Ticker("TWD=X").history(start="2021-01-01", end="2025-12-31", interval="1mo")
        if not twd.empty:
            twd["year"] = twd.index.year
            for y, avg in twd.groupby("year")["Close"].mean().items():
                if y in YEARS and avg:
                    fx[("TWD", y)] = 1.0 / float(avg)
                    records.append({"currency": "TWD", "year": y,
                                    "usd_to_twd": round(float(avg), 4),
                                    "twd_to_usd": round(1.0/float(avg), 6)})
    except Exception as e:
        print("  [警告] 新台币汇率拉取失败:", str(e)[:80])

    # 把用到的汇率存档,方便面试时说明"我的换汇口径"
    if records:
        pd.DataFrame(records).to_csv("fx_rates_used.csv", index=False, encoding="utf-8-sig")
        print("  汇率已存档 -> fx_rates_used.csv")
    return fx


# ---------------------------------------------------------------------------
# 2. 主流程
# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("Day 2 · 半导体 10 家公司财务数据采集 (2021-2025)")
    print("=" * 60)

    print("\n[1/3] 拉取年度平均汇率 ...")
    fx = get_yearly_fx()

    print("\n[2/3] 逐家拉取财务三表 ...")
    all_rows = []
    for ticker, info in COMPANIES.items():
        print(f"  -> {info['name']} ({ticker}) [{info['currency']}]")
        tk = yf.Ticker(ticker)

        inc = fetch_statement(tk, "income")
        bal = fetch_statement(tk, "balance")
        cf  = fetch_statement(tk, "cashflow")
        time.sleep(1)  # 礼貌性间隔,避免被限流

        # 把每个字段按年取出来
        field_data = {}
        for f in INCOME_FIELDS:
            field_data[f] = pick(inc, FIELD_ALIASES[f])
        for f in BALANCE_FIELDS:
            field_data[f] = pick(bal, FIELD_ALIASES[f])
        for f in CASHFLOW_FIELDS:
            field_data[f] = pick(cf, FIELD_ALIASES[f])

        # 组装成长表:每个 (公司, 年份) 一行
        for y in YEARS:
            row = {"ticker": ticker, "name": info["name"], "year": y,
                   "currency_orig": info["currency"]}
            has_any = False
            for f in INCOME_FIELDS + BALANCE_FIELDS + CASHFLOW_FIELDS:
                val = field_data[f].get(y)
                row[f] = val
                if val is not None:
                    has_any = True

            # 换汇:非美元的,把所有金额字段乘以汇率
            rate = 1.0
            if info["currency"] != "USD":
                rate = fx.get((info["currency"], y))
            row["fx_to_usd"] = rate if rate else None
            if rate and rate != 1.0:
                for f in INCOME_FIELDS + BALANCE_FIELDS + CASHFLOW_FIELDS:
                    if row[f] is not None:
                        row[f] = row[f] * rate

            if has_any:
                all_rows.append(row)

    if not all_rows:
        print("\n[错误] 没有拉到任何数据。常见原因:")
        print("  1) 网络无法访问 Yahoo Finance(公司网络/VPN/防火墙)")
        print("  2) yfinance 版本过旧,请: pip install -U yfinance")
        sys.exit(1)

    df = pd.DataFrame(all_rows)

    # capex 通常是负数(现金流出),取绝对值更直观
    if "capex" in df.columns:
        df["capex"] = df["capex"].abs()

    # 列顺序整理
    col_order = ["ticker", "name", "year", "currency_orig", "fx_to_usd",
                 "revenue", "cogs", "gross_profit", "rd_expense", "sga_expense",
                 "operating_income", "net_income",
                 "inventory", "receivables", "payables", "capex"]
    df = df[[c for c in col_order if c in df.columns]]
    df = df.sort_values(["ticker", "year"]).reset_index(drop=True)

    print("\n[3/3] 保存 ...")
    df.to_csv("semi_financials_raw.csv", index=False, encoding="utf-8-sig")
    print(f"  已保存 semi_financials_raw.csv  共 {len(df)} 行")
    print(f"  覆盖公司: {df['ticker'].nunique()}/10  年份: {sorted(df['year'].unique())}")
    print("\n完成! 下一步运行 build_db.py 入库,或 health_check.py 做数据体检。")


if __name__ == "__main__":
    main()
