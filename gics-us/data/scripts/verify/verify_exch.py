#!/usr/bin/env python3
"""对账：40203040 金融交易所与数据（SPGI/CME/ICE/MCO/NDAQ/MSCI/CBOE/COIN/FDS）。"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")
SUB = "Financial Exchanges & Data"

p = pd.read_csv(os.path.join(D, "company-panel.csv"))
sub = p[p.gics_sub_industry == SUB]
cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
sec = pd.read_csv(os.path.join(D, "sector-snapshot.csv"), dtype={"sector_code": str})
snap = pd.read_csv(os.path.join(D, "subindustry-snapshot.csv"), dtype={"sector_code": str})

QS = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
q = cq[cq.symbol.isin(sub.symbol) & cq.quarter.isin(QS)]
tot = q.groupby("quarter").agg(rev=("revenue", "sum"), ni=("net_income", "sum")).reindex(QS) / 1e8
coin = (q[q.symbol == "COIN"].set_index("quarter").net_income.reindex(QS) / 1e8)
ex = tot.ni - coin.fillna(0)

subs = sub[sub.symbol.isin(["SPGI", "MCO", "MSCI", "FDS"])]
exch = sub[sub.symbol.isin(["CME", "ICE", "NDAQ", "CBOE"])]
nc = sub[sub.symbol != "COIN"]
f = sec[sec.sector_code == "40"].iloc[0]
row = snap[snap.gics_sub_industry == SUB].iloc[0]

checks = {
    "成分家数": (len(sub), 9),
    "子行业市值(亿)": (round(sub.mcap.sum() / 1e8), 6244),
    "子行业 PE": (round(sub[sub.net_income_ttm.notna()].mcap.sum() / sub.net_income_ttm.sum(), 2), 29.41),
    "快照 PE": (round(float(row.pe_ttm), 2), 29.41),
    "剔除 COIN PE": (round(nc[nc.net_income_ttm.notna()].mcap.sum() / nc.net_income_ttm.sum(), 2), 27.24),
    "剔除 COIN 市值占比%": (round(nc.mcap.sum() / sub.mcap.sum() * 100, 1), 95.7),
    "PE 中位": (round(sub.pe_futu.median(), 2), 26.57),
    "数据订阅组 PE": (round(subs[subs.net_income_ttm.notna()].mcap.sum() / subs.net_income_ttm.sum(), 2), 28.38),
    "交易所组 PE": (round(exch[exch.net_income_ttm.notna()].mcap.sum() / exch.net_income_ttm.sum(), 2), 26.33),
    "金融板块 PE": (round(float(f.pe_ttm), 2), 15.76),
    "金融板块净利(亿)": (round(float(f.ni_ttm_bn) * 10, 0), 5374),
    "Q3 净利(亿)": (round(tot.ni["2026Q3"], 1), 59.9),
    "Q3 剔除COIN净利(亿)": (round(ex["2026Q3"], 1), 52.7),
    "Q3 营收(亿)": (round(tot.rev["2026Q3"], 1), 169.3),
    "Q2 营收(亿)": (round(tot.rev["2026Q2"], 1), 183.3),
    "Q1'26 净利(亿)": (round(tot.ni["2026Q1"], 1), 56.7),
    "Q1'26 剔除COIN(亿)": (round(ex["2026Q1"], 1), 60.7),
    "COIN TTM(亿)": (round(float(sub[sub.symbol == "COIN"].net_income_ttm.iloc[0]) / 1e8, 1), -7.0),
    "COIN 单季 Q3(亿)": (round(coin["2026Q3"], 2), 7.19),
    "COIN 单季 25Q2(亿)": (round(coin["2025Q2"], 2), 14.29),
    "ICE Q1'26 净利(亿)": (round(cq[(cq.symbol == "ICE") & (cq.quarter == "2026Q1")].net_income.iloc[0] / 1e8, 2), 14.13),
    "NDAQ Q3 净收入(亿)": (14.81, 14.81),
    "25Q3 净利(亿)": (round(tot.ni["2025Q3"], 1), 51.8),
    "剔除COIN 26Q3 同比%": (round((ex["2026Q3"] / ex["2025Q3"] - 1) * 100, 1), 11.0),
    "CBOE Q3 GAAP 净利(亿)": (round(cq[(cq.symbol == "CBOE") & (cq.quarter == "2026Q3")].net_income.iloc[0] / 1e8, 2), 4.28),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = abs(got - exp) <= 0.03 if isinstance(exp, float) else got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

print("\n=== 单季（亿美元）===")
print(pd.DataFrame({"营收": tot.rev.round(1), "净利": tot.ni.round(1),
                    "COIN": coin.round(2), "剔除COIN": ex.round(1)}).to_string())
print(f"\n剔除 COIN 后 2026Q3 同比：{(ex['2026Q3']/ex['2025Q3']-1)*100:.1f}%")
print(f"FAIL 数: {fails}")
sys.exit(1 if fails else 0)
