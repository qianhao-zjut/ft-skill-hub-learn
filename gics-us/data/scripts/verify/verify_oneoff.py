#!/usr/bin/env python3
"""对账：data/one-off-items.csv 与 data/one-off-summary.csv（一次性项目登记表）。

只读 CSV，不联网。FAIL 时先判断是期望值旧了还是表写错了。
"""
import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")
CATS = {"减值", "投资重估", "收购IPR&D", "诉讼", "重组", "处置", "衍生品", "税项", "监管", "巨灾", "并表", "其他"}

oo = pd.read_csv(os.path.join(D, "one-off-items.csv"), dtype={"sector_code": str})
sm = pd.read_csv(os.path.join(D, "one-off-summary.csv"), dtype={"sector_code": str})
byq = pd.read_csv(os.path.join(D, "one-off-by-sector-quarter.csv"), dtype={"sector_code": str})
for c in ["pretax_usd_mn", "tax_rate", "aftertax_usd_mn"]:
    oo[c] = pd.to_numeric(oo[c], errors="coerce")


def adj(code):
    r = sm[sm.sector_code == code]
    return None if r.empty else float(r.adjusted_yoy_pct.iloc[0]) if "adjusted_yoy_pct" in sm.columns else float(r["adjusted_yoy_%"].iloc[0])


def share(code, q):
    r = byq[(byq.sector_code == code) & (byq.quarter == q)]
    return None if r.empty else float(r.share_of_ni_pct.iloc[0]) if "share_of_ni_pct" in byq.columns else float(r["share_of_ni_%"].iloc[0])


checks = {
    "登记行数": (len(oo), 49),
    "有金额行数": (int(oo.aftertax_usd_mn.notna().sum()), 37),
    "仅定性行数": (int(oo.aftertax_usd_mn.isna().sum()), 12),
    "待核行数": (int((oo.confidence == "待核").sum()), 17),
    "覆盖板块数": (int(oo.sector_code.nunique()), 9),
    "类别数": (int(oo.category.nunique()), 12),
    "id 唯一": (int(oo.id.is_unique), 1),
    "类别闭合": (int(set(oo.category) <= CATS), 1),
    "URL 齐全": (int(oo.source_url.notna().all()), 1),
    "医疗剔除后同比": (round(adj("35"), 1), 20.1),
    "金融剔除后同比": (round(adj("40"), 1), -1.0),
    "通信剔除后同比": (round(adj("50"), 1), 26.0),
    "公用剔除后同比": (round(adj("55"), 1), 22.9),
    "房地产剔除后同比": (round(adj("60"), 1), 13.7),
    "通信 Q2 占净利%": (round(share("50", "2026Q2"), 1), 73.6),
    "医疗 25Q3 占净利%": (round(share("35", "2025Q3"), 1), -26.3),
    "公用 Q3 占净利%": (round(share("55", "2026Q3"), 1), 8.1),
    "金融 Q3 占净利%": (round(share("40", "2026Q3"), 1), -6.6),
}

fails = 0
for k, (got, exp) in checks.items():
    ok = (got == exp) if isinstance(exp, int) else (abs(got - exp) <= 0.05)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

# 派生量：computed 行必须与 税前 ×(1−税率) 收敛
comp = oo[(oo.amount_basis == "computed") & oo.pretax_usd_mn.notna() & oo.tax_rate.notna()]
tol = (0.01 * comp.pretax_usd_mn.abs()).clip(lower=5)
bad = comp[(comp.aftertax_usd_mn - comp.pretax_usd_mn * (1 - comp.tax_rate)).abs() > tol]
print(f"{'OK  ' if bad.empty else 'FAIL'} computed 行税后自洽: {len(comp)} 行，偏差 {len(bad)} 行")
fails += (not bad.empty)
if not bad.empty:
    print(bad[["id", "symbol", "pretax_usd_mn", "tax_rate", "aftertax_usd_mn"]].to_string(index=False))

# 符号：减值/诉讼类 level 项目不应为正（除非是抵消项，已在 item 里写明）
neg_cats = {"减值", "诉讼"}
pos = oo[(oo.category.isin(neg_cats)) & (oo.aftertax_usd_mn > 0)]
print(f"{'OK  ' if pos.empty else 'FAIL'} 减值/诉讼类符号: 正数 {len(pos)} 行（应为 0，抵消项归 处置）")
fails += (not pos.empty)

# delta 行不得进入剔除后同比
delta_rows = oo[oo.basis == "delta"]
print(f"INFO delta 行 {len(delta_rows)} 行（不参与剔除后同比）：{', '.join(delta_rows.symbol)}")

print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
