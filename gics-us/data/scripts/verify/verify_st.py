import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
st = p[p.sector.str.contains("必需消费")]
bv = st[st.gics_sub_industry == "Soft Drinks & Non-alcoholic Beverages"]
dist = st[st.gics_sub_industry == "Distillers & Vintners"]
ret = st[st.gics_sub_industry == "Consumer Staples Merchandise Retail"]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.sector.str.contains("必需消费") & cq.quarter.isin(["2025Q3", "2026Q3"])].drop_duplicates(["symbol", "quarter"])
pv = q.pivot_table(index="symbol", columns="quarter", values="net_income")
three = pv.loc[[s for s in ["KO", "PEP", "MNST"] if s in pv.index]]
checks = {
    "板块 PE": (round(st[st.net_income_ttm.notna()].mcap.sum() / st.net_income_ttm.sum(), 2), 29.69),
    "PE 中位": (round(st.pe_futu.median(), 1), 20.1),
    "302010 市值(亿)": (round((bv.mcap.sum() + dist.mcap.sum()) / 1e8, 0), 7683),
    "302010 占板块%": (round((bv.mcap.sum() + dist.mcap.sum()) / st.mcap.sum() * 100, 1), 20.2),
    "饮料4家 PE": (round(bv[bv.net_income_ttm.notna()].mcap.sum() / bv.net_income_ttm.sum(), 2), 24.98),
    "零售5家 PE": (round(ret[ret.net_income_ttm.notna()].mcap.sum() / ret.net_income_ttm.sum(), 2), 40.73),
    "WMT+COST 占板块%": (round(st[st.symbol.isin(["WMT", "COST"])].mcap.sum() / st.mcap.sum() * 100, 1), 38.2),
    "剔 KDP 后 3 家同比%": (round((three["2026Q3"].sum() / three["2025Q3"].sum() - 1) * 100, 1), 11.9),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.15, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

sq = pd.read_csv(D + "sector-quarterly.csv")
e = sq[sq.sector.str.contains("必需消费")].set_index("quarter")
print("Q3 净利同比 %.1f%% (文档 +16.6)" % ((e.loc["2026Q3", "net_income_bn"] / e.loc["2025Q3", "net_income_bn"] - 1) * 100))
print("Q3 营收同比 %.1f%% (文档 +6.7)" % ((e.loc["2026Q3", "revenue_bn"] / e.loc["2025Q3", "revenue_bn"] - 1) * 100))
