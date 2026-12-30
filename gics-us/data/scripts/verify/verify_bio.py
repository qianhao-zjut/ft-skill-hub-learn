"""352010 生物科技 逐篇对账 — 2026-12-28（第 22 篇）"""
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
CN = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/"
p = pd.read_csv(D + "company-panel.csv")
cq = pd.read_csv(D + "company-quarterly.csv")
sq = pd.read_csv(D + "sector-quarterly.csv").astype({"sector_code": str})
si = pd.read_csv(D + "subindustry-snapshot.csv")
pc = pd.read_csv(D + "sector-pe-percentile.csv")
pc["sector"] = pc.sector.astype(str)

BIO = "Biotechnology"
g = p[p.gics_sub_industry == BIO]
hc = p[p.sector.str.contains("医疗")]
ph = p[p.gics_sub_industry == "Pharmaceuticals"]
q = cq[cq.symbol.isin(set(g.symbol))].drop_duplicates(["symbol", "quarter"])
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e8
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e8

tot_m = g.mcap.sum() / 1e8
tot_ni = g.net_income_ttm.sum() / 1e8
neg = g[g.net_income_ttm < 0]
pos = g[g.net_income_ttm > 0]
ab = g[g.symbol == "ABBV"].iloc[0]
b = ni[["2025Q3", "2026Q3"]].dropna()
rb = rev[["2025Q3", "2026Q3"]].dropna()
rb2 = rb.drop(index=["ROIV"])

def r(s, c):
    return float(g[g.symbol == s][c].iloc[0])

d35 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-industries.csv")
d35["ttm"] = d35.np_25q4 + d35.np_26q1 + d35.np_26q2 + d35.np_26q3
dsw = d35[d35.industry_cn == "生物制品"].iloc[0]
dch = d35[d35.industry_cn == "化学制药"].iloc[0]
s35 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-sectors.csv")
shc = s35[s35.gics_code.astype(str) == "35"].iloc[0]

checks = {
    # 规模 / 集中度
    "352010 家数": (len(g), 9),
    "352010 市值(亿)": (round(tot_m, 0), 14209),
    "352010 TTM净利(亿)": (round(tot_ni, 1), 222.8),
    "352010 PE": (round(tot_m / tot_ni, 2), 63.77),
    "占医疗市值%": (round(g.mcap.sum() / hc.mcap.sum() * 100, 1), 20.7),
    "占医疗TTM净利%": (round(g.net_income_ttm.sum() / hc.net_income_ttm.sum() * 100, 1), 11.3),
    "ABBV 占市值%": (round(ab.mcap / g.mcap.sum() * 100, 1), 36.4),
    "ABBV 占净利%": (round(ab.net_income_ttm / g.net_income_ttm.sum() * 100, 1), 46.4),
    "ABBV+AMGN 占市值%": (round(g[g.symbol.isin(["ABBV", "AMGN"])].mcap.sum() / g.mcap.sum() * 100, 1), 54.5),
    "ABBV+AMGN 占净利%": (round(g[g.symbol.isin(["ABBV", "AMGN"])].net_income_ttm.sum() / g.net_income_ttm.sum() * 100, 1), 88.6),
    "其余7家 TTM净利(亿)": (round((g.net_income_ttm.sum() - g[g.symbol.isin(["ABBV", "AMGN"])].net_income_ttm.sum()) / 1e8, 1), 25.5),
    "前三占市值%": (round(g.nlargest(3, "mcap").mcap.sum() / g.mcap.sum() * 100, 1), 68.8),
    # 剔负分母
    "负分母家数": (len(neg), 3),
    "负分母市值(亿)": (round(neg.mcap.sum() / 1e8, 0), 3357),
    "负分母净利(亿)": (round(neg.net_income_ttm.sum() / 1e8, 1), -70.0),
    "剔负分母 市值(亿)": (round(pos.mcap.sum() / 1e8, 0), 10852),
    "剔负分母 净利(亿)": (round(pos.net_income_ttm.sum() / 1e8, 1), 292.8),
    "剔负分母 PE": (round(pos[pos.net_income_ttm.notna()].mcap.sum() / pos.net_income_ttm.sum(), 2), 37.06),
    # 公司 PE / PB / 净利率
    "ABBV PE(富途)": (round(r("ABBV", "pe_futu"), 2), 50.36),
    "ABBV 自算PE": (round(r("ABBV", "mcap") / r("ABBV", "net_income_ttm"), 2), 50.00),
    "ABBV PB": (round(r("ABBV", "pb_ratio"), 2), -112.85),
    "AMGN PE": (round(r("AMGN", "pe_futu"), 2), 27.62),
    "VRTX PE": (round(r("VRTX", "pe_futu"), 2), 33.81),
    "REGN PE": (round(r("REGN", "pe_futu"), 2), 23.20),
    "GILD PE": (round(r("GILD", "pe_futu"), 2), -52.18),
    "MRNA PE": (round(r("MRNA", "pe_futu"), 2), -35.63),
    "BIIB PE": (round(r("BIIB", "pe_futu"), 2), 131.79),
    "ROIV PE": (round(r("ROIV", "pe_futu"), 2), -75.21),
    "INCY PE": (round(r("INCY", "pe_futu"), 2), 58.64),
    "ABBV 净利率%": (round(r("ABBV", "net_income_ttm") / r("ABBV", "revenue_ttm") * 100, 1), 15.7),
    "AMGN 净利率%": (round(r("AMGN", "net_income_ttm") / r("AMGN", "revenue_ttm") * 100, 1), 24.1),
    "GILD 净利率%": (round(r("GILD", "net_income_ttm") / r("GILD", "revenue_ttm") * 100, 1), -12.5),
    "VRTX 净利率%": (round(r("VRTX", "net_income_ttm") / r("VRTX", "revenue_ttm") * 100, 1), 30.7),
    "REGN 净利率%": (round(r("REGN", "net_income_ttm") / r("REGN", "revenue_ttm") * 100, 1), 28.5),
    "BIIB 净利率%": (round(r("BIIB", "net_income_ttm") / r("BIIB", "revenue_ttm") * 100, 1), 3.4),
    "INCY 净利率%": (round(r("INCY", "net_income_ttm") / r("INCY", "revenue_ttm") * 100, 1), 6.7),
    "AMGN PB": (round(r("AMGN", "pb_ratio"), 2), 17.96),
    "GILD PB": (round(r("GILD", "pb_ratio"), 2), 15.54),
    # 季度同比
    "Q3 净利 2025(亿)": (round(b["2025Q3"].sum(), 1), 95.7),
    "Q3 净利 2026(亿)": (round(b["2026Q3"].sum(), 1), 122.8),
    "Q3 净利同比%": (round((b["2026Q3"].sum() / b["2025Q3"].sum() - 1) * 100, 1), 28.2),
    "Q3 增量(亿)": (round(b["2026Q3"].sum() - b["2025Q3"].sum(), 1), 27.0),
    "ABBV Q3 增量(亿)": (round(ni.loc["ABBV", "2026Q3"] - ni.loc["ABBV", "2025Q3"], 1), 40.3),
    "ABBV 占增量%": (round((ni.loc["ABBV", "2026Q3"] - ni.loc["ABBV", "2025Q3"]) / (b["2026Q3"].sum() - b["2025Q3"].sum()) * 100, 0), 149),
    "ABBV Q3 净利同比%": (round((ni.loc["ABBV", "2026Q3"] / ni.loc["ABBV", "2025Q3"] - 1) * 100, 0), 2168),
    "GILD Q3 净利同比%": (round((ni.loc["GILD", "2026Q3"] / ni.loc["GILD", "2025Q3"] - 1) * 100, 1), -20.4),
    "VRTX Q3 净利同比%": (round((ni.loc["VRTX", "2026Q3"] / ni.loc["VRTX", "2025Q3"] - 1) * 100, 1), -39.6),
    "REGN Q3 净利同比%": (round((ni.loc["REGN", "2026Q3"] / ni.loc["REGN", "2025Q3"] - 1) * 100, 1), 33.5),
    "INCY Q3 净利同比%": (round((ni.loc["INCY", "2026Q3"] / ni.loc["INCY", "2025Q3"] - 1) * 100, 0), -285),
    "AMGN Q3 净利同比%": (round((ni.loc["AMGN", "2026Q3"] / ni.loc["AMGN", "2025Q3"] - 1) * 100, 1), 20.1),
    "Q2 净利(亿)": (round(ni["2026Q2"].sum(), 1), -24.0),
    "Q2 剔GILD(亿)": (round(ni["2026Q2"].drop("GILD").sum(), 1), 81.0),
    "Q2 剔GILD 上年(亿)": (round(ni["2025Q2"].drop("GILD").sum(), 1), 47.9),
    "Q2 剔GILD 同比%": (round((ni["2026Q2"].drop("GILD").sum() / ni["2025Q2"].drop("GILD").sum() - 1) * 100, 1), 69.2),
    "GILD Q2 净利(亿)": (round(ni.loc["GILD", "2026Q2"], 1), -105.0),
    # 营收
    "Q3 营收 2025(亿)": (round(rb["2025Q3"].sum(), 0), 449),
    "Q3 营收 2026(亿)": (round(rb["2026Q3"].sum(), 0), 503),
    "Q3 营收同比%": (round((rb2["2026Q3"].sum() / rb2["2025Q3"].sum() - 1) * 100, 1), 12.2),
    "ABBV Q3 营收同比%": (round((rev.loc["ABBV", "2026Q3"] / rev.loc["ABBV", "2025Q3"] - 1) * 100, 1), 10.3),
    "REGN Q3 营收同比%": (round((rev.loc["REGN", "2026Q3"] / rev.loc["REGN", "2025Q3"] - 1) * 100, 1), 36.3),
    "GILD Q3 营收同比%": (round((rev.loc["GILD", "2026Q3"] / rev.loc["GILD", "2025Q3"] - 1) * 100, 1), 6.8),
    "VRTX Q3 营收同比%": (round((rev.loc["VRTX", "2026Q3"] / rev.loc["VRTX", "2025Q3"] - 1) * 100, 1), 11.8),
    # 板块 / 对照
    "医疗板块 PE": (round(hc[hc.net_income_ttm.notna()].mcap.sum() / hc.net_income_ttm.sum(), 2), 34.77),
    "医疗分位%": (round(float(pc[pc.sector.str.startswith("35")].pct_rank.iloc[0]), 1), 96.7),
    "医疗中位 PE": (round(float(pc[pc.sector.str.startswith("35")]["median"].iloc[0]), 1), 25.2),
    "制药 7 家 PE": (round(ph[ph.net_income_ttm.notna()].mcap.sum() / ph.net_income_ttm.sum(), 2), 40.94),
    "制药 TTM净利(亿)": (round(ph.net_income_ttm.sum() / 1e8, 1), 619.1),
    "352010 占医疗 Q3 净利%": (round(ni["2026Q3"].sum() / (sq[(sq.sector_code == "35") & (sq.quarter == "2026Q3")].net_income_bn.iloc[0] * 10) * 100, 1), 20.9),
    # A 股
    "A股 生物制品 家数": (int(dsw.n), 55),
    "A股 生物制品 市值(亿)": (round(dsw.mcap / 1e8, 0), 7006),
    "A股 生物制品 TTM净利(亿)": (round(dsw.ttm / 1e8, 0), -18),
    "A股 生物制品 Q3(亿)": (round(dsw.np_26q3 / 1e8, 1), 33.2),
    "A股 生物制品 Q3同比%": (round(dsw.np_yoy_26q3 * 100, 1), 2.4),
    "A股 生物制品 亏损家数": (int(dsw.np_26q3_loss), 19),
    "A股 化学制药 家数": (int(dch.n), 160),
    "A股 化学制药 市值(亿)": (round(dch.mcap / 1e8, 0), 20689),
    "A股 化学制药 PE": (round(dch.mcap / dch.ttm, 1), 37.4),
    "A股 化学制药 Q3(亿)": (round(dch.np_26q3 / 1e8, 1), 194.0),
    "A股 化学制药 Q3同比%": (round(dch.np_yoy_26q3 * 100, 1), 65.4),
    "A股 35 家数": (int(shc.n), 515),
    "A股 35 市值(万亿)": (round(shc.mcap / 1e12, 2), 6.27),
    "A股 35 PE(年化)": (round(shc.pe_annualized_26q3, 2), 28.25),
    "A股 35 Q3净利(亿)": (round(shc.np_26q3 / 1e8, 1), 554.8),
    "A股 35 Q3同比%": (round(shc.np_yoy_26q3 * 100, 1), 28.3),
}

bad = 0
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.06, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

print("\n单季净利序列(亿):", [round(ni[c].sum(), 1) for c in QS])
print("单季营收序列(亿):", [round(rev[c].sum(), 0) for c in QS])
print("各季非空家数:", [int(ni[c].notna().sum()) for c in QS])
print("医疗板块单季净利(亿):", [round(x.net_income_bn * 10, 0) for x in sq[sq.sector_code == "35"].itertuples()])
print("\nFAIL 数:", bad)
