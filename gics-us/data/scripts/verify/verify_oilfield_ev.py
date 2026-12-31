"""第 43 轮专项对账：油服（101010，SLB/BKR/HAL）净债务、NCI 匹配 EV、Adjusted EBITDA TTM 与报告正文一致性。FAIL 退出码 1。"""
import sys
from pathlib import Path
import gzip
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[3]
D = str(ROOT / "data") + "/"
v = pd.read_csv(D + "oilfield-ev.csv").set_index("symbol")
ce = pd.read_csv(D + "company-ebitda.csv").set_index("symbol")
sub = pd.read_csv(D + "subindustry-snapshot.csv")
repo = Path(D)
md = (ROOT / "sectors/10-energy/101010-services-and-midstream.md").read_text(encoding="utf-8")

checks = []


def add(name, got, exp, tol=0.02):
    checks.append((name, got, exp, tol))


add("oilfield-ev 行数", len(v), 3, 0)
add("标的集合", ",".join(sorted(v.index)), "BKR,HAL,SLB", 0)
add("BS 日期全部 2026-09-30", int((v.bs_date == "2026-09-30").sum()), 3, 0)
add("NCI 口径全部为 incl_nci", int((v.nci_basis_of_ebitda == "incl_nci").sum()), 3, 0)
add("Adj EBITDA 覆盖 3/3", int(v.adj_ebitda_ttm_usd.notna().sum()), 3, 0)
add("三路径最大相对差<0.5%家数", int((v.adj_ttm_max_diff < 0.005).sum()), 3, 0)
add("HAL 三路径精确相等", int(v.loc["HAL"].adj_ttm_max_diff == 0), 1, 0)

exp_pe = {"SLB": 22.41, "BKR": 16.73, "HAL": 12.82}
exp_debt = {"SLB": 128.00, "BKR": 182.64, "HAL": 71.62}
exp_cash = {"SLB": 26.21, "BKR": 40.68, "HAL": 18.43}
exp_nd = {"SLB": 101.79, "BKR": 141.96, "HAL": 53.19}
exp_nci = {"SLB": 11.62, "BKR": 4.28, "HAL": 0.43}
exp_adj = {"SLB": 80.70, "BKR": 51.41, "HAL": 39.88}
exp_base = {"SLB": 71.57, "BKR": 51.18, "HAL": 38.93}
exp_evadj = {"SLB": 10.01, "BKR": 12.27, "HAL": 7.78}
exp_evbase = {"SLB": 11.28, "BKR": 12.33, "HAL": 7.97}
exp_ndadj = {"SLB": 1.26, "BKR": 2.76, "HAL": 1.33}

for sym in exp_pe:
    r = v.loc[sym]
    add(f"{sym} 自算 PE", round(r.pe_self, 2), exp_pe[sym], 0.005)
    add(f"{sym} 总债务(亿)", round(r.total_debt_usd / 1e8, 2), exp_debt[sym], 0.001)
    add(f"{sym} 现金(亿)", round(r.cash_usd / 1e8, 2), exp_cash[sym], 0.001)
    add(f"{sym} 净债务(亿)", round(r.net_debt_usd / 1e8, 2), exp_nd[sym], 0.001)
    add(f"{sym} NCI(亿)", round(r.nci_claim_usd / 1e8, 2), exp_nci[sym], 0.001)
    add(f"{sym} Adj EBITDA TTM(亿)", round(r.adj_ebitda_ttm_usd / 1e8, 2), exp_adj[sym], 0.001)
    add(f"{sym} base EBITDA TTM(亿)", round(r.base_ebitda_ttm_usd / 1e8, 2), exp_base[sym], 0.001)
    add(f"{sym} EV/Adj EBITDA", round(r.ev_adj_ebitda, 2), exp_evadj[sym], 0.005)
    add(f"{sym} EV/base EBITDA", round(r.ev_base_ebitda, 2), exp_evbase[sym], 0.005)
    add(f"{sym} 净债/Adj EBITDA", round(r.net_debt_to_adj_ebitda, 2), exp_ndadj[sym], 0.005)
    # EV 恒等式与 ev_matched 口径
    add(f"{sym} EV_incl 恒等误差(百万)", abs(r.ev_incl_nci_usd - (r.mcap_usd + r.net_debt_usd + r.nci_claim_usd)) / 1e6, 0, 0.001)
    add(f"{sym} ev_matched=EV_incl 误差(百万)", abs(r.ev_matched_usd - r.ev_incl_nci_usd) / 1e6, 0, 0.001)
    # 三路径均值等于 ttm
    add(f"{sym} TTM=三路径均值误差(百万)", abs(r.adj_ebitda_ttm_usd - (r.adj_ttm_pathA_usd + r.adj_ttm_pathB_usd + r.adj_ttm_pathC_usd) / 3) / 1e6, 0, 0.001)

# 独立披露锚点与交叉文件核验
add("SLB 官方净债(亿)", round(v.loc["SLB"].slb_official_net_debt_usd / 1e8, 2), 92.49, 0.001)
add("SLB 短投(亿)", round(v.loc["SLB"].short_term_invest_usd / 1e8, 2), 9.30, 0.001)
add("SLB 扣短投后 EV/Adj", round(v.loc["SLB"].ev_adj_deduct_sti, 2), 9.89, 0.005)
add("SLB 官方净债/Adj EBITDA", round(v.loc["SLB"].slb_official_net_debt_to_adj, 2), 1.15, 0.005)
add("SLB Adj 与 base 差(亿)", round(v.loc["SLB"].adj_less_base_ttm_usd / 1e8, 2), 9.13, 0.001)
add("BKR Adj 与 base 差(亿)", round(v.loc["BKR"].adj_less_base_ttm_usd / 1e8, 2), 0.23, 0.001)
add("HAL Adj 与 base 差(亿)", round(v.loc["HAL"].adj_less_base_ttm_usd / 1e8, 2), 0.95, 0.001)

# BKR 三路径精确百万数：A=C=5141M, B=5142M；SLB A=C=8070M, B=8069M
add("SLB pathA(百万)", round(v.loc["SLB"].adj_ttm_pathA_usd / 1e6), 8070, 0)
add("SLB pathB(百万)", round(v.loc["SLB"].adj_ttm_pathB_usd / 1e6), 8069, 0)
add("SLB pathC(百万)", round(v.loc["SLB"].adj_ttm_pathC_usd / 1e6), 8070, 0)
add("BKR pathA(百万)", round(v.loc["BKR"].adj_ttm_pathA_usd / 1e6), 5141, 0)
add("BKR pathB(百万)", round(v.loc["BKR"].adj_ttm_pathB_usd / 1e6), 5142, 0)
add("BKR pathC(百万)", round(v.loc["BKR"].adj_ttm_pathC_usd / 1e6), 5141, 0)
add("HAL pathA(百万)", round(v.loc["HAL"].adj_ttm_pathA_usd / 1e6), 3988, 0)
add("HAL fy25_adj(百万)", round(v.loc["HAL"].fy25_adj / 1e6), 4113, 0)
add("HAL fy25 EBITDA_base(百万)", round(v.loc["HAL"].hal_fy25_ebitda_base / 1e6), 3259, 0)

# 子行业快照 PE 零改动 & 与中游轮次隔离（company-ev.csv 仍 5 行）
er = sub[sub.gics_sub_industry == "Oil & Gas Equipment & Services"].iloc[0]
add("快照子行业 PE 17.95 不变", round(er.pe_ttm, 2), 17.95, 0.005)
add("自算 PE 与快照一致", round(v.mcap_usd.sum() / v.ni_ttm_usd.sum(), 2), 17.95, 0.005)
cev_mid = pd.read_csv(D + "company-ev.csv")
add("中游 company-ev.csv 未被外溢（仍5行）", len(cev_mid), 5, 0)

# 整体指标
tot_ev = v.ev_matched_usd.sum()
tot_adj = v.adj_ebitda_ttm_usd.sum()
add("3家市值合计(亿)", round(v.mcap_usd.sum() / 1e8, 2), 1435.49, 0.005)
add("3家总债务合计(亿)", round(v.total_debt_usd.sum() / 1e8, 2), 382.26, 0.005)
add("3家现金合计(亿)", round(v.cash_usd.sum() / 1e8, 2), 85.32, 0.005)
add("3家净债合计(亿)", round(v.net_debt_usd.sum() / 1e8, 2), 296.94, 0.005)
add("3家NCI合计(亿)", round(v.nci_claim_usd.sum() / 1e8, 2), 16.33, 0.005)
add("3家EV合计(亿)", round(tot_ev / 1e8, 2), 1748.76, 0.005)
add("3家Adj EBITDA合计(亿)", round(tot_adj / 1e8, 2), 171.99, 0.005)
add("3家整体 EV/Adj EBITDA", round(tot_ev / tot_adj, 2), 10.17, 0.005)
add("3家整体 EV/base EBITDA", round(tot_ev / v.base_ebitda_ttm_usd.sum(), 2), 10.82, 0.005)
add("3家总净债/总Adj", round(v.net_debt_usd.sum() / tot_adj, 2), 1.73, 0.005)
add("3家净债+NCI占EV比例%", round((v.net_debt_usd.sum() + v.nci_claim_usd.sum()) / v.ev_incl_nci_usd.sum() * 100, 2), 17.91, 0.005)
add("整体扣SLB短投后EV/Adj", round((tot_ev - v.loc["SLB"].short_term_invest_usd) / tot_adj, 2), 10.11, 0.005)

# 派生对比比例
add("BKR 自算PE比SLB便宜%", round((1 - v.loc["BKR"].pe_self / v.loc["SLB"].pe_self) * 100, 1), 25.4, 0.05)
add("SLB EV/Adj比BKR便宜%", round((1 - v.loc["SLB"].ev_adj_ebitda / v.loc["BKR"].ev_adj_ebitda) * 100, 1), 18.5, 0.05)
add("油服整体EV/Adj较中游12.95折让%", round((1 - (tot_ev / tot_adj) / 12.95) * 100, 1), 21.5, 0.05)
add("SLB EV/Adj较中游12.95折让%", round((1 - v.loc["SLB"].ev_adj_ebitda / 12.95) * 100, 1), 22.7, 0.05)
add("BKR总债较年初增幅%", round((18264 / 6087 - 1) * 100, 2), 200.05, 0.005)

# BKR Chart 与备考表交叉核验
b = v.loc["BKR"]
add("BKR Chart 对价(亿美元)", round(b.chart_consideration_usd / 1e8, 2), 148.00, 0.001)
add("BKR Chart Q3分部EBITDA(亿美元)", round(b.chart_q3_segment_ebitda_usd / 1e8, 2), 1.56, 0.001)
add("BKR 9M26 GAAP营收(亿)", round(b.gaap_9m26_rev_usd / 1e8, 2), 213.54, 0.005)
add("BKR 9M26 备考营收(亿)", round(b.pf_9m26_rev_usd / 1e8, 2), 232.95, 0.005)
add("BKR 9M26 GAAP归母(亿)", round(b.gaap_9m26_ni_usd / 1e8, 2), 20.22, 0.005)
add("BKR 9M26 备考归母(亿)", round(b.pf_9m26_ni_usd / 1e8, 2), 20.46, 0.005)
add("BKR 备考TTM营收(亿)", round(b.pf_ttm_rev_usd / 1e8, 2), 306.81, 0.005)
add("BKR 备考TTM归母(亿)", round(b.pf_ttm_ni_usd / 1e8, 2), 29.22, 0.005)
add("BKR 备考TTM PE", round(b.pf_ttm_pe, 2), 16.59, 0.005)

# HAL 历史 8-K 原文无 EBITDA 的实证断言（Q4'25 与 Q2'26）
for fn_part in ["000004501226000008_livemastererdocument.htm", "000004501226000057_livemastererdocument.htm"]:
    p = next((ROOT / "data/raw/oilfield_8k").glob(f"*{fn_part}*.html.gz"))
    raw = gzip.open(p, "rt", encoding="utf-8", errors="ignore").read()
    txt = BeautifulSoup(raw, "html.parser").get_text("", strip=True)
    add(f"HAL 历史公告无 EBITDA 字样({fn_part[:10]})", txt.lower().count("ebitda"), 0, 0)

# 正文表格行与关键句存在性核对（防止报告改了而 CSV 对不上或反之）
md_rows = {
    "SLB": "| SLB | 694.18 | 22.41 | 128.00 | 26.21 | 101.79 | 11.62 | 80.70 | **10.01** | 11.28 | 1.26x | incl_nci |",
    "BKR": "| BKR | 484.82 | 16.73 | 182.64 | 40.68 | 141.96 | 4.28 | 51.41 | **12.27** | 12.33 | 2.76x | incl_nci |",
    "HAL": "| HAL | 256.49 | 12.82 | 71.62 | 18.43 | 53.19 | 0.43 | 39.88 | **7.78** | 7.97 | 1.33x | incl_nci |",
}
for sym, line in md_rows.items():
    add(f"报告含 {sym} 完整估值行", int(line in md), 1, 0)
for phrase in ["**10.17** | **10.82**", "0.0124%", "0.0195%", "4,113 − 3,019 = 1,094", "232.95 亿美元", "213.54 亿美元",
               "306.81 亿美元", "29.22 亿美元", "16.59 倍", "10.01 降至 9.89 倍", "10.11 倍"]:
    add(f"报告关键文本[{phrase[:24]}]", int(phrase in md), 1, 0)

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
