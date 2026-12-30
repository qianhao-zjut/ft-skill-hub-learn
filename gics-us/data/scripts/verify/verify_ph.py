import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
hc = p[p.sector.str.contains("医疗")]
ph = hc[hc.gics_sub_industry == "Pharmaceuticals"]
ex = ph[ph.symbol != "LLY"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(ph.symbol))].drop_duplicates(["symbol", "quarter"])
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e9
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
checks = {
    "制药家数": (len(ph), 7),
    "制药市值(万亿)": (round(ph.mcap.sum() / 1e12, 2), 2.56),
    "制药 PE": (round(ph[ph.net_income_ttm.notna()].mcap.sum() / ph.net_income_ttm.sum(), 2), 40.94),
    "剔除LLY PE": (round(ex[ex.net_income_ttm.notna()].mcap.sum() / ex.net_income_ttm.sum(), 2), 36.84),
    "LLY占市值%": (round(ph[ph.symbol == "LLY"].mcap.sum() / ph.mcap.sum() * 100, 1), 49.7),
    "LLY占利润%": (round(ph[ph.symbol == "LLY"].net_income_ttm.sum() / ph.net_income_ttm.sum() * 100, 1), 44.5),
    "占医疗板块%": (round(ph.mcap.sum() / hc.mcap.sum() * 100, 1), 37.2),
    "营收同比%": (round((rev["2026Q3"].sum() / rev["2025Q3"].sum() - 1) * 100, 1), 10.4),
    "剔除LLY营收%": (round((rev.drop(index="LLY")["2026Q3"].sum() / rev.drop(index="LLY")["2025Q3"].sum() - 1) * 100, 1), 3.9),
    "LLY占收入增量%": (round((rev.loc["LLY", "2026Q3"] - rev.loc["LLY", "2025Q3"]) / (rev["2026Q3"].sum() - rev["2025Q3"].sum()) * 100, 0), 70),
    "Q3净利同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), -23.9),
    "剔除JNJ净利%": (round((ni.drop(index="JNJ")["2026Q3"].sum() / ni.drop(index="JNJ")["2025Q3"].sum() - 1) * 100, 1), -2.9),
    "JNJ 26Q3净利(亿)": (round(ni.loc["JNJ", "2026Q3"] * 10, 1), 2.1),
    "JNJ 25Q3净利(亿)": (round(ni.loc["JNJ", "2025Q3"] * 10, 1), 51.5),
    "MRK 26Q1(亿)": (round(ni.loc["MRK", "2026Q1"] * 10, 1), -42.4),
    "LLY 26Q3营收(亿)": (round(rev.loc["LLY", "2026Q3"] * 10, 1), 244.0),
    "LLY 26Q3净利(亿)": (round(ni.loc["LLY", "2026Q3"] * 10, 1), 64.5),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
print("\n礼来 non-GAAP PE:", round(1349.81 / 35.5, 1), "~", round(1349.81 / 36, 1))
