import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
re_ = p[p.sector.str.contains("房地产")]
v = pd.read_csv(D + "reit-valuation.csv")
rr = v[v.gics_sub_industry == "Retail REITs"]
ok = v[v.cfo_ttm.notna()]
checks = {
    "板块 PE": (round(re_[re_.net_income_ttm.notna()].mcap.sum() / re_.net_income_ttm.sum(), 2), 36.31),
    "板块家数": (len(re_), 29),
    "亏损家数": (int((re_.net_income_ttm < 0).sum()), 1),
    "板块 P/CFO": (round(ok.mcap.sum() / ok.cfo_ttm.sum(), 2), 21.19),
    "CFO 覆盖家数": (len(ok), 29),
    "CFO 覆盖市值%": (round(ok.mcap.sum() / re_.mcap.sum() * 100, 0), 100),
    "零售 REIT 市值(亿)": (round(rr.mcap.sum() / 1e8, 0), 1817),
    "零售 PE": (round(rr[rr.net_income_ttm.notna()].mcap.sum() / rr.net_income_ttm.sum(), 2), 21.68),
    "零售 P/CFO": (round(rr[rr.cfo_ttm.notna()].mcap.sum() / rr[rr.cfo_ttm.notna()].cfo_ttm.sum(), 2), 16.22),
    "SPG PE": (round(rr[rr.symbol == "SPG"].pe.iloc[0], 1), 16.1),
    "SPG P/CFO": (round(rr[rr.symbol == "SPG"].p_cfo.iloc[0], 1), 19.6),
    "O PE": (round(rr[rr.symbol == "O"].pe.iloc[0], 1), 40.3),
    "O P/CFO": (round(rr[rr.symbol == "O"].p_cfo.iloc[0], 1), 13.8),
    "SPG P/FFO(年化)": (round(rr[rr.symbol == "SPG"].mcap.iloc[0] / 1e9 / (1.277 * 4), 1), 16.6),
}
for k, (got, exp) in checks.items():
    ok_ = abs(float(got) - float(exp)) <= max(0.11, abs(float(exp)) * 0.02)
    print(f"{'OK ' if ok_ else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
