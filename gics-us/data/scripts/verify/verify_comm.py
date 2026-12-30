#!/usr/bin/env python3
"""对账：452010 通信设备（CSCO/ANET/MSI/LITE/CIEN/FFIV）。

本篇核心断言：原始「78.07 倍」不成立——修正 Arista 两个 Q4 后为 61.74，
剔除 Lumentum 的 77.57 亿转股清偿损失（两条路径）后为 41.9–42.2。
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")
SUB = "Communications Equipment"
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

p = pd.read_csv(os.path.join(D, "company-panel.csv"))
sub = p[p.gics_sub_industry == SUB]
cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
q = cq[cq.symbol.isin(sub.symbol)]
rev = (q.groupby("quarter").revenue.sum() / 1e8).reindex(QS)
ni = (q.groupby("quarter").net_income.sum() / 1e8).reindex(QS)
lite = (q[q.symbol == "LITE"].set_index("quarter").net_income.reindex(QS) / 1e8).fillna(0)
nc = sub[sub.symbol != "LITE"]
sec = pd.read_csv(os.path.join(D, "sector-snapshot.csv"), dtype={"sector_code": str})
r45 = sec[sec.sector_code == "45"].iloc[0]

checks = {
    "成分家数": (len(sub), 6),
    "子行业市值(亿)": (round(sub.mcap.sum() / 1e8), 10365),
    "加权 PE": (round(sub[sub.net_income_ttm.notna()].mcap.sum() / sub.net_income_ttm.sum(), 2), 61.74),
    "剔除 LITE PE": (round(nc[nc.net_income_ttm.notna()].mcap.sum() / nc.net_income_ttm.sum(), 2), 41.90),
    "TTM 净利(亿)": (round(sub.net_income_ttm.sum() / 1e8, 1), 167.9),
    "TTM 营收(亿)": (round(sub.revenue_ttm.sum() / 1e8, 0), 1051),
    "PE 中位": (round(sub.pe_futu.median(), 2), 40.85),
    "CSCO+ANET 占市值%": (round(sub[sub.symbol.isin(["CSCO", "ANET"])].mcap.sum() / sub.mcap.sum() * 100, 1), 79.3),
    "CSCO+ANET 占净利%": (round(sub[sub.symbol.isin(["CSCO", "ANET"])].net_income_ttm.sum() / sub.net_income_ttm.sum() * 100, 1), 117.4),
    "其余三家占市值%": (round(sub[~sub.symbol.isin(["CSCO", "ANET", "MSI"])].mcap.sum() / sub.mcap.sum() * 100, 1), 11.7),
    "ANET 净利 TTM(亿)": (round(sub[sub.symbol == "ANET"].net_income_ttm.iloc[0] / 1e8, 1), 47.5),
    "ANET 2024Q4(亿)": (round(cq[(cq.symbol == "ANET") & (cq.quarter == "2024Q4")].net_income.iloc[0] / 1e8, 2), 8.01),
    "ANET 2025Q4(亿)": (round(cq[(cq.symbol == "ANET") & (cq.quarter == "2025Q4")].net_income.iloc[0] / 1e8, 2), 9.55),
    "LITE TTM(亿)": (round(sub[sub.symbol == "LITE"].net_income_ttm.iloc[0] / 1e8, 1), -65.8),
    "LITE 2026Q2(亿)": (round(cq[(cq.symbol == "LITE") & (cq.quarter == "2026Q2")].net_income.iloc[0] / 1e8, 1), -71.6),
    "LITE 2026Q2 营收(亿)": (round(cq[(cq.symbol == "LITE") & (cq.quarter == "2026Q2")].revenue.iloc[0] / 1e8, 2), 10.10),
    "Q3 营收(亿)": (round(rev["2026Q3"], 1), 295.3),
    "Q3 营收同比%": (round((rev["2026Q3"] / rev["2025Q3"] - 1) * 100, 1), 29.0),
    "Q3 营收环比%": (round((rev["2026Q3"] / rev["2026Q2"] - 1) * 100, 1), 9.5),
    "Q3 净利(亿)": (round(ni["2026Q3"], 1), 73.8),
    "Q3 净利同比%": (round((ni["2026Q3"] / ni["2025Q3"] - 1) * 100, 1), 64.5),
    "Q3 剔 LITE 同比%": (round(((ni["2026Q3"] - lite["2026Q3"]) / (ni["2025Q3"] - lite["2025Q3"]) - 1) * 100, 1), 56.6),
    "24Q4 净利(亿)": (round(ni["2024Q4"], 1), 39.9),
    "24Q4 剔 LITE(亿)": (round(ni["2024Q4"] - lite["2024Q4"], 1), 40.5),
    "25Q4 净利(亿)": (round(ni["2025Q4"], 1), 51.9),
    "板块45 PE": (round(float(r45.pe_ttm), 2), 25.15),
    "LITE 加回后 PE": (round((sub.mcap.sum() / 1e8) / ((sub.net_income_ttm.sum() + 7756.6e6) / 1e8), 1), 42.2),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = abs(got - exp) <= 0.02 if isinstance(exp, float) else got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

print("\n=== 单季（亿美元）===")
print(pd.DataFrame({"营收": rev.round(1), "净利": ni.round(1), "LITE": lite.round(2),
                    "剔LITE": (ni - lite).round(1)}).to_string())
print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
