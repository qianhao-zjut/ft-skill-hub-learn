#!/usr/bin/env python3
"""第 36 轮 TTM 口径加固专项对账。

铁律：
- 进入整体法 PE 的 SEC TTM 必须是连续 4 个财季（ttm_gap=3 且 ttm_end >= 2026Q3，
  或 ttm_src=sec_4q_16w_chain 且窗口首尾连续、总跨度 350–380 天）；
- 拼不出连续 4 季的 9 家记 ttm_src=unavailable、净利 NaN，不再回退富途 net_profit，
  且其市值也不得进入板块/子行业整体法 PE 的分子；
- SYY 财务主键继续为实际申报主体 CIK 96021（新壳 2134688 无 10-K/10-Q）。
"""
from pathlib import Path
import sys
import pandas as pd

D = Path(__file__).resolve().parents[2]
p = pd.read_csv(D / "company-panel.csv")
s = pd.read_csv(D / "sector-snapshot.csv", dtype={"sector_code": str})
si = pd.read_csv(D / "subindustry-snapshot.csv")
cons = pd.read_csv(D / "raw" / "constituents.csv")

fails = 0


def check(name, cond, detail=""):
    global fails
    ok = bool(cond)
    fails += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


src_cnt = p.ttm_src.value_counts().to_dict()
check("ttm_src 构成 486/5/9（R42归季修正：JBL/FDS 归位 sec_4q）", src_cnt == {"sec_4q": 486, "sec_4q_16w_chain": 5, "unavailable": 9}, str(src_cnt))
normal = p[p.ttm_src != "unavailable"]
check("非 unavailable 行 ttm_gap 全为 3 且 TTM 非空",
      bool((normal.ttm_gap == 3).all() and normal.net_income_ttm.notna().all()))

exp_chain = {
    "COST": ("2025-11-24~2026-11-22", 9.739e9),
    "PEP": ("2025-09-06~2026-09-05", 10.896e9),
    "AZO": ("2025-11-23~2026-11-21", 2.657714e9),
    "KR": ("2025-11-08~2026-11-07", 3.067e9),
    "DPZ": ("2025-09-07~2026-09-06", 0.609383e9),
}
for sym, (win, val) in exp_chain.items():
    r = p[p.symbol == sym].iloc[0]
    check(f"{sym} 16周区间链 TTM 重拼", r.ttm_src == "sec_4q_16w_chain" and r.ttm_window == win
          and abs(r.net_income_ttm / val - 1) < 0.003,
          f"{r.ttm_window}, NI={r.net_income_ttm/1e8:.2f}亿, 自算PE={r.mcap/r.net_income_ttm:.2f}")

# JBL / FDS 在第 42 轮标签治理后恢复标准季度格点（sec_4q），TTM 数值不变
for sym, val in [("JBL", 1.042e9), ("FDS", 0.533481e9)]:
    r = p[p.symbol == sym].iloc[0]
    check(f"{sym} 归位标准季度 sec_4q 且 TTM 不变", r.ttm_src == "sec_4q" and abs(r.net_income_ttm / val - 1) < 1e-6,
          f"src={r.ttm_src}, NI={r.net_income_ttm/1e8:.4f}亿")
import importlib.util
spec = importlib.util.spec_from_file_location("bt_mod", D / "scripts/build_tables.py")
bt_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt_mod)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    _df0, _, _, _ = bt_mod.load()
    _, wide_b = bt_mod.add_financials(_df0)
sec_iv = {(int(r.cik), r.quarter): r.ni_iv_end for r in wide_b.itertuples()}
# 以主表实际采用的 net_income 行区间为准：按 net_income_ttm 反验最近连续 4 季
import math
n_iv_checked = 0
for r in p[p.ttm_src == "sec_4q"].itertuples():
    g = wide_b[(wide_b.cik == r.cik) & wide_b.net_income.notna()].sort_values("quarter").tail(4)
    ends = sorted(pd.Timestamp(e) for e in g.ni_iv_end)
    ed = [(ends[i] - ends[i-1]).days for i in range(1, 4)]
    assert all(75 <= d <= 118 for d in ed), (r.symbol, ed)
    assert abs(g.net_income.sum() - r.net_income_ttm) < 1.0, (r.symbol, g.net_income.sum(), r.net_income_ttm)
    n_iv_checked += 1
check(f"全部 {n_iv_checked} 家 sec_4q TTM 区间与 panel 加总精确一致且截止日间隔 75–118 天", n_iv_checked == 486, str(n_iv_checked))

# 独立交叉验证：COST/PEP/DPZ 自算 PE 与富途 pe_ttm 偏差 <3%
for sym in ("COST", "PEP", "DPZ"):
    r = p[p.symbol == sym].iloc[0]
    pe_c = r.mcap / r.net_income_ttm
    dev = abs(pe_c / r.pe_futu - 1)
    check(f"{sym} 自算PE与富途TTM独立偏差<3%", dev < 0.03, f"自算 {pe_c:.2f} vs 富途 {r.pe_futu:.3f} (偏差 {dev*100:.2f}%)")

exp_unav = {"FDX", "HONA", "FERG", "VYLR", "VTRS", "IFF", "FDXF", "CLX", "SKYD"}
unav = p[p.ttm_src == "unavailable"]
check("9 家 unavailable 名单与全 NaN", set(unav.symbol) == exp_unav and unav.net_income_ttm.isna().all()
      and unav.ttm_gap.isna().all(), str(sorted(unav.symbol)))

# 子行业分子分母一致性
max_pe_err = 0.0
max_cov_err = 0.0
for _, r in si.iterrows():
    g = p[p.gics_sub_industry == r.gics_sub_industry]
    gc = g[g.net_income_ttm.notna()]
    ni = gc.net_income_ttm.sum(min_count=1)
    pe_exp = gc.mcap.sum() / ni if pd.notna(ni) and ni > 0 else float("nan")
    if pd.notna(pe_exp) and pd.notna(r.pe_ttm):
        max_pe_err = max(max_pe_err, abs(r.pe_ttm / pe_exp - 1))
    cov_exp = gc.mcap.sum() / g.mcap.sum()
    max_cov_err = max(max_cov_err, abs(r.ni_ttm_mcap_cov - cov_exp))
check("子行业 PE 分子分母均为 TTM 覆盖样本", max_pe_err < 1e-9, f"max rel err={max_pe_err:.2e}")
check("子行业 ni_ttm_mcap_cov 覆盖率准确", max_cov_err < 1e-9, f"max err={max_cov_err:.2e}")

max_spe_err = 0.0
for _, r in s.iterrows():
    g = p[p.sector_code.astype(str) == r.sector_code]
    gc = g[g.net_income_ttm.notna()]
    pe_exp = gc.mcap.sum() / gc.net_income_ttm.sum()
    max_spe_err = max(max_spe_err, abs(r.pe_ttm / pe_exp - 1))
    if int((gc.net_income_ttm < 0).sum()) != int(r.loss_makers):
        max_spe_err = 1.0
check("板块 PE 分子分母覆盖一致且 loss_makers 口径一致", max_spe_err < 1e-9, f"max rel err={max_spe_err:.2e}")

syy = p[p.symbol == "SYY"].iloc[0]
check("SYY 财务主键保留实际申报主体 CIK 96021", int(syy.cik) == 96021 and int(cons[cons.symbol == "SYY"].iloc[0].cik) == 96021
      and not (p.cik == 2134688).any(), f"panel cik={syy.cik}, ttm={syy.net_income_ttm/1e8:.2f}亿")

exp_spe = {"15": 24.87, "20": 27.07, "25": 28.82, "30": 29.78, "35": 34.77, "45": 25.15, "50": 17.30}
for code, val in exp_spe.items():
    got = round(float(s[s.sector_code == code].iloc[0].pe_ttm), 2)
    check(f"板块 {code} 快照 PE={val}", abs(got - val) <= 0.005, f"got={got}")

print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
