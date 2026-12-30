"""40201030 多行业控股（伯克希尔）逐篇对账 — 2026-12-28（第 23 篇）"""
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
CN = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/"
p = pd.read_csv(D + "company-panel.csv")
cq = pd.read_csv(D + "company-quarterly.csv")
sq = pd.read_csv(D + "sector-quarterly.csv").astype({"sector_code": str})
pc = pd.read_csv(D + "sector-pe-percentile.csv")
pc["sector"] = pc.sector.astype(str)
con = pd.read_csv(D + "sector-contribution.csv")

g = p[p.gics_sub_industry == "Multi-Sector Holdings"]
r = g.iloc[0]
fin = p[p.sector.str.contains("金融")]
mcap = r.mcap / 1e8
ni_ttm = r.net_income_ttm / 1e8
q = cq[cq.symbol == "BRK.B"].drop_duplicates(["symbol", "quarter"]).set_index("quarter")
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

# 公司披露（百万美元）
OP_Q3_26, OP_Q3_25 = 12705, 13485
OP_9M_26, OP_9M_25 = 37034, 34286
OP_Q4_25, OP_Q4_24 = 10200, 14527
NI_Q3_26, NI_Q3_25 = 22112, 30796
NI_9M_26, NI_9M_25 = 57885, 47769
GAIN_Q3_26, GAIN_Q3_25 = 9407, 17311
SEG_26 = {"承保": 1352, "保险投资收益": 2734, "BNSF": 1729, "BHE": 1612, "制造服务零售": 4042, "其他": 1236}
SEG_25 = {"承保": 2369, "保险投资收益": 3181, "BNSF": 1449, "BHE": 1489, "制造服务零售": 3616, "其他": 1381}
CASH = (36034 + 4666 + 336735 - 20489) / 100     # 亿：现金 + 短债 - 应付短债购买款
EQ = 335515 / 100
DEBT = (45767 + 85016) / 100
BOOK = 763628 / 100
op_ttm = (OP_Q4_25 + OP_9M_26) / 100

d40 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-industries.csv")
d40["ttm"] = d40.np_25q4 + d40.np_26q1 + d40.np_26q2 + d40.np_26q3
dins = d40[d40.industry_cn == "保险Ⅱ"].iloc[0]
ddiv = d40[d40.industry_cn == "多元金融"].iloc[0]
s40 = pd.read_csv(CN + "2025-2026-a-share-single-quarter-sectors.csv")
sfin = s40[s40.gics_code.astype(str) == "40"].iloc[0]
tot3 = cq[(cq.sector.str.contains("金融")) & (cq.quarter == "2026Q3")].drop_duplicates(["symbol", "quarter"]).net_income.sum()
brk_row = con[con.symbol == "BRK.B"].iloc[0]

checks = {
    # 规模
    "家数": (len(g), 1),
    "市值(亿)": (round(mcap, 0), 12489),
    "TTM净利(亿)": (round(ni_ttm, 1), 770.8),
    "TTM营收(亿)": (round(r.revenue_ttm / 1e8, 1), 2703.1),
    "PE": (round(mcap / ni_ttm, 2), 16.20),
    "富途PE": (round(r.pe_futu, 2), 16.41),
    "PB": (round(r.pb_ratio, 2), 1.64),
    "占金融市值%": (round(g.mcap.sum() / fin.mcap.sum() * 100, 1), 14.7),
    "占金融净利%": (round(g.net_income_ttm.sum() / fin.net_income_ttm.sum() * 100, 1), 14.3),
    "占板块Q3净利%": (round(q.loc["2026Q3", "net_income"] / tot3 * 100, 1), 16.6),
    # 营业利润口径
    "TTM营业利润(亿)": (round(op_ttm, 1), 472.3),
    "P/营业利润": (round(mcap / op_ttm, 2), 26.44),
    "TTM投资收益(亿)": (round(ni_ttm - op_ttm, 1), 298.5),
    "投资收益占净利%": (round((ni_ttm - op_ttm) / ni_ttm * 100, 1), 38.7),
    # 资产负债与分部加总
    "现金+短债(亿)": (round(CASH, 1), 3569.5),
    "现金占市值%": (round(CASH / mcap * 100, 1), 28.6),
    "股票投资(亿)": (round(EQ, 1), 3355.2),
    "股票占市值%": (round(EQ / mcap * 100, 1), 26.9),
    "两者合计(亿)": (round(CASH + EQ, 1), 6924.6),
    "两者占市值%": (round((CASH + EQ) / mcap * 100, 1), 55.4),
    "扣证券后剩余(亿)": (round(mcap - CASH - EQ, 1), 5564.2),
    "扣证券后倍数": (round((mcap - CASH - EQ) / op_ttm, 2), 11.78),
    "再扣债务倍数": (round((mcap - CASH - EQ - DEBT) / op_ttm, 2), 9.01),
    "股东权益(亿)": (round(BOOK, 1), 7636.3),
    "P/B 自算": (round(mcap / BOOK, 2), 1.64),
    "债务(亿)": (round(DEBT, 1), 1307.8),
    # 分部
    "承保Q3(mn)": (SEG_26["承保"], 1352),
    "承保同比%": (round((SEG_26["承保"] / SEG_25["承保"] - 1) * 100, 1), -42.9),
    "承保占营业利润%": (round(SEG_26["承保"] / OP_Q3_26 * 100, 1), 10.6),
    "保险投资收入Q3(mn)": (SEG_26["保险投资收益"], 2734),
    "保险投资收入同比%": (round((SEG_26["保险投资收益"] / SEG_25["保险投资收益"] - 1) * 100, 1), -14.1),
    "保险投资收入占比%": (round(SEG_26["保险投资收益"] / OP_Q3_26 * 100, 1), 21.5),
    "保险合计占营业利润%": (round((SEG_26["承保"] + SEG_26["保险投资收益"]) / OP_Q3_26 * 100, 1), 32.2),
    "BNSF同比%": (round((SEG_26["BNSF"] / SEG_25["BNSF"] - 1) * 100, 1), 19.3),
    "BHE同比%": (round((SEG_26["BHE"] / SEG_25["BHE"] - 1) * 100, 1), 8.3),
    "制造服务零售同比%": (round((SEG_26["制造服务零售"] / SEG_25["制造服务零售"] - 1) * 100, 1), 11.8),
    "制造服务零售占比%": (round(SEG_26["制造服务零售"] / OP_Q3_26 * 100, 1), 31.8),
    "其他同比%": (round((SEG_26["其他"] / SEG_25["其他"] - 1) * 100, 1), -10.5),
    "BNSF+BHE占比%": (round((SEG_26["BNSF"] + SEG_26["BHE"]) / OP_Q3_26 * 100, 1), 26.3),
    "分部合计Q3(mn)": (sum(SEG_26.values()), 12705),
    # 同比
    "营业Q3同比%": (round((OP_Q3_26 / OP_Q3_25 - 1) * 100, 1), -5.8),
    "净利Q3同比%": (round((NI_Q3_26 / NI_Q3_25 - 1) * 100, 1), -28.2),
    "净利差(亿)": (round((NI_Q3_26 - NI_Q3_25) / 100, 1), -86.8),
    "投资收益差(亿)": (round((GAIN_Q3_26 - GAIN_Q3_25) / 100, 1), -79.0),
    "营业利润差(亿)": (round((OP_Q3_26 - OP_Q3_25) / 100, 1), -7.8),
    "9M营业同比%": (round((OP_9M_26 / OP_9M_25 - 1) * 100, 1), 8.0),
    "9M净利同比%": (round((NI_9M_26 / NI_9M_25 - 1) * 100, 1), 21.2),
    "Q4'25营业vsQ4'24%": (round((OP_Q4_25 / OP_Q4_24 - 1) * 100, 1), -29.8),
    "CSV Q3净利(亿)": (round(q.loc["2026Q3", "net_income"] / 1e8, 1), 221.1),
    "CSV Q3'25净利(亿)": (round(q.loc["2025Q3", "net_income"] / 1e8, 1), 308.0),
    "CSV Q1净利(亿)": (round(q.loc["2026Q1", "net_income"] / 1e8, 1), 101.1),
    "CSV Q3营收(亿)": (round(q.loc["2026Q3", "revenue"] / 1e8, 0), 743),
    # 板块 / 分位
    "金融板块PE": (round(fin[fin.net_income_ttm.notna()].mcap.sum() / fin.net_income_ttm.sum(), 2), 15.76),
    "金融分位%": (round(float(pc[pc.sector.str.startswith("40")].pct_rank.iloc[0]), 1), 76.7),
    "贡献表 delta(亿)": (round(brk_row.delta_bn * 10, 1), -86.8),
    "贡献表 占板块降幅%": (round(brk_row.share_of_sector_delta * 100, 1), 85.3),
    # A 股
    "A股 保险Ⅱ 家数": (int(dins.n), 5),
    "A股 保险Ⅱ 市值(万亿)": (round(dins.mcap / 1e12, 2), 2.77),
    "A股 保险Ⅱ PE": (round(dins.mcap / dins.ttm, 1), 10.1),
    "A股 保险Ⅱ Q3(亿)": (round(dins.np_26q3 / 1e8, 1), -408.1),
    "A股 保险Ⅱ Q3同比%": (round(dins.np_yoy_26q3 * 100, 1), -116.5),
    "A股 多元金融 家数": (int(ddiv.n), 26),
    "A股 多元金融 市值(亿)": (round(ddiv.mcap / 1e8, 0), 4280),
    "A股 多元金融 PE": (round(ddiv.mcap / ddiv.ttm, 1), 15.9),
    "A股 多元金融 Q3(亿)": (round(ddiv.np_26q3 / 1e8, 1), 43.1),
    "A股 40 PE(年化)": (round(sfin.pe_annualized_26q3, 2), 9.42),
    "A股 40 Q3(亿)": (round(sfin.np_26q3 / 1e8, 1), 6350.8),
}

bad = 0
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.06, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

print("\nCSV 单季净利(亿):", [round(q.loc[x, 'net_income'] / 1e8, 1) for x in QS])
print("CSV 单季营收(亿):", [round(q.loc[x, 'revenue'] / 1e8, 0) for x in QS])
print("CSV operating_income 非空数:", int(q.operating_income.notna().sum()), "/", len(q))
print("\nFAIL 数:", bad)
