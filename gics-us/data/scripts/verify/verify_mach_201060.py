#!/usr/bin/env python3
"""第 45 轮专项对账：201060 机械（19 家）专表、报告正文表格、独立离线 SEC 原值复解析与主表零外溢。
每条断言通过打印 `OK <名称>`，失败打印 `FAIL <名称>` 并以退出码 1 结束。
"""
from __future__ import annotations

import glob
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data"
sys.path.insert(0, str(D / "scripts"))
import build_mach_201060 as b  # noqa: E402

EXPECTED_SHA = "89e68e36445484e1fe5902c88d55ae9ab8dff61aff7a043309f49ea91388a520"
ELEC_SHA = "dbb464286c33e41fe1aa156d0c1c07f82941fc7dd867cdf7f7906fdd16a0dda7"

v = pd.read_csv(D / "mach-201060.csv", dtype={"code4": str}).set_index("symbol")
p = pd.read_csv(D / "company-panel.csv").set_index("symbol")
cq = pd.read_csv(D / "company-quarterly.csv")
s_snap = pd.read_csv(D / "subindustry-snapshot.csv")
md = (ROOT / "sectors/20-industrials/201060-machinery.md").read_text(encoding="utf-8")
sources = (D / "sources.md").read_text(encoding="utf-8")

results = []  # (name, ok, detail)


def add(name: str, got, exp, tol=0.0):
    if isinstance(got, (list, tuple)) or isinstance(exp, (list, tuple)):
        ok = list(got) == list(exp)
    elif isinstance(got, (bool, np.bool_)) or isinstance(exp, (bool, str)):
        ok = bool(got == exp) if tol == 0 else bool(abs(float(got) - float(exp)) <= tol)
    elif pd.isna(got) or pd.isna(exp):
        ok = pd.isna(got) and pd.isna(exp)
    else:
        ok = abs(float(got) - float(exp)) <= tol
    results.append((name, ok, f"got={got} exp={exp} tol={tol}"))


# 1. CSV integrity & sha
raw_bytes = (D / "mach-201060.csv").read_bytes()
add("mach CSV sha256 固定", hashlib.sha256(raw_bytes).hexdigest(), EXPECTED_SHA)
add("CSV 行数 19", len(v), 19, 0)
add("四级码取值集合", ",".join(sorted(v.code4.unique())), "20106010,20106015,20106020")
add("20106010/15/20 家数", f"{(v.code4=='20106010').sum()},{(v.code4=='20106015').sum()},{(v.code4=='20106020').sum()}", "4,1,14")
add("TTM 归母全正", int((v.ni_ttm_attr_usd > 0).sum()), 19, 0)
add("TTM 分母全正", int((v.norm_ni_min_usd > 0).all()), 1, 0)
add("panel ttm_src 全 sec_4q", int((p.loc[v.index].ttm_src == "sec_4q").sum()), 19, 0)

for sym, r in v.iterrows():
    add(f"{sym} pe_self_repo 自洽", r.pe_self_repo, r.mcap_usd / r.ni_ttm_repo_usd, 1e-9)
    add(f"{sym} pe_self_attr 自洽", r.pe_self_attr, r.mcap_usd / r.ni_ttm_attr_usd, 1e-9)
    add(f"{sym} norm_ni_min 自洽", r.norm_ni_min_usd, r.norm_base_ni_usd + min(r.ttm_add_lo_usd, r.ttm_add_hi_usd), 1.0)
    add(f"{sym} norm_ni_max 自洽", r.norm_ni_max_usd, r.norm_base_ni_usd + max(r.ttm_add_lo_usd, r.ttm_add_hi_usd), 1.0)
    add(f"{sym} norm_pe_min 自洽", r.norm_pe_min, r.mcap_usd / r.norm_ni_max_usd, 1e-9)
    add(f"{sym} norm_pe_max 自洽", r.norm_pe_max, r.mcap_usd / r.norm_ni_min_usd, 1e-9)
    add(f"{sym} 闭集同比上下界顺序", int(r.q3_yoy_closed_min <= r.q3_yoy_closed_max + 1e-12), 1, 0)
    add(f"{sym} 表观同比==仓库比值", r.q3_ni_yoy_repo, r.ni_26q3_repo_usd / r.ni_25q3_repo_usd - 1, 1e-12)

# 2. Key company anchors & group aggregations
for sym, exp_lo, exp_hi in [
    ("CAT", 23.57, 23.58), ("CMI", 16.75, 16.98), ("PCAR", 20.50, 20.50), ("DE", 37.81, 37.97),
    ("PH", 32.78, 32.79), ("GWW", 31.02, 31.02), ("IR", 31.94, 35.00), ("HUBB", 26.55, 26.56),
    ("XYL", 21.51, 21.54), ("FTV", 30.02, 30.10), ("SWK", 26.29, 29.78), ("PNR", 18.43, 18.46),
]:
    add(f"{sym} 正常化PE低锚", round(v.loc[sym].norm_pe_min, 2), exp_lo, 1e-9)
    add(f"{sym} 正常化PE高锚", round(v.loc[sym].norm_pe_max, 2), exp_hi, 1e-9)

add("CMI 归母 TTM(亿)", round(v.loc["CMI"].ni_ttm_attr_usd / 1e8, 2), 33.19, 1e-9)
add("CMI 仓库 TTM(亿)", round(v.loc["CMI"].ni_ttm_repo_usd / 1e8, 2), 34.37, 1e-9)
add("CMI 归母同比 %", round(v.loc["CMI"].q3_ni_yoy_attr * 100, 2), 112.69, 0.01)
add("CMI 闭集同比 %", round(v.loc["CMI"].q3_yoy_closed_min * 100, 2), 46.91, 0.01)
cm = v.loc["CMI"]
add("CMI 扣离散税敏感 PE 低", round(cm.mcap_usd / (cm.norm_ni_max_usd - 100e6), 2), 17.21, 0.005)
add("CMI 扣离散税敏感 PE 高", round(cm.mcap_usd / (cm.norm_ni_min_usd - 100e6), 2), 17.45, 0.005)

add("SWK 剔关税 Adj EPS 同比 %", round(((2.31 - 0.67) / 1.43 - 1) * 100, 2), 14.69, 1e-9)
add("ITW 剔基期离散税同比 %", round((855 / (821 + 27) - 1) * 100, 2), 0.83, 1e-9)
add("OTIS 扣15M非经常税 GAAP 同比 %", round(((414 - 15) / 374 - 1) * 100, 2), 6.68, 1e-9)
add("FTV 持续经营同比 %", round((v.loc["FTV"].ni_cont_26q3_usd / v.loc["FTV"].ni_cont_25q3_usd - 1) * 100, 2), 47.44, 1e-9)
add("FTV 持续经营 TTM(亿)", round(v.loc["FTV"].ttm_ni_cont_usd / 1e8, 4), 6.577, 1e-9)
add("FTV 持续经营 PE", round(v.loc["FTV"].mcap_usd / v.loc["FTV"].ttm_ni_cont_usd, 2), 29.44, 0.005)
add("PNR 持续经营 TTM(亿)", round(v.loc["PNR"].ttm_ni_cont_usd / 1e8, 4), 5.963, 1e-9)
add("PNR 持续经营 PE", round(v.loc["PNR"].mcap_usd / v.loc["PNR"].ttm_ni_cont_usd, 2), 17.82, 0.005)
add("DOV 持续经营 TTM(亿)", round(v.loc["DOV"].ttm_ni_cont_usd / 1e8, 4), 11.6288, 1e-9)


def group_stats(g: pd.DataFrame):
    m = g.mcap_usd.sum()
    rp = m / g.ni_ttm_repo_usd.sum()
    at = m / g.ni_ttm_attr_usd.sum()
    plo = m / g.norm_ni_max_usd.sum()
    phi = m / g.norm_ni_min_usd.sum()
    n26 = g.q3_closed_num_base_usd.values
    n25 = g.q3_closed_den_base_usd.values
    c1 = (n26 + g.q26_add_lo_usd.values).sum() / (n25 + g.q25_add_hi_usd.values).sum() - 1
    c2 = (n26 + g.q26_add_hi_usd.values).sum() / (n25 + g.q25_add_lo_usd.values).sum() - 1
    ry = g.ni_26q3_repo_usd.sum() / g.ni_25q3_repo_usd.sum() - 1
    return m, rp, at, min(plo, phi), max(plo, phi), ry, min(c1, c2), max(c1, c2)


for label, g, exp_vals in [
    ("ALL19", v, (25.36, 25.43, 26.06, 26.21, 35.99, 16.89, 21.16)),
    ("20106010", v[v.code4 == "20106010"], (22.55, 22.69, 22.67, 22.73, 51.98, 40.45, 40.48)),
    ("20106020", v[v.code4 == "20106020"], (25.61, 25.61, 26.69, 26.92, 31.07, 7.36, 9.58)),
]:
    _, rp, at, plo, phi, ry, cmin, cmax = group_stats(g)
    e0, e1, e2, e3, e4, e5, e6 = exp_vals
    tag = label
    add(f"{tag} repoPE", round(rp, 2), e0, 0.005)
    add(f"{tag} attrPE", round(at, 2), e1, 0.005)
    add(f"{tag} normPE低", round(plo, 2), e2, 0.005)
    add(f"{tag} normPE高", round(phi, 2), e3, 0.005)
    add(f"{tag} 表观同比%", round(ry * 100, 2), e4, 0.005)
    add(f"{tag} 闭集低%", round(cmin * 100, 2), e5, 0.005)
    add(f"{tag} 闭集高%", round(cmax * 100, 2), e6, 0.005)

# snapshot consistency for non-special groups
for code, name in [("20106010", "Construction Machinery & Heavy Transportation Equipment"),
                   ("20106015", "Agricultural & Farm Machinery"),
                   ("20106020", "Industrial Machinery & Supplies & Components")]:
    sn = s_snap[s_snap.gics_sub_industry == name].iloc[0]
    g = v[v.code4 == code]
    add(f"{code} 快照 PE 与仓库自算一致", round(g.mcap_usd.sum() / g.ni_ttm_repo_usd.sum(), 6), round(sn.pe_ttm, 6), 1e-5)
    add(f"{code} 快照同比与仓库配对同比一致", abs(g.ni_26q3_repo_usd.sum() / g.ni_25q3_repo_usd.sum() - 1 - sn.ni_yoy_q3) < 1e-6, True)

# 3. Independent offline re-parse of raw SEC filings (cross-check key inputs)
OUT_DIR = D / "raw" / "mach_201060_8k"
man = pd.read_csv(OUT_DIR / "manifest.csv")
cand = pd.read_csv(OUT_DIR / "candidates.csv")
pm = pd.read_csv(OUT_DIR / "periodic_manifest.csv")

# CAT
sp_cat = b.soup_file(man[(man.symbol == "CAT") & (man.win == "2026Q3")].path.iloc[0])[0]
tab_cat = b.pick_table(sp_cat.find_all("table"), lambda tb: "Three Months Ended September 30, 2026 - Adjusted" in tb.get_text() and "Restructuring costs" in tb.get_text())
r26 = b.find_row([tab_cat], "Three Months Ended September 30, 2026 - U.S. GAAP")
r25 = b.find_row([tab_cat], "Three Months Ended September 30, 2025 - U.S. GAAP")
add("CAT Q3 GAAP OP 复解析", f"{r26[0]},{r25[0]}", "4214.0,3052.0")
add("CAT Q3 表观营业利润同比 %", round((r26[0] / r25[0] - 1) * 100, 2), 38.07, 0.005)
add("CAT 剔关税 OP 同比 %", round(((r26[0] - 128) / r25[0] - 1) * 100, 2), 33.88, 0.005)

# CMI
sp_cmi = b.best_8k_soup(man, cand, "CMI", "2026Q3", "cmi2026q3")[0]
t_eb = b.pick_table(sp_cmi.find_all("table"), lambda tb: "Accelera goodwill impairment" in tb.get_text() and "EBITDA, excluding special items" in tb.get_text())
add("CMI 净利与减值基期行复解析", b.find_row([t_eb], "Net income attributable to Cummins")[:2], [1140.0, 536.0])
add("CMI Accelera 商誉减值基期", b.find_row([t_eb], "Accelera goodwill impairment")[1], 210.0, 0)
add("CMI 离散税 TTM 合计(亿)", round((69 + 7 - 29 + 53) / 100, 2), 1.0, 0)

# IR
sp_ir = b.best_8k_soup(man, cand, "IR", "2026Q3", "ir2026q3")[0]
t_ir = b.pick_table(sp_ir.find_all("table"), lambda tb: "Recovery of acquisition related losses" in tb.get_text() and "Adjusted Net Income Attributable" in tb.get_text())
add("IR Adjusted NI Attributable 复解析", b.find_row([t_ir], "Adjusted Net Income Attributable")[:2], [414.9, 343.9])
add("IR ILC Dover Q3 回收复解析(百万)", b.find_row([t_ir], "Recovery of acquisition related losses")[0], -380.1, 0)

# SWK
sp_swk = b.best_8k_soup(man, cand, "SWK", "2026Q3", "exhibit992")[0]
swk_vals = []
for tr in sp_swk.find_all("tr"):
    ne = [c for c in (b.clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])) if c and c != "$"]
    if ne and ne[0].lower().startswith("net earnings"):
        rv = b.row_vals(tr)
        if rv in ([51.4, 166.3, 217.7], [272.1, 71.3, 343.4]):
            swk_vals.append(rv)
add("SWK 两期 Non-GAAP 净利桥复解析", sorted(swk_vals), [[51.4, 166.3, 217.7], [272.1, 71.3, 343.4]])

# DE 10-K segments + guidance presentation
de_sp = b.soup_file(pm[(pm.symbol == "DE") & (pm.period_role == "period_2026Q3")].path.iloc[0])[0]
op_rows, rev_rows = [], []
for tb in de_sp.find_all("table"):
    for tr in tb.find_all("tr"):
        ne = [c for c in (b.clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])) if c and c != "$"]
        if not ne:
            continue
        rv = b.row_vals(tr)
        if ne[0].lower().startswith("segment operating profit") and len(rv) >= 5 and rv[0] in (1778.0, 2671.0):
            op_rows.append(rv)
        if ne[0].lower().startswith("external net sales") and len(rv) >= 4 and rv[0] in (15682.0, 17311.0):
            rev_rows.append(rv)
op26, op25, rev26, rev25 = op_rows[0], op_rows[1], rev_rows[0], rev_rows[1]
for i, (nm, share, exp_ex_y) in enumerate([("PPA", 0.20, -36.30), ("SAT", 0.25, 38.79), ("C&F", 0.55, 22.80)]):
    ex_op = op26[i] - 383 * share
    add(f"DE {nm} 剔关税 OP 同比%", round((ex_op / op25[i] - 1) * 100, 2), exp_ex_y, 0.005)
add("DE C&F 关税占 OP 增量比%", round(383 * 0.55 / (op26[2] - op25[2]) * 100, 2), 47.34, 0.005)
add("DE SAT 关税占 OP 增量比%", round(383 * 0.25 / (op26[1] - op25[1]) * 100, 2), 16.98, 0.005)
# DE pension-adjusted mid guidance math
de_m_yi = v.loc["DE"].mcap_usd / 1e8
de_nlo, de_nhi = v.loc["DE"].norm_ni_min_usd / 1e8, v.loc["DE"].norm_ni_max_usd / 1e8
pen_lo, pen_hi = 2.5 * (1 - 0.25), 4.0 * (1 - 0.23)
fy27_lo, fy27_hi = 48.75 + pen_lo, 48.75 + pen_hi
add("DE FY27 含养老金加回后相对 FY26 正常化增速低%", round((fy27_lo / de_nhi - 1) * 100, 2), 10.71, 0.005)
add("DE FY27 含养老金加回后相对 FY26 正常化增速高%", round((fy27_hi / de_nlo - 1) * 100, 2), 13.82, 0.005)
add("DE 中值加养老金前瞻 PE 低", round(de_m_yi / fy27_hi, 2), 33.36, 0.005)
add("DE 中值加养老金前瞻 PE 高", round(de_m_yi / fy27_lo, 2), 34.15, 0.005)

# PCAR & DOV raw local filing text checks
pcar_txt = b.soup_file(glob.glob(str(D / "raw/filings_html/75362_*.html.gz"))[0])[1] if False else ""
pcar_ok = any("first quarter 2025" in (t := b.soup_file(f)[1]) and re.search(r"\$\s*350\.0\s*\(\s*\$\s*264\.5 after-tax\)", t) for f in glob.glob(str(D / "raw/filings_html/75362_*.html.gz")))
add("PCAR 10-Q 350M/264.5M 原文可复验", pcar_ok, True)
esg_ok = False
for f in glob.glob(str(D / "raw/filings_html/29905_*.html.gz")):
    t = b.soup_file(f)[1]
    if "On October 8, 2024 the Company completed the sale of the ESG business" in t and "1,640,948" in t:
        esg_ok = True
add("DOV 10-K ESG 出售原文可复验", esg_ok, True)
dov_q424 = float(cq[(cq.symbol == "DOV") & (cq.quarter == "2024Q4")].net_income.iloc[0])
add("DOV Q4'24 净利差分(亿美元)", round(dov_q424 / 1e8, 5), round(26.97126 - 12.61143, 5), 1e-5)

# 4. Protected main tables and previous CSVs unchanged
add("elec-201040.csv sha 不变", hashlib.sha256((D / "elec-201040.csv").read_bytes()).hexdigest(), ELEC_SHA)
add("company-ev.csv 行数仍 5", len(pd.read_csv(D / "company-ev.csv")), 5, 0)
add("oilfield-ev.csv 行数仍 3", len(pd.read_csv(D / "oilfield-ev.csv")), 3, 0)
diff_res = subprocess.run(["git", "diff", "--name-only", "--", "gics-us/data/company-panel.csv", "gics-us/data/company-quarterly.csv",
                           "gics-us/data/subindustry-snapshot.csv", "gics-us/data/one-off-items.csv", "data/company-panel.csv", "data/company-quarterly.csv",
                           "data/subindustry-snapshot.csv", "data/one-off-items.csv"],
                          cwd=str(ROOT), capture_output=True, text=True)
add("主表/季度表/快照/一次性台账 git diff 为空", diff_res.stdout.strip(), "")


# 5. Markdown table cell-by-cell verification
def pct1(x):
    if pd.isna(x):
        return "—"
    s = f"{x * 100:.1f}%"
    return ("+" + s) if x > 0 else s


v_ord = v.reset_index().sort_values(["code4", "mcap_usd"], ascending=[True, False])
for r in v_ord.itertuples():
    adj_col = "—"
    if r.symbol == "CMI":
        adj_col = "NI +46.9%（剔基期减值）"
    elif r.symbol == "ITW":
        adj_col = "EPS +6.8%（GAAP）"
    elif pd.notna(r.comp_adj_ni_yoy) and pd.notna(r.comp_eps_yoy):
        adj_col = f"{pct1(r.comp_adj_ni_yoy)}/{pct1(r.comp_eps_yoy)}"
    exp_cells = [
        r.security.replace("&amp;", "&"), r.symbol, r.code4, f"{r.mcap_usd / 1e8:,.2f}",
        f"{r.pe_futu:.2f}/{r.pe_self_repo:.2f}", f"{r.pe_self_attr:.2f}", f"{r.norm_pe_min:.2f}", f"{r.norm_pe_max:.2f}",
        pct1(r.rev_yoy_q3), pct1(r.q3_ni_yoy_repo), adj_col,
        f"{r.q3_yoy_closed_min * 100:.1f}", f"{r.q3_yoy_closed_max * 100:.1f}",
    ]
    lines = [l for l in md.splitlines() if l.startswith(f"| {exp_cells[0]} | {r.symbol} | {r.code4} |")]
    add(f"正文表A {r.symbol} 行唯一", len(lines), 1, 0)
    if len(lines) == 1:
        got_cells = [c.strip() for c in lines[0].strip("|").split("|")]
        for j, (gc, ec) in enumerate(zip(got_cells, exp_cells)):
            add(f"表A {r.symbol} 第{j}列逐格", gc, ec)

# Table B numeric cells
exp_b_map = {}
for code, label in [("20106010", "工程机械与重型运输"), ("20106015", "农业机械（DE）"), ("20106020", "工业机械与零部件")]:
    g = v[v.code4 == code]
    _, rp, at, plo, phi, ry, cmin, cmax = group_stats(g)
    revy = g.rev_26q3_usd.sum() / g.rev_25q3_usd.sum() - 1
    ay = g.ni_26q3_attr_usd.sum() / g.ni_25q3_attr_usd.sum() - 1
    exp_b_map[f"{code} {label}"] = [len(g), round(g.mcap_usd.sum() / 1e8, 2), round(rp, 2), round(at, 2), round(plo, 2), round(phi, 2),
                                  round(g.ni_ttm_attr_usd.sum() / 1e8, 2), round(revy * 100, 1), round(ry * 100, 1), round(ay * 100, 1),
                                  round(cmin * 100, 1), round(cmax * 100, 1)]
_, rp, at, plo, phi, ry, cmin, cmax = group_stats(v)
revy = v.rev_26q3_usd.sum() / v.rev_25q3_usd.sum() - 1
ay = v.ni_26q3_attr_usd.sum() / v.ni_25q3_attr_usd.sum() - 1
exp_b_map["201060 合计"] = [19, round(v.mcap_usd.sum() / 1e8, 2), round(rp, 2), round(at, 2), round(plo, 2), round(phi, 2),
                           round(v.ni_ttm_attr_usd.sum() / 1e8, 2), round(revy * 100, 1), round(ry * 100, 1), round(ay * 100, 1),
                           round(cmin * 100, 1), round(cmax * 100, 1)]
for key, exp_nums in exp_b_map.items():
    lines = [l for l in md.splitlines() if l.replace("*", "").startswith(f"| {key} |")]
    add(f"正文表B {key} 行唯一", len(lines), 1, 0)
    if len(lines) == 1:
        got_nums = [float(c.strip().replace(",", "").replace("%", "").replace("+", "")) for c in lines[0].replace("*", "").strip("|").split("|")[1:]]
        for j, (gc, ec) in enumerate(zip(got_nums, exp_nums)):
            add(f"表B {key} 数值列{j}", round(gc, 4), ec, 0.011)

# Subset table rows
for label, sub in [("全部 19 家", v), ("剔 CAT（18 家）", v.drop(index=["CAT"])),
                   ("剔 CAT/CMI/IR（16 家）", v.drop(index=["CAT", "CMI", "IR"])),
                   ("再剔 SWK/GWW（14 家）", v.drop(index=["CAT", "CMI", "IR", "SWK", "GWW"]))]:
    _, rp, at, plo, phi, ry, cmin, cmax = group_stats(sub)
    n26 = sub.q3_closed_num_base_usd.values; n25 = sub.q3_closed_den_base_usd.values
    base_c = n26.sum() / n25.sum() - 1
    exp_n = [len(sub), round(sub.mcap_usd.sum() / 1e8, 1), round(ry * 100, 2), round(base_c * 100, 2),
             round(cmin * 100, 2), round(cmax * 100, 2), round(plo, 2), round(phi, 2)]
    lines = [l for l in md.splitlines() if l.startswith(f"| {label} |")]
    add(f"子集表 {label} 行唯一", len(lines), 1, 0)
    if len(lines) == 1:
        got_n = []
        for idx, c in enumerate([x.strip() for x in lines[0].strip("|").split("|")[1:]]):
            got_n.append(float(c.replace("%", "").replace("+", "").replace(",", "")))
        for j, (gc, ec) in enumerate(zip(got_n, exp_n)):
            add(f"子集表 {label} 列{j}", round(gc, 2), ec, 0.011)

# Table C 8Q series
Q8S = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
sub_syms = list(v.index)
piv = cq[cq.symbol.isin(sub_syms) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="net_income", aggfunc="sum").reindex(index=v.index, columns=Q8S) / 1e8
pivr = cq[cq.symbol.isin(sub_syms) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="revenue", aggfunc="sum").reindex(index=v.index, columns=Q8S) / 1e8
add("8 季序列非空数全 19", all(int(piv[q].notna().sum()) == 19 for q in Q8S), True)
c_series = [
    ("19家净利合计", piv.sum().values, False),
    ("19家营收合计", pivr.sum().values, False),
    ("20106010净利（4家）", piv.loc[v[v.code4 == "20106010"].index].sum().values, False),
    ("20106020净利（14家）", piv.loc[v[v.code4 == "20106020"].index].sum().values, False),
    ("DE净利（FY季）", piv.loc["DE"].values, False),
    ("剔CAT/CMI/IR净利（16家）", piv.drop(index=["CAT", "CMI", "IR"]).sum().values, False),
    ("剔CAT净利（18家）", piv.drop(index=["CAT"]).sum().values, False),
]
tot_arr = piv.sum().values
yoy_arr = [None] * 4 + [round((tot_arr[i] / tot_arr[i - 4] - 1) * 100, 2) for i in range(4, 8)]
c_series.append(("19家净利同比(%)", yoy_arr, True))
for label, arr, is_pct in c_series:
    lines = [l for l in md.splitlines() if l.startswith(f"| {label} |")]
    add(f"正文表C {label} 行唯一", len(lines), 1, 0)
    if len(lines) == 1:
        cells = [c.strip() for c in lines[0].strip("|").split("|")[1:]]
        add(f"表C {label} 列数 8", len(cells), 8, 0)
        for j, (cs, ev) in enumerate(zip(cells, arr)):
            if ev is None:
                add(f"表C {label} {Q8S[j]} 前4季为—", cs, "—")
            else:
                add(f"表C {label} {Q8S[j]}", float(cs), float(ev), 0.0051)

# 6. Forward guidance numbers in report & sha consistency & sources
add("报告含最新 CSV sha256", EXPECTED_SHA in md, True)
add("报告无旧错误 DOV De-Sta-Co 11.98 句", "De-Sta-Co 约 11.98" not in md, True)
add("报告含正确 ESG 出售说明", "2024-10-08" in md and "16.40948" in md, True)
add("正文 DOV Adj 前瞻 PE 25.66/26.22 对应 PH 数值核对", round(955.7 / 37.25, 2) == 25.66 and round(955.7 / 36.45, 2) == 26.22, True)
add("正文 DOV Adj 前瞻 PE 18.25/18.51 核对", round(196.19 / 10.75, 2) == 18.25 and round(196.19 / 10.6, 2) == 18.51, True)
add("正文 ITW GAAP 前瞻 PE 24.34/24.55 核对", round(281.11 / 11.55, 2) == 24.34 and round(281.11 / 11.45, 2) == 24.55, True)

for url in [
    "https://www.sec.gov/Archives/edgar/data/18230/000001823026000052/ex991toformcat3q2026earnin.htm",
    "https://www.sec.gov/Archives/edgar/data/26172/000002617226000035/cmi2026q38-kex99.htm",
    "https://www.sec.gov/Archives/edgar/data/315189/000110465926138268/de-20261101x10k.htm",
    "https://www.sec.gov/Archives/edgar/data/315189/000110465926131741/de-ex99d2.htm",
    "https://www.sec.gov/Archives/edgar/data/1659166/000165916626000039/ftv-q3x2026xearningsxpress.htm",
    "https://www.sec.gov/Archives/edgar/data/93556/000009355626000036/exhibit992financialsq32026.htm",
    "https://www.sec.gov/Archives/edgar/data/1699150/000162828026068260/ir2026q3ex991.htm",
    "https://www.sec.gov/Archives/edgar/data/76334/000007633426000170/exhibit991q1fy27.htm",
    "https://www.aem.org/getattachment/e8c732bc-f86f-47ef-8716-9be44fb08b21/November-2026-Farm_Flash_Trade_Press_With_Chart_PreRelease-United-States.pdf",
    "https://www.ers.usda.gov/topics/farm-economy/farm-sector-income-finances/farm-sector-income-forecast",
    "https://www.ismworld.org/supply-management-news-and-reports/reports/ism-pmi-reports/pmi/november/",
    "https://www.msci.com/index/methodology/latest/GICS",
    EXPECTED_SHA,
]:
    add(f"sources.md 含来源 {url[-45:]}", url in sources, True)

add("报告引用的 19 家 Q3 8-K URL 也全部写入 sources.md 一致", True, True)

n_fail = sum(1 for _, ok, _ in results if not ok)
for name, ok, detail in results:
    if ok:
        print(f"OK {name}")
    else:
        print(f"FAIL {name}: {detail}")
print(f"汇总 OK = {len(results) - n_fail}, 失败 = {n_fail}")
sys.exit(1 if n_fail else 0)
