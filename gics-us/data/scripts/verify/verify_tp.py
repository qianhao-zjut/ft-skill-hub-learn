"""40201060 交易与支付处理服务 逐篇对账 — 2026-12-28（第 21 篇）"""
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
CN = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/"
p = pd.read_csv(D + "company-panel.csv")
cq = pd.read_csv(D + "company-quarterly.csv")
sq = pd.read_csv(D + "sector-quarterly.csv").astype({"sector_code": str})
pc = pd.read_csv(D + "sector-pe-percentile.csv")
pc["sector"] = pc.sector.astype(str)

FIN = "Transaction & Payment Processing Services"
g = p[p.gics_sub_industry == FIN]
q = cq[cq.symbol.isin(set(g.symbol))].drop_duplicates(["symbol", "quarter"])
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e8
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e8

tot_m = g.mcap.sum() / 1e8
tot_ni = g.net_income_ttm.sum() / 1e8
pe = tot_m / tot_ni
vm = g[g.symbol.isin(["V", "MA"])]
neg = g[g.net_income_ttm < 0]
pos = g[g.net_income_ttm > 0]
ex_vm = g[~g.symbol.isin(["V", "MA"])]
ex4 = g[~g.symbol.isin(["V", "MA", "FISV", "GPN"])]
fin = p[p.sector.str.contains("金融")]
b = ni[["2025Q3", "2026Q3"]].dropna()
exf = b.drop(index=["FISV"])
rb = rev[["2025Q3", "2026Q3"]].dropna()
rb6 = rb.drop(index=[i for i in ["GPN", "FIS", "XYZ"] if i in rb.index])

def r(s, c):  # 单公司值
    return float(g[g.symbol == s][c].iloc[0])

d40 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-industries.csv")
d40["ttm"] = d40.np_25q4 + d40.np_26q1 + d40.np_26q2 + d40.np_26q3
dfin = d40[d40.industry_cn == "多元金融"].iloc[0]
s40 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-sectors.csv")
sfin = s40[s40.gics_code.astype(str) == "40"].iloc[0]
dbank = d40[d40.industry_cn == "银行Ⅱ"].iloc[0]

checks = {
    # 规模与集中度
    "402020 家数": (len(g), 9),
    "402020 市值(亿)": (round(tot_m, 0), 16242),
    "402020 TTM净利(亿)": (round(tot_ni, 1), 456.5),
    "402020 PE": (round(pe, 2), 35.58),
    "V 市值(亿)": (round(r("V", "mcap") / 1e8, 0), 8297),
    "V 占子行业市值%": (round(r("V", "mcap") / g.mcap.sum() * 100, 1), 51.1),
    "V+MA 市值占比%": (round(vm.mcap.sum() / g.mcap.sum() * 100, 1), 87.8),
    "V+MA 净利占比%": (round(vm.net_income_ttm.sum() / g.net_income_ttm.sum() * 100, 1), 88.6),
    "占金融市值%": (round(g.mcap.sum() / fin.mcap.sum() * 100, 1), 19.2),
    "占金融TTM净利%": (round(g.net_income_ttm.sum() / fin.net_income_ttm.sum() * 100, 1), 8.5),
    # 四套 PE 口径
    "剔负分母 PE": (round(pos[pos.net_income_ttm.notna()].mcap.sum() / pos.net_income_ttm.sum(), 2), 30.93),
    "剔V+MA PE": (round(ex_vm[ex_vm.net_income_ttm.notna()].mcap.sum() / ex_vm.net_income_ttm.sum(), 2), 38.01),
    "剔V/MA/FISV/GPN PE": (round(ex4[ex4.net_income_ttm.notna()].mcap.sum() / ex4.net_income_ttm.sum(), 2), 14.07),
    "剔4家 市值(亿)": (round(ex4.mcap.sum() / 1e8, 0), 1465),
    "剔4家 净利(亿)": (round(ex4.net_income_ttm.sum() / 1e8, 1), 104.1),
    "负分母家数": (len(neg), 2),
    "负分母市值(亿)": (round(neg.mcap.sum() / 1e8, 0), 509),
    # 公司 PE / PB / 净利率
    "V PE(富途)": (round(r("V", "pe_futu"), 2), 36.31),
    "MA PE(富途)": (round(r("MA", "pe_futu"), 2), 35.87),
    "V 自算 PE": (round(r("V", "mcap") / r("V", "net_income_ttm"), 2), 35.30),
    "PYPL PE(富途)": (round(r("PYPL", "pe_futu"), 2), 10.91),
    "XYZ PE(富途)": (round(r("XYZ", "pe_futu"), 2), 97.83),
    "CPAY PE(富途)": (round(r("CPAY", "pe_futu"), 2), 25.89),
    "JKHY PE(富途)": (round(r("JKHY", "pe_futu"), 2), 21.78),
    "FIS PE(富途)": (round(r("FIS", "pe_futu"), 2), 3.74),
    "FISV PE(富途)": (round(r("FISV", "pe_futu"), 2), -6.85),
    "GPN PE(富途)": (round(r("GPN", "pe_futu"), 2), -19.38),
    "V PB": (round(r("V", "pb_ratio"), 2), 22.98),
    "MA PB": (round(r("MA", "pb_ratio"), 2), 88.43),
    "GPN PB": (round(r("GPN", "pb_ratio"), 2), 1.03),
    "FISV PB": (round(r("FISV", "pb_ratio"), 2), 1.28),
    "FIS PB": (round(r("FIS", "pb_ratio"), 2), 0.79),
    "V 净利率%": (round(r("V", "net_income_ttm") / r("V", "revenue_ttm") * 100, 1), 51.2),
    "MA 净利率%": (round(r("MA", "net_income_ttm") / r("MA", "revenue_ttm") * 100, 1), 46.7),
    "PYPL 净利率%": (round(r("PYPL", "net_income_ttm") / r("PYPL", "revenue_ttm") * 100, 1), 13.8),
    "XYZ 净利率%": (round(r("XYZ", "net_income_ttm") / r("XYZ", "revenue_ttm") * 100, 1), 1.8),
    "GPN 净利率%": (round(r("GPN", "net_income_ttm") / r("GPN", "revenue_ttm") * 100, 1), -11.2),
    "FIS 正常化 PE": (round(r("FIS", "mcap") / 1e8 / 13.6, 1), 9.5),
    # 季度同比
    "Q3 净利 2025(亿)": (round(b["2025Q3"].sum(), 1), 128.4),
    "Q3 净利 2026(亿)": (round(b["2026Q3"].sum(), 1), 75.0),
    "Q3 净利同比%": (round((b["2026Q3"].sum() / b["2025Q3"].sum() - 1) * 100, 1), -41.6),
    "剔FISV 同比%": (round((exf["2026Q3"].sum() / exf["2025Q3"].sum() - 1) * 100, 1), 11.6),
    "剔FISV 2025(亿)": (round(exf["2025Q3"].sum(), 1), 120.5),
    "剔FISV 2026(亿)": (round(exf["2026Q3"].sum(), 1), 134.4),
    "V+MA Q3 增量(亿)": (round((b.loc[["V", "MA"], "2026Q3"].sum() - b.loc[["V", "MA"], "2025Q3"].sum()), 1), 16.1),
    "FISV Q3 拖累(亿)": (round(b.loc["FISV", "2026Q3"] - b.loc["FISV", "2025Q3"], 1), -67.3),
    "V Q3 净利同比%": (round((ni.loc["V", "2026Q3"] / ni.loc["V", "2025Q3"] - 1) * 100, 1), 17.9),
    "MA Q3 净利同比%": (round((ni.loc["MA", "2026Q3"] / ni.loc["MA", "2025Q3"] - 1) * 100, 1), 17.9),
    "PYPL Q3 净利同比%": (round((ni.loc["PYPL", "2026Q3"] / ni.loc["PYPL", "2025Q3"] - 1) * 100, 1), -14.0),
    "GPN Q3 净利同比%": (round((ni.loc["GPN", "2026Q3"] / ni.loc["GPN", "2025Q3"] - 1) * 100, 1), -55.8),
    "FIS Q3 净利同比%": (round((ni.loc["FIS", "2026Q3"] / ni.loc["FIS", "2025Q3"] - 1) * 100, 1), 34.8),
    # 营收
    "Q3 营收 2025(亿)": (round(rb["2025Q3"].sum(), 0), 457),
    "Q3 营收 2026(亿)": (round(rb["2026Q3"].sum(), 0), 513),
    "Q3 营收同比%": (round((rb["2026Q3"].sum() / rb["2025Q3"].sum() - 1) * 100, 1), 12.3),
    "剔GPN/FIS/XYZ 营收同比%": (round((rb6["2026Q3"].sum() / rb6["2025Q3"].sum() - 1) * 100, 1), 8.6),
    "GPN Q3 营收同比%": (round((rev.loc["GPN", "2026Q3"] / rev.loc["GPN", "2025Q3"] - 1) * 100, 1), 63.7),
    "FIS Q3 营收同比%": (round((rev.loc["FIS", "2026Q3"] / rev.loc["FIS", "2025Q3"] - 1) * 100, 1), 27.1),
    "V Q3 营收同比%": (round((rev.loc["V", "2026Q3"] / rev.loc["V", "2025Q3"] - 1) * 100, 1), 13.2),
    "MA Q3 营收同比%": (round((rev.loc["MA", "2026Q3"] / rev.loc["MA", "2025Q3"] - 1) * 100, 1), 14.0),
    "PYPL Q3 营收同比%": (round((rev.loc["PYPL", "2026Q3"] / rev.loc["PYPL", "2025Q3"] - 1) * 100, 1), 2.0),
    "FISV Q3 营收同比%": (round((rev.loc["FISV", "2026Q3"] / rev.loc["FISV", "2025Q3"] - 1) * 100, 1), -1.3),
    # 板块
    "金融板块 PE(快照)": (round(fin[fin.net_income_ttm.notna()].mcap.sum() / fin.net_income_ttm.sum(), 2), 15.76),
    "金融分位%": (round(float(pc[pc.sector.str.startswith("40")].pct_rank.iloc[0]), 1), 76.7),
    "金融 PE(分位表口径)": (round(float(pc[pc.sector.str.startswith("40")].pe_current.iloc[0]), 2), 15.71),
    "金融中位 PE": (round(float(pc[pc.sector.str.startswith("40")]["median"].iloc[0]), 1), 14.6),
    "金融 Q3 净利(亿)": (round(sq[(sq.sector_code == "40") & (sq.quarter == "2026Q3")].net_income_bn.iloc[0] * 10, 0), 1330),
    "402020 占板块 Q3%": (round(ni["2026Q3"].sum() * 1e8 / (sq[(sq.sector_code == "40") & (sq.quarter == "2026Q3")].net_income_bn.iloc[0] * 1e9) * 100, 1), 5.6),
    # A 股
    "A股 多元金融 家数": (int(dfin.n), 26),
    "A股 多元金融 市值(亿)": (round(dfin.mcap / 1e8, 0), 4280),
    "A股 多元金融 TTM净利(亿)": (round(dfin.ttm / 1e8, 0), 270),
    "A股 多元金融 PE": (round(dfin.mcap / dfin.ttm, 1), 15.9),
    "A股 多元金融 Q3(亿)": (round(dfin.np_26q3 / 1e8, 1), 43.1),
    "A股 多元金融 Q3同比%": (round(dfin.np_yoy_26q3 * 100, 1), -44.7),
    "A股 多元金融 亏损家数": (int(dfin.np_26q3_loss), 7),
    "A股 40 家数": (int(sfin.n), 121),
    "A股 40 市值(万亿)": (round(sfin.mcap / 1e12, 2), 23.94),
    "A股 40 Q3净利(亿)": (round(sfin.np_26q3 / 1e8, 1), 6350.8),
    "A股 40 Q3同比%": (round(sfin.np_yoy_26q3 * 100, 1), -30.1),
    "A股 40 PE(年化)": (round(sfin.pe_annualized_26q3, 2), 9.42),
    "A股 银行 Q3净利(亿)": (round(dbank.np_26q3 / 1e8, 1), 6140.6),
}

bad = 0
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.06, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

print("\n单季净利序列(亿):", [round(ni[c].sum(), 1) for c in QS])
print("单季营收序列(亿):", [round(rev[c].sum(), 0) for c in QS])
print("各季非空净利家数:", [int(ni[c].notna().sum()) for c in QS])
print("各季非空营收家数:", [int(rev[c].notna().sum()) for c in QS])
print("金融板块单季净利(亿):", [round(x.net_income_bn * 10, 0) for x in sq[sq.sector_code == "40"].itertuples()])
print("\nFAIL 数:", bad)
