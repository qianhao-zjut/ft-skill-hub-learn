"""REIT 的 FFO 代理口径（companyconcept 版）：FFO_TTM ≈ NI_TTM + D&A_TTM。

用 companyconcept 逐家取 D&A 的多种标签，把累计数差分出单季，取最近 4 季加总。
未剔除资产处置损益与减值，属**代理口径**，需与公司披露的 FFO 对照使用。
"""
import gzip
import json
import os
import time

import pandas as pd
import requests

ROOT = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us"
CACHE = os.path.join(ROOT, "data", "raw", "da")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "research qianhao@example.com"}

TAGS = [
    "DepreciationDepletionAndAmortization",
    "DepreciationAmortizationAndAccretionNet",
    "DepreciationAndAmortization",
    "RealEstateDepreciationAndAmortization",
    "Depreciation",
]
TARGET_QUARTERS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def quarter_of(end: str) -> str:
    y, m = int(end[:4]), int(end[5:7])
    return f"{y}Q{(m - 1) // 3 + 1}"


def get(cik: int, tag: str) -> dict:
    path = os.path.join(CACHE, f"{cik}_{tag}.json.gz")
    if os.path.exists(path):
        with gzip.open(path, "rt") as f:
            return json.load(f)
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json"
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=30)
        except Exception:
            time.sleep(2)
            continue
        if r.status_code == 200:
            d = r.json()
            with gzip.open(path, "wt") as f:
                json.dump(d, f)
            return d
        if r.status_code == 404:
            with gzip.open(path, "wt") as f:
                json.dump({}, f)
            return {}
        time.sleep(1 + i)
    return {}


def quarterly_from_units(units: list) -> dict:
    """把 (start,end,val) 序列转成单季值：3 个月区间直接取；更长周期按"长减次长"差分。"""
    by_end = {}
    for u in units:
        if "start" not in u:
            continue
        days = (pd.Timestamp(u["end"]) - pd.Timestamp(u["start"])).days
        by_end.setdefault(u["end"], []).append((days, float(u["val"])))
    out = {}
    for end, items in by_end.items():
        three = [v for d, v in items if 80 <= d <= 100]
        if three:
            out[quarter_of(end)] = max(three)
            continue
        # 累计口径（同一 end 下有多档长度）：最长的年度值减去次长的 9M，得到 Q4
        ytd = sorted([(d, v) for d, v in items if d > 100], reverse=True)
        if len(ytd) >= 2 and ytd[0][1] > ytd[1][1]:
            out[quarter_of(end)] = ytd[0][1] - ytd[1][1]
    return out


panel = pd.read_csv(os.path.join(ROOT, "data", "company-panel.csv"))
reit = panel[panel.sector.str.contains("房地产")].copy()

rows = []
for _, r in reit.iterrows():
    best, best_tag = {}, None
    for tag in TAGS:
        d = get(int(r.cik), tag)
        units = d.get("units", {}).get("USD", [])
        if not units:
            continue
        q = quarterly_from_units(units)
        covered = [x for x in TARGET_QUARTERS if x in q and q[x] > 0]
        if len(covered) > len([x for x in TARGET_QUARTERS if x in best and best[x] > 0]):
            best, best_tag = q, tag
    vals = [best.get(q) for q in TARGET_QUARTERS]
    da_ttm = sum(vals) if all(v is not None and v > 0 for v in vals) else None
    rows.append({"symbol": r.symbol, "cik": int(r.cik), "gics_sub_industry": r.gics_sub_industry,
                 "mcap": r.mcap, "net_income_ttm": r.net_income_ttm, "da_tag": best_tag,
                 "da_ttm": da_ttm})

out = pd.DataFrame(rows)
out["ffo_ttm"] = out.net_income_ttm + out.da_ttm
out["pe"] = out.mcap / out.net_income_ttm
out["p_ffo"] = out.mcap / out.ffo_ttm
out = out.sort_values("mcap", ascending=False)
out.to_csv(os.path.join(ROOT, "data", "reit-ffo.csv"), index=False)

print("D&A 覆盖:", out.da_ttm.notna().sum(), "/", len(out))
print(out.assign(mcap=lambda d: (d.mcap / 1e9).round(0), ni=lambda d: (d.net_income_ttm / 1e9).round(2),
                 da=lambda d: (d.da_ttm / 1e9).round(2), ffo=lambda d: (d.ffo_ttm / 1e9).round(2),
                 pe=lambda d: d.pe.round(1), pf=lambda d: d.p_ffo.round(1))
      [["symbol", "gics_sub_industry", "da_tag", "mcap", "ni", "da", "ffo", "pe", "pf"]].to_string(index=False))
ok = out[out.ffo_ttm.notna()]
print(f"\n覆盖样本：市值 {ok.mcap.sum()/1e9:.0f}B / {out.mcap.sum()/1e9:.0f}B；"
      f"P/FFO {ok.mcap.sum()/ok.ffo_ttm.sum():.2f}；对照 PE {ok.mcap.sum()/ok.net_income_ttm.sum():.2f}")
