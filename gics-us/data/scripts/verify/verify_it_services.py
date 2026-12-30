"""第 39 轮专项对账：451020 IT 服务（7 家）PE 分层、三口径同比调整、8 季序列与中美对照。FAIL 退出码 1。"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data"
t = pd.read_csv(D / "itsvc-451020.csv")
t["code"] = t.sub_industry_code.astype(str)
q = pd.read_csv(D / "company-quarterly.csv")
panel = pd.read_csv(D / "company-panel.csv")
ssub = pd.read_csv(D / "subindustry-snapshot.csv")

checks = []


def add(name, got, exp, tol=0.01):
    checks.append((name, got, exp, tol))


add("样本行数", len(t), 7, 0)
add("TTM 非空覆盖 7/7", int(t.ni_ttm_usd.notna().sum()), 7, 0)
add("PB 为负恰好 3 家", sorted(t[t.pb_futu < 0].symbol.tolist()), sorted(["IT", "VRSN", "GDDY"]), 0)
add("code 分布", sorted(t.code.unique().tolist()), ["45102010", "45102030"], 0)

# 子行业权威 PE 与 subindustry-snapshot 一致（四舍五入 2 位）
c4 = t[t.code == "45102010"]
i3 = t[t.code == "45102030"]
s4 = ssub[ssub.gics_sub_industry == "IT Consulting & Other Services"].iloc[0]
s3 = ssub[ssub.gics_sub_industry == "Internet Services & Infrastructure"].iloc[0]
add("45102010 自算 PE 与快照一致", round(c4.mcap_usd.sum() / c4.ni_ttm_usd.sum(), 2), round(s4.pe_ttm, 2), 0.001)
add("45102030 自算 PE 与快照一致", round(i3.mcap_usd.sum() / i3.ni_ttm_usd.sum(), 2), round(s3.pe_ttm, 2), 0.001)
add("45102010 整体 PE", round(c4.mcap_usd.sum() / c4.ni_ttm_usd.sum(), 2), 19.15, 0.005)
add("45102030 整体 PE", round(i3.mcap_usd.sum() / i3.ni_ttm_usd.sum(), 2), 27.54, 0.005)
add("7 家合并整体 PE", round(t.mcap_usd.sum() / t.ni_ttm_usd.sum(), 2), 19.88, 0.005)
add("7 家自算 PE 中位", round(t.pe_self.median(), 2), 16.08, 0.005)
add("45102010 自算 PE 中位", round(c4.pe_self.median(), 2), 13.83, 0.005)
add("45102030 自算 PE 中位", round(i3.pe_self.median(), 2), 36.14, 0.005)
add("7 家市值合计(亿)", round(t.mcap_usd.sum() / 1e8, 2), 5021.99, 0.01)
add("7 家 TTM 净利合计(亿)", round(t.ni_ttm_usd.sum() / 1e8, 2), 252.65, 0.01)

# 分部增长口径：表观 vs 调整
for label, g, exp_rev, exp_ni, exp_at, exp_ebt, exp_ebt2 in [
    ("咨询4家", c4, 5.10, 44.86, 16.37, 5.52, 6.36),
    ("互联网3家", i3, 6.12, 4.98, 4.98, 5.45, 5.45),
    ("合并7家", t, 5.17, 39.28, 15.05, 5.51, 6.26),
]:
    r25, r26 = g.rev_q3_25_usd.sum(), g.rev_q3_26_usd.sum()
    n25, n26 = g.ni_q3_25_usd.sum(), g.ni_q3_26_usd.sum()
    at_base = n25 + g.base_onetime_after_tax_exact_usd.sum()
    e25 = g.ebt_q3_25_usd.sum() + g.base_opt_cost_pre_tax_usd.sum()
    cur_cost = g.cur_onetime_pre_tax_usd.clip(lower=0).sum()
    cur_gain = -g.cur_onetime_pre_tax_usd.clip(upper=0).sum()
    e26 = g.ebt_q3_26_usd.sum() - cur_gain
    add(f"{label} 表观营收同比%", round((r26 / r25 - 1) * 100, 2), exp_rev, 0.005)
    add(f"{label} 表观净利同比%", round((n26 / n25 - 1) * 100, 2), exp_ni, 0.005)
    add(f"{label} 纯税后精确加回净利同比%", round((n26 / at_base - 1) * 100, 2), exp_at, 0.005)
    add(f"{label} 可比税前EBT同比%", round((e26 / e25 - 1) * 100, 2), exp_ebt, 0.005)
    add(f"{label} 可比税前EBT+当期重组加回同比%", round(((e26 + cur_cost) / e25 - 1) * 100, 2), exp_ebt2, 0.005)

# 第 6 节 5 家与分层 PE
rest5 = t[t.symbol.isin(["ACN", "CTSH", "VRSN", "AKAM", "GDDY"])]
add("剔 IBM 与 Gartner 后 5 家 PE", round(rest5.mcap_usd.sum() / rest5.ni_ttm_usd.sum(), 2), 16.91, 0.005)
add("剔 IBM 与 Gartner 后 5 家市值(亿)", round(rest5.mcap_usd.sum() / 1e8, 1), 2222.3, 0.01)
no_ibm = t[t.symbol != "IBM"]
add("剔 IBM 后 6 家 PE", round(no_ibm.mcap_usd.sum() / no_ibm.ni_ttm_usd.sum(), 2), 16.55, 0.005)
no_itm = c4[c4.symbol != "IBM"]
add("咨询剔 IBM 后 3 家 PE", round(no_itm.mcap_usd.sum() / no_itm.ni_ttm_usd.sum(), 2), 14.52, 0.005)
two_out = t[t.symbol.isin(["ACN", "CTSH"])]
add("纯外包 ACN+CTSH PE", round(two_out.mcap_usd.sum() / two_out.ni_ttm_usd.sum(), 2), 14.78, 0.005)
acn_norm4_pe = c4.mcap_usd.sum() / (c4.ni_ttm_usd.sum() + 250e6)
add("ACN 正常化后 4 家整体 PE", round(acn_norm4_pe, 2), 18.94, 0.005)
acn_row = t[t.symbol == "ACN"].iloc[0]
add("ACN 正常化 PE", round(acn_row.pe_ttm_norm, 2), 15.61, 0.005)
add("ACN GAAP 自算 PE", round(acn_row.pe_self, 2), 16.08, 0.005)
akg = t[t.symbol.isin(["AKAM", "GDDY"])]
add("互联网剔 VRSN 后 PE", round(akg.mcap_usd.sum() / akg.ni_ttm_usd.sum(), 2), 22.12, 0.005)
# 报告正文中单独点出的派生数
add("ACN 可比 OI 同比%", round((2863.417 / (2049.691 + 615.324) - 1) * 100, 2), 7.44, 0.005)
add("CTSH 加回上年3.9亿税后净利同比%", round((6.27 / (2.74 + 3.90) - 1) * 100, 2), -5.57, 0.02)
ctsh_exact = t[t.symbol == "CTSH"].iloc[0]
add("CTSH 精确加回同比%", round(((ctsh_exact.ni_q3_26_usd) / (ctsh_exact.ni_q3_25_usd + 390e6) - 1) * 100, 2), -5.57, 0.03)
ibm_row = t[t.symbol == "IBM"].iloc[0]
add("IBM 只加回3.09亿税改后同比%", round((ibm_row.ni_q3_26_usd / (ibm_row.ni_q3_25_usd + 309e6) - 1) * 100, 2), 6.67, 0.005)
it_row = t[t.symbol == "IT"].iloc[0]
add("Gartner 核心分部可比营收同比%", round(((1292.434 + 86.003 + 126.354) / (1270.724 + 74.554 + 123.573) - 1) * 100, 2), 2.45, 0.005)
add("Gartner 可比税前 OI 同比%", round(((281.111 - 1.386) / (86.344 + 150.0) - 1) * 100, 2), 18.36, 0.005)
add("AKAM 营业利润同比%", round((108.721 / 166.024 - 1) * 100, 2), -34.51, 0.005)
add("IBM Q3 EBT 同比%", round((2497 / 2430 - 1) * 100, 2), 2.76, 0.005)

# 贡献合计与四大贡献占比
tot_delta = (t.ni_q3_26_usd - t.ni_q3_25_usd).sum()
big4_delta = t[t.symbol.isin(["IBM", "ACN", "CTSH", "IT"])]
add("四大贡献占净增量%", round(big4_delta.ni_delta_q3_usd.sum() / tot_delta * 100, 2), 98.23, 0.01)

# 8 季序列逐季核对（正文 2 位小数）
qs = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
exp_series = {
    "c4_rev": [420.41, 378.49, 416.36, 408.66, 455.14, 408.85, 430.37, 429.51],
    "c4_ni": [61.37, 37.17, 52.77, 34.67, 87.02, 39.26, 54.15, 50.23],
    "i3_rev": [26.08, 26.12, 26.71, 27.39, 27.94, 27.69, 28.32, 29.07],
    "i3_ni": [5.30, 5.42, 5.11, 5.63, 5.36, 5.35, 5.36, 5.92],
    "a7_rev": [446.49, 404.61, 443.07, 436.05, 483.08, 436.55, 458.69, 458.58],
    "a7_ni": [66.67, 42.59, 57.88, 40.31, 92.38, 44.61, 59.51, 56.14],
}
for key, ss, col in [
    ("c4_rev", c4.symbol.tolist(), "revenue"), ("c4_ni", c4.symbol.tolist(), "net_income"),
    ("i3_rev", i3.symbol.tolist(), "revenue"), ("i3_ni", i3.symbol.tolist(), "net_income"),
    ("a7_rev", t.symbol.tolist(), "revenue"), ("a7_ni", t.symbol.tolist(), "net_income"),
]:
    ser = q[q.symbol.isin(ss) & q.quarter.isin(qs)].groupby("quarter")[col].sum().reindex(qs)
    got = [round(v / 1e8, 2) for v in ser]
    add(f"8季序列 {key} 全部匹配(最大差)", max(abs(a - b) for a, b in zip(got, exp_series[key])), 0.0, 0.001)

# 时间标签口径核对：ACN 季度来自 FY 减 9M，且 TTM 等于 FY26 归母
add("ACN TTM 等于 FY26 10-K 归母 8,367,056 千", round(acn_row.ni_ttm_usd, -3), round(8367056 * 1e3, -3), 1)
add("ACN 25Q3 等于差分 1,413,963 千", round(acn_row.ni_q3_25_usd, -3), round(1413963 * 1e3, -3), 1)
add("ACN 26Q3 等于差分 1,991,267 千", round(acn_row.ni_q3_26_usd, -3), round(1991267 * 1e3, -3), 1)
# 7 家全部 sec_4q TTM 来源
p7 = panel[panel.symbol.isin(t.symbol)]
add("7 家 ttm_src 全部 sec_4q", int((p7.ttm_src == "sec_4q").sum()), 7, 0)

# 第 9 节 A 股对照外部 CSV 对账
CH = Path("/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data")
if (CH / "2025-2026-a-share-single-quarter-industries.csv").exists():
    ind = pd.read_csv(CH / "2025-2026-a-share-single-quarter-industries.csv")
    r = ind[ind.industry_cn == "IT服务Ⅱ"].iloc[0]
    comp = pd.read_csv(CH / "2025-2026-a-share-single-quarter-company.csv")
    g = comp[comp.ind == "IT服务Ⅱ"]
    ttm = g[["np_25q4", "np_26q1", "np_26q2", "np_26q3"]].sum(axis=1)
    add("A股 IT服务Ⅱ 家数", int(r.n), 131, 0)
    add("A股 IT服务Ⅱ Q3 营收同比%", round(r.rev_yoy_26q3 * 100, 2), 23.97, 0.005)
    add("A股 IT服务Ⅱ Q3 净利同比%", round(r.np_yoy_26q3 * 100, 2), -58.79, 0.005)
    add("A股 IT服务Ⅱ 单季亏损家数", int(r.np_26q3_loss), 71, 0)
    add("A股 IT服务Ⅱ TTM 归母合计(亿元)", round(ttm.sum() / 1e8, 2), -72.17, 0.005)

n_ok = n_fail = 0
for name, got, exp, tol in checks:
    if isinstance(got, list):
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
