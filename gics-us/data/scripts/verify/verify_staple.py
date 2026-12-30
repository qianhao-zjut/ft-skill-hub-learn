#!/usr/bin/env python3
"""对账：301010 必需消费综合零售（WMT/COST/TGT/DG/DLTR）。

重点断言：五家加总、剔除一次性后的同比（+3.9%，第42轮COST真16周财季归位后）、两家占 91.8%/78.2%、
其余三家 15.65 倍、台账 7 行（id 37–43）。所有"剔除后"数字都必须能追到 one-off-items.csv。
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")
SUB = "Consumer Staples Merchandise Retail"

p = pd.read_csv(os.path.join(D, "company-panel.csv"))
sub = p[p.gics_sub_industry == SUB]
cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
sq = pd.read_csv(os.path.join(D, "staple-retail-quarterly.csv"))
sn = pd.read_csv(os.path.join(D, "staple-retail-snapshot.csv"))
oo = pd.read_csv(os.path.join(D, "one-off-items.csv"), dtype={"sector_code": str})
oo30 = oo[oo.sector_code == "30"]

wc = sub[sub.symbol.isin(["WMT", "COST"])]
rest = sub[~sub.symbol.isin(["WMT", "COST"])]


def q3(col, df=None):
    d = sn if df is None else df
    r = d[d.quarter == "2026Q3"]
    return float(r[col].iloc[0])


def ni(sym, quarter):
    r = cq[(cq.symbol == sym) & (cq.quarter == quarter)]
    return float(r.net_income.iloc[0]) / 1e6 if len(r) else None


checks = {
    "成分家数": (len(sub), 5),
    "子行业市值(亿)": (round(sub.mcap.sum() / 1e8), 15836),
    "子行业 PE": (round(sub[sub.net_income_ttm.notna()].mcap.sum() / sub.net_income_ttm.sum(), 2), 40.73),
    "PE 中位": (round(sub.pe_futu.median(), 2), 17.96),
    "WMT+COST 占市值%": (round(wc.mcap.sum() / sub.mcap.sum() * 100, 1), 91.8),
    "WMT+COST 占净利%": (round(wc.net_income_ttm.sum() / sub.net_income_ttm.sum() * 100, 1), 78.7),
    "其余三家 PE": (round(rest[rest.net_income_ttm.notna()].mcap.sum() / rest.net_income_ttm.sum(), 2), 15.65),
    "等权平均 PE": (round(sub.pe_futu.mean(), 2), 29.17),
    "Q3 净利(百万)": (round(q3("net_income_mn"), 1), 9714.0),
    "Q3 报告同比%": (round(q3("reported_yoy_%"), 1), -2.6),
    "Q3 剔除后净利(百万)": (round(q3("adj_net_income_mn", sq), 1), 9419.6),
    "Q3 剔除后同比%": (round(q3("adjusted_yoy_%"), 1), 3.9),
    "台账 301010 行数": (len(oo30), 7),
    "台账 id 连续 37-43": (oo30.id.min(), 37),
    "WMT 26Q3 净利(百万)": (round(ni("WMT", "2026Q3"), 1), 4945.0),
    "WMT 25Q3 净利(百万)": (round(ni("WMT", "2025Q3"), 1), 6143.0),
    "COST 26Q3 净利(百万)": (round(ni("COST", "2026Q3"), 1), 2998.0),
    "TGT 26Q3 净利(百万)": (round(ni("TGT", "2026Q3"), 1), 1211.0),
    "DLTR 24Q4 净利(百万)": (round(ni("DLTR", "2024Q4"), 1), -3695.9),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = abs(got - exp) <= 0.02 if isinstance(exp, float) else got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

# 沃尔玛单独剔除后（CSV 口径）
w26 = ni("WMT", "2026Q3") + 257.9
w25 = ni("WMT", "2025Q3") - 1547.6 + 520.8
got = round((w26 / w25 - 1) * 100, 1)
print(f"{'OK  ' if abs(got - 1.7) <= 0.1 else 'FAIL'} WMT 剔除后同比%: 实际 {got} / 文档 1.7")
fails += abs(got - 1.7) > 0.1

# 板块 30 剔除后（由 build_oneoffs 产出）
s = pd.read_csv(os.path.join(D, "one-off-summary.csv"), dtype={"sector_code": str})
r = s[s.sector_code == "30"].iloc[0]
print(f"{'OK  ' if abs(r['adjusted_yoy_%'] - 18.2) <= 0.1 else 'FAIL'} 板块30 剔除后同比%: 实际 {r['adjusted_yoy_%']} / 文档 18.2")
fails += abs(r["adjusted_yoy_%"] - 18.2) > 0.1

print(f"\n未量化行（剔除后同比是边界值）：{int(r['unquantified_rows'])} 行")
print(f"\n未通过项数: {fails}")
sys.exit(1 if fails else 0)
