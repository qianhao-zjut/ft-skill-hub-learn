#!/usr/bin/env python3
"""用 SEC XBRL Frames API 拉取按日历季度对齐的财务数据（主口径）。

frames 接口一次返回某一日历季度全部申报公司的同一个 XBRL 标签，
天然解决"财年不对齐"和"公司改用别的标签"两类问题。

输出：data/raw/sec_frames_quarterly.csv
  cik, tag, concept, quarter, start, end, val, accn, form, filed

用法：python3 pull_frames.py [--start 2018Q4]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
CACHE = RAW / "frames"
CACHE.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "gics-us research maomao research@example.com"}
BASE = "https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{period}.json"

CONCEPTS = {
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                "RevenueFromContractWithCustomerIncludingAssessedTax",
                "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue"],
    "operating_income": ["OperatingIncomeLoss"],
    # 第 28 轮新增：EBITDA 与资本开支（均为现金流量表项目，很多公司只报 YTD，需按 3 个月跨度过滤）
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
           "DepreciationAndAmortization", "DepreciationAmortizationAndOther"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
}


def quarters(start: str, end: str) -> list[str]:
    y, q = int(start[:4]), int(start[-1])
    out = []
    while f"{y}Q{q}" <= end:
        out.append(f"{y}Q{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def fetch(tag: str, period: str) -> list[dict]:
    path = CACHE / f"{tag}_{period}.json.gz"
    import gzip
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            d = json.load(fh)
        return d.get("data", [])
    url = BASE.format(tag=tag, period=f"CY{period}")
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 404:
                d = {"data": []}
                break
            r.raise_for_status()
            d = r.json()
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 3:
                print(f"  !! {tag} {period}: {exc}", file=sys.stderr)
                return []
            time.sleep(2 * (attempt + 1))
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump({"data": d.get("data", [])}, fh)
    return d.get("data", [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2018Q4")
    ap.add_argument("--end", default="2026Q3")
    ap.add_argument("--only", default="", help="只拉这些 concept（逗号分隔），如 da,capex")
    ap.add_argument("--merge", action="store_true", help="与已有 sec_frames_quarterly.csv 合并而不是覆盖")
    ap.add_argument("--periods", default="", help="直接指定期间（如 2025,2026 表示年度帧 CY2025/CY2026），绕过 --start/--end")
    args = ap.parse_args()

    wanted = [c.strip() for c in args.only.split(",") if c.strip()] or list(CONCEPTS)
    rows = []
    periods = [p.strip() for p in args.periods.split(",") if p.strip()] if args.periods else quarters(args.start, args.end)
    for period in periods:
        for concept, tags in CONCEPTS.items():
            if concept not in wanted:
                continue
            for tag in tags:
                data = fetch(tag, period)
                for x in data:
                    rows.append({
                        "cik": int(x["cik"]), "tag": tag, "concept": concept,
                        "quarter": ("FY" + period) if len(period) == 4 else period, "start": x.get("start"), "end": x["end"],
                        "val": x["val"], "accn": x.get("accn", ""),
                        "form": x.get("form", ""), "filed": x.get("filed", ""),
                    })
                time.sleep(0.11)
        print(f"  {period}: {len(rows)} 行", flush=True)
    df = pd.DataFrame(rows)
    out = RAW / "sec_frames_quarterly.csv"
    if args.merge and out.exists():
        old = pd.read_csv(out)
        df = (pd.concat([old, df], ignore_index=True)
                .drop_duplicates(["cik", "tag", "quarter", "start", "end"], keep="last"))
    df.to_csv(out, index=False)
    print(f"frames: {len(df)} 行, {df['cik'].nunique()} 家公司")
    piv = df.groupby(["quarter", "concept"])["cik"].nunique().unstack()
    print(piv.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
