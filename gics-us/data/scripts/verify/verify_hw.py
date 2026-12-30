import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
it = p[p.sector.str.contains("信息技术")]
h = it[it.gics_sub_industry.str.contains("Technology Hardware", na=False)]
aapl = h[h.symbol == "AAPL"]
ex = h[h.symbol != "AAPL"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(h.symbol))].drop_duplicates(["symbol", "quarter"])
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e9
qi = q.groupby("quarter").net_income.sum() / 1e8
delta = ni["2026Q3"].sum() - ni["2025Q3"].sum()
checks = {
    "家数": (len(h), 10),
    "市值(亿)": (round(h.mcap.sum() / 1e8, 0), 58324),
    "PE": (round(h[h.net_income_ttm.notna()].mcap.sum() / h.net_income_ttm.sum(), 2), 30.08),
    "TTM净利(亿)": (round(h.net_income_ttm.sum() / 1e8, 0), 1939),
    "占IT%": (round(h.mcap.sum() / it.mcap.sum() * 100, 1), 25.4),
    "AAPL占市值%": (round(aapl.mcap.sum() / h.mcap.sum() * 100, 1), 86.1),
    "AAPL占利润%": (round(aapl.net_income_ttm.sum() / h.net_income_ttm.sum() * 100, 1), 68.2),
    "AAPL PE": (round(aapl.mcap.iloc[0] / aapl.net_income_ttm.iloc[0], 2), 38.49),
    "剔除AAPL PE": (round(ex[ex.net_income_ttm.notna()].mcap.sum() / ex.net_income_ttm.sum(), 2), 13.11),
    "AAPL/其余倍数": (round(aapl.mcap.sum() / ex.mcap.sum(), 1), 6.2),
    "Q3净利同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), 63.1),
    "AAPL增量%": (round((ni.loc["AAPL", "2026Q3"] - ni.loc["AAPL", "2025Q3"]) / delta * 100, 0), 16),
    "非AAPL增量%": (round((delta - (ni.loc["AAPL", "2026Q3"] - ni.loc["AAPL", "2025Q3"])) / delta * 100, 0), 84),
    "非AAPL Q3 25(亿)": (round((qi["2025Q3"] - ni.loc["AAPL", "2025Q3"] * 10), 0), 49),
    "非AAPL Q3 26(亿)": (round((qi["2026Q3"] - ni.loc["AAPL", "2026Q3"] * 10), 0), 221),
    "DELL 营收同比%": (round((rev.loc["DELL", "2026Q3"] / rev.loc["DELL", "2025Q3"] - 1) * 100, 0), 103),
    "DELL 净利同比%": (round((ni.loc["DELL", "2026Q3"] / ni.loc["DELL", "2025Q3"] - 1) * 100, 0), 266),
    "SNDK 营收同比%": (round((rev.loc["SNDK", "2026Q3"] / rev.loc["SNDK", "2025Q3"] - 1) * 100, 0), 378),
    "SNDK PE": (round(h[h.symbol == "SNDK"].mcap.iloc[0] / h[h.symbol == "SNDK"].net_income_ttm.iloc[0], 2), 5.57),
    "SMCI 营收同比%": (round((rev.loc["SMCI", "2026Q3"] / rev.loc["SMCI", "2025Q3"] - 1) * 100, 0), 298),
    "25Q1 单季(亿)": (round(qi["2025Q1"], 0), 245),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
