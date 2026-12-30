"""255030 综合零售（Broadline Retail）逐篇对账 — 2026-12-28"""
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
CN = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/"
p = pd.read_csv(D + "company-panel.csv")
cq = pd.read_csv(D + "company-quarterly.csv")
sq = pd.read_csv(D + "sector-quarterly.csv").astype({"sector_code": str})
si = pd.read_csv(D + "subindustry-snapshot.csv")

g = p[p.gics_sub_industry == "Broadline Retail"]
cd = p[p.sector.str.contains("可选消费")]
amzn = g[g.symbol == "AMZN"].iloc[0]
ebay = g[g.symbol == "EBAY"].iloc[0]
q = cq[cq.symbol.isin(["AMZN", "EBAY"])].drop_duplicates(["symbol", "quarter"])
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e8
oi = q.pivot_table(index="symbol", columns="quarter", values="operating_income") / 1e8
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e8
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

mcap_bn = g.mcap.sum()
pe = mcap_bn / g.net_income_ttm.sum()
ttm_oi = oi.loc["AMZN", ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]].sum()
ttm_ni = ni.loc["AMZN", ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]].sum()
GAIN_PRETAX = 159.8 + 534.0          # 2026H1 非经营性收益（亿美元）
sector_mcap = cd.mcap.sum()
sector_ni = cd.net_income_ttm.sum()

retail_others = cd[(cd.gics_sub_industry.isin(["Home Improvement Retail", "Apparel Retail", "Automotive Retail",
                                               "Other Specialty Retail", "Computer & Electronics Retail",
                                               "Homefurnishing Retail", "Apparel, Accessories & Luxury Goods",
                                               "Footwear"]))]
cs = p[p.sector.str.contains("必需消费")]
csm = cs[cs.gics_sub_industry == "Consumer Staples Merchandise Retail"]
wmc = csm[csm.symbol.isin(["WMT", "COST"])]

# A 股
d = pd.read_csv(CN + "2025-2026-a-share-single-quarter-industries.csv")
d["ttm"] = d.np_25q4 + d.np_26q1 + d.np_26q2 + d.np_26q3
cn = d[d.industry_cn.isin(["一般零售", "互联网电商", "专业连锁Ⅱ", "旅游零售Ⅱ"])]

checks = {
    # 家数 / 规模
    "255030 家数": (len(g), 2),
    "255030 市值(亿)": (round(mcap_bn / 1e8, 0), 30083),
    "255030 TTM净利(亿)": (round(g.net_income_ttm.sum() / 1e8, 1), 1368.8),
    "255030 PE": (round(pe, 2), 21.98),
    "AMZN 占市值%": (round(amzn.mcap / mcap_bn * 100, 1), 98.6),
    "AMZN 占净利%": (round(amzn.net_income_ttm / g.net_income_ttm.sum() * 100, 1), 98.5),
    "255030 占板块市值%": (round(mcap_bn / sector_mcap * 100, 1), 42.4),
    "255030 占板块净利%": (round(g.net_income_ttm.sum() / sector_ni * 100, 1), 55.9),
    "板块 PE": (round(sector_mcap / sector_ni, 2), 28.93),
    "板块 TTM净利(亿)": (round(sector_ni / 1e8, 1), 2451.8),
    # 单季同比
    "子行业 Q3 净利同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), -2.9),
    "子行业 Q3 营业利润同比%": (round((oi["2026Q3"].sum() / oi["2025Q3"].sum() - 1) * 100, 1), 59.5),
    "子行业 Q3 营收同比%": (round((rev["2026Q3"].sum() / rev["2025Q3"].sum() - 1) * 100, 1), 12.1),
    "AMZN Q3 净利同比%": (round((ni.loc["AMZN", "2026Q3"] / ni.loc["AMZN", "2025Q3"] - 1) * 100, 1), -2.4),
    "AMZN Q3 营业利润同比%": (round((oi.loc["AMZN", "2026Q3"] / oi.loc["AMZN", "2025Q3"] - 1) * 100, 1), 61.2),
    "AMZN Q3 营收同比%": (round((rev.loc["AMZN", "2026Q3"] / rev.loc["AMZN", "2025Q3"] - 1) * 100, 1), 12.1),
    "EBAY Q3 净利同比%": (round((ni.loc["EBAY", "2026Q3"] / ni.loc["EBAY", "2025Q3"] - 1) * 100, 1), -20.6),
    "EBAY Q3 营收同比%": (round((rev.loc["EBAY", "2026Q3"] / rev.loc["EBAY", "2025Q3"] - 1) * 100, 1), 13.8),
    # 估值四口径
    "AMZN TTM 营业利润(亿)": (round(ttm_oi, 1), 1043.7),
    "AMZN TTM 净利(亿)": (round(ttm_ni, 1), 1347.8),
    "AMZN 市值/OI": (round(amzn.mcap / 1e8 / ttm_oi, 2), 28.41),
    "剔重估 PE(税21%)": (round(amzn.mcap / 1e8 / (ttm_ni - GAIN_PRETAX * 0.79), 2), 37.08),
    "剔重估 PE(税25%)": (round(amzn.mcap / 1e8 / (ttm_ni - GAIN_PRETAX * 0.75), 2), 35.83),
    "OI×79% 折净利 PE": (round(amzn.mcap / 1e8 / (ttm_oi * 0.79), 2), 35.96),
    "AMZN 剔上年重估后 Q3 同比%": (round((ni.loc["AMZN", "2026Q3"] / (ni.loc["AMZN", "2025Q3"] - 95 * 0.79) - 1) * 100, 0), 51),
    "板块剔重估后 PE": (round((sector_mcap / 1e8) / (sector_ni / 1e8 - GAIN_PRETAX * 0.79), 1), 37.3),
    "板块 Q2 净利(亿)": (round(sq[(sq.sector_code == "25") & (sq.quarter == "2026Q2")].net_income_bn.iloc[0] * 10, 0), 939),
    "板块 Q2 净利同比%": (round(sq[(sq.sector_code == "25") & (sq.quarter == "2026Q2")].ni_yoy.iloc[0] * 100, 0), 105),
    # 可比组
    "其余16家零售 市值(亿)": (round(retail_others.mcap.sum() / 1e8, 0), 10507),
    "其余16家零售 PE": (round(retail_others[retail_others.net_income_ttm.notna()].mcap.sum() / retail_others.net_income_ttm.sum(), 2), 20.94),
    "其余16家零售 TTM净利(亿)": (round(retail_others.net_income_ttm.sum() / 1e8, 1), 501.7),
    "301010 市值(亿)": (round(csm.mcap.sum() / 1e8, 0), 15836),
    "301010 PE": (round(csm[csm.net_income_ttm.notna()].mcap.sum() / csm.net_income_ttm.sum(), 2), 40.73),
    "301010 TTM净利(亿)": (round(csm.net_income_ttm.sum() / 1e8, 1), 388.8),
    "WMT+COST 占301010市值%": (round(wmc.mcap.sum() / csm.mcap.sum() * 100, 1), 91.8),
    "WMT+COST 占301010净利%": (round(wmc.net_income_ttm.sum() / csm.net_income_ttm.sum() * 100, 1), 78.7),
    "301010 剔WMT+COST PE": (round((csm.mcap.sum() - wmc.mcap.sum()) / (csm.net_income_ttm.sum() - wmc.net_income_ttm.sum()), 2), 15.65),
    "AMZN PB": (round(amzn.pb_ratio, 2), 4.83),
    "EBAY PB": (round(ebay.pb_ratio, 2), 9.80),
    "AMZN 富途PE": (round(amzn.pe_futu, 2), 22.17),
    "EBAY 富途PE": (round(ebay.pe_futu, 2), 21.42),
    # A 股
    "A股 一般零售 家数": (int(cn[cn.industry_cn == "一般零售"].n.iloc[0]), 62),
    "A股 一般零售 市值(亿)": (round(cn[cn.industry_cn == "一般零售"].mcap.iloc[0] / 1e8, 0), 4263),
    "A股 一般零售 TTM净利(亿)": (round(cn[cn.industry_cn == "一般零售"].ttm.iloc[0] / 1e8, 0), -217),
    "A股 互联网电商 家数": (int(cn[cn.industry_cn == "互联网电商"].n.iloc[0]), 19),
    "A股 互联网电商 PE": (round((cn[cn.industry_cn == "互联网电商"].mcap.iloc[0] / cn[cn.industry_cn == "互联网电商"].ttm.iloc[0]), 1), 34.7),
    "A股 互联网电商 Q3同比%": (round(cn[cn.industry_cn == "互联网电商"].np_yoy_26q3.iloc[0] * 100, 1), 48.0),
    "A股 专业连锁 PE": (round((cn[cn.industry_cn == "专业连锁Ⅱ"].mcap.iloc[0] / cn[cn.industry_cn == "专业连锁Ⅱ"].ttm.iloc[0]), 1), 75.3),
    "A股 旅游零售 PE": (round((cn[cn.industry_cn == "旅游零售Ⅱ"].mcap.iloc[0] / cn[cn.industry_cn == "旅游零售Ⅱ"].ttm.iloc[0]), 1), 29.8),
    "A股 四块合计市值(亿)": (round(cn.mcap.sum() / 1e8, 0), 6892),
    "A股 四块合计家数": (int(cn.n.sum()), 90),
}

bad = 0
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

print("\n单季净利序列(亿):", [round(ni[c].sum(), 1) for c in QS])
print("单季营业利润序列(亿):", [round(oi[c].sum(), 1) for c in QS])
print("单季营收序列(亿):", [round(rev[c].sum(), 0) for c in QS])
print("板块单季净利(亿):", [round(r.net_income_bn * 10, 0) for r in sq[sq.sector_code == "25"].itertuples()])
print("AMZN 单季净利(亿):", [round(ni.loc['AMZN', c], 1) for c in QS])
print("AMZN 单季营业利润(亿):", [round(oi.loc['AMZN', c], 1) for c in QS])
print("\n未通过项数:", bad)
