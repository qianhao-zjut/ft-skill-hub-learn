import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
it = p[p.sector.str.contains("信息技术")]
sw = it[it.gics_sub_industry.str.contains("Software", na=False)]
sys_ = sw[sw.gics_sub_industry == "Systems Software"]
app = sw[sw.gics_sub_industry == "Application Software"]
ex = sw[sw.symbol != "MSFT"]
cq = pd.read_csv(D + "company-quarterly.csv")
qs = cq[cq.symbol.isin(set(sw.symbol))].drop_duplicates(["symbol", "quarter"])
qi = qs.groupby("quarter").net_income.sum() / 1e8
q3 = qs[qs.quarter.isin(["2025Q3", "2026Q3"])].pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
checks = {
    "软件家数": (len(sw), 22),
    "软件市值(万亿)": (round(sw.mcap.sum() / 1e12, 2), 6.00),
    "软件 PE": (round(sw[sw.net_income_ttm.notna()].mcap.sum() / sw.net_income_ttm.sum(), 2), 29.69),
    "剔除 MSFT 后 PE": (round(ex[ex.net_income_ttm.notna()].mcap.sum() / ex.net_income_ttm.sum(), 2), 43.85),
    "MSFT 占市值%": (round(sw[sw.symbol == "MSFT"].mcap.sum() / sw.mcap.sum() * 100, 1), 57.7),
    "MSFT 占利润%": (round(sw[sw.symbol == "MSFT"].net_income_ttm.sum() / sw.net_income_ttm.sum() * 100, 1), 70.6),
    "系统软件 PE": (round(sys_[sys_.net_income_ttm.notna()].mcap.sum() / sys_.net_income_ttm.sum(), 2), 29.61),
    "应用软件 PE": (round(app[app.net_income_ttm.notna()].mcap.sum() / app.net_income_ttm.sum(), 2), 30.91),
    "IT PE": (round(it[it.net_income_ttm.notna()].mcap.sum() / it.net_income_ttm.sum(), 2), 25.54),
    "IT TTM净利(亿)": (round(it.net_income_ttm.sum() / 1e8, 0), 8988),
    "软件占 IT 市值%": (round(sw.mcap.sum() / it.mcap.sum() * 100, 1), 26.2),
    "软件占 IT 利润%": (round(sw.net_income_ttm.sum() / it.net_income_ttm.sum() * 100, 1), 22.5),
    "软件 26Q3 净利(亿)": (round(qi.get("2026Q3", 0), 0), 509),
    "软件 25Q4 净利(亿)": (round(qi.get("2025Q4", 0), 0), 528),
    "ORCL Q3 同比%": (round((q3.loc["ORCL", "2026Q3"] / q3.loc["ORCL", "2025Q3"] - 1) * 100, 0), 62),
    "NOW Q3 同比%": (round((q3.loc["NOW", "2026Q3"] / q3.loc["NOW", "2025Q3"] - 1) * 100, 0), -45.0),
    "PLTR Q3 同比%": (round((q3.loc["PLTR", "2026Q3"] / q3.loc["PLTR", "2025Q3"] - 1) * 100, 0), 135),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
