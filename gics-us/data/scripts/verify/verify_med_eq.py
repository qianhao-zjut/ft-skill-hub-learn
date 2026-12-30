"""第 37 轮专项对账：351010 医疗设备与耗材（含合并子行业 16+3=19 家）及 10-Q 核实一次性项目。FAIL 退出码 1。

10-Q 原文外部核实常量（见 data/sources.md 第九节 URL）：
- MDT 10-Q（2026-10-30 期，filed 2026-12-02）：'Gain on MiniMed separation' = 1,983 百万美元 = 19.83 亿美元（营业利润内一次性收益）。
- ISRG 10-Q（2026-09-30 期，filed 2026-10-21）：'Antitrust class action litigation settlement' = 450.0 百万美元 = 4.50 亿美元（营业费用）。
- ABT 10-Q（2026-09-30 期，filed 2026-11-04）：2026-03-23 完成收购 Exact Sciences 约 20.6 billion 美元（含 20.0 billion 长期债融资）。
"""
import sys
import numpy as np
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
q = pd.read_csv(D + "company-quarterly.csv")
ss = pd.read_csv(D + "subindustry-snapshot.csv")

eq = p[p.gics_sub_industry == "Health Care Equipment"]
su = p[p.gics_sub_industry == "Health Care Supplies"]
both19 = pd.concat([eq, su])

MDT_GAIN = 19.83e8
ISRG_LIT = 4.50e8
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
checks = []


def add(name, got, exp, tol=0.02):
    checks.append((name, got, exp, tol))


def qsum(symbols, col, quarter):
    return q[(q.symbol.isin(symbols)) & (q.quarter == quarter)][col].sum()


eq_ni8 = [round(qsum(eq.symbol, "net_income", k) / 1e8, 1) for k in QS]
eq_rev8 = [round(qsum(eq.symbol, "revenue", k) / 1e8, 1) for k in QS]
exp_ni8 = [145.4, 68.8, 79.0, 79.8, 66.1, 71.4, 82.2, 91.1]
exp_rev8 = [553.7, 533.1, 557.7, 570.1, 603.6, 580.7, 614.4, 617.6]
for k, g, e in zip(QS, eq_ni8, exp_ni8):
    add(f"EQ16 {k} 净利(亿)", g, e, 0.05)
for k, g, e in zip(QS, eq_rev8, exp_rev8):
    add(f"EQ16 {k} 营收(亿)", g, e, 0.05)

add("EQ16 家数", len(eq), 16, 0)
add("EQ16 市值(亿)", round(eq.mcap.sum() / 1e8, 1), 9997.4, 0.2)
add("EQ16 TTM 净利(亿)", round(eq.net_income_ttm.sum() / 1e8, 2), 310.75, 0.02)
add("EQ16 整体 PE", round(eq.mcap.sum() / eq.net_income_ttm.sum(), 2), 32.17, 0.01)
add("EQ16 子行业快照 PE 一致", round(ss[ss.gics_sub_industry == "Health Care Equipment"].pe_ttm.iloc[0], 2), 32.17, 0.01)
add("EQ16 亏损家数(BAX)", int((eq.net_income_ttm < 0).sum()), 1, 0)

eq_rev_yoy = (qsum(eq.symbol, "revenue", "2026Q3") / qsum(eq.symbol, "revenue", "2025Q3") - 1) * 100
eq_ni_yoy = (qsum(eq.symbol, "net_income", "2026Q3") / qsum(eq.symbol, "net_income", "2025Q3") - 1) * 100
add("EQ16 Q3 营收同比%", round(eq_rev_yoy, 2), 8.33, 0.01)
add("EQ16 Q3 净利同比%", round(eq_ni_yoy, 2), 14.09, 0.01)

ex_mdt = [s for s in eq.symbol if s != "MDT"]
ex_mdt_yoy = (qsum(ex_mdt, "net_income", "2026Q3") / qsum(ex_mdt, "net_income", "2025Q3") - 1) * 100
add("剔除 MDT 后 15 家 Q3 净利同比%", round(ex_mdt_yoy, 2), -4.58, 0.01)
add("剔除 MDT 后 15 家 PE", round(eq[eq.symbol != "MDT"].mcap.sum() / eq[eq.symbol != "MDT"].net_income_ttm.sum(), 2), 36.21, 0.01)

# MDT 10-Q 一次性与营业利润
mdt = eq[eq.symbol == "MDT"].iloc[0]
add("MDT TTM 净利(亿)", round(mdt.net_income_ttm / 1e8, 2), 66.59, 0.01)
add("MDT 表观 PE", round(mdt.mcap / mdt.net_income_ttm, 2), 17.36, 0.01)
add("MDT 扣税前 MiniMed 收益分母 PE 下限", round(mdt.mcap / (mdt.net_income_ttm - MDT_GAIN), 2), 24.72, 0.01)
mdt_oi25 = qsum(["MDT"], "operating_income", "2025Q3") / 1e8
mdt_oi26 = qsum(["MDT"], "operating_income", "2026Q3") / 1e8
add("MDT Q3 表观 OI 同比%", round((mdt_oi26 / mdt_oi25 - 1) * 100, 2), 97.7, 0.05)
add("MDT Q3 剔除税前分拆收益后 OI 同比%", round(((mdt_oi26 - 19.83) / mdt_oi25 - 1) * 100, 2), -19.93, 0.02)

# EQ16 分母剔除税前 MiniMed 收益的 PE（未扣税盾，保守下限）
add("EQ16 剔除税前 MiniMed 收益后 PE 下限", round(eq.mcap.sum() / (eq.net_income_ttm.sum() - MDT_GAIN), 2), 34.36, 0.01)

# ISRG 10-Q 诉讼和解与毛利率
isrg_oi25 = qsum(["ISRG"], "operating_income", "2025Q3") / 1e8
isrg_oi26 = qsum(["ISRG"], "operating_income", "2026Q3") / 1e8
isrg_rev25 = qsum(["ISRG"], "revenue", "2025Q3") / 1e8
isrg_rev26 = qsum(["ISRG"], "revenue", "2026Q3") / 1e8
add("ISRG Q3 营收同比%", round((isrg_rev26 / isrg_rev25 - 1) * 100, 2), 21.70, 0.01)
add("ISRG Q3 表观 OI 同比%", round((isrg_oi26 / isrg_oi25 - 1) * 100, 2), -22.00, 0.01)
add("ISRG Q3 剔除税前诉讼和解后 OI 同比%", round(((isrg_oi26 + 4.50) / isrg_oi25 - 1) * 100, 2), 37.24, 0.01)
isrg = eq[eq.symbol == "ISRG"].iloc[0]
add("ISRG 自算 PE", round(isrg.mcap / isrg.net_income_ttm, 2), 51.38, 0.01)

# ABT 10-Q Exact Sciences 收购后费用
abt_rev25 = qsum(["ABT"], "revenue", "2025Q3") / 1e8
abt_rev26 = qsum(["ABT"], "revenue", "2026Q3") / 1e8
abt_oi25 = qsum(["ABT"], "operating_income", "2025Q3") / 1e8
abt_oi26 = qsum(["ABT"], "operating_income", "2026Q3") / 1e8
add("ABT Q3 营收同比%", round((abt_rev26 / abt_rev25 - 1) * 100, 2), 14.46, 0.02)
add("ABT Q3 OI 同比%", round((abt_oi26 / abt_oi25 - 1) * 100, 2), -33.98, 0.01)
abt = eq[eq.symbol == "ABT"].iloc[0]
add("ABT Q3 净利(25Q3/26Q3 亿)", f"{abt.ni_25q3/1e8:.2f}->{abt.ni_26q3/1e8:.2f}", "16.44->9.20", 0)
add("ABT 自算 PE", round(abt.mcap / abt.net_income_ttm, 2), 39.80, 0.01)

add("EQ16 前四市值占比%", round(eq.sort_values("mcap", ascending=False).head(4).mcap.sum() / eq.mcap.sum() * 100, 2), 56.86, 0.01)
add("EQ16 占医疗板块市值%", round(eq.mcap.sum() / 6870.238208e9 * 100, 2), 14.55, 0.01)

add("SU3 家数", len(su), 3, 0)
add("SU3 市值(亿)", round(su.mcap.sum() / 1e8, 1), 481.6, 0.1)
add("SU3 整体 PE", round(su.mcap.sum() / su.net_income_ttm.sum(), 2), 27.88, 0.01)
add("SU3 Q3 净利同比%", round((su.ni_26q3.sum() / su.ni_25q3.sum() - 1) * 100, 2), 63.48, 0.01)
add("SU3 剔除 ALGN 后 PE", round(su[su.symbol != "ALGN"].mcap.sum() / su[su.symbol != "ALGN"].net_income_ttm.sum(), 2), 30.58, 0.01)
add("EQ+SU 19 家整体 PE", round(both19.mcap.sum() / both19.net_income_ttm.sum(), 2), 31.95, 0.01)
add("EQ+SU 19 家市值(亿)", round(both19.mcap.sum() / 1e8, 1), 10479.0, 0.5)

n_fail = n_ok = 0
for name, got, exp, tol in checks:
    ok = got == exp if (isinstance(got, str) or tol == 0) else abs(float(got) - float(exp)) <= tol
    if ok:
        n_ok += 1
        print(f"OK  {name}: 实际 {got} / 文档 {exp}")
    else:
        n_fail += 1
        print(f"FAIL {name}: 实际 {got} / 文档 {exp}")
print(f"汇总 OK={n_ok} FAIL={n_fail}")
sys.exit(1 if n_fail else 0)
