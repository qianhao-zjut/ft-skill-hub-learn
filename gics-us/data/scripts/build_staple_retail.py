#!/usr/bin/env python3
"""301010 必需消费综合零售（WMT/COST/TGT/DG/DLTR）的单季序列与剔除一次性后同比。

为什么单独一张表
- 这五家**全部是零售业财年**（WMT/TGT/DG/DLTR 财年在 1 月底，COST 在 8 月底），
  XBRL 事实的期末落在 10 月底–11 月中，被仓库统一归到 "2026Q3"。
  所以本表 2026Q3 = **财政三季度**（期末 2026-10-30/31 与 COST 的 2026-11-22），
  比日历三季度晚约一个月——这是**数据更新更及时**，但**不可与日历季公司直接比**。
- COST 的季度末（11 月下旬）有时跨出季度窗口，2025Q2/2026Q2 在库里是缺口，本表照实留空。

输出 data/staple-retail-quarterly.csv：
  quarter, revenue_mn, net_income_mn, adj_aftertax_mn, adj_net_income_mn, companies_ni
  以及 data/staple-retail-snapshot.csv（单季同比 + 剔除后同比）

用法：python3 build_staple_retail.py
"""
from __future__ import annotations

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data")
SYMS = ["WMT", "COST", "TGT", "DG", "DLTR"]
SUB = "Consumer Staples Merchandise Retail"
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def main() -> None:
    cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
    cq = cq[cq.symbol.isin(SYMS) & cq.quarter.isin(QS)]
    g = (cq.groupby("quarter")
            .agg(revenue_mn=("revenue", "sum"), net_income_mn=("net_income", "sum"),
                 companies=("symbol", "nunique"))
            .reindex(QS))
    # company-quarterly 里的金额是**美元**，本表统一换算成百万美元
    g["revenue_mn"] = (g.revenue_mn / 1e6).round(1)
    g["net_income_mn"] = (g.net_income_mn / 1e6).round(1)

    oo = pd.read_csv(os.path.join(D, "one-off-items.csv"), dtype={"sector_code": str})
    oo = oo[(oo.sector_code == "30") & oo.symbol.isin(SYMS) & (oo.basis == "level")]
    oo["aftertax_usd_mn"] = pd.to_numeric(oo.aftertax_usd_mn, errors="coerce")
    adj = oo.groupby("quarter").aftertax_usd_mn.sum()          # 正数 = 需从净利里扣掉
    g["adj_aftertax_mn"] = adj.reindex(QS).fillna(0.0)
    g["adj_net_income_mn"] = g.net_income_mn - g.adj_aftertax_mn
    g["companies_ni"] = cq.groupby("quarter").net_income.apply(lambda s: s.notna().sum()).reindex(QS)
    g = g.reset_index().rename(columns={"index": "quarter"})
    g["revenue_mn"] = g.revenue_mn.round(1)
    g["net_income_mn"] = g.net_income_mn.round(1)
    g["adj_net_income_mn"] = g.adj_net_income_mn.round(1)
    g.to_csv(os.path.join(D, "staple-retail-quarterly.csv"), index=False)

    snap = []
    for q, pq in (("2026Q3", "2025Q3"), ("2026Q2", "2025Q2"), ("2026Q1", "2025Q1"), ("2025Q4", "2024Q4")):
        r = g[g.quarter == q].iloc[0]
        b = g[g.quarter == pq]
        if b.empty or pd.isna(r.net_income_mn):
            continue
        b = b.iloc[0]
        rep = r.net_income_mn / b.net_income_mn - 1 if pd.notna(b.net_income_mn) and b.net_income_mn else None
        adjg = (r.adj_net_income_mn / b.adj_net_income_mn - 1
                if pd.notna(b.adj_net_income_mn) and b.adj_net_income_mn else None)
        snap.append({"quarter": q, "net_income_mn": r.net_income_mn, "base_ni_mn": b.net_income_mn,
                     "reported_yoy_%": None if rep is None else round(rep * 100, 1),
                     "adj_ni_mn": r.adj_net_income_mn, "adj_base_ni_mn": b.adj_net_income_mn,
                     "adjusted_yoy_%": None if adjg is None else round(adjg * 100, 1),
                     "one_off_mn": round(r.adj_aftertax_mn, 1), "base_one_off_mn": round(b.adj_aftertax_mn, 1)})
    s = pd.DataFrame(snap)
    s.to_csv(os.path.join(D, "staple-retail-snapshot.csv"), index=False)
    print(s.to_string(index=False))

    print("\n=== 单季序列（百万美元）===")
    print(g[["quarter", "companies", "companies_ni", "revenue_mn", "net_income_mn",
             "adj_aftertax_mn", "adj_net_income_mn"]].to_string(index=False))

    tot = g[g.quarter.isin(["2025Q4", "2026Q1", "2026Q2", "2026Q3"])]
    print(f"\nTTM 净利 {tot.net_income_mn.sum()/100:.1f} 亿美元；剔除后 {tot.adj_net_income_mn.sum()/100:.1f} 亿美元")
    p = pd.read_csv(os.path.join(D, "company-panel.csv"))
    sub = p[p.gics_sub_industry == SUB]
    print(f"TTM 营收 {tot.revenue_mn.sum()/100:.0f} 亿美元；子行业 PE {sub.mcap.sum()/sub.net_income_ttm.sum():.2f}"
          f"；市值 {sub.mcap.sum()/1e8:.0f} 亿美元")
    wc = sub[sub.symbol.isin(["WMT", "COST"])]
    print(f"WMT+COST 占市值 {wc.mcap.sum()/sub.mcap.sum()*100:.1f}%、占净利 {wc.net_income_ttm.sum()/sub.net_income_ttm.sum()*100:.1f}%；"
          f"其余三家 PE {wc.mcap.sum() if wc.empty else (sub.mcap.sum()-wc.mcap.sum())/(sub.net_income_ttm.sum()-wc.net_income_ttm.sum()):.2f}")


if __name__ == "__main__":
    main()
