#!/usr/bin/env python3
"""把 10-Q 里的现金流量表事实（YTD）补进 companyconcept 缓存，修复 REIT 的 CFO 缺口。

问题：`companyconcept` 对多数 REIT 停在 2026Q1（10-Q 早已提交），
`build_reit_valuation.py` 读的是缓存的 companyconcept，于是 2026Q2/Q3 的 CFO 缺失，
工业与数据中心两格 P/CFO 只能是空的。

做法：下载 10-Q 主文档，解析 inline XBRL 里 **无维度** 的
`NetCashProvidedByUsedInOperatingActivities`（及 ContinuingOperations 变体）事实，
按 (start, end) 追加进同一份 `data/raw/cfo/{cik}_{tag}.json.gz`。
缓存里补的是**累计（YTD）值**，`build_reit_valuation.py` 的 `quarterize()` 会自动差分，
不需要改它。**不插补**：只写申报原文里真实存在的数。

用法：
  python3 patch_cfo_from_10q.py                # 自动找出 sector=60 且缺 CFO 的公司
  python3 patch_cfo_from_10q.py --cik 1045609  # 指定公司
  python3 patch_cfo_from_10q.py --dry-run
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import os
import re
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data")
CACHE = os.path.join(D, "raw", "cfo")
TAGS = ["NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
# 需要补的季度末（TTM 窗口里的 Q2/Q3）
PERIOD_ENDS = ["2026-06-30", "2026-09-30"]


def _inline():
    spec = importlib.util.spec_from_file_location("p10q", os.path.join(D, "scripts", "pull_10q_inline.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def targets(only_cik: int | None) -> list[int]:
    if only_cik:
        return [only_cik]
    panel = pd.read_csv(os.path.join(D, "company-panel.csv"))
    reits = panel[panel.sector.str.contains("房地产")]
    rv = pd.read_csv(os.path.join(D, "reit-valuation.csv"))
    miss = set(rv[rv.cfo_ttm.isna()].symbol)
    return sorted(int(c) for c in reits[reits.symbol.isin(miss)].cik.dropna().unique())


def load_cache(cik: int, tag: str) -> dict:
    path = os.path.join(CACHE, f"{cik}_{tag}.json.gz")
    if os.path.exists(path):
        with gzip.open(path, "rt") as fh:
            return json.load(fh)
    return {"cik": cik, "taxonomy": "us-gaap", "tag": tag, "units": {"USD": []}}


def facts_from_doc(html: str, ctx: dict, want_end: str) -> list[dict]:
    """取无维度、end == 季末、跨度 >=80 天的 CFO 事实（3 个月或累计都收）。"""
    out = []
    for m in re.finditer(r"<ix:nonFraction\b([^>]*)>(.*?)</ix:nonFraction>", html, re.S):
        attrs, text = m.group(1), m.group(2)
        mt = re.search(r'name="us-gaap:([A-Za-z0-9]+)"', attrs)
        if not mt or mt.group(1) not in TAGS:
            continue
        mc = re.search(r'contextRef="([^"]+)"', attrs)
        if not mc:
            continue
        c = ctx.get(mc.group(1))
        if not c or c[2]:                                  # 带维度 → 跳过
            continue
        start, end = c[0], c[1]
        if end != want_end:
            continue
        days = (pd.Timestamp(end) - pd.Timestamp(start)).days
        if days < 80:
            continue
        scale_m = re.search(r'scale="(-?\d+)"', attrs)
        scale = int(scale_m.group(1)) if scale_m else 0
        sign = -1 if ("sign=" + '"-"') in attrs else 1
        raw = re.sub(r"[^0-9.]", "", text)
        if not raw:
            continue
        out.append({"tag": mt.group(1), "start": start, "end": end,
                    "val": sign * float(raw) * (10 ** scale), "days": days})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cik", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    p = _inline()
    s = p.session()
    ciks = targets(args.cik or None)
    panel = pd.read_csv(os.path.join(D, "company-panel.csv"))
    sym = dict(zip(panel.cik.astype("Int64"), panel.symbol))
    print(f"目标 {len(ciks)} 家：{', '.join(str(sym.get(c, c)) for c in ciks)}")

    added_total = 0
    for cik in ciks:
        sub = p.get_submissions(s, cik)
        cache = {t: load_cache(cik, t) for t in TAGS}
        got = 0
        for end in PERIOD_ENDS:
            try:
                acc, doc = p.filing_for(sub, end)
            except Exception as exc:  # noqa: BLE001
                print(f"  ! {sym.get(cik, cik)} {end}: 找不到申报（{exc}）")
                continue
            html = p.fetch_doc(s, cik, acc, doc)
            ctx = p.parse_contexts(html)
            for f in facts_from_doc(html, ctx, end):
                units = cache[f["tag"]].setdefault("units", {"USD": []}).setdefault("USD", [])
                if any(u.get("start") == f["start"] and u.get("end") == f["end"] for u in units):
                    continue
                units.append({"start": f["start"], "end": f["end"], "val": f["val"],
                              "accn": acc, "fy": int(end[:4]), "fp": f"Q{(int(end[5:7]) - 1) // 3 + 1}",
                              "form": "10-Q", "filed": "", "frame": f"CY{end[:4]}Q{(int(end[5:7]) - 1) // 3 + 1}"})
                got += 1
        if got and not args.dry_run:
            for t, d in cache.items():
                with gzip.open(os.path.join(CACHE, f"{cik}_{t}.json.gz"), "wt") as fh:
                    json.dump(d, fh)
        added_total += got
        print(f"  {sym.get(cik, cik):6s} 新增 {got} 条 YTD 事实{'（dry-run）' if args.dry_run else ''}")

    print(f"\n合计新增 {added_total} 条。下一步：python3 data/scripts/build_reit_valuation.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
