import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
cd = p[p.sector.str.contains("可选消费")]
h = cd[cd.gics_sub_industry == "Hotels, Resorts & Cruise Lines"]
ota = h[h.symbol.isin(["BKNG", "EXPE", "ABNB"])]
br = h[h.symbol.isin(["MAR", "HLT"])]
cr = h[h.symbol.isin(["RCL", "CCL", "NCLH"])]
cq = pd.read_csv(D + "company-quarterly.csv")
q = cq[cq.symbol.isin(set(h.symbol))].drop_duplicates(["symbol", "quarter"])
ni = q.pivot_table(index="symbol", columns="quarter", values="net_income") / 1e9
rev = q.pivot_table(index="symbol", columns="quarter", values="revenue") / 1e9
qi = q.groupby("quarter").net_income.sum() / 1e8


def pe(s):
    return round(s.mcap.sum() / s.net_income_ttm.sum(), 2)


checks = {
    "家数": (len(h), 8),
    "市值(亿)": (round(h.mcap.sum() / 1e8, 0), 5656),
    "PE": (pe(h), 29.08),
    "TTM净利(亿)": (round(h.net_income_ttm.sum() / 1e8, 0), 195),
    "占可选消费%": (round(h.mcap.sum() / cd.mcap.sum() * 100, 1), 8.0),
    "OTA 市值占比%": (round(ota.mcap.sum() / h.mcap.sum() * 100, 1), 44.2),
    "OTA PE": (pe(ota), 37.12),
    "OTA 利润占比%": (round(ota.net_income_ttm.sum() / h.net_income_ttm.sum() * 100, 1), 34.7),
    "品牌 市值占比%": (round(br.mcap.sum() / h.mcap.sum() * 100, 1), 32.4),
    "品牌 PE": (pe(br), 42.13),
    "品牌 利润占比%": (round(br.net_income_ttm.sum() / h.net_income_ttm.sum() * 100, 1), 22.4),
    "邮轮 市值占比%": (round(cr.mcap.sum() / h.mcap.sum() * 100, 1), 23.3),
    "邮轮 PE": (pe(cr), 15.79),
    "邮轮 利润占比%": (round(cr.net_income_ttm.sum() / h.net_income_ttm.sum() * 100, 1), 43.0),
    "BKNG 占子行业%": (round(h[h.symbol == "BKNG"].mcap.iloc[0] / h.mcap.sum() * 100, 1), 20.1),
    "Q3 净利同比%": (round((ni["2026Q3"].sum() / ni["2025Q3"].sum() - 1) * 100, 1), 14.5),
    "Q3 营收同比%": (round((rev["2026Q3"].sum() / rev["2025Q3"].sum() - 1) * 100, 1), 8.0),
    "Q3 净利(亿)": (round(qi["2026Q3"], 0), 84),
    "邮轮 Q3 占%": (round(ni[ni.index.isin(cr.symbol)]["2026Q3"].sum() * 1e9 / (qi["2026Q3"] * 1e8) * 100, 0), 49),
    "ABNB Q3 同比%": (round((ni.loc["ABNB", "2026Q3"] / ni.loc["ABNB", "2025Q3"] - 1) * 100, 0), 38),
    "HLT Q3 同比%": (round((ni.loc["HLT", "2026Q3"] / ni.loc["HLT", "2025Q3"] - 1) * 100, 0), 28),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.6, abs(float(exp)) * 0.025)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
