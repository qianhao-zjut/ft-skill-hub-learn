import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
fi = p[p.sector.str.contains("金融")]
ins = fi[fi.gics_sub_industry.str.contains("Insurance|Reinsurance", na=False)]
pc = ins[ins.gics_sub_industry == "Property & Casualty Insurance"]
br = ins[ins.gics_sub_industry == "Insurance Brokers"]
lf = ins[ins.gics_sub_industry == "Life & Health Insurance"]
cq = pd.read_csv(D + "company-quarterly.csv")
qs = cq[cq.symbol.isin(set(ins.symbol))].drop_duplicates(["symbol", "quarter"])
a = qs[qs.quarter == "2025Q3"].set_index("symbol").net_income
b = qs[qs.quarter == "2026Q3"].set_index("symbol").net_income
pair = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
ex = pair.drop(index=["ALL", "AFL", "CINF"])
qi = qs.groupby("quarter").net_income.sum() / 1e8
checks = {
    "保险家数": (len(ins), 23),
    "保险市值(万亿)": (round(ins.mcap.sum() / 1e12, 2), 1.13),
    "保险 PE": (round(ins[ins.net_income_ttm.notna()].mcap.sum() / ins.net_income_ttm.sum(), 2), 12.26),
    "占金融%": (round(ins.mcap.sum() / fi.mcap.sum() * 100, 1), 13.4),
    "财险 PE": (round(pc[pc.net_income_ttm.notna()].mcap.sum() / pc.net_income_ttm.sum(), 2), 9.63),
    "经纪 PE": (round(br[br.net_income_ttm.notna()].mcap.sum() / br.net_income_ttm.sum(), 2), 24.24),
    "寿险 PE": (round(lf[lf.net_income_ttm.notna()].mcap.sum() / lf.net_income_ttm.sum(), 2), 11.93),
    "Q3 配对家数": (len(pair), 23),
    "Q3 同比%": (round((pair.b.sum() / pair.a.sum() - 1) * 100, 1), -6.9),
    "剔除三家后%": (round((ex.b.sum() / ex.a.sum() - 1) * 100, 1), 12.1),
    "25Q4 净利(亿)": (round(qi["2025Q4"], 0), 251),
    "26Q3 净利(亿)": (round(qi["2026Q3"], 0), 218),
    "ALL Q3(亿)": (round(pair.loc["ALL", "b"] / 1e8, 1), 20.8),
    "AFL Q3(亿)": (round(pair.loc["AFL", "b"] / 1e8, 1), 3.0),
    "CINF Q3(亿)": (round(pair.loc["CINF", "b"] / 1e8, 1), 4.6),
    "MET Q3 同比%": (round((pair.loc["MET", "b"] / pair.loc["MET", "a"] - 1) * 100, 0), 168),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
