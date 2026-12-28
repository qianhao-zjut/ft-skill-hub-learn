import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
cd = p[p.sector.str.contains("可选")]
au = cd[cd.gics_sub_industry == "Automobile Manufacturers"]
checks = {
    "板块 PE": (round(cd.mcap.sum() / cd.net_income_ttm.sum(), 2), 28.08),
    "板块 TTM(亿)": (round(cd.net_income_ttm.sum() / 1e8, 0), 2527),
    "汽车 PE": (round(au.mcap.sum() / au.net_income_ttm.sum(), 2), 129.07),
    "汽车市值(万亿)": (round(au.mcap.sum() / 1e12, 2), 1.68),
    "TSLA 占市值%": (round(au[au.symbol == "TSLA"].mcap.sum() / au.mcap.sum() * 100, 1), 92.4),
    "TSLA 占利润%": (round(au[au.symbol == "TSLA"].net_income_ttm.sum() / au.net_income_ttm.sum() * 100, 1), 25.1),
    "TSLA PE": (round(au[au.symbol == "TSLA"].mcap.sum() / au[au.symbol == "TSLA"].net_income_ttm.sum(), 1), 432.4),
    "AMZN 占板块市值%": (round(cd[cd.symbol == "AMZN"].mcap.sum() / cd.mcap.sum() * 100, 1), 41.8),
    "AMZN 占板块净利%": (round(cd[cd.symbol == "AMZN"].net_income_ttm.sum() / cd.net_income_ttm.sum() * 100, 1), 53.3),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.05, abs(float(exp)) * 0.01)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
