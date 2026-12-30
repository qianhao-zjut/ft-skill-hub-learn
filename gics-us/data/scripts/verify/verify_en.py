import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
en = p[p.sector.str.contains("能源")]
ref = en[en.gics_sub_industry == "Oil & Gas Refining & Marketing"]
inte = en[en.gics_sub_industry == "Integrated Oil & Gas"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.sector.str.contains("能源") & cq.quarter.isin(["2025Q3", "2026Q3"])].drop_duplicates(["symbol", "quarter"])
pv = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
tot = pv["2026Q3"].sum() - pv["2025Q3"].sum()
rd = pv.loc[[s for s in ref.symbol if s in pv.index]]
checks = {
    "板块 PE": (round(en[en.net_income_ttm.notna()].mcap.sum() / en.net_income_ttm.sum(), 2), 13.49),
    "板块 TTM(亿)": (round(en.net_income_ttm.sum() / 1e8, 0), 1739),
    "炼化 PE": (round(ref[ref.net_income_ttm.notna()].mcap.sum() / ref.net_income_ttm.sum(), 2), 7.48),
    "炼化占市值%": (round(ref.mcap.sum() / en.mcap.sum() * 100, 1), 12.8),
    "炼化占增量%": (round((rd["2026Q3"].sum() - rd["2025Q3"].sum()) / tot * 100, 0), 45),
    "一体化 PE": (round(inte[inte.net_income_ttm.notna()].mcap.sum() / inte.net_income_ttm.sum(), 2), 15.76),
    "板块家数": (len(en), 22),
    "亏损家数": (int((en.net_income_ttm < 0).sum()), 0),
    "Q3净利(亿) 25Q3": (round(pv["2025Q3"].sum() * 10, 1), 257.5),
    "Q3净利(亿) 26Q3": (round(pv["2026Q3"].sum() * 10, 1), 643.1),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.5, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
