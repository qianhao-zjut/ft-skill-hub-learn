"""第 37 轮专项对账：REIT 公司披露真 FFO（data/reit-ffo.csv + reit-valuation.csv 接入校验）。FAIL 时退出码 1。"""
import sys
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
f = pd.read_csv(D + "reit-ffo.csv")
v = pd.read_csv(D + "reit-valuation.csv")
m = pd.read_csv(D + "reit-ffo.csv")  # mcap 口径一致

checks = []


def add(name, got, exp, tol=0.02):
    checks.append((name, got, exp, tol))


cov = f[f.ffo_ttm.notna()]
both = f[f.ttm_4q_vs_9m_diff.notna()]
consistent = both[both.ttm_4q_vs_9m_diff.abs() < 0.02]
pure_nareit = cov[cov.ffo_basis.isin(["Nareit FFO", "Real Estate FFO", "FFO (unqualified)"])]
missing_syms = sorted(f[f.ffo_ttm.isna()].symbol.tolist())

add("样本行数", len(f), 29, 0)
add("真 FFO TTM 覆盖家数", len(cov), 26, 0)
add("真 FFO 覆盖市值占比%", round(cov.mcap.sum() / f.mcap.sum() * 100, 2), 94.75, 0.01)
add("未覆盖公司仅为 CBRE/CSGP/WY", ",".join(missing_syms), "CBRE,CSGP,WY", 0)
add("可双路径互验家数", len(both), 22, 0)
add("双路径差 <2% 家数", len(consistent), 21, 0)
add("最大跨路径差绝对值<3%（BXP）", round(f.ttm_4q_vs_9m_diff.abs().max(), 4), 0.0255, 0.0002)
add("覆盖 26 家整体 P/FFO", round(cov.mcap.sum() / cov.ffo_ttm.sum(), 2), 22.01, 0.01)
add("覆盖 26 家对照 PE", round(cov.mcap.sum() / cov.net_income_ttm.sum(), 2), 36.49, 0.01)
add("纯 Nareit/Real Estate FFO 家数", len(pure_nareit), 24, 0)
add("纯 Nareit 24 家整体 P/FFO", round(pure_nareit.mcap.sum() / pure_nareit.ffo_ttm.sum(), 2), 21.75, 0.01)

for sym, exp_pf in [("SPG", 16.71), ("O", 14.23), ("EQIX", 34.32), ("DLR", 21.82), ("AMT", 18.91), ("HST", 11.23), ("IRM", 36.19)]:
    r = f[f.symbol == sym].iloc[0]
    add(f"{sym} P/FFO", round(r.mcap / r.ffo_ttm, 2), exp_pf, 0.01)
    assert r.ffo_ttm > 0

well = f[f.symbol == "WELL"].iloc[0]
add("WELL Nareit FFO TTM(亿)", round(well.ffo_ttm / 1e8, 1), 26.1, 0.1)
add("WELL Normalized FFO 参考 TTM(亿)", round(well.norm_or_core_ffo_ttm / 1e8, 1), 45.3, 0.1)
assert well.norm_or_core_ffo_ttm > well.ffo_ttm * 1.5

pld = f[f.symbol == "PLD"].iloc[0]
add("PLD Core FFO TTM(亿)", round(pld.ffo_ttm / 1e8, 1), 59.3, 0.1)
assert abs(pld.ttm_4q_vs_9m_diff) < 0.001

# reit-valuation.csv 同口径合并校验
mrg = v[v.ffo_ttm_true.notna()]
add("reit-valuation 接入真 FFO 家数", len(mrg), 26, 0)
add("reit-valuation 真 FFO 与源表一致最大偏差", float((mrg.ffo_ttm_true - mrg.symbol.map(cov.set_index("symbol").ffo_ttm)).abs().max()), 0, 1)
add("同 26 家 P/CFO", round(mrg.mcap.sum() / mrg.cfo_ttm.sum(), 2), 20.96, 0.01)
add("零售 REIT 5/5 真 P/FFO", round(v[v.gics_sub_industry == "Retail REITs"].mcap.sum() / v[v.gics_sub_industry == "Retail REITs"].ffo_ttm_true.sum(), 2), 15.32, 0.01)
add("数据中心 2/2 真 P/FFO", round(v[v.gics_sub_industry == "Data Center REITs"].mcap.sum() / v[v.gics_sub_industry == "Data Center REITs"].ffo_ttm_true.sum(), 2), 28.08, 0.01)

n_fail = 0
n_ok = 0
for name, got, exp, tol in checks:
    ok = got == exp if tol == 0 else abs(float(got) - float(exp)) <= tol
    if ok:
        n_ok += 1
        print(f"OK  {name}: 实际 {got} / 文档 {exp}")
    else:
        n_fail += 1
        print(f"FAIL {name}: 实际 {got} / 文档 {exp}")
print(f"汇总 OK={n_ok} FAIL={n_fail}")
sys.exit(1 if n_fail else 0)
