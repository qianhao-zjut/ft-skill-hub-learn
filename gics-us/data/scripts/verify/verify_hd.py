import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
cd = p[p.sector.str.contains("可选消费")]
g = cd[cd.gics_sub_industry.isin(["Homebuilding", "Household Appliances", "Homefurnishings",
                                 "Leisure Products", "Consumer Electronics"])]
hb = g[g.gics_sub_industry == "Homebuilding"]
nh = g[g.gics_sub_industry != "Homebuilding"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(g.symbol))].drop_duplicates(["symbol", "quarter"])
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
qi = q.groupby("quarter").net_income.sum() / 1e8
s = cq[cq.sector.str.contains("可选消费")].drop_duplicates(["symbol", "quarter"])
checks = {
    "7家家数": (len(g), 7),
    "7家市值(亿)": (round(g.mcap.sum() / 1e8, 0), 1887),
    "7家 PE": (round(g[g.net_income_ttm.notna()].mcap.sum() / g.net_income_ttm.sum(), 2), 17.81),
    "7家TTM净利(亿)": (round(g.net_income_ttm.sum() / 1e8, 0), 109),
    "占可选消费%": (round(g.mcap.sum() / cd.mcap.sum() * 100, 1), 2.7),
    "建商家数": (len(hb), 4),
    "建商市值(亿)": (round(hb.mcap.sum() / 1e8, 0), 840),
    "建商 PE": (round(hb[hb.net_income_ttm.notna()].mcap.sum() / hb.net_income_ttm.sum(), 2), 12.39),
    "建商占子行业%": (round(hb.mcap.sum() / g.mcap.sum() * 100, 1), 44.5),
    "建商Q3同比%": (round((ni[ni.index.isin(hb.symbol)]["2026Q3"].sum() / ni[ni.index.isin(hb.symbol)]["2025Q3"].sum() - 1) * 100, 1), -27.8),
    "非房Q3同比%": (round((ni[ni.index.isin(nh.symbol)]["2026Q3"].sum() / ni[ni.index.isin(nh.symbol)]["2025Q3"].sum() - 1) * 100, 1), 54.8),
    "7家Q3同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), -6.9),
    "LEN Q3同比%": (round((ni.loc["LEN", "2026Q3"] / ni.loc["LEN", "2025Q3"] - 1) * 100, 0), -52),
    "SN Q3同比%": (round((ni.loc["SN", "2026Q3"] / ni.loc["SN", "2025Q3"] - 1) * 100, 0), 79),
    "板块26Q3净利(亿)": (round(s[s.quarter == "2026Q3"].net_income.sum() / 1e8, 0), 604),
    "252010占板块Q3%": (round(q[q.quarter == "2026Q3"].net_income.sum() / s[s.quarter == "2026Q3"].net_income.sum() * 100, 1), 5.0),
    "25Q3净利(亿)": (round(qi["2025Q3"], 0), 32),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
print("\n单季序列(亿):", {k: round(v) for k, v in qi.items()})
