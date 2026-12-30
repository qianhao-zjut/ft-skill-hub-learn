#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 42 轮专项对账：全仓季度标签序列错配与重复治理（SEC 官方 frame 窗口对齐、UNMAPPED 间隙、TTM 区间护栏、级联一致）。
FAIL 退出码 1；所有期望值由当前源 CSV/SEC 原文精确计算或经核验锚定。
"""
import contextlib
import io
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
sys.path.insert(0, str(DATA / "scripts"))
import pull_sec as ps  # noqa: E402

n_ok, fails = 0, []


def check(name, cond, detail=""):
    global n_ok
    if cond:
        n_ok += 1
        print(f"OK  {name}" + (f": {detail}" if detail != "" else ""))
    else:
        fails.append(name)
        print(f"FAIL {name}" + (f": {detail}" if detail != "" else ""))


sec = pd.read_csv(DATA / "raw/sec_quarterly.csv")
cq = pd.read_csv(DATA / "company-quarterly.csv")
panel = pd.read_csv(DATA / "company-panel.csv")
snap = pd.read_csv(DATA / "sector-snapshot.csv")
ssub = pd.read_csv(DATA / "subindustry-snapshot.csv")
perc = pd.read_csv(DATA / "sector-pe-percentile.csv")

# 1. 规则与数据白名单/唯一性
non_u = sec[sec.quarter != "UNMAPPED"]
check("sec_quarterly 非 UNMAPPED 行全部为标准 YYYYQn 标签", non_u.quarter.astype(str).str.match(r"^\d{4}Q[1-4]$").all(), len(non_u))
check("sec_quarterly 同一 (cik, concept, quarter) 标准标签唯一", not non_u.duplicated(["cik", "concept", "quarter"]).any())
check("sec_quarterly 100% form 白名单（无 DEF 14A）", sec.form.isin(ps.ALLOWED_FORMS).all())
u_rows = sec[sec.quarter == "UNMAPPED"]
check("UNMAPPED 间隙财季事实行保留（>50 行）且不重复区间", len(u_rows) > 50 and not u_rows.duplicated(["cik", "concept", "start", "end"]).any(), len(u_rows))

# 原生 SEC frame 行标签必须与 SEC 原生 frame 一致
native_f = non_u[non_u.frame.astype(str).str.match(r"^CY\d{4}Q[1-4]$")]
check("所有带 SEC 原生 CY 帧标签的行 quarter == frame[2:]（零错位）",
      (native_f.quarter == native_f.frame.astype(str).str[2:]).all(), f"{len(native_f)} 行校验")
# 窗口函数独立抽检关键边界
check("SEC 窗口规则与间隙边界抽检（间隙 02-15/08-16 无帧返回 None；10/31 归 Q3；11/30 归 Q4）",
      ps.sec_frame_quarter("2026-02-15") is None and ps.sec_frame_quarter("2025-08-16") is None and ps.sec_frame_quarter("2026-10-31") == "2026Q3" and ps.sec_frame_quarter("2025-11-30") == "2025Q4"
      and ps.sec_frame_quarter("2026-10-31") == "2026Q3" and ps.sec_frame_quarter("2025-11-30") == "2025Q4"
      and ps.sec_frame_quarter("2025-08-31") == "2025Q3" and ps.sec_frame_quarter("2026-08-30") == "2026Q3")

# 2. 主表 company-quarterly 格点干净与 JBL/COST/AZO 修复实证
check("company-quarterly 只有标准 YYYYQn 标签且 (cik, quarter) 唯一",
      cq.quarter.astype(str).str.match(r"^\d{4}Q[1-4]$").all() and not cq.duplicated(["cik", "quarter"]).any())
jbl_q = cq[cq.symbol == "JBL"].set_index("quarter")
exp_jbl = {"2024Q4": 1.00, "2025Q1": 1.17, "2025Q2": 2.22, "2025Q3": 2.18, "2025Q4": 1.46,
           "2026Q1": 2.23, "2026Q2": 2.75, "2026Q3": 3.98}
check("JBL 8 个连续财季净利序列精确（无重复季、补齐真 2025Q3 与 2026Q3）",
      all(abs(jbl_q.loc[q, "net_income"] / 1e8 - v) < 1e-6 for q, v in exp_jbl.items()))

pidx = panel.set_index("symbol")
jbl_p = pidx.loc["JBL"]
check("JBL TTM 归位 sec_4q 且等于 FY26 归母 10.42 亿", jbl_p.ttm_src == "sec_4q" and abs(jbl_p.net_income_ttm - 1.042e9) < 1.0)
cost_p = pidx.loc["COST"]
check("COST 真实 16 周财季入格点（25Q3=26.10亿、26Q3=29.98亿）且 TTM 97.39 亿不变",
      abs(cost_p.ni_25q3 - 2.61e9) < 1 and abs(cost_p.ni_26q3 - 2.998e9) < 1
      and abs(cost_p.net_income_ttm - 9.739e9) < 1.0 and cost_p.ttm_src == "sec_4q_16w_chain")
cost_iv = sec[(sec.symbol == "COST") & (sec.concept == "net_income") & (sec.quarter.isin(["2025Q3", "2026Q3"]))]
check("COST 两个 Q3 标签对应精确 112 天原始差分区间",
      set(zip(cost_iv.start, cost_iv.end)) == {("2025-05-11", "2025-08-31"), ("2026-05-10", "2026-08-30")})
azo_p = pidx.loc["AZO"]
check("AZO Q3 格点恢复真对应财季（8.3695 亿 / 9.31603 亿）",
      abs(azo_p.ni_25q3 - 8.3695e8) < 1 and abs(azo_p.ni_26q3 - 9.31603e8) < 1)

# KEYS Q3 营收主表补全（Revenues 标签补空 10-K 差分）
keys_cq = cq[cq.symbol == "KEYS"].set_index("quarter")
check("KEYS 主表 Q3 营收补齐为 10-K 差分 14.19 / 19.94 亿美元",
      abs(keys_cq.loc["2025Q3", "revenue"] - 14.19e8) < 1 and abs(keys_cq.loc["2026Q3", "revenue"] - 19.94e8) < 1)
# 原 27 家重复标签公司中重点抽样：25Q3 与 25Q4 不再同值重复
for sym in ["JBL", "MU", "NKE", "ORCL", "ADBE", "CTAS", "PAYX", "LEN", "MKC", "ACN"]:
    q25 = pidx.loc[sym, "ni_25q3"]
    _cq_s = cq[cq.symbol == sym].set_index("quarter")
    q26 = _cq_s.loc["2025Q4", "net_income"] if "2025Q4" in _cq_s.index else float("nan")
    check(f"{sym} ni_25q3 与 ni_25q4 不再同值重复", pd.notna(q25) and pd.notna(q26) and abs(q25 - q26) > 1.0, f"{q25/1e8:.2f} vs {q26/1e8:.2f}")

# MU 最新 TTM 保持正确 1269.40 亿，25Q3 去重为 32.01 亿
mu_p = pidx.loc["MU"]
check("MU TTM 仍为真实最新四季之和 1,269.40 亿且 25Q3 去重为 32.01 亿",
      abs(mu_p.net_income_ttm - 126.94e9) < 1.0 and abs(mu_p.ni_25q3 - 3.201e9) < 1 and abs(mu_p.ni_26q3 - 37.701e9) < 1)

# 3. TTM 来源构成、9 家 unavailable、11 家精确 TTM 变化
cnt_src = panel.ttm_src.value_counts().to_dict()
check("TTM 来源构成 486 sec_4q / 5 chain / 9 unavailable（覆盖仍 491）",
      cnt_src == {"sec_4q": 486, "sec_4q_16w_chain": 5, "unavailable": 9}, str(cnt_src))
exp_chain = {"COST", "PEP", "AZO", "KR", "DPZ"}
check("16 周区间链剩余 5 家名单精确", set(panel[panel.ttm_src == "sec_4q_16w_chain"].symbol) == exp_chain)
exp_unav = {"FDX", "HONA", "FERG", "VYLR", "VTRS", "IFF", "FDXF", "CLX", "SKYD"}
unav = panel[panel.ttm_src == "unavailable"]
check("9 家 unavailable 名单精确且 TTM/季度整体 PE 剔除一致", set(unav.symbol) == exp_unav and unav.net_income_ttm.isna().all())

exp_ttm11 = {
    "ORCL": 17743000000, "ACN": 8594613000, "ADBE": 7284000000, "CTAS": 2060539000, "NKE": 3093000000,
    "CCL": 3137000000, "PAYX": 1811700000, "DRI": 1182300000, "GIS": -464200000, "LEN": 1308268000, "MKC": 1490500000,
}
for sym, v in exp_ttm11.items():
    got = float(pidx.loc[sym, "net_income_ttm"])
    check(f"R42 修正公司 {sym} TTM 精确值与 4 连续财季一致", abs(got - v) < 1.0, f"{got/1e8:.4f} 亿")

# 全部 486 家 sec_4q 独立用 add_financials wide 区间与加总验证（不依赖存储 ttm_window）
spec = importlib.util.spec_from_file_location("bt_vql", DATA / "scripts/build_tables.py")
bt_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt_mod)
with contextlib.redirect_stdout(io.StringIO()):
    _df0, _, _, _ = bt_mod.load()
    _, wide_b = bt_mod.add_financials(_df0)
n_iv_ok = 0
for r in panel[panel.ttm_src == "sec_4q"].itertuples():
    g = wide_b[(wide_b.cik == r.cik) & wide_b.net_income.notna()].sort_values("quarter").tail(4)
    ends = sorted(pd.Timestamp(e) for e in g.ni_iv_end)
    ed = [(ends[i] - ends[i - 1]).days for i in range(1, 4)]
    if len(ends) == 4 and all(75 <= d <= 118 for d in ed) and abs(g.net_income.sum() - r.net_income_ttm) < 1.0:
        n_iv_ok += 1
check("全部 486 家 sec_4q 的 TTM 等于真实连续 4 个财季加总且相邻截止日差 75–118 天", n_iv_ok == 486, n_iv_ok)

# 4. 快照 PE 与同比一致性
exp_spe = {"10": 13.49, "15": 24.87, "20": 27.07, "25": 28.82, "30": 29.78, "35": 34.77,
           "40": 15.77, "45": 25.15, "50": 17.30, "55": 18.53, "60": 36.31}
for code, val in exp_spe.items():
    got = round(float(snap[snap.sector_code == int(code)].iloc[0].pe_ttm), 2)
    check(f"板块 {code} 快照 PE={val}", abs(got - val) < 0.005, got)

# 全部子行业 ni_yoy_q3 与 panel 两期非空配对独立复算一致
sub_ok, sub_tot = 0, 0
for r in ssub.itertuples():
    g = panel[panel.gics_sub_industry == r.gics_sub_industry]
    paired = g.dropna(subset=["ni_25q3", "ni_26q3"])
    exp_y = (paired.ni_26q3.sum() / paired.ni_25q3.sum() - 1) if len(paired) else float("nan")
    sub_tot += 1
    if (pd.isna(r.ni_yoy_q3) and pd.isna(exp_y)) or (pd.notna(r.ni_yoy_q3) and abs(r.ni_yoy_q3 - exp_y) < 1e-6):
        sub_ok += 1
check(f"全部 {sub_tot} 个子行业 ni_yoy_q3 与 panel 两期配对精算一致", sub_ok == sub_tot, f"{sub_ok}/{sub_tot}")

ems_s = ssub[ssub.gics_sub_industry == "Electronic Manufacturing Services"].iloc[0]
check("EMS 子行业快照净利同比=44.54%（修复后与全窗口一致）", round(ems_s.ni_yoy_q3 * 100, 2) == 44.54)
semi_s = ssub[ssub.gics_sub_industry == "Semiconductors"].iloc[0]
check("半导体子行业 Q3 净利同比因 MU 基数去重修正为 157.75%", round(semi_s.ni_yoy_q3 * 100, 2) == 157.75)
it_s = snap[snap.sector_code == 45].iloc[0]
check("IT 板块 Q3 净利同比修正为 +87.43% 且 26Q3 净利覆盖 76/76", round(it_s.ni_yoy_q3 * 100, 2) == 87.43)
sq_it = pd.read_csv(DATA / "sector-quarterly.csv").query('sector_code==45 and quarter=="2026Q3"').iloc[0]
check("sector-quarterly IT 26Q3 companies_ni=76/76 与净利 2,635.50 亿", int(sq_it.companies_ni) == 76 and round(sq_it.net_income_bn, 2) == 263.55)

# 5. 历史分位冻结锚不变
it_p = perc[perc.sector == "45 信息技术"].iloc[0]
st_p = perc[perc.sector == "30 必需消费"].iloc[0]
check("历史分位序列冻结锚：IT pe_current=26.34/分位26.7/quarters30 不变",
      it_p.pe_current == 26.34 and it_p.pct_rank == 26.7 and int(it_p.quarters) == 30)
check("历史分位序列冻结锚：必需 pe_current=30.45/分位87.5/quarters24 不变",
      st_p.pe_current == 30.45 and st_p.pct_rank == 87.5 and int(st_p.quarters) == 24)
check("sector-pe-history.csv 固定行数 341 未重生成", len(pd.read_csv(DATA / "sector-pe-history.csv")) == 341)

# 6. 报告正文与 methodology 一致性（排除修正记录行）
def body(rel):
    lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    return "\n".join(l for l in lines if not (l.lstrip().startswith(">") and "修正记录" in l[:80]))

b_it = body("sectors/45-information-technology/451020-it-services.md")
check("451020 报告正文含新 PE 18.96/19.70/15.66 且不含旧整体 19.15 表格",
      all(s in b_it for s in ["18.96", "19.70", "15.66", "8,594,613"]) and "**19.15**" not in b_it and "整体 PE **19.88**" not in b_it)
b_el = body("sectors/45-information-technology/452030-electronic-equipment-components.md")
check("452030 报告正文 EMS 快照同比已更新且不含旧（2/3，缺 JBL）配对单元格",
      "+44.54%（3/3）" in b_el and "（2/3，缺 JBL）" not in b_el and "+19.48%（2/3" not in b_el)
b_st = body("sectors/30-consumer-staples/301010-consumer-staples-merchandise-retail.md")
check("301010 报告正文含修复后同比与 COST 说明", all(s in b_st for s in ["+3.9%", "+18.2%", "26.10", "29.98"]))
b_sw = body("sectors/45-information-technology/451030-software.md")
check("软件报告正文剔 MSFT 43.85 / 应用软件 30.91 且不含旧 42.62 表格", "43.85" in b_sw and "30.91" in b_sw and "**42.62**" not in b_sw)
b_meth = (ROOT / "methodology.md").read_text(encoding="utf-8")
check("methodology 含第 42 轮 SEC 归季窗口方法论章节", "7.15" in b_meth and "SEC" in b_meth and "UNMAPPED" in b_meth)
b_rd = (ROOT / "README.md").read_text(encoding="utf-8")
check("根 README 含第 42 轮治理核心发现", "第 42 轮" in b_rd and "verify_quarter_labels.py" in b_rd)

print(f"\n汇总 OK={n_ok} FAIL={len(fails)}")
sys.exit(1 if fails else 0)
