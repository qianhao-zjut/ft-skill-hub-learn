import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
hc = p[p.sector.str.contains("医疗")]
subs = ["Health Care Distributors", "Health Care Services", "Health Care Facilities", "Managed Health Care", "Health Care Technology"]
s = hc[hc.gics_sub_industry.isin(subs)]
mhc = hc[hc.gics_sub_industry == "Managed Health Care"]
checks = {
    "板块 PE": (round(hc[hc.net_income_ttm.notna()].mcap.sum() / hc.net_income_ttm.sum(), 2), 34.77),
    "板块 TTM 净利(亿)": (round(hc.net_income_ttm.sum() / 1e8, 0), 1969),
    "351020 家数": (len(s), 17),
    "351020 PE": (round(s[s.net_income_ttm.notna()].mcap.sum() / s.net_income_ttm.sum(), 2), 18.43),
    "351020 市值(万亿)": (round(s.mcap.sum() / 1e12, 2), 1.17),
    "UNH 占管理式医疗": (round(mhc[mhc.symbol == "UNH"].mcap.sum() / mhc.mcap.sum(), 3), 0.652),
    "板块亏损家数": (int((hc.net_income_ttm < 0).sum()), 4),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.02, abs(float(exp)) * 0.01)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

src = open(D + "sources.md", encoding="utf-8").read()
print("sources 表格行数:", sum(1 for ln in src.splitlines() if ln.startswith("| ") and ln.count("|") >= 5) - 0)
