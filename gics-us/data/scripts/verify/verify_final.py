import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
pc = pd.read_csv(D + "sector-pe-percentile.csv").set_index("sector")
sn = pd.read_csv(D + "sector-snapshot.csv").set_index("sector")
p = pd.read_csv(D + "company-panel.csv")
f = p[p.sector.str.contains("金融")]
banks = f[f.gics_sub_industry == "Diversified Banks"]

# 2026-12-29 第 35 轮 DEF 14A 清理与主文档补缺后同步期望值
checks = {
    "金融 PE": (round(f[f.net_income_ttm.notna()].mcap.sum() / f.net_income_ttm.sum(), 2), 15.76),
    "银行 PE": (round(banks[banks.net_income_ttm.notna()].mcap.sum() / banks.net_income_ttm.sum(), 2), 11.08),
    "银行 PB 中位": (round(banks.pb_ratio.median(), 2), 1.29),
    "JPM 占银行市值": (round(banks[banks.symbol == "JPM"].mcap.sum() / banks.mcap.sum(), 3), 0.461),
    "医疗分位": (pc.loc["35 医疗保健", "pct_rank"], 96.7),
    "IT 分位": (pc.loc["45 信息技术", "pct_rank"], 26.7),
    "IT PE 重建": (pc.loc["45 信息技术", "pe_current"], 26.34),
    "金融分位": (pc.loc["40 金融", "pct_rank"], 76.7),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) < max(0.02, abs(float(exp)) * 0.01)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
