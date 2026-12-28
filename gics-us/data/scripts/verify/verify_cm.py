import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
fi = p[p.sector.str.contains("金融")]
cm = fi[fi.gics_sub_industry.isin(["Asset Management & Custody Banks", "Investment Banking & Brokerage",
                                   "Financial Exchanges & Data", "Diversified Capital Markets"])]
ib = cm[cm.gics_sub_industry == "Investment Banking & Brokerage"]
am = cm[cm.gics_sub_industry == "Asset Management & Custody Banks"]
ex_ = cm[cm.gics_sub_industry == "Financial Exchanges & Data"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(cm.symbol))].drop_duplicates(["symbol", "quarter"])
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
qi = q.groupby("quarter").net_income.sum() / 1e8
noapo = ni.drop(index="APO")
checks = {
    "家数": (len(cm), 27),
    "市值(亿)": (round(cm.mcap.sum() / 1e8, 0), 21342),
    "PE": (round(cm.mcap.sum() / cm.net_income_ttm.sum(), 2), 19.46),
    "TTM净利(亿)": (round(cm.net_income_ttm.sum() / 1e8, 0), 1097),
    "占金融%": (round(cm.mcap.sum() / fi.mcap.sum() * 100, 1), 25.2),
    "投行 PE": (round(ib.mcap.sum() / ib.net_income_ttm.sum(), 2), 14.88),
    "投行 市值占比%": (round(ib.mcap.sum() / cm.mcap.sum() * 100, 1), 37.5),
    "投行 利润占比%": (round(ib.net_income_ttm.sum() / cm.net_income_ttm.sum() * 100, 1), 49.1),
    "资管 PE": (round(am.mcap.sum() / am.net_income_ttm.sum(), 2), 20.52),
    "资管 利润占比%": (round(am.net_income_ttm.sum() / cm.net_income_ttm.sum() * 100, 1), 31.5),
    "交易所 PE": (round(ex_.mcap.sum() / ex_.net_income_ttm.sum(), 2), 29.32),
    "交易所 利润占比%": (round(ex_.net_income_ttm.sum() / cm.net_income_ttm.sum() * 100, 1), 19.4),
    "Q3 同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), 6.7),
    "剔除 APO 同比%": (round((noapo["2026Q3"].sum() / noapo["2025Q3"].sum() - 1) * 100, 1), 17.7),
    "APO 26Q3(亿)": (round(ni.loc["APO", "2026Q3"] * 10, 1), -10.6),
    "APO 25Q3(亿)": (round(ni.loc["APO", "2025Q3"] * 10, 1), 17.4),
    "GS Q3 同比%": (round((ni.loc["GS", "2026Q3"] / ni.loc["GS", "2025Q3"] - 1) * 100, 0), 29),
    "26Q2 单季(亿)": (round(qi["2026Q2"], 0), 338),
    "25Q4 单季(亿)": (round(qi["2025Q4"], 0), 164),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
print("\nANI 替换测算:", round((ni["2026Q3"].sum() + 1.06 + 1.293) / ni["2025Q3"].sum() * 100 - 100, 1), "%")
