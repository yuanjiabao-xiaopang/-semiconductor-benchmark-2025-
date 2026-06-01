"""
build_db.py  —  Day 2 数据库重建脚本 (v2 完整版)

【做什么】
读取两个 CSV,建一个含三张表的 SQLite 数据库:
  - companies          公司基础信息 (10 家)
  - annual_financials  年度财务三表数据 (10 家 × 5 年 = 50 行)
  - business_segments  业务分部数据 (NVDA/QCOM/TXN/IFX.DE 4 家 = 80 行)

【输入】
  - semi_financials_complete.csv  (主财务数据,2021-2025)
  - business_segments.csv         (4 家重点公司的分部数据)

【输出】
  - ../03_database/semi.db        SQLite 数据库
  - data_health_report.md         数据健康度报告

【怎么运行】把两个 CSV 放在同目录,然后:
    python build_db.py
"""

import os
import sqlite3
import pandas as pd

# ---- 路径配置 ----
MAIN_CSV = "semi_financials_complete.csv"
SEG_CSV  = "business_segments.csv"
DB_PATH  = "../03_database/semi.db"
REPORT   = "data_health_report.md"

# ---- 预期值,用于健康检查 ----
EXPECTED_TICKERS = ["NVDA","AMD","AVGO","QCOM","2454.TW","TXN","ADI","IFX.DE","MU","AMAT"]
EXPECTED_YEARS   = [2021,2022,2023,2024,2025]
CRITICAL_FIELDS  = ["revenue","cogs","inventory","receivables","payables"]
SEGMENT_TICKERS  = ["NVDA","QCOM","TXN","IFX.DE"]  # 有分部数据的公司


def build_database(main_df, seg_df):
    """建三张表"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    # 表 1: companies
    companies = (main_df[["ticker","name","currency_orig"]]
                 .drop_duplicates()
                 .rename(columns={"currency_orig":"currency"}))
    companies.to_sql("companies", conn, if_exists="replace", index=False)

    # 表 2: annual_financials
    fin_cols = [c for c in main_df.columns if c not in ("name","currency_orig")]
    main_df[fin_cols].to_sql("annual_financials", conn, if_exists="replace", index=False)

    # 表 3: business_segments (新增)
    seg_df.to_sql("business_segments", conn, if_exists="replace", index=False)

    conn.commit()
    conn.close()
    print(f"  数据库 -> {DB_PATH}")
    print(f"    companies: {len(companies)} 家")
    print(f"    annual_financials: {len(main_df)} 行")
    print(f"    business_segments: {len(seg_df)} 行")


def health_check(main_df, seg_df):
    """生成数据健康度报告"""
    lines = ["# 数据健康度报告 (Day 2 v2)\n\n"]

    # 1) 主表覆盖完整性
    lines.append("## 1. 主表覆盖完整性 (期望 10 公司 × 5 年 = 50 行)\n")
    got_tickers = set(main_df["ticker"].unique())
    miss_t = [t for t in EXPECTED_TICKERS if t not in got_tickers]
    if miss_t:
        lines.append(f"- ⚠️ 缺失公司: {miss_t}\n")
    else:
        lines.append("- ✅ 10 家公司齐全\n")
    for t in EXPECTED_TICKERS:
        if t in got_tickers:
            yrs = sorted(int(y) for y in main_df[main_df["ticker"]==t]["year"].unique())
            miss_y = [y for y in EXPECTED_YEARS if y not in yrs]
            flag = "✅" if not miss_y else f"⚠️ 缺 {miss_y}"
            lines.append(f"- {t}: {yrs} {flag}\n")

    # 2) NVDA 重复行检查 (针对之前的 bug)
    lines.append("\n## 2. NVDA 重复行检查 (历史 bug 防回归)\n")
    for t in EXPECTED_TICKERS:
        dup = main_df[main_df["ticker"]==t]["year"].duplicated().any()
        if dup:
            lines.append(f"- ⚠️ {t} 存在重复年份!\n")
    if not main_df.duplicated(subset=["ticker","year"]).any():
        lines.append("- ✅ 主表无重复 (ticker, year) 组合\n")

    # 3) 关键字段缺失
    lines.append("\n## 3. 关键字段缺失检查\n")
    for f in CRITICAL_FIELDS:
        n_missing = main_df[f].isna().sum()
        flag = "✅" if n_missing==0 else f"⚠️ 缺 {n_missing} 处"
        lines.append(f"- {f}: {flag}\n")

    # 4) 分部表交叉校验 (新增)
    lines.append("\n## 4. 分部数据交叉校验 (分部加总 vs 主表总营收)\n")
    all_ok = True
    for t in SEGMENT_TICKERS:
        for y in EXPECTED_YEARS:
            seg_sum = seg_df[(seg_df["ticker"]==t)&(seg_df["year"]==y)]["revenue_usd_m"].sum()
            main_rev = main_df[(main_df["ticker"]==t)&(main_df["year"]==y)]["revenue"].values
            if len(main_rev)==0:
                lines.append(f"- ⚠️ {t} {y}: 主表缺数据\n")
                all_ok = False
                continue
            main_rev_m = main_rev[0]/1e6
            diff_pct = abs(seg_sum-main_rev_m)/main_rev_m*100 if main_rev_m else 0
            if diff_pct < 2:
                pass  # ok,不输出
            else:
                lines.append(f"- ⚠️ {t} {y}: 分部加总 {seg_sum:.0f} vs 主表 {main_rev_m:.0f}, 差 {diff_pct:.1f}%\n")
                all_ok = False
    if all_ok:
        lines.append("- ✅ 4 家 × 5 年 = 20 个校验点全部通过 (差异均 < 2%)\n")

    # 5) 异常值
    lines.append("\n## 5. 异常值检查\n")
    issues = []
    tmp = main_df[main_df["revenue"]>0].copy()
    tmp["gm"] = tmp["gross_profit"]/tmp["revenue"]
    weird = tmp[(tmp["gm"]<0)|(tmp["gm"]>0.9)]
    for _, r in weird.iterrows():
        issues.append(f"{r['ticker']} {int(r['year'])} 毛利率 {r['gm']:.0%} (存储下行期负毛利属合理)")
    if issues:
        for it in issues:
            lines.append(f"- ℹ️ {it}\n")
    else:
        lines.append("- ✅ 无异常\n")

    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write("".join(lines))
    print(f"  健康报告 -> {REPORT}")


def main():
    print("="*60)
    print("Day 2 数据库重建 (v2: 主表 + 分部表)")
    print("="*60)

    if not os.path.exists(MAIN_CSV):
        print(f"[错误] 找不到 {MAIN_CSV}")
        return
    if not os.path.exists(SEG_CSV):
        print(f"[错误] 找不到 {SEG_CSV}")
        return

    main_df = pd.read_csv(MAIN_CSV)
    seg_df = pd.read_csv(SEG_CSV)
    print(f"\n读到主表 {len(main_df)} 行,分部表 {len(seg_df)} 行")

    print("\n[1/2] 建数据库 ...")
    build_database(main_df, seg_df)

    print("\n[2/2] 健康度检查 ...")
    health_check(main_df, seg_df)

    print("\n完成! 可以进入 Day 3 分析了。")


if __name__ == "__main__":
    main()
