#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 41 轮专项对账：452030 电子元件、仪器与制造服务组（11 家）专表、估值分层、一次性基数、8 季序列与 A 股外部对照。
FAIL 退出码 1。所有期望由源 CSV/原文精确常量程序计算，禁凭手算四舍五入写死派生值。"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
REPORT = (ROOT / "sectors/45-information-technology/452030-electronic-equipment-components.md").read_text(encoding="utf-8")

ok, fail = 0, 0
fails = []


def check(name, cond, detail: object = ""):
    global ok, fail
    if cond:
        ok += 1
        print(f"OK {name}")
    else:
        fail += 1
        fails.append(f"FAIL {name}: {detail}")


t = pd.read_csv(DATA / "elec-452030.csv")
t["sub_industry_code"] = t["sub_industry_code"].astype(str)
panel = pd.read_csv(DATA / "company-panel.csv")
snap = pd.read_csv(DATA / "subindustry-snapshot.csv")
q = pd.read_csv(DATA / "company-quarterly.csv")

# 1. Structure & coverage & upstream consistency
check("行数=11", len(t) == 11, len(t))
codes = ["45203010", "45203015", "45203020", "45203030"]
check("四个官方代码", sorted(t.sub_industry_code.unique().tolist()) == codes, t.sub_industry_code.unique().tolist())
cnt = t.groupby("sub_industry_code").size().to_dict()
check("各子行业家数4/3/3/1", [cnt[c] for c in codes] == [4, 3, 3, 1], cnt)
check("TTM 11/11 非空", t.ni_ttm_usd.notna().sum() == 11 and (t.ni_ttm_usd > 0).all())
check("PB 全部为正", (t.pb_ratio > 0).all())

pm = panel.set_index("symbol")
for r in t.itertuples():
    check(f"{r.symbol} mcap 与 panel 一致", abs(r.mcap_usd - pm.loc[r.symbol, "mcap"]) < 1.0)
    check(f"{r.symbol} ni_ttm 与 panel 一致", abs(r.ni_ttm_usd - pm.loc[r.symbol, "net_income_ttm"]) < 1.0)
    check(f"{r.symbol} self_pe 公式自洽", abs(r.self_pe_ttm - r.mcap_usd / r.ni_ttm_usd) < 1e-10)
    check(f"{r.symbol} rev_yoy 公式自洽", abs(r.rev_yoy_pct - (r.rev_26_usd / r.rev_25_usd - 1) * 100) < 1e-10)
    check(f"{r.symbol} ni_yoy 公式自洽", abs(r.ni_yoy_pct - (r.ni_26_usd / r.ni_25_usd - 1) * 100) < 1e-10)

check("总市值 6,290.30 亿在正文", round(t.mcap_usd.sum() / 1e8, 2) == 6290.30 and "6,290.30" in REPORT)
pe_all = t.mcap_usd.sum() / t.ni_ttm_usd.sum()
check("全组自算 PE 29.66 且正文含", round(pe_all, 2) == 29.66 and "**29.66" in REPORT, pe_all)
check("全组 TTM 净利 212.09 亿在正文", round(t.ni_ttm_usd.sum() / 1e8, 2) == 212.09 and "212.09" in REPORT)
check("PE 中位 29.91 在正文", round(t.self_pe_ttm.median(), 2) == 29.91 and "29.91" in REPORT)
check("SPY 权重和 0.9802 四舍五入 0.98", round(t.weight.sum(), 2) == 0.98 and round(t.weight.sum(), 4) == 0.9802)
it_mcap = panel[panel.sector_code == 45].mcap.sum()
check("占 IT 市值比重 2.74% 与占总样本 0.93%", round(t.mcap_usd.sum() / it_mcap * 100, 2) == 2.74 and round(t.mcap_usd.sum() / panel.mcap.sum() * 100, 2) == 0.93)

# 2. Sub-industry PE matches snapshot & snapshot paired YoY matches repo-label pairing
for code, ename in [("45203010", "Electronic Equipment & Instruments"), ("45203015", "Electronic Components"),
                    ("45203020", "Electronic Manufacturing Services"), ("45203030", "Technology Distributors")]:
    g = t[t.sub_industry_code == code]
    srow = snap[snap.gics_sub_industry == ename].iloc[0]
    pe_g = g.mcap_usd.sum() / g.ni_ttm_usd.sum()
    check(f"{ename} PE 与快照一致且正文含", round(pe_g, 2) == round(srow.pe_ttm, 2) and f"{pe_g:.2f}" in REPORT, (pe_g, srow.pe_ttm))
    pr = g[g.repo_ni_25q3_usd.notna() & g.repo_ni_26q3_usd.notna()]
    ni_pair = (pr.repo_ni_26q3_usd.sum() / pr.repo_ni_25q3_usd.sum() - 1)
    check(f"{ename} 快照净利同比与仓库配对一致", abs(ni_pair - srow.ni_yoy_q3) < 1e-6, (ni_pair, srow.ni_yoy_q3))
    pv = g[g.repo_rev_25q3_usd.notna() & g.repo_rev_26q3_usd.notna()]
    rev_pair = (pv.repo_rev_26q3_usd.sum() / pv.repo_rev_25q3_usd.sum() - 1)
    exp_rp = {"Electronic Equipment & Instruments": 18.56, "Electronic Components": 46.98,
              "Electronic Manufacturing Services": 23.30, "Technology Distributors": 17.73}[ename]
    check(f"{ename} 营收仓库配对同比为 {exp_rp}% 且正文含", round(rev_pair * 100, 2) == exp_rp and f"+{rev_pair*100:.2f}%" in REPORT, rev_pair)

# Full-window exact numbers from SEC originals (millions -> USD)
exact_rev26 = {"APH": 10229.7, "GLW": 4855, "COHR": 2370.324, "ROP": 2171.8, "CDW": 6754.5, "TDY": 1684.9, "ZBRA": 1614, "FLEX": 8491,
               "TEL": 19885 - 14573, "KEYS": 7157 - 5163, "JBL": 35954 - 25338}
exact_rev25 = {"APH": 6194.4, "GLW": 4100, "COHR": 1581.378, "ROP": 2017.5, "CDW": 5737.4, "TDY": 1539.5, "ZBRA": 1320, "FLEX": 6804,
               "TEL": 17262 - 12513, "KEYS": 5375 - 3956, "JBL": 29802 - 21550}
exact_ni26 = {"APH": 2034.3, "GLW": 680, "COHR": 384.673, "ROP": 484.7, "CDW": 309.8, "TDY": 272.8, "ZBRA": 164, "FLEX": 263,
              "TEL": 3253 - 2353, "KEYS": 1513 - 1027, "JBL": 1042 - 644}
exact_ni25 = {"APH": 1245.7, "GLW": 430, "COHR": 226.349, "ROP": 398.5, "CDW": 291.0, "TDY": 220.7, "ZBRA": 101, "FLEX": 199,
              "TEL": 1842 - 1179, "KEYS": 850 - 617, "JBL": 657 - 439}
for sym in exact_rev26:
    row = t[t.symbol == sym].iloc[0]
    check(f"{sym} 原文差分营收精确", abs(row.rev_26_usd - exact_rev26[sym] * 1e6) < 1.0 and abs(row.rev_25_usd - exact_rev25[sym] * 1e6) < 1.0)
    check(f"{sym} 原文差分归母净利精确", abs(row.ni_26_usd - exact_ni26[sym] * 1e6) < 1.0 and abs(row.ni_25_usd - exact_ni25[sym] * 1e6) < 1.0)

# 3. Repo label anomalies for JBL & KEYS documented by raw XBRL interval
jbl_q = q[q.symbol == "JBL"].set_index("quarter")
check("R42后主表JBL标签已修复：25Q3=2.18亿(真FY25Q4)、25Q4=1.46亿(FY26Q1)、26Q3=3.98亿(FY26Q4)且互不重复", jbl_q.loc["2025Q3", "net_income"] == 218e6 and jbl_q.loc["2025Q4", "net_income"] == 146e6 and jbl_q.loc["2026Q3", "net_income"] == 398e6)
j = json.load(gzip.open(DATA / "raw/sec/898293_NetIncomeLoss.json.gz", "rt"))
vals = [x for x in j["units"]["USD"] if x["val"] == 146000000 and x.get("start") == "2025-09-01" and x.get("end") == "2025-11-30"]
check("XBRL 证明146M区间为2025-09-01~11-30(FY26Q1)", len(vals) >= 1)
check("JBL TTM = FY26 归母净利 10.42 亿且归位标准 sec_4q", abs(pm.loc["JBL", "net_income_ttm"] - 1042e6) < 1.0 and pm.loc["JBL", "ttm_src"] == "sec_4q")

# 4. Full-window aggregate YoY and core OI
for ename, exp_rev, exp_ni, exp_core in [
    ("Electronic Components", 46.98, 62.93, 75.29),
    ("Electronic Equipment & Instruments", 18.56, 47.66, 42.81),
    ("Electronic Manufacturing Services", 23.30, 44.54, 25.77),
    ("Technology Distributors", 17.73, 6.46, 10.42),
]:
    g = t[t.gics_sub_industry == ename]
    r_y = (g.rev_26_usd.sum() / g.rev_25_usd.sum() - 1) * 100
    n_y = (g.ni_26_usd.sum() / g.ni_25_usd.sum() - 1) * 100
    c_y = (g.core_oi_26_usd.sum() / g.core_oi_25_usd.sum() - 1) * 100
    check(f"{ename} 全窗口营收/净利/核心OI同比与正文一致",
          round(r_y, 2) == exp_rev and round(n_y, 2) == exp_ni and round(c_y, 2) == exp_core
          and f"{r_y:.2f}%" in REPORT and f"{n_y:.2f}%" in REPORT and f"{c_y:.2f}%" in REPORT, (r_y, n_y, c_y))
all_r = (t.rev_26_usd.sum() / t.rev_25_usd.sum() - 1) * 100
all_n = (t.ni_26_usd.sum() / t.ni_25_usd.sum() - 1) * 100
all_c = (t.core_oi_26_usd.sum() / t.core_oi_25_usd.sum() - 1) * 100
check("11家全窗口同比 28.32/50.90/49.13 与正文一致",
      (round(all_r, 2), round(all_n, 2), round(all_c, 2)) == (28.32, 50.90, 49.13) and "+28.32%" in REPORT and "+50.90%" in REPORT and "+49.13%" in REPORT)
pr_all = t[t.repo_ni_25q3_usd.notna() & t.repo_ni_26q3_usd.notna()]
check("R42后11家仓库净利全配对同比50.90%（原10家病灶49.17%已消除）", len(pr_all) == 11 and round((pr_all.repo_ni_26q3_usd.sum() / pr_all.repo_ni_25q3_usd.sum() - 1) * 100, 2) == 50.90)
ems = t[t.gics_sub_industry == "Electronic Manufacturing Services"]
check("R42后EMS仓库净利配对与全窗口一致44.54%（原混配15.38%病灶已消除）", round((ems.repo_ni_26q3_usd.sum() / ems.repo_ni_25q3_usd.sum() - 1) * 100, 2) == 44.54 and "44.54%" in REPORT)
# 5. Layered PEs
def sub(g):
    return g.mcap_usd.sum() / g.ni_ttm_usd.sum()

check("剔 APH 全组 PE 28.49 与市值 4,352.67", round(sub(t[t.symbol != "APH"]), 2) == 28.49 and round(t[t.symbol != "APH"].mcap_usd.sum() / 1e8, 2) == 4352.67 and "4,352.67" in REPORT)
ins = t[t.sub_industry_code == "45203010"]
check("仪器组剔 ROP PE 31.34 与市值 984.73", round(sub(ins[ins.symbol != "ROP"]), 2) == 31.34 and round(ins[ins.symbol != "ROP"].mcap_usd.sum() / 1e8, 2) == 984.73 and "984.73" in REPORT)
ec = t[t.sub_industry_code == "45203015"]
check("元件组剔 APH PE 45.92 与市值 1,429.62", round(sub(ec[ec.symbol != "APH"]), 2) == 45.92 and round(ec[ec.symbol != "APH"].mcap_usd.sum() / 1e8, 2) == 1429.62 and "1,429.62" in REPORT)
check("APH 在元件组市值占比 57.54% / KEYS 在仪器组 36.59% / TEL 在 EMS 50.31%",
      round(t[t.symbol == "APH"].mcap_usd.iloc[0] / ec.mcap_usd.sum() * 100, 2) == 57.54
      and round(t[t.symbol == "KEYS"].mcap_usd.iloc[0] / ins.mcap_usd.sum() * 100, 2) == 36.59
      and round(t[t.symbol == "TEL"].mcap_usd.iloc[0] / ems.mcap_usd.sum() * 100, 2) == 50.31)

# 6. ROP normalization
r = t[t.symbol == "ROP"].iloc[0]
ni_a = r.ni_ttm_usd - 1058.7e6 * 0.79
ni_b = r.ni_ttm_usd - (1058.7e6 - 150e6)
check("ROP 正常化净利公式精确", abs(r.rop_norm_ni_high_usd - ni_a) < 1 and abs(r.rop_norm_ni_low_usd - ni_b) < 1)
check("ROP 正常化 PE 25.53–26.62 与抬升幅度 47.68%–54.03%",
      round(r.norm_pe_low, 2) == 25.53 and round(r.norm_pe_high, 2) == 26.62
      and round((r.norm_pe_low / r.self_pe_ttm - 1) * 100, 2) == 47.68 and round((r.norm_pe_high / r.self_pe_ttm - 1) * 100, 2) == 54.03
      and "25.53–26.62" in REPORT and "47.68%–54.03%" in REPORT)
all_norm_lo = t.mcap_usd.sum() / (t.ni_ttm_usd.sum() - r.ni_ttm_usd + ni_a)
all_norm_hi = t.mcap_usd.sum() / (t.ni_ttm_usd.sum() - r.ni_ttm_usd + ni_b)
check("全组正常化 PE 区间 30.88–30.99 在正文", round(all_norm_lo, 2) == 30.88 and round(all_norm_hi, 2) == 30.99 and "30.88–30.99" in REPORT)

# 7. COHR core OI, prior sale gain, preferred dividends
c = t[t.symbol == "COHR"].iloc[0]
core26 = (2370.324 - 1442.559 - 236.599 - 304.720) * 1e6
core25 = (1581.378 - 1002.178 - 154.877 - 252.084) * 1e6
check("COHR 核心经营利润精确", abs(c.core_oi_26_usd - core26) < 1 and abs(c.core_oi_25_usd - core25) < 1)
check("COHR 四层增速 124.37/65.41/69.95/99.45/EPS 59.66",
      round(c.core_oi_yoy_pct, 2) == 124.37
      and round((c.ebt_26_usd / c.ebt_25_usd - 1) * 100, 2) == 65.41
      and round(c.ni_yoy_pct, 2) == 69.95
      and round((c.ni_common_26_usd / c.ni_common_25_usd - 1) * 100, 2) == 99.45
      and round((1.90 / 1.19 - 1) * 100, 2) == 59.66
      and all(s in REPORT for s in ["+124.37%", "+65.41%", "+69.95%", "+99.45%", "+59.66%"]))
check("COHR 上年处置收益与优先股股息精确", abs(c.sale_gain_25_pre_tax_usd - 115.211e6) < 1 and abs(c.ni_common_25_usd - 192.870e6) < 1 and c.pref_div_26_usd == 0)
check("COHR 负有效税率 -6.37% / -3.83%", round(c.etr_26_pct, 2) == -6.37 and round(c.etr_25_pct, 2) == -3.83 and "−6.37%" in REPORT and "−3.83%" in REPORT)

# 8. KEYS tax & Spirent sensitivities
k = t[t.symbol == "KEYS"].iloc[0]
ni_k_norm = 1677e6 * (1 - 213 / 1082)
pe_k_norm = k.mcap_usd / ni_k_norm
check("KEYS FY26 Q4 EBT 5.84 亿/税 0.97 亿与 NI 差", abs(k.ebt_26_usd - 584e6) < 1 and abs(k.tax_26_usd - 97e6) < 1 and round(k.etr_26_pct, 2) == 16.61)
check("KEYS 税率敏感性 PE 38.91 与净利 13.47 亿一致在正文", round(pe_k_norm, 2) == 38.91 and round(ni_k_norm / 1e8, 2) == 13.47 and round(k.norm_pe_high, 2) == 38.91 and "38.91" in REPORT and "13.47 亿美元" in REPORT)
check("KEYS OI 率 29.39% vs 15.29%", round(k.om_26_pct, 2) == 29.39 and round(k.om_25_pct, 2) == 15.29 and "29.39%（15.29%）" in REPORT)
jrow = t[t.symbol == "JBL"].iloc[0]
check("JBL 核心 OI 6.11 亿 vs 4.72 亿，增速 29.45%，利润率 5.76%/5.72%",
      abs(jrow.core_oi_26_usd - 611e6) < 1 and abs(jrow.core_oi_25_usd - 472e6) < 1
      and round(jrow.core_oi_yoy_pct, 2) == 29.45 and round(jrow.core_oi_26_usd / jrow.rev_26_usd * 100, 2) == 5.76
      and round(jrow.core_oi_25_usd / jrow.rev_25_usd * 100, 2) == 5.72 and "5.76% vs 上年核心 5.72%" in REPORT)

# 9. 8Q series exact recomputation
qs = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
syms10 = [s for s in t.symbol if s != "JBL"]
syms9 = [s for s in syms10 if s != "ROP"]
for qq in qs:
    subq = q[q.quarter == qq]
    s10 = subq[subq.symbol.isin(syms10)].net_income.sum() / 1e8
    s9 = subq[subq.symbol.isin(syms9)].net_income.sum() / 1e8
    check(f"8季净利 {qq} 10家/9家与正文一致", f"{s10:.2f}" in REPORT and (f"{s9:.2f}" in REPORT or (s9 == 27.453 and "27.45（精确 27.453）" in REPORT)), (qq, s10, s9))
for i, exp10, exp9 in [(4, 31.12, 37.59), (5, 77.63, 81.69), (6, 71.43, 54.54), (7, 49.17, 52.21)]:
    y10 = ((q[(q.quarter == qs[i]) & (q.symbol.isin(syms10))].net_income.sum()) / (q[(q.quarter == qs[i-4]) & (q.symbol.isin(syms10))].net_income.sum()) - 1) * 100
    y9 = ((q[(q.quarter == qs[i]) & (q.symbol.isin(syms9))].net_income.sum()) / (q[(q.quarter == qs[i-4]) & (q.symbol.isin(syms9))].net_income.sum()) - 1) * 100
    check(f"{qs[i]} 配对同比 10家={exp10}/9家={exp9}", round(y10, 2) == exp10 and round(y9, 2) == exp9 and f"+{y10:.2f}%" in REPORT and f"+{y9:.2f}%" in REPORT)

# 10. Report hygiene (no draft placeholders)
for bad in ["xx亿", "12,8", "TODO", "待填", "897?", "12,xxx"]:
    check(f"正文无草稿占位 {bad}", bad not in REPORT)

# 11. A-share external data cross-check from gics-china CSV
cind = pd.read_csv("/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/2025-2026-a-share-single-quarter-industries.csv")
for name, exp_ry, exp_ny, exp_pe, exp_loss in [
    ("元件", 61.53, 151.20, 26.9, "5/66"),
    ("消费电子", 33.78, 17.80, 22.9, "37/96"),
    ("其他电子Ⅱ", 163.61, 152.30, 21.5, "7/33"),
    ("光学光电子", -4.34, -98.45, 156.5, "34/94"),
]:
    rr = cind[cind.industry_cn == name].iloc[0]
    ry = (rr.rev_26q3 / rr.rev_25q3 - 1) * 100
    ny = (rr.np_26q3 / rr.np_25q3 - 1) * 100
    pe = rr.mcap / (rr.np_25q4 + rr.np_26q1 + rr.np_26q2 + rr.np_26q3)
    sign_ry = f"+{ry:.2f}%" if ry >= 0 else f"−{abs(ry):.2f}%"
    check(f"A股 {name} 对照与正文一致",
          round(ry, 2) == exp_ry and round(ny, 2) == exp_ny and round(pe, 1) == exp_pe and f"{int(rr.np_26q3_loss)}/{int(rr.n)}" == exp_loss
          and sign_ry in REPORT and exp_loss in REPORT and f"{pe:.1f}" in REPORT, (ry, ny, pe))

check("GLW 真税额来自所得税行而非 EBT−归母（222M vs 80M，税率 22.93%/14.55%）",
      abs(t[t.symbol == "GLW"].iloc[0].tax_26_usd - 222e6) < 1 and abs(t[t.symbol == "GLW"].iloc[0].tax_25_usd - 80e6) < 1
      and round(t[t.symbol == "GLW"].iloc[0].etr_26_pct, 2) == 22.93 and round(t[t.symbol == "GLW"].iloc[0].etr_25_pct, 2) == 14.55
      and "14.55% 升至 22.93%" in REPORT)
check("APH 真税额含 NCI 前口径 774.5M vs 385.8M（税率 27.38%/23.51%）",
      abs(t[t.symbol == "APH"].iloc[0].tax_26_usd - 774.5e6) < 1 and round(t[t.symbol == "APH"].iloc[0].etr_26_pct, 2) == 27.38)
check("TEL Q4 真税额差分 175M vs 233M（税率 16.26%/25.98%）",
      abs(t[t.symbol == "TEL"].iloc[0].tax_26_usd - 175e6) < 1 and abs(t[t.symbol == "TEL"].iloc[0].tax_25_usd - 233e6) < 1
      and round(t[t.symbol == "TEL"].iloc[0].etr_26_pct, 2) == 16.26 and round(t[t.symbol == "TEL"].iloc[0].etr_25_pct, 2) == 25.98)
check("JBL Q4 真税额差分 125M vs 61M（税率 23.95%/21.86%）",
      abs(t[t.symbol == "JBL"].iloc[0].tax_26_usd - 125e6) < 1 and abs(t[t.symbol == "JBL"].iloc[0].tax_25_usd - 61e6) < 1
      and round(t[t.symbol == "JBL"].iloc[0].etr_26_pct, 2) == 23.95)

print(f"汇总 OK={ok} FAIL={fail}")
for line in fails:
    print(line)
if fail > 0:
    sys.exit(1)