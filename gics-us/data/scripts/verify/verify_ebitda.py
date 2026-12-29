#!/usr/bin/env python3
"""对账：data/company-ebitda.csv / ebitda-snapshot.csv / ebitda-subindustry.csv。

重点不是"数字对不对"，而是**覆盖率与口径**：EBITDA 只在覆盖率够的格子里才能引用。
"""
import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")

co = pd.read_csv(os.path.join(D, "company-ebitda.csv"), dtype={"sector_code": str})
sec = pd.read_csv(os.path.join(D, "ebitda-snapshot.csv"), dtype={"sector_code": str})
sub = pd.read_csv(os.path.join(D, "ebitda-subindustry.csv"), dtype={"sector_code": str})


def secrow(code, col):
    r = sec[sec.sector_code == code]
    return None if r.empty else float(r[col].iloc[0])


def subrow(name, col):
    r = sub[sub.gics_sub_industry == name]
    return None if r.empty else float(r[col].iloc[0])


usable = sub[(sub.coverage_mcap >= 0.5) & (sub.companies >= 3)]
odd = sub[(sub.companies >= 3) & (sub.ebitda_margin > 1.5)]

checks = {
    "公司数": (len(co), 500),
    "有 D&A TTM": (int(co.da_ttm.notna().sum()), 179),
    "有 EBITDA": (int(co.ebitda_ttm.notna().sum()), 145),
    "有 capex TTM": (int(co.capex_ttm.notna().sum()), 16),
    "TTM 来源=q4差分": (int((co.da_ttm_src == "q4_diff+3q").sum()), 179),
    "负 D&A 家数": (int((co.da_ttm < 0).sum()), 0),
    "能源覆盖率": (round(secrow("10", "coverage_mcap"), 3), 0.301),
    "可选消费覆盖率": (round(secrow("25", "coverage_mcap"), 3), 0.619),
    "中游覆盖率": (round(subrow("Oil & Gas Storage & Transportation", "coverage_mcap"), 3), 0.741),
    "中游 EBITDA 利润率": (round(subrow("Oil & Gas Storage & Transportation", "ebitda_margin"), 3), 0.288),
    "中游 D&A/EBITDA": (round(subrow("Oil & Gas Storage & Transportation", "da_to_ebitda"), 3), 0.248),
    "可用子行业数(≥50%市值)": (len(usable), 20),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = abs(got - exp) <= 0.002 if isinstance(exp, float) else got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

print(f"\nEBITDA 利润率 >150% 的子行业（口径可疑，不得引用）：{len(odd)} 个")
if len(odd):
    print(odd[["sector_code", "gics_sub_industry", "companies", "coverage_mcap", "ebitda_margin"]].to_string(index=False))

gaps = sub[(sub.companies >= 3) & (sub.coverage_mcap < 0.2)]
print(f"\n覆盖率 <20% 的子行业：{len(gaps)} 个（报告里不得给 EBITDA/EV-EBITDA）")
print(f"FAIL 数: {fails}")
sys.exit(1 if fails else 0)
