"""第 38 轮专项对账：中游（10102040）净债务、NCI 匹配 EV 与公司披露 Adjusted EBITDA TTM。FAIL 退出码 1。"""
import sys
import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
v = pd.read_csv(D + "company-ev.csv")
ce = pd.read_csv(D + "company-ebitda.csv")
es = pd.read_csv(D + "ebitda-subindustry.csv")

checks = []


def add(name, got, exp, tol=0.02):
    checks.append((name, got, exp, tol))


add("company-ev 行数", len(v), 5, 0)
add("BS 日期全部 2026-09-30", int((v.bs_date == "2026-09-30").sum()), 5, 0)
add("Adj EBITDA 覆盖家数", int(v.adj_ebitda_ttm_usd.notna().sum()), 5, 0)
add("GAAP EBITDA 覆盖家数", int(v.gaap_ebitda_ttm_usd.notna().sum()), 5, 0)
add("三路径最大相对差<0.5%家数", int((v.adj_ttm_max_diff < 0.005).sum()), 5, 0)
add("三路径最大相对差精确为0%家数", int((v.adj_ttm_max_diff.abs() < 1e-9).sum()), 5, 0)

# EV 恒等式逐家成立
max_ev_err = float(((v.ev_ex_nci_usd - (v.mcap_usd + v.net_debt_usd + v.preferred_claim_usd)).abs()).max() / 1e6)
add("EV 恒等式最大绝对误差(百万美元)", max_ev_err, 0.0, 0.01)

exp_ev_adj = {"WMB": 15.95, "KMI": 11.76, "TRGP": 14.97, "LNG": 11.37, "OKE": 11.45}
exp_adj_ttm = {"WMB": 82.47, "KMI": 91.89, "TRGP": 58.51, "LNG": 80.84, "OKE": 85.01}
exp_gaap_eb = {"WMB": 70.76, "KMI": 78.13, "TRGP": 58.24, "LNG": 80.17, "OKE": 76.69}
for sym in exp_ev_adj:
    r = v[v.symbol == sym].iloc[0]
    add(f"{sym} EV/Adj EBITDA", round(r.ev_adj_ebitda, 2), exp_ev_adj[sym], 0.005)
    add(f"{sym} Adj EBITDA TTM(亿)", round(r.adj_ebitda_ttm_usd / 1e8, 2), exp_adj_ttm[sym], 0.01)
    add(f"{sym} GAAP EBITDA TTM(亿)", round(r.gaap_ebitda_ttm_usd / 1e8, 2), exp_gaap_eb[sym], 0.01)
    # 与 company-ebitda.csv 同源一致
    ce_v = ce[ce.symbol == sym].iloc[0].ebitda_ttm
    add(f"{sym} GAAP EBITDA 与 company-ebitda 一致", abs(r.gaap_ebitda_ttm_usd - ce_v) / 1e6, 0, 0.01)

add("5 家整体 EV/Adj EBITDA（各自匹配 NCI 口径）", round(v.ev_matched_usd.sum() / v.adj_ebitda_ttm_usd.sum(), 2), 12.95, 0.01)
add("统一全含 NCI 分子机械对照 EV/Adj EBITDA", round(v.ev_incl_nci_usd.sum() / v.adj_ebitda_ttm_usd.sum(), 2), 12.99, 0.01)
add("5 家整体 GAAP EV/EBITDA（含 NCI EV）", round(v.ev_incl_nci_usd.sum() / v.gaap_ebitda_ttm_usd.sum(), 2), 14.23, 0.005)
add("5 家整体自算 PE", round(v.mcap_usd.sum() / v.ni_ttm_usd.sum(), 2), 22.19, 0.01)
add("净债务+NCI 占 EV_incl 比重%", round((v.net_debt_usd.sum() + v.nci_claim_usd.sum()) / v.ev_incl_nci_usd.sum() * 100, 2), 30.20, 0.01)

# 独立披露交叉锚
add("KMI 公司直披 LTM Adj EBITDA 与解析差%", round((v[v.symbol == "KMI"].adj_ebitda_ttm_usd.iloc[0] / v[v.symbol == "KMI"].kmi_disclosed_ltm_adj_ebitda_usd.iloc[0] - 1) * 100, 4), 0.0, 0.001)
wmb = v[v.symbol == "WMB"].iloc[0]
add("WMB 扣 8.57 亿设备款后净债/Adj EBITDA（对公告 3.80x）", round((wmb.net_debt_usd - 8.57e8) / wmb.adj_ebitda_ttm_usd, 2), 3.80, 0.005)
oke = v[v.symbol == "OKE"].iloc[0]
add("OKE 额外扣除 40 亿收购现金后 EV/Adj EBITDA", round((oke.ev_matched_usd - oke.cash_held_for_acq_usd) / oke.adj_ebitda_ttm_usd, 2), 10.98, 0.01)

# EBITDA 表变化严格无外溢：仅中游 WMB 增加 1 家
add("company-ebitda 总 EBITDA 非空家数", int(ce.ebitda_ttm.notna().sum()), 146, 0)
add("非中游子行业 D&A 非空家数不变(175)", int(ce[ce.gics_sub_industry != "Oil & Gas Storage & Transportation"].da_ttm.notna().sum()), 175, 0)
er = es[es.gics_sub_industry == "Oil & Gas Storage & Transportation"].iloc[0]
add("ebitda-subindustry 中游覆盖 100%", round(er.coverage_mcap, 4), 1.0, 0)
add("ebitda-subindustry 中游 EBITDA 利润率%", round(er.ebitda_margin * 100, 2), 30.90, 0.01)
add("ebitda-subindustry 中游 D&A/EBITDA%", round(er.da_to_ebitda * 100, 2), 26.54, 0.01)

# NCI 口径配对标注
exp_basis = {"WMB": "incl_nci", "KMI": "excl_nci", "TRGP": "excl_nci", "LNG": "incl_nci", "OKE": "incl_nci"}
for sym, b in exp_basis.items():
    r = v[v.symbol == sym].iloc[0]
    add(f"{sym} NCI 口径标注", r.nci_basis_of_ebitda, b, 0)
    expected_ev = r.ev_incl_nci_usd if b == "incl_nci" else r.ev_ex_nci_usd
    add(f"{sym} ev_matched 使用对应口径 EV", abs(r.ev_matched_usd - expected_ev) / 1e6, 0, 0.01)

n_fail = n_ok = 0
for name, got, exp, tol in checks:
    ok = got == exp if (isinstance(got, str) or tol == 0) else abs(float(got) - float(exp)) <= tol
    if ok:
        n_ok += 1
        print(f"OK  {name}: 实际 {got} / 文档 {exp}")
    else:
        n_fail += 1
        print(f"FAIL {name}: 实际 {got} / 文档 {exp}")
print(f"汇总 OK={n_ok} FAIL={n_fail}")
sys.exit(1 if n_fail else 0)
