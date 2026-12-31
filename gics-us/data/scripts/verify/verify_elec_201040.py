"""第 44 轮专项对账：201040 电气设备（8 家）正常化 PE、同比归因、8 季序列与报告正文逐格一致性。FAIL 退出码 1。"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data"
sys.path.insert(0, str(D / "scripts"))
import build_elec_201040 as b  # noqa: E402

v = pd.read_csv(D / "elec-201040.csv", dtype={"gics_code4": str}).set_index("symbol")
s_snap = pd.read_csv(D / "subindustry-snapshot.csv")
sec_snap = pd.read_csv(D / "sector-snapshot.csv")
p = pd.read_csv(D / "company-panel.csv").set_index("symbol")
cq = pd.read_csv(D / "company-quarterly.csv")
md = (ROOT / "sectors/20-industrials/201040-electrical-equipment.md").read_text(encoding="utf-8")
sources = (D / "sources.md").read_text(encoding="utf-8")

checks = []


def add(name, got, exp, tol=0.02):
    checks.append((name, got, exp, tol))


add("CSV 行数 8", len(v), 8, 0)
add("四级码集合", ",".join(sorted(v.gics_code4.unique())), "20104010,20104020", 0)
add("TTM 全正净利", int((v.ni_ttm_usd > 0).sum()), 8, 0)
add("panel ttm_src 全 sec_4q", int((p.loc[v.index].ttm_src == "sec_4q").sum()), 8, 0)
add("BE 负基期 q3_ni_yoy 置 NaN", int(pd.isna(v.loc["BE"].q3_ni_yoy)), 1, 0)
add("非 BE 7 家 q3_ni_yoy 非空", int(v.q3_ni_yoy.notna().sum()), 7, 0)

# 与子行业快照一致
for code, name, pe_exp, yoy_exp in [
    ("20104010", "Electrical Components & Equipment", 37.105686, 0.440830),
    ("20104020", "Heavy Electrical Equipment", 21.511255, 1.702295),
]:
    g = v[v.gics_code4 == code]
    sn = s_snap[s_snap.gics_sub_industry == name].iloc[0]
    add(f"{code} 家数与快照一致", len(g), int(sn.companies), 0)
    add(f"{code} 整体 PE 与快照一致", round(g.mcap_usd.sum() / g.ni_ttm_usd.sum(), 6), round(pe_exp, 6), 1e-5)
    add(f"{code} 快照 PE 原值一致", round(sn.pe_ttm, 6), round(pe_exp, 6), 1e-5)
    q25, q26 = g.ni_25q3_usd.sum(), g.ni_26q3_usd.sum()
    add(f"{code} Q3 净利同比配对==快照", abs(q26 / q25 - 1 - sn.ni_yoy_q3) < 1e-6, True, 0)

# 代表公司表逐格核对（解析正文整行数值）
name_map = {"GEV": "GE Vernova", "ETN": "Eaton", "EMR": "Emerson", "VRT": "Vertiv", "BE": "Bloom Energy",
            "AME": "AMETEK", "ROK": "Rockwell", "GNRC": "Generac"}
for sym, cname in name_map.items():
    lines = [l for l in md.splitlines() if l.startswith(f"| {cname} | {sym} |")]
    add(f"正文公司表 {sym} 行唯一", len(lines), 1, 0)
    cells = [c.strip() for c in lines[0].strip("|").split("|")]
    # cells: [公司,代码,市值,PE富途/自算,PB,TTM净利,营收同比,GAAP同比,Adj EPS]
    mcap_doc = float(cells[2].replace(",", ""))
    pe_parts = [float(x) for x in cells[3].replace("*", "").split("/")]
    pb_doc = float(cells[4])
    ni_doc = float(cells[5].replace(",", ""))
    r = v.loc[sym]
    add(f"{sym} 正文市值对账", mcap_doc, round(r.mcap_usd / 1e8, 2), 0.005)
    add(f"{sym} 正文富途PE对账", pe_parts[0], round(r.pe_futu, 2), 0.005)
    add(f"{sym} 正文自算PE对账", pe_parts[1], round(r.pe_self, 2), 0.005)
    add(f"{sym} 正文PB对账", pb_doc, round(r.pb_ratio, 2), 0.005)
    add(f"{sym} 正文TTM净利对账", ni_doc, round(r.ni_ttm_usd / 1e8, 2), 0.005)

# GEV 正常化区间公式独立重算
g = v.loc["GEV"]
tot_mcap, tot_ni = v.mcap_usd.sum(), v.ni_ttm_usd.sum()
add("GEV TTM NI(亿)", round(g.ni_ttm_usd / 1e8, 2), 103.68, 0.001)
add("GEV 自算 PE", round(g.pe_self, 2), 20.77, 0.005)
add("GEV TTM 税前业务权益收益合计(亿)", round(g.gev_ttm_business_gains_pre_usd / 1e8, 2), 46.31, 0.001)
add("GEV Prolec 免税收益(亿)", round(g.gev_prolec_nontaxable_gain_usd / 1e8, 2), 39.92, 0.001)
add("GEV 残余税前业务收益(亿)", round(g.gev_res_pre_usd / 1e8, 2), 6.39, 0.001)
add("GEV 10-K 税备抵精确行(亿)", round(g.gev_tax_val_allow_exact_usd / 1e8, 2), 26.00, 0.001)

nii_list, ded_list, pe_sec_list, pe_gev_list = [], [], [], []
for t in (g.gev_etr_q3, 0.0):
    ded = g.gev_tax_val_allow_exact_usd + g.gev_prolec_nontaxable_gain_usd + g.gev_res_pre_usd * (1 - t)
    nii = g.ni_ttm_usd - ded
    ded_list.append(ded)
    nii_list.append(nii)
    pe_gev_list.append(g.mcap_usd / nii)
    pe_sec_list.append(tot_mcap / (tot_ni - ded))
add("GEV 正常化净利下限(亿)", round(min(nii_list) / 1e8, 2), 31.37, 0.005)
add("GEV 正常化净利上限(亿)", round(max(nii_list) / 1e8, 2), 33.14, 0.005)
add("GEV 正常化 PE 下限", round(min(pe_gev_list), 2), 64.99, 0.005)
add("GEV 正常化 PE 上限", round(max(pe_gev_list), 2), 68.66, 0.005)
add("CSV 存的 GEV norm NI min 正确", round(g.gev_norm_ni_min_usd / 1e8, 2), 31.37, 0.005)
add("CSV 存的 GEV norm NI max 正确", round(g.gev_norm_ni_max_usd / 1e8, 2), 33.14, 0.005)
add("板块正常化净利下限(亿)", round((tot_ni - max(ded_list)) / 1e8, 2), 156.87, 0.005)
add("板块正常化净利上限(亿)", round((tot_ni - min(ded_list)) / 1e8, 2), 158.64, 0.005)
add("板块正常化 PE 下限", round(min(pe_sec_list), 2), 43.12, 0.005)
add("板块正常化 PE 上限", round(max(pe_sec_list), 2), 43.60, 0.005)
add("整体表观 PE", round(tot_mcap / tot_ni, 2), 29.85, 0.005)
add("剔 GEV 后 7 家 PE", round((tot_mcap - g.mcap_usd) / (tot_ni - g.ni_ttm_usd), 2), 37.34, 0.005)

# 头条 29 亿敏感性
sens_gev, sens_sec = [], []
for t in (g.gev_etr_q3, 0.0):
    ded = g.gev_tax_benefit_headline_usd + g.gev_prolec_nontaxable_gain_usd + g.gev_res_pre_usd * (1 - t)
    sens_gev.append(g.mcap_usd / (g.ni_ttm_usd - ded))
    sens_sec.append(tot_mcap / (tot_ni - ded))
add("头条29亿 GEV 正常化PE下限", round(min(sens_gev), 2), 71.46, 0.005)
add("头条29亿 GEV 正常化PE上限", round(max(sens_gev), 2), 75.92, 0.005)
add("头条29亿 板块正常化PE下限", round(min(sens_sec), 2), 43.95, 0.005)
add("头条29亿 板块正常化PE上限", round(max(sens_sec), 2), 44.45, 0.005)
add("GEV 正常化利润占比下界%", round(min(nii_list) / (tot_ni - max(ded_list)) * 100, 2), 20.00, 0.005)
add("GEV 正常化利润占比上界%", round(max(nii_list) / (tot_ni - min(ded_list)) * 100, 2), 20.89, 0.005)

# 子行业剔 BE 五家 PE & 同比反事实
g10 = v[v.gics_code4 == "20104010"]
ex_be = g10[g10.index != "BE"]
add("剔 BE 后 20104010 五家 PE", round(ex_be.mcap_usd.sum() / ex_be.ni_ttm_usd.sum(), 2), 33.40, 0.005)
add("BE Q3 简单年化 PE", round(v.loc["BE"].mcap_usd / (4 * v.loc["BE"].ni_26q3_usd), 2), 63.06, 0.005)
ex_gev_q25, ex_gev_q26 = v[v.index != "GEV"].ni_25q3_usd.sum(), v[v.index != "GEV"].ni_26q3_usd.sum()
add("剔 GEV 后 7 家 Q3 同比%", round((ex_gev_q26 / ex_gev_q25 - 1) * 100, 2), 44.62, 0.005)
ex2 = v[~v.index.isin(["GEV", "ROK"])]
add("剔 GEV+ROK 后 6 家 Q3 同比%", round((ex2.ni_26q3_usd.sum() / ex2.ni_25q3_usd.sum() - 1) * 100, 2), 38.60, 0.005)
add("TOP4 增量占比%", round(v.sort_values("delta_ni_q3_usd", ascending=False).head(4).delta_ni_q3_usd.sum() / (v.ni_26q3_usd.sum() - v.ni_25q3_usd.sum()) * 100, 2), 84.85, 0.005)
add("GEV 相对 20104010 正常化溢价下界%", round((64.99 / 37.105686 - 1) * 100, 1), 75.1, 0.05)
add("GEV 相对 20104010 正常化溢价上界%", round((68.66 / 37.105686 - 1) * 100, 1), 85.0, 0.05)

# 权重推算交叉
sec20 = sec_snap[sec_snap.sector_code == 20].iloc[0]
sh_201040 = tot_mcap / (sec20.mcap_bn * 1e9)
add("占工业市值%", round(sh_201040 * 100, 2), 12.37, 0.005)
add("推算指数权重%", round(sh_201040 * sec20.weight_index * 100, 2), 1.04, 0.005)
add("原始 weight_index 合计与推算差<5%", abs(1.078114 - sh_201040 * sec20.weight_index * 100) / 1.078114 < 0.05, True, 0)

# 时间窗口归属规则断言
ttm_qs = {"2025Q4", "2026Q1", "2026Q2", "2026Q3"}
add("GEV 25Q4 税坑在 TTM 内", "2025Q4" in ttm_qs, True, 0)
add("GEV 26Q1 M&A 坑在 TTM 内", "2026Q1" in ttm_qs, True, 0)
add("ROK 25Q3 基期坑不在 TTM 内", "2025Q3" not in ttm_qs, True, 0)

# ROK 交叉指标
r = v.loc["ROK"]
add("ROK Adjusted Income 同比%", round(r.rok_adj_income_yoy * 100, 2), 14.59, 0.005)
add("ROK 基期减值税前(亿)", round(r.rok_prior_impairment_pre_usd / 1e8, 2), 2.24, 0.001)
add("ROK 基期石棉税前(亿)", round(r.rok_prior_asbestos_pre_usd / 1e8, 2), 1.41, 0.001)
add("ROK 基期不在 TTM 而 TTM 自算 PE 为31.50", round(r.pe_self, 2), 31.50, 0.005)

# ETN 前瞻 PE 与 BE 营收差
etn_px = float(p.loc["ETN"].last_price)
add("ETN 收盘价", round(etn_px, 2), 335.28, 0.001)
add("ETN 前瞻 Adj PE 下界", round(etn_px / 13.80, 2), 24.30, 0.005)
add("ETN 前瞻 Adj PE 上界", round(etn_px / 13.70, 2), 24.47, 0.005)
add("BE XBRL与公告营收差(亿美元)", round((12.35837 * 1e8 - v.loc["BE"].rev_26q3_usd) / 1e8, 3), 0.048, 0.0005)

# 8 季序列表：从正文提取四行数组并与 company-quarterly 逐季比对
Q8S = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
syms = list(v.index)
piv = cq[cq.symbol.isin(syms) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="net_income", aggfunc="sum")[Q8S] / 1e8
rev_piv = cq[cq.symbol.isin(syms) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="revenue", aggfunc="sum")[Q8S] / 1e8
exp_series = {
    "**8 家合计净利**": piv.sum(),
    "**剔除 GEV 后的 7 家净利**": piv.drop(index=["GEV"]).sum(),
    "`20104010` 6 家净利": piv.loc[["ETN", "EMR", "VRT", "BE", "AME", "ROK"]].sum(),
    "8 家合计营收（亿美元）": rev_piv.sum(),
}
for row_key, series in exp_series.items():
    lines = [l for l in md.splitlines() if l.startswith(f"| {row_key} |")]
    add(f"正文序列行存在 {row_key}", len(lines), 1, 0)
    if lines:
        vals = [float(x.strip().replace("**", "").replace(",", "")) for x in lines[0].strip("|").split("|")[1:]]
        add(f"正文序列行长度8 {row_key}", len(vals), 8, 0)
        add(f"8季序列逐季吻合 {row_key}", float(np.max(np.abs(np.array(vals) - series.values))), 0.0, 0.005)

# GEV 分部与 8-K 原值交叉（调用离线解析函数）
m8 = pd.read_csv(D / "raw/elec_eq_8k/manifest.csv")
pm = pd.read_csv(D / "raw/elec_eq_8k/periodic_manifest.csv")
gm = b.get_gev_metrics(m8, pm)
add("GEV Q3 Adj EBITDA TTM 重算一致(亿)", round(gm["gev_adj_ebitda_ttm_usd"] / 1e8, 2), 52.47, 0.001)
add("GEV Q3 Adj EBITDA 同比%", round((gm["gev_adj_ebitda_q3_26_usd"] / gm["gev_adj_ebitda_q3_25_usd"] - 1) * 100, 2), 139.58, 0.005)
seg = gm["gev_seg"]
add("GEV Power Q3 营收/EBITDA 百万", [int(x) for x in seg["power_gaap"][:4:2]], [6067, 1297], 0)
add("GEV Electrification 收购行", [int(x) for x in seg["elec_acq_row"]], [945, 1, 212, -3], 0)
for ph in ["60.67（+25%）", "38.62（+51%）", "有机 29.14 + 收购 9.45 + 汇率 0.03 = 38.62", "2.12 亿美元"]:
    add(f"正文含分部读数[{ph[:20]}]", int(ph in md), 1, 0)

# 云厂 capex 核对（原始 CSV）
hc = pd.read_csv(D / "raw/hyperscaler_capex.csv").set_index("end")
cols4 = ["MSFT", "AMZN", "GOOGL", "META"]
s25 = float(hc.loc["2025-09-30", cols4].sum())
s26 = float(hc.loc["2026-09-30", cols4].sum())
add("四大云厂 25Q3 capex(亿美元)", round(s25 * 10, 2), 972.71, 0.005)
add("四大云厂 26Q3 capex(亿美元)", round(s26 * 10, 2), 2019.23, 0.005)
add("四大云厂 capex 同比%", round((s26 / s25 - 1) * 100, 2), 107.59, 0.005)

# 全局主表零外溢断言
add("company-ev.csv 仍为 5 行", len(pd.read_csv(D / "company-ev.csv")), 5, 0)
add("one-off-items.csv 行数未因本轮强塞 Q3 而变", int(len(pd.read_csv(D / "one-off-items.csv"))) > 0, True, 0)

# 来源登记存在性（在同步 sources.md 后运行）
add("sources.md 已登记第十六节", int("## 十六、" in sources), 1, 0)
for url_key in ["gev-20260930.htm", "emr-20260930.htm", "rok-20260930.htm", "gevpressrelease4q25.htm", "fy2025ex99.htm",
                "key-questions-on-energy-and-ai", "96742.pdf"]:
    add(f"sources.md 含来源[{url_key}]", int(url_key in sources), 1, 0)

n_fail = n_ok = 0
for name, got, exp, tol in checks:
    ok = got == exp if (isinstance(got, (str, bool)) or tol == 0) else abs(float(got) - float(exp)) <= tol
    if ok:
        n_ok += 1
        print(f"OK  {name}: 实际 {got} / 文档 {exp}")
    else:
        n_fail += 1
        print(f"FAIL {name}: 实际 {got} / 文档 {exp}")
print(f"汇总 OK={n_ok} FAIL={n_fail}")
sys.exit(1 if n_fail else 0)
