import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
mt = p[p.sector.str.contains("原材料")]
mm = mt[mt.gics_sub_industry.isin(["Gold", "Copper", "Steel"])]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.sector.str.contains("原材料") & cq.quarter.isin(["2025Q3", "2026Q3"])].drop_duplicates(["symbol", "quarter"])
pv = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
tot = pv["2026Q3"].sum() - pv["2025Q3"].sum()
chem = pv.loc[[s for s in ["LYB", "DOW", "ALB"] if s in pv.index]]
checks = {
    "板块 PE": (round(mt[mt.net_income_ttm.notna()].mcap.sum() / mt.net_income_ttm.sum(), 2), 24.87),
    "板块 TTM(亿)": (round(mt.net_income_ttm.sum() / 1e8, 0), 435),
    "PE 中位": (round(mt.pe_futu.median(), 1), 19.1),
    "金属三段 PE": (round(mm[mm.net_income_ttm.notna()].mcap.sum() / mm.net_income_ttm.sum(), 2), 14.94),
    "金属三段占板块%": (round(mm.mcap.sum() / mt.mcap.sum() * 100, 1), 25.5),
    "板块增量(亿)": (round(tot * 10, 1), 41.0),
    "化工三家增量(亿)": (round((chem["2026Q3"].sum() - chem["2025Q3"].sum()) * 10, 1), 25.0),
    "LYB 占增量%": (round((pv.loc["LYB", "2026Q3"] - pv.loc["LYB", "2025Q3"]) / tot * 100, 1), 40.2),
    "黄金 PE": (round(mt[mt.symbol == "NEM"].pe_futu.iloc[0], 2), 12.61),
    "APD PE": (round(mt[mt.symbol == "APD"].pe_futu.iloc[0], 1), 123.9),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.1, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
sq = pd.read_csv(D + "sector-quarterly.csv")
e = sq[sq.sector.str.contains("原材料")].set_index("quarter")
print("Q3 净利同比 %.1f%% (文档 +44.3)" % ((e.loc["2026Q3", "net_income_bn"] / e.loc["2025Q3", "net_income_bn"] - 1) * 100))
print("Q3 营收同比 %.1f%% (文档 +11.4)" % ((e.loc["2026Q3", "revenue_bn"] / e.loc["2025Q3", "revenue_bn"] - 1) * 100))
print("Q1 净利/上年Q4 跳升 %.0f%% (文档 +206)" % ((e.loc["2026Q1", "net_income_bn"] / e.loc["2025Q4", "net_income_bn"] - 1) * 100))
