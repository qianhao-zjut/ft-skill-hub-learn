import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
e = p[p.sector.str.contains("能源")]
sv = e[e.gics_sub_industry == "Oil & Gas Equipment & Services"]
mid = e[e.gics_sub_industry == "Oil & Gas Storage & Transportation"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(sv.symbol) | set(mid.symbol))].drop_duplicates(["symbol", "quarter"])
qi = q.groupby("quarter").net_income.sum() / 1e8
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
t = pd.concat([ni["2025Q3"].rename("a"), ni["2026Q3"].rename("b")], axis=1).dropna()
svt = t[t.index.isin(sv.symbol)]
midt = t[t.index.isin(mid.symbol)]
checks = {
    "油服家数": (len(sv), 3),
    "油服市值(亿)": (round(sv.mcap.sum() / 1e8, 0), 1435),
    "油服 PE": (round(sv[sv.net_income_ttm.notna()].mcap.sum() / sv.net_income_ttm.sum(), 2), 17.95),
    "中游家数": (len(mid), 5),
    "中游市值(亿)": (round(mid.mcap.sum() / 1e8, 0), 3614),
    "中游 PE": (round(mid[mid.net_income_ttm.notna()].mcap.sum() / mid.net_income_ttm.sum(), 2), 22.19),
    "合计市值(亿)": (round((sv.mcap.sum() + mid.mcap.sum()) / 1e8, 0), 5049),
    "占能源%": (round((sv.mcap.sum() + mid.mcap.sum()) / e.mcap.sum() * 100, 1), 21.5),
    "油服 Q3 同比%": (round((svt.b.sum() / svt.a.sum() - 1) * 100, 1), 14.6),
    "中游 Q3 同比%": (round((midt.b.sum() / midt.a.sum() - 1) * 100, 1), 24.1),
    "中游配对数": (len(midt), 5),
    "26Q3 合计(亿)": (round(qi["2026Q3"], 0), 62),
    "25Q3 合计(亿)": (round(qi["2025Q3"], 0), 51),
    "24Q4 合计(亿)": (round(qi["2024Q4"], 0), 63),
    "26Q2 合计(亿)": (round(qi["2026Q2"], 0), 85),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
print("\n8 家单季(亿):", {k: round(v) for k, v in qi.items()})
en = cq[cq.sector.str.contains("能源")].drop_duplicates(["symbol", "quarter"])
eqi = en.groupby("quarter").net_income.sum() / 1e8
print("能源板块 25Q3→26Q3:", round(eqi["2025Q3"]), "→", round(eqi["2026Q3"]), round(eqi["2026Q3"] / eqi["2025Q3"], 1), "倍")
print("油服利润占比%", round(sv.net_income_ttm.sum() / e.net_income_ttm.sum() * 100, 1),
      "中游利润占比%", round(mid.net_income_ttm.sum() / e.net_income_ttm.sum() * 100, 1))
