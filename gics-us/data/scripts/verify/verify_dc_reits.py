"""第 40 轮专项对账：60108050 数据中心 REIT（EQIX/DLR）多口径估值、TTM 调节项、EV/EBITDA 与外部对照。FAIL 退出码 1。"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data"
t = pd.read_csv(D / "dc-reits.csv")
ffo = pd.read_csv(D / "reit-ffo.csv")
rv = pd.read_csv(D / "reit-valuation.csv")
q = pd.read_csv(D / "company-quarterly.csv")

checks = []


def add(name, got, exp, tol=0.01):
    checks.append((name, got, exp, tol))


add("行数与代码", (len(t), sorted(t.sub_industry_code.astype(str).unique().tolist())), (2, ["60108050"]), 0)
add("BS 统一 2026-09-30", int((t.bs_date == "2026-09-30").sum()), 2, 0)

eq = t[t.symbol == "EQIX"].iloc[0]
dl = t[t.symbol == "DLR"].iloc[0]

# 与 reit-ffo.csv / reit-valuation.csv 同源交叉断言
for r in [eq, dl]:
    f = ffo[ffo.symbol == r.symbol].iloc[0]
    add(f"{r.symbol} 真 FFO 与 reit-ffo 完全一致", abs(r.ffo_ttm_nareit_usd - f.ffo_ttm), 0.0, 1.0)
    add(f"{r.symbol} 真 P/FFO 与 reit-ffo 一致", round(r.p_ffo_nareit, 2), round(f.p_ffo, 2), 0.001)
    rvv = rv[rv.symbol == r.symbol].iloc[0]
    add(f"{r.symbol} P/CFO 与 reit-valuation 一致", round(r.p_cfo, 4), round(r.mcap_usd / rvv.cfo_ttm, 4), 0.0001)

# 单家权威倍数
add("EQIX 自算 PE", round(eq.pe_self, 2), 64.45, 0.005)
add("DLR 自算 PE", round(dl.pe_self, 2), 72.57, 0.005)
add("EQIX 真 P/FFO", round(eq.p_ffo_nareit, 2), 34.32, 0.005)
add("DLR 真 P/FFO", round(dl.p_ffo_nareit, 2), 21.82, 0.005)
add("DLR Core FFO(ex-promote) TTM(亿)", round(dl.core_ffo_ex_promote_ttm_usd / 1e8, 2), 29.29, 0.005)
add("DLR P/Core FFO(ex-promote)", round(dl.p_core_ffo_ex_promote, 2), 22.95, 0.005)
add("DLR TTM promote 含额(亿)", round(dl.promote_in_ttm_usd / 1e8, 5), 1.87871, 0.00001)
add("EQIX AFFO TTM(亿)", round(eq.affo_ttm_usd / 1e8, 2), 42.66, 0.005)
add("DLR 表观 AFFO TTM(亿)", dl.affo_ttm_usd / 1e8, 27.18722, 1e-6)
add("DLR 正常化 AFFO TTM(亿)", dl.affo_ttm_norm_usd / 1e8, 25.30851, 1e-6)
add("EQIX P/AFFO 表观", round(eq.p_affo_reported, 2), 24.90, 0.005)
add("DLR P/AFFO 表观", round(dl.p_affo_reported, 2), 24.73, 0.005)
add("EQIX P/AFFO 正常化", round(eq.p_affo_norm, 2), 24.90, 0.005)
add("DLR P/AFFO 正常化", round(dl.p_affo_norm, 2), 26.57, 0.005)
add("EQIX SBC TTM(亿)", round(eq.sbc_ttm_usd / 1e8, 2), 5.42, 0.005)
add("DLR SBC TTM(亿)", dl.sbc_ttm_usd / 1e8, 0.82403, 1e-6)
add("EQIX P/(AFFO−SBC)", round(eq.p_affo_after_sbc, 2), 28.52, 0.005)
add("DLR P/(AFFO−SBC)", round(dl.p_affo_after_sbc, 2), 27.46, 0.005)
add("EQIX recurring capex TTM(亿)", round(eq.recurring_capex_ttm_usd / 1e8, 2), 2.88, 0.005)
add("DLR recurring capex TTM(亿)", round(dl.recurring_capex_ttm_usd / 1e8, 2), 4.11, 0.005)
add("EQIX recurring capex 占正常化 AFFO%", round(eq.recurring_capex_pct_of_affo_norm, 2), 6.75, 0.005)
add("DLR recurring capex 占正常化 AFFO%", round(dl.recurring_capex_pct_of_affo_norm, 2), 16.23, 0.005)

# DLR P/(FFO - promote) 派生数验证（正文 23.23）
add("DLR P/(FFO−promote)", round(dl.mcap_usd / (dl.ffo_ttm_nareit_usd - dl.promote_in_ttm_usd), 2), 23.23, 0.005)
add("EQIX Q4 recurring capex 相对非经常 capex 指引中点倍数",
    round(((eq.nonrec_capex_guide_low_usd + eq.nonrec_capex_guide_high_usd) / 2) / eq.recurring_capex_ttm_usd, 1), 18.1, 0.1)

# 债务与 EV/EBITDA（自算净债杠杆与公司口径并列）
add("EQIX 总债务(亿)", round(eq.total_debt_usd / 1e8, 2), 250.25, 0.005)
add("EQIX 净债务(亿)", round(eq.net_debt_usd / 1e8, 2), 226.63, 0.005)
add("EQIX EV(亿)", round(eq.ev_incl_nci_usd / 1e8, 2), 1288.99, 0.01)
add("EQIX Adj EBITDA TTM(亿)", round(eq.adj_ebitda_ttm_usd / 1e8, 2), 51.48, 0.005)
add("EQIX EV/Adj EBITDA", round(eq.ev_adj_ebitda, 2), 25.04, 0.005)
add("EQIX 自算净债/Adj EBITDA", round(eq.self_net_debt_to_adj_ebitda_x, 2), 4.40, 0.005)

add("DLR 总债务(亿)", dl.total_debt_usd / 1e8, 194.94615, 1e-6)
add("DLR EV(亿)", round(dl.ev_incl_nci_usd / 1e8, 2), 888.11, 0.01)
add("DLR Adj EBITDA TTM(亿)", dl.adj_ebitda_ttm_usd / 1e8, 37.32434, 1e-6)
add("DLR EV/Adj EBITDA", round(dl.ev_adj_ebitda, 2), 23.79, 0.005)
add("DLR 自算净债/Adj EBITDA", round(dl.self_net_debt_to_adj_ebitda_x, 2), 5.01, 0.005)
add("DLR 公司自报净杠杆", round(dl.company_reported_net_lev_x, 2), 5.20, 0.005)
add("DLR 优先股清算价值(亿)", round(dl.preferred_liq_usd / 1e8, 2), 7.55, 0.005)
add("DLR NCI 债权合计(亿)", round(dl.nci_claim_usd / 1e8, 2), 21.28, 0.005)
add("2 家优先+NCI 合计(亿)", round((eq.nci_claim_usd + dl.preferred_liq_usd + dl.nci_claim_usd) / 1e8, 2), 29.08, 0.005)
add("2 家总债务合计(亿)", round((eq.total_debt_usd + dl.total_debt_usd) / 1e8, 2), 445.20, 0.005)
add("2 家现金合计(亿)", round((eq.cash_usd + dl.cash_usd) / 1e8, 2), 31.65, 0.005)
add("2 家 EV 合计(亿美元一位小数)", round(t.ev_incl_nci_usd.sum() / 1e8, 1), 2177.1, 0.01)
add("2 家 Adj EBITDA 合计(亿)", round(t.adj_ebitda_ttm_usd.sum() / 1e8, 2), 88.80, 0.005)

# 前瞻指引倍数
add("EQIX 前瞻 P/指引每股中点", round(eq.p_guidance_per_share, 2), 24.44, 0.005)
add("DLR 前瞻 P/指引每股中点", round(dl.p_guidance_per_share, 2), 21.54, 0.005)
add("DLR TTM ex-promote 每股加总", round(1.86 + 2.04 + 2.13 + 2.10, 2), 8.13, 0.005)
add("DLR 按 TTM 每股加总的前瞻倍数", round(dl.price_usd / 8.13, 2), 22.06, 0.005)

# 合并整体法（对齐地产 README 与 verify_reit_ffo）
add("合并 PE 整体法", round(t.mcap_usd.sum() / t.ni_ttm_usd.sum(), 2), 67.37, 0.005)
add("合并真 P/FFO（对齐地产 README 28.08）", round(t.mcap_usd.sum() / t.ffo_ttm_nareit_usd.sum(), 2), 28.08, 0.005)
add("合并 P/FFO 与 verify_reit_ffo 同值", round((rv[rv.gics_sub_industry == "Data Center REITs"].mcap.sum()) / (rv[rv.gics_sub_industry == "Data Center REITs"].ffo_ttm_true.sum()), 2), 28.08, 0.001)
add("合并 P/AFFO 表观", round(t.mcap_usd.sum() / t.affo_ttm_usd.sum(), 2), 24.83, 0.005)
add("合并 P/AFFO 正常化", round(t.mcap_usd.sum() / t.affo_ttm_norm_usd.sum(), 2), 25.52, 0.005)
add("合并 P/(AFFO−SBC)", round(t.mcap_usd.sum() / t.affo_after_sbc_usd.sum(), 2), 28.10, 0.005)
add("合并 P/CFO", round(t.mcap_usd.sum() / t.cfo_ttm_usd.sum(), 2), 25.26, 0.005)
add("合并 EV/Adj EBITDA", round(t.ev_incl_nci_usd.sum() / t.adj_ebitda_ttm_usd.sum(), 2), 24.52, 0.005)
add("合并 AFFO 表观和(亿)", round(t.affo_ttm_usd.sum() / 1e8, 2), 69.85, 0.005)
add("合并正常化 AFFO 和(亿)", round(t.affo_ttm_norm_usd.sum() / 1e8, 2), 67.97, 0.005)
add("合并扣 SBC AFFO 和(亿)", round(t.affo_after_sbc_usd.sum() / 1e8, 2), 61.72, 0.005)

# 股息率
add("EQIX 预计年分红/市值股息率%", round(20.37e8 / eq.mcap_usd * 100, 2), 1.92, 0.005)
add("DLR 年化季度股息/股价股息率%", round(4.88 / dl.price_usd * 100, 2), 2.72, 0.005)

# 8 季序列逐季对账
qs = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
exp_q = {
    "EQIX": {"revenue": [22.61, 22.25, 22.56, 23.16, 24.20, 24.44, 26.25, 25.71],
             "net_income": [-0.14, 3.43, 3.68, 3.74, 2.65, 4.15, 4.79, 4.89]},
    "DLR": {"revenue": [14.36, 14.08, 14.93, 15.77, 16.35, 16.35, 19.24, 19.02],
            "net_income": [1.90, 1.10, 10.32, 0.68, 0.99, 1.79, 4.53, 1.95]},
}
for s in ["EQIX", "DLR"]:
    ser = q[q.symbol == s].set_index("quarter").reindex(qs)
    for col in ["revenue", "net_income"]:
        got = [round(v / 1e8, 2) for v in ser[col]]
        add(f"{s} {col} 8季序列最大差", max(abs(a - b) for a, b in zip(got, exp_q[s][col])), 0.0, 0.001)
add("EQIX Q3 营收同比%", round(2571 / 2316 * 100 - 100, 2), 11.01, 0.005)
add("EQIX Q3 经常性收入同比%", round(2442 / 2215 * 100 - 100, 2), 10.25, 0.005)
add("EQIX Q3 GAAP 净利同比%", round(489 / 374 * 100 - 100, 2), 30.75, 0.005)
add("DLR Q3 营收同比%", round((q[q.symbol == "DLR"].set_index("quarter").loc["2026Q3", "revenue"] / q[q.symbol == "DLR"].set_index("quarter").loc["2025Q3", "revenue"] - 1) * 100, 2), 20.62, 0.005)
add("DLR Q3 GAAP 净利同比%(panel)", round((q[q.symbol == "DLR"].set_index("quarter").loc["2026Q3", "net_income"] / q[q.symbol == "DLR"].set_index("quarter").loc["2025Q3", "net_income"] - 1) * 100, 2), 188.07, 0.005)

# 房地产子行业对照抽查（正文表值）
for sub_name, exp_pffo, exp_pcfo in [("Retail REITs", 15.32, 16.22), ("Telecom Tower REITs", 18.79, 17.16), ("Health Care REITs", 45.15, 39.88), ("Data Center REITs", 28.08, 25.26)]:
    g = rv[rv.gics_sub_industry == sub_name]
    pg = g[g.ffo_ttm_true.notna()]
    add(f"子行业对照 {sub_name} P/FFO", round(pg.mcap.sum() / pg.ffo_ttm_true.sum(), 2), exp_pffo, 0.005)
    add(f"子行业对照 {sub_name} P/CFO", round(g.mcap.sum() / g.cfo_ttm.sum(), 2), exp_pcfo, 0.005)

n_ok = n_fail = 0
for name, got, exp, tol in checks:
    if isinstance(got, tuple):
        ok = got == exp
    elif tol == 0:
        ok = got == exp
    else:
        ok = abs(float(got) - float(exp)) <= tol
    if ok:
        n_ok += 1
        print(f"OK  {name}: 实际 {got} / 文档 {exp}")
    else:
        n_fail += 1
        print(f"FAIL {name}: 实际 {got} / 文档 {exp}")
print(f"汇总 OK={n_ok} FAIL={n_fail}")
sys.exit(1 if n_fail else 0)
