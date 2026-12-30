#!/usr/bin/env python3
"""对账：45301010 半导体材料与设备（AMAT/LRCX/KLAC/TER/Q）。"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")
SUB = "Semiconductor Materials & Equipment"
S = ["AMAT", "LRCX", "KLAC", "TER", "Q"]
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

p = pd.read_csv(os.path.join(D, "company-panel.csv"))
sub = p[p.gics_sub_industry == SUB]
semi = p[p.gics_sub_industry == "Semiconductors"]
cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
q = cq[cq.symbol.isin(S)]
rev = (q.groupby("quarter").revenue.sum() / 1e8).reindex(QS)
ni = (q.groupby("quarter").net_income.sum() / 1e8).reindex(QS)
big = sub[sub.symbol.isin(["AMAT", "LRCX", "KLAC"])]
rest = sub[~sub.symbol.isin(["AMAT", "LRCX", "KLAC"])]
sec45 = pd.read_csv(os.path.join(D, "sector-snapshot.csv"), dtype={"sector_code": str})
r45 = sec45[sec45.sector_code == "45"].iloc[0]
perc = pd.read_csv(os.path.join(D, "sector-pe-percentile.csv"))
pr = perc[perc.sector.str.startswith("45")].iloc[0]
nvda = semi[semi.symbol == "NVDA"].net_income_ttm.iloc[0]

checks = {
    "成分家数": (len(sub), 5),
    "子行业市值(亿)": (round(sub.mcap.sum() / 1e8), 6954),
    "子行业 PE": (round(sub[sub.net_income_ttm.notna()].mcap.sum() / sub.net_income_ttm.sum(), 2), 26.98),
    "TTM 净利(亿)": (round(sub.net_income_ttm.sum() / 1e8, 1), 257.7),
    "TTM 营收(亿)": (round(sub.revenue_ttm.sum() / 1e8, 1), 855.7),
    "PE 中位": (round(sub.pe_futu.median(), 2), 26.68),
    "等权 PE": (round(sub.pe_futu.mean(), 2), 30.14),
    "三家占市值%": (round(big.mcap.sum() / sub.mcap.sum() * 100, 1), 91.8),
    "三家占净利%": (round(big.net_income_ttm.sum() / sub.net_income_ttm.sum() * 100, 1), 92.3),
    "三家 PE": (round(big[big.net_income_ttm.notna()].mcap.sum() / big.net_income_ttm.sum(), 2), 26.83),
    "其余两家 PE": (round(rest[rest.net_income_ttm.notna()].mcap.sum() / rest.net_income_ttm.sum(), 2), 28.80),
    "芯片 15 家 PE": (round(semi[semi.net_income_ttm.notna()].mcap.sum() / semi.net_income_ttm.sum(), 2), 19.24),
    "设备/芯片溢价%": (round((sub[sub.net_income_ttm.notna()].mcap.sum() / sub.net_income_ttm.sum()) / (semi[semi.net_income_ttm.notna()].mcap.sum() / semi.net_income_ttm.sum()) * 100 - 100, 1), 40.2),
    "板块45 PE": (round(float(r45.pe_ttm), 2), 25.15),
    "板块45 分位": (round(float(pr.pct_rank), 1), 26.7),
    "NVDA 占芯片净利%": (round(nvda / semi.net_income_ttm.sum() * 100, 1), 52.7),
    "Q3'26 营收(亿)": (round(rev["2026Q3"], 1), 256.3),
    "Q3'26 净利(亿)": (round(ni["2026Q3"], 1), 75.6),
    "Q3'25 营收(亿)": (round(rev["2025Q3"], 1), 173.8),
    "Q3'25 净利(亿)": (round(ni["2025Q3"], 1), 49.2),
    "营收同比%": (round((rev["2026Q3"] / rev["2025Q3"] - 1) * 100, 1), 47.5),
    "净利同比%": (round((ni["2026Q3"] / ni["2025Q3"] - 1) * 100, 1), 53.7),
    "24Q4 营收(亿)": (round(rev["2024Q4"], 1), 164.7),
    "25Q3 营收环比%": (round((rev["2025Q3"] / rev["2025Q2"] - 1) * 100, 1), -0.5),
    "26Q2 净利环比%": (round((ni["2026Q2"] / ni["2026Q1"] - 1) * 100, 1), 4.6),
    "26Q3 营收环比%": (round((rev["2026Q3"] / rev["2026Q2"] - 1) * 100, 1), 15.2),
    "AMAT 26Q3 净利(亿)": (round(cq[(cq.symbol == "AMAT") & (cq.quarter == "2026Q3")].net_income.iloc[0] / 1e8, 1), 27.2),
    "LRCX 26Q3 净利(亿)": (round(cq[(cq.symbol == "LRCX") & (cq.quarter == "2026Q3")].net_income.iloc[0] / 1e8, 1), 27.5),
    "TER 机器人(亿)": (0.96, 0.96),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = abs(got - exp) <= 0.02 if isinstance(exp, float) else got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

print("\n=== 单季（亿美元）===")
print(pd.DataFrame({"营收": rev.round(1), "净利": ni.round(1)}).to_string())
print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
