"""公用事业单季数据修复：30 家里只有 10 家在 SEC Frames 里有 2026Q3 单季值。

原因：公用事业普遍只报年初至今（YTD）累计数，10-Q 的 XBRL 没有 3 个月区间的事实。
做法：逐家用 companyconcept 取净利与营收的候选标签，按"同一会计年度起点"依次差分
（6M−Q1、9M−6M、年报−9M），得到真正的单季值，与 Frames 已有值合并（Frames 优先）。

输出：data/utilities-quarterly.csv（symbol, quarter, revenue, net_income, ni_src, rev_src）
"""
import gzip
import json
import os
import time

import pandas as pd
import requests

ROOT = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us"
CACHE = os.path.join(ROOT, "data", "raw", "utilities")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "research qianhao@example.com"}

NI_TAGS = ["NetIncomeLoss", "ProfitLoss"]
REV_TAGS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
            "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]
QS = ["2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def quarter_of(end: str) -> str:
    return f"{int(end[:4])}Q{(int(end[5:7]) - 1) // 3 + 1}"


def prev_q(q: str) -> str:
    y, k = int(q[:4]), int(q[-1])
    return f"{y - 1}Q4" if k == 1 else f"{y}Q{k - 1}"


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
        elif r.status_code == 404:
            d = {}
        else:
            time.sleep(1 + i)
            continue
        with gzip.open(path, "wt") as f:
            json.dump(d, f)
        return d
    return {}


def quarterize(units: list) -> dict:
    """3 个月区间优先；否则按同一会计年度起点依次差分得到单季。"""
    three, ytd = {}, {}
    for u in units:
        if "start" not in u or u.get("form") == "5":
            continue
        days = (pd.Timestamp(u["end"]) - pd.Timestamp(u["start"])).days
        if 80 <= days <= 100:
            prev = three.get(u["end"])
            three[u["end"]] = max(prev, float(u["val"])) if prev is not None else float(u["val"])
        elif days > 100:
            ytd.setdefault(u["start"], []).append((u["end"], float(u["val"])))
    out = {quarter_of(e): v for e, v in three.items()}
    for _, arr in ytd.items():
        arr.sort()
        prev_val = None
        for end, val in arr:
            q = quarter_of(end)
            if q in out:
                prev_val = val
                continue
            if prev_val is None:
                if prev_q(q) in out:
                    out[q] = val - out[prev_q(q)]
            else:
                out[q] = val - prev_val
            prev_val = val
    return out


def best_series(cik: int, tags: list) -> tuple[dict, str | None]:
    merged, tag_used = {}, None
    for tag in reversed(tags):  # 主标签优先覆盖
        d = get(cik, tag)
        units = d.get("units", {}).get("USD", [])
        if not units:
            continue
        merged.update(quarterize(units))
        tag_used = tag_used or tag
    return merged, tag_used


panel = pd.read_csv(os.path.join(ROOT, "data", "company-panel.csv"))
ut = panel[panel.sector.str.contains("公用事业")].copy()
cq = pd.read_csv(os.path.join(ROOT, "data", "company-quarterly.csv"))
fut = cq[cq.sector.str.contains("公用事业")].drop_duplicates(["symbol", "quarter"])
fut_ni = fut.pivot_table(index="symbol", columns="quarter", values="net_income")
fut_rev = fut.pivot_table(index="symbol", columns="quarter", values="revenue")

rows = []
for _, r in ut.iterrows():
    ni, ni_tag = best_series(int(r.cik), NI_TAGS)
    rev, rev_tag = best_series(int(r.cik), REV_TAGS)
    for q in QS:
        v_ni = fut_ni.at[r.symbol, q] if r.symbol in fut_ni.index and q in fut_ni.columns else None
        v_rev = fut_rev.at[r.symbol, q] if r.symbol in fut_rev.index and q in fut_rev.columns else None
        src_ni, src_rev = ("frames", "frames")
        if v_ni is None or pd.isna(v_ni):
            v_ni, src_ni = ni.get(q), f"concept:{ni_tag}"
        if v_rev is None or pd.isna(v_rev):
            v_rev, src_rev = rev.get(q), f"concept:{rev_tag}"
        rows.append({"symbol": r.symbol, "cik": int(r.cik), "sector": r.sector,
                     "gics_sub_industry": r.gics_sub_industry, "quarter": q,
                     "revenue": v_rev, "net_income": v_ni, "rev_src": src_rev, "ni_src": src_ni})

out = pd.DataFrame(rows)
out.to_csv(os.path.join(ROOT, "data", "utilities-quarterly.csv"), index=False)

print("=== 单季覆盖率（30 家）===")
for q in QS:
    s = out[out.quarter == q]
    print(f"{q}: 净利 {s.net_income.notna().sum()}/30  营收 {s.revenue.notna().sum()}/30")

print("\n=== 2026Q3 vs 2025Q3（配对，十亿美元）===")
a = out[out.quarter == "2025Q3"].set_index("symbol").net_income
b = out[out.quarter == "2026Q3"].set_index("symbol").net_income
pair = pd.concat([a.rename("y25"), b.rename("y26")], axis=1).dropna() / 1e9
print(f"配对公司 {len(pair)} 家；2025Q3 {pair.y25.sum():.2f} → 2026Q3 {pair.y26.sum():.2f} = {pair.y26.sum()/pair.y25.sum()-1:+.1%}")
print((pair.assign(delta=lambda d: d.y26 - d.y25).sort_values("delta", ascending=False)).round(2).to_string())

print("\n=== 板块 2026Q3 全样本加总 vs 报告值 ===")
print("净利合计 %.2f 十亿（报告口径未修复时为 5.69）" % (out[out.quarter == "2026Q3"].net_income.sum() / 1e9))
