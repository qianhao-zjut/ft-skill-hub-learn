#!/usr/bin/env python3
"""从维基「List of S&P 500 companies」的 `Date added` 列，量化幸存者偏差的规模。

输出 data/index-cohorts.csv：
  symbol, security, sector, sector_code, date_added, cohort_2019
  cohort_2019 = True 表示在 2019-12-31 之前就在指数里（"2019 批次"），
  历史 PE 序列限定在这批公司上，就消除了"今天才进指数的高成长公司被回滚到 2019"的前视偏差。

注意：**这个口径只消除"加入"侧的前视偏差，不消除"剔除"侧**——2019 年后被踢出指数的公司
（往往下跌或被并购）不在今天的 500 家里，没有价格，因此无法回滚。所以 cohort 序列是
"无前视但偏幸存"的口径，与全样本序列（"有前视但不偏幸存"）互为上下界。

用法：python3 build_index_cohorts.py
"""
from __future__ import annotations

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data")
CUT = pd.Timestamp("2019-12-31")


def main() -> None:
    html = os.path.join(D, "raw", "sp500_wiki.html")
    t = pd.read_html(html)[0]
    t["date_added"] = pd.to_datetime(t["Date added"], errors="coerce", format="mixed")
    t = t.rename(columns={"Symbol": "symbol", "Security": "security",
                          "GICS Sector": "sector", "GICS Sub-Industry": "gics_sub_industry",
                          "CIK": "cik"})
    t["cohort_2019"] = t.date_added <= CUT

    panel = pd.read_csv(os.path.join(D, "company-panel.csv"), dtype={"cik": "Int64"})
    # 双类别股票（GOOGL/GOOG 等）按公司只保留权重最大的一行
    keep = panel.sort_values("mcap", ascending=False).drop_duplicates("cik")
    cur = keep[["symbol", "cik", "mcap", "net_income_ttm", "weight"]]

    out = t.merge(cur, on="symbol", how="left", suffixes=("", "_panel"))
    out.loc[out.cik_panel.notna(), "cik"] = out.loc[out.cik_panel.notna(), "cik_panel"]
    out = out[["symbol", "security", "sector", "gics_sub_industry", "cik", "date_added",
               "cohort_2019", "mcap", "net_income_ttm", "weight"]]
    out = out.sort_values(["cohort_2019", "date_added"], ascending=[True, False])
    out.to_csv(os.path.join(D, "index-cohorts.csv"), index=False)

    inpanel = out[out.mcap.notna()]
    post = inpanel[~inpanel.cohort_2019]
    pre = inpanel[inpanel.cohort_2019]
    print(f"指数成分 {len(out)} 行（{out.cik.nunique()} 家公司）；能对上 panel 的 {len(inpanel)} 行")
    print(f"2019-12-31 之前就在指数里：{len(pre)} 行，占市值 {pre.mcap.sum()/inpanel.mcap.sum()*100:.1f}%、"
          f"占 TTM 净利 {pre.net_income_ttm.sum()/inpanel.net_income_ttm.sum()*100:.1f}%")
    print(f"2019 之后加入：{len(post)} 行，占市值 {post.mcap.sum()/inpanel.mcap.sum()*100:.1f}%、"
          f"占 TTM 净利 {post.net_income_ttm.sum()/inpanel.net_income_ttm.sum()*100:.1f}%")
    big = post.nlargest(8, "mcap")[["symbol", "security", "sector", "date_added", "mcap"]]
    print("\n2019 之后加入、今天市值最大的 8 家：")
    print(big.assign(mcap_bn=lambda d: (d.mcap / 1e9).round(0)).drop(columns="mcap").to_string(index=False))
    print("\n每年加入家数：")
    print(post.date_added.dt.year.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
