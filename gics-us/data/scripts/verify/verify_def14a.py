#!/usr/bin/env python3
"""第 35 轮对账：DEF 14A 委托书污染清理 + 10-K/10-Q 主文档净利补缺（2026-12-29）。"""
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[2]
ALLOWED = {"10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT", "10-KT/A", "8-K", "8-K/A"}

sec = pd.read_csv(D / "raw/sec_quarterly.csv")
cq = pd.read_csv(D / "company-quarterly.csv")
p = pd.read_csv(D / "company-panel.csv").set_index("symbol")
pct = pd.read_csv(D / "sector-pe-percentile.csv").set_index("sector")

fails = 0


def check(name, ok, detail=""):
    global fails
    fails += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {detail}")


check("sec_quarterly 表单 100% 白名单", set(sec.form.dropna()) <= ALLOWED,
      f"非白名单 {(~sec.form.isin(ALLOWED)).sum()} 行；DEF 14A 类 {(sec.form.astype(str).str.startswith('DEF')).sum()} 行")
check("DEF* 表单一律为 0", int(sec.form.astype(str).str.startswith("DEF").sum()) == 0)

n_fill = int(sec.derived.isin(["filing_3m_fill", "filing_q4_fill"]).sum())
check("主文档净利补缺行数", n_fill == 100, f"实际 {n_fill} 行（filing_3m_fill + filing_q4_fill）")


def ni_val(sym, q):
    r = cq[(cq.symbol == sym) & (cq.quarter == q)]
    return float(r.net_income.iloc[0]) / 1e8 if len(r) and pd.notna(r.net_income.iloc[0]) else float("nan")


check("SCHW 2025Q4 净利(亿)", abs(ni_val("SCHW", "2025Q4") - 24.59) < 0.05, f"{ni_val('SCHW', '2025Q4'):.2f}（旧假值 −63.84）")
check("SCHW TTM 净利(亿)", abs(p.loc["SCHW", "net_income_ttm"] / 1e8 - 106.44) < 0.2, f"{p.loc['SCHW','net_income_ttm']/1e8:.2f}（旧 18.01）")
check("MDT 2026Q1 净利(亿)", abs(ni_val("MDT", "2026Q1") - 12.44) < 0.05, f"{ni_val('MDT', '2026Q1'):.2f}（旧假值 −35.57）")
check("ED 2025Q4 净利(亿)", abs(ni_val("ED", "2025Q4") - 2.97) < 0.05, f"{ni_val('ED', '2025Q4'):.2f}（旧假值 −17.24）")
check("ANET 2024Q4 净利(亿)", abs(ni_val("ANET", "2024Q4") - 8.01) < 0.02, f"{ni_val('ANET', '2024Q4'):.2f}")
check("福特 2025Q4 净利(亿)", abs(ni_val("F", "2025Q4") - (-110.64)) < 0.05, f"{ni_val('F', '2025Q4'):.2f}（公告约 −111 亿）")

xom_q = cq[(cq.symbol == "XOM") & (cq.quarter.isin(["2025Q4", "2026Q1", "2026Q2", "2026Q3"]))]
check("XOM 连续四季净利齐全", len(xom_q) == 4 and xom_q.net_income.notna().all(),
      f"四季和 {xom_q.net_income.sum()/1e8:.2f} 亿（TTM 面板 {p.loc['XOM','net_income_ttm']/1e8:.2f} 亿）")

check("LITE 2026Q2 营收恢复(亿)", abs(float(cq[(cq.symbol == 'LITE') & (cq.quarter == '2026Q2')].revenue.iloc[0]) / 1e8 - 10.10) < 0.02)
check("BKNG ttm_end 修复至 2026Q3", p.loc["BKNG", "ttm_end"] == "2026Q3", f"{p.loc['BKNG','ttm_end']}")

e_row = pct.loc["10 能源"]
check("能源分位有效季度数 24 且门槛 0.65", int(e_row.quarters) == 24 and float(e_row.min_cov_thr) == 0.65,
      f"quarters={e_row.quarters}, thr={e_row.min_cov_thr}, pct_rank={e_row.pct_rank}")

print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
