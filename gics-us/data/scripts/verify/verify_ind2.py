import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
ind = p[p.sector.str.contains("工业")]
ad = ind[ind.gics_sub_industry == "Aerospace & Defense"]
mach = ind[ind.gics_sub_industry.isin(["Industrial Machinery & Supplies & Components",
                                     "Construction Machinery & Heavy Transportation Equipment",
                                     "Agricultural & Farm Machinery"])]
pc = pd.read_csv(D + "sector-pe-percentile.csv").set_index("sector")
checks = {
    "板块 PE": (round(ind[ind.net_income_ttm.notna()].mcap.sum() / ind.net_income_ttm.sum(), 2), 27.06),
    "板块 TTM(亿)": (round(ind.net_income_ttm.sum() / 1e8, 0), 1971),
    "A&D 家数": (len(ad), 13),
    "A&D PE": (round(ad[ad.net_income_ttm.notna()].mcap.sum() / ad.net_income_ttm.sum(), 2), 28.56),
    "A&D 市值(万亿)": (round(ad.mcap.sum() / 1e12, 2), 1.46),
    "A&D 占板块": (round(ad.mcap.sum() / ind.mcap.sum(), 3), 0.263),
    "机械3组 PE": (round(mach[mach.net_income_ttm.notna()].mcap.sum() / mach.net_income_ttm.sum(), 1), 25.6),
    "工业 7 年分位": (pc.loc["20 工业", "pct_rank"], 72.4),
    "亏损家数": (int((ind.net_income_ttm < 0).sum()), 1),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.02, abs(float(exp)) * 0.01)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
