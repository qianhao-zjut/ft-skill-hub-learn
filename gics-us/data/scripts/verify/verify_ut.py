import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
ut = p[p.sector.str.contains("公用事业")]
el = ut[ut.gics_sub_industry == "Electric Utilities"]
u = pd.read_csv(D + "utilities-quarterly.csv")
cq = pd.read_csv(D + "company-quarterly.csv")

a = cq[(cq.sector.str.contains("公用事业")) & (cq.quarter == "2025Q1")].drop_duplicates("symbol").set_index("symbol").net_income
b = cq[(cq.sector.str.contains("公用事业")) & (cq.quarter == "2026Q1")].drop_duplicates("symbol").set_index("symbol").net_income
pair = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
q3 = u[u.quarter.isin(["2025Q3", "2026Q3"])].pivot(index="symbol", columns="quarter", values="net_income").dropna()
delta3 = (q3["2026Q3"] - q3["2025Q3"]).sort_values(ascending=False)

checks = {
    "板块 PE": (round(ut[ut.net_income_ttm.notna()].mcap.sum() / ut.net_income_ttm.sum(), 2), 18.53),
    "板块家数": (len(ut), 30),
    "TTM净利(亿)": (round(ut.net_income_ttm.sum() / 1e8, 0), 747),
    "551010 家数": (len(el), 15),
    "551010 市值(亿)": (round(el.mcap.sum() / 1e8, 0), 7435),
    "551010 PE": (round(el[el.net_income_ttm.notna()].mcap.sum() / el.net_income_ttm.sum(), 2), 18.67),
    "551010 占板块%": (round(el.mcap.sum() / ut.mcap.sum() * 100, 1), 53.8),
    "2026Q1 同比%": (round((pair.b.sum() / pair.a.sum() - 1) * 100, 1), 23.7),
    "Q3 配对家数": (len(q3), 30),
    "Q3 同比%": (round((q3["2026Q3"].sum() / q3["2025Q3"].sum() - 1) * 100, 1), 33.8),
    "VST Q3 同比%": (round((q3.loc["VST", "2026Q3"] / q3.loc["VST", "2025Q3"] - 1) * 100, 0), 75),
    "XEL Q3 同比%": (round((q3.loc["XEL", "2026Q3"] / q3.loc["XEL", "2025Q3"] - 1) * 100, 0), 83),
    "三家占 Q3 增量%": (round(delta3[["VST", "XEL", "NRG"]].sum() / delta3.sum() * 100, 0), 20),
    "NEE 占 Q3 增量%": (round(delta3["NEE"] / delta3.sum() * 100, 0), 36),
    "CEG Q3 同比%": (round((q3.loc["CEG", "2026Q3"] / q3.loc["CEG", "2025Q3"] - 1) * 100, 0), 97),
    "SRE Q3 同比%": (round((q3.loc["SRE", "2026Q3"] / q3.loc["SRE", "2025Q3"] - 1) * 100, 0), 830),
    "EIX PE": (round(ut[ut.symbol == "EIX"].pe_futu.iloc[0], 2), 6.89),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
print("\n三家增量合计 %.2f 亿 / 样本增量 %.2f 亿" % (delta3[["VST", "XEL", "NRG"]].sum() / 1e8, delta3.sum() / 1e8))
