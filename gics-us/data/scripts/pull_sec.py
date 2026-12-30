#!/usr/bin/env python3
"""从 SEC EDGAR XBRL companyconcept 接口拉取标普 500 成分股的季度财务数据。

每个公司取 4 个概念（按优先级回退）：
  营收: RevenueFromContractWithCustomerExcludingAssessedTax / Revenues /
        RevenueFromContractWithCustomerIncludingAssessedTax / RevenuesNetOfInterestExpense
  净利: NetIncomeLoss（归母）
  营业利润: OperatingIncomeLoss（行业报告用，可缺）

季度值推导（只做减法，不估计）：
  3 个月（70–110 天）→ 直接取
  Q4 = 年报（340–380 天）− 前 9 个月（255–290 天），同一 end 日期配对
  日历年季度归属：按期末月份 Mar–May→Q1, Jun–Aug→Q2, Sep–Nov→Q3, Dec–Feb→Q4

输出：
  data/raw/sec/{cik}_{tag}.json.gz   原始响应（缓存，可断点续跑）
  data/raw/sec_quarterly.csv         逐公司逐季长表

用法：python3 pull_sec.py [--limit N]
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
CACHE = RAW / "sec"
CACHE.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "gics-us research maomao research@example.com"}
BASE = "https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json"

REV_TAGS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "RevenuesNetOfInterestExpense",
    "SalesRevenueNet",
]
OTHER_TAGS = ["NetIncomeLoss", "OperatingIncomeLoss"]
# 只接受定期报告与 8-K 的 XBRL 事实；DEF 14A 委托书（薪酬 PvP 表等）的上下文曾被
# ytd_diff 当成季度差分，产生“前 9 个月累计取负”的假亏损（如 SCHW 2025Q4 −63.84 亿）。
ALLOWED_FORMS = {"10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT", "10-KT/A", "8-K", "8-K/A"}


def quarter_of(end: str) -> str:
    y, m = int(end[:4]), int(end[5:7])
    if m in (12, 1, 2):
        y = y if m == 12 else y - 1
        return f"{y}Q4"
    if m in (3, 4, 5):
        return f"{y}Q1"
    if m in (6, 7, 8):
        return f"{y}Q2"
    return f"{y}Q3"


def fetch(cik: int, tag: str) -> dict | None:
    path = CACHE / f"{cik}_{tag}.json.gz"
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    url = BASE.format(cik=cik, tag=tag)
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=30)
            if r.status_code == 404:
                data = {"units": {}}
                break
            r.raise_for_status()
            data = r.json()
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 3:
                print(f"  !! {cik} {tag} 失败: {exc}", file=sys.stderr)
                return None
            time.sleep(2 * (attempt + 1))
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(data, fh)
    return data


def facts(data: dict) -> list[dict]:
    out = []
    for unit, items in (data.get("units") or {}).items():
        if unit != "USD":
            continue
        for it in items:
            if "start" not in it or "end" not in it:
                continue
            if it.get("form", "") not in ALLOWED_FORMS:
                continue
            days = (pd.Timestamp(it["end"]) - pd.Timestamp(it["start"])).days
            if not (60 <= days <= 400):
                continue
            out.append({
                "start": it["start"], "end": it["end"], "days": days,
                "val": it["val"], "form": it.get("form", ""),
                "fy": it.get("fy"), "fp": it.get("fp", ""),
                "filed": it.get("filed", ""), "frame": it.get("frame", ""),
            })
    return out


def to_quarters(items: list[dict]) -> list[dict]:
    """从原始 facts 抽出季度值。

    ① 有 3 个月（70–110 天）披露的直接取；
    ② 只披露累计数（部分公用事业／工业公司利润表只有 YTD 列）按同一财政年起点做差；
    ③ Q4 = 年报 − 前 9 个月（补足年报与三季报口径不同的公司）。
    同一季度多条来源时优先级：reported_quarter > annual_minus_9m > ytd_diff。
    """
    best: dict[tuple[str, int], dict] = {}
    for it in items:
        key = (it["end"], it["days"])
        if key not in best or it["filed"] > best[key]["filed"]:
            best[key] = it
    rows = []
    for (_, days), it in best.items():
        if 70 <= days <= 110:
            rows.append({**it, "derived": "reported_quarter"})
    have = {r["end"] for r in rows}

    # 累计数差分：同一 start（财政年起点）的相邻累计期相减
    groups: dict[str, list[dict]] = {}
    for it in best.values():
        groups.setdefault(it["start"], []).append(it)
    for start, g in groups.items():
        g = sorted(g, key=lambda x: x["end"])
        prev = None
        for it in g:
            if prev is not None and it["end"] not in have:
                d = it["days"] - prev["days"]
                if 70 <= d <= 110:
                    rows.append({
                        "start": prev["end"], "end": it["end"], "days": d,
                        "val": it["val"] - prev["val"], "form": it["form"],
                        "fy": it["fy"], "fp": it["fp"], "filed": it["filed"],
                        "frame": it["frame"], "derived": "ytd_diff",
                    })
                    have.add(it["end"])
            prev = it

    # Q4 = 年报 − 前 9 个月（同一 start，9M 的 end 早于年报 end）
    annual = [it for it in best.values() if 340 <= it["days"] <= 380]
    nine = [it for it in best.values() if 255 <= it["days"] <= 290]
    for fy in annual:
        cands = [m for m in nine if m["start"] == fy["start"] and m["end"] < fy["end"]]
        if not cands:
            continue
        m9 = max(cands, key=lambda x: x["end"])
        if fy["end"] in have:
            continue
        rows.append({
            "start": m9["end"], "end": fy["end"],
            "days": fy["days"] - m9["days"], "val": fy["val"] - m9["val"],
            "form": fy["form"], "fy": fy["fy"], "fp": "Q4", "filed": fy["filed"],
            "frame": f"CY{quarter_of(fy['end'])[:4]}{quarter_of(fy['end'])[4:]}",
            "derived": "annual_minus_9m",
        })
    for r in rows:
        r["quarter"] = quarter_of(r["end"])
    prio = {"reported_quarter": 0, "annual_minus_9m": 1, "ytd_diff": 2}
    rows.sort(key=lambda r: (r["quarter"], prio[r["derived"]], r["filed"]))
    dedup: dict[str, dict] = {}
    for r in rows:
        dedup.setdefault(r["quarter"], r)
    return list(dedup.values())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    cons = pd.read_csv(RAW / "constituents.csv")
    if args.limit:
        cons = cons.head(args.limit)
    rows = []
    for i, r in enumerate(cons.itertuples(), 1):
        cik = int(r.cik)
        picked = None
        for tag in REV_TAGS:
            data = fetch(cik, tag)
            if not data:
                continue
            qs = to_quarters(facts(data))
            recent = [q for q in qs if q["quarter"] >= "2024Q1"]
            if len(recent) >= 4:
                picked = (tag, qs)
                break
        if picked:
            tag, qs = picked
            for q in qs:
                rows.append({"cik": cik, "symbol": r.symbol, "concept": "revenue",
                             "tag": tag, **q})
        else:
            print(f"  !! {r.symbol} 无可用营收标签", file=sys.stderr)

        for tag in OTHER_TAGS:
            data = fetch(cik, tag)
            if not data:
                continue
            for q in to_quarters(facts(data)):
                rows.append({"cik": cik, "symbol": r.symbol, "concept":
                             "net_income" if tag == "NetIncomeLoss" else "operating_income",
                             "tag": tag, **q})
        if i % 50 == 0:
            print(f"  {i}/{len(cons)} ...", flush=True)
        time.sleep(0.12)

    df = pd.DataFrame(rows)
    # 保留 form 在白名单内的既有补缺行（如 pull_10q_inline.py 的 10-Q inline 行、
    # fill_ni_from_filings.py 的主文档净利补缺行、以及个别公司 8-K 3M 营收事实），
    # 仅当新结果未覆盖该 (cik, concept, quarter) 时补入，绝不保留 DEF 14A 等非白名单旧行。
    out_path = RAW / "sec_quarterly.csv"
    if out_path.exists():
        prev = pd.read_csv(out_path)
        prev = prev[prev["form"].isin(ALLOWED_FORMS)]
        have = set(zip(df["cik"], df["concept"], df["quarter"]))
        keep = prev[[ (r.cik, r.concept, r.quarter) not in have for r in prev.itertuples() ]]
        if len(keep):
            df = pd.concat([df, keep], ignore_index=True)
    df = df.drop_duplicates(subset=["cik", "concept", "quarter"], keep="last")
    df.to_csv(out_path, index=False)
    print(f"sec_quarterly: {len(df)} 行, {df['symbol'].nunique()} 家公司")
    print(df.groupby("concept")["symbol"].nunique().to_string())
    cv = df[df["quarter"].between("2025Q1", "2026Q3")].groupby(["quarter", "concept"])["symbol"].nunique()
    print(cv.unstack().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
