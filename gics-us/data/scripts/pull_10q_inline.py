#!/usr/bin/env python3
"""从 10-Q 的 inline XBRL 里直接取单季财务数据，补 SEC companyfacts/companyconcept 缺口。

背景：SEC 的 XBRL 聚合接口（companyfacts / companyconcept / frames）对部分申报人
（实测 DUK、NEE 等公用事业）停在 2026-03-31，尽管其 2026-06-30 与 2026-09-30 的 10-Q
已分别于 2026-08-04 / 2026-11-05 提交。本脚本直接解析 10-Q 主文档的 inline XBRL，
取"无维度、三个月"的 fact，写入 data/raw/sec_quarterly.csv（concept/filed/derived 齐全），
使 build_tables.py 能自然地把缺口补上。不做任何插补与估算。

用法：
  python3 pull_10q_inline.py --cik 1326160 --quarters 2026Q2,2026Q3      # 单家
  python3 pull_10q_inline.py --missing                                  # 自动找出缺口公司并补
  python3 pull_10q_inline.py --missing --dry-run                        # 只报告，不写文件
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
SUB_CACHE = RAW / "10q"
SUB_CACHE.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "gics-us research maomao research@example.com"}
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"

# 与 pull_sec.py 保持同名 concept，便于 build_tables 直接消费
# concept -> {tag: 优先级}（数字越小越优先；同一 concept 出现多标签时按此取胜者）
TAG2CONCEPT = {
    "NetIncomeLoss": "net_income",
    # 部分公用事业（实测 AEP、Exelon）的合并净利只用 ProfitLoss 标记，NetIncomeLoss 仅出现在分部（带维度）
    "ProfitLoss": "net_income",
    "Revenues": "revenue",
    "RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
    "RevenueFromContractWithCustomerIncludingAssessedTax": "revenue",
    "OperatingIncomeLoss": "operating_income",
}
TAG_PRIORITY = {
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "operating_income": ["OperatingIncomeLoss"],
}
CONCEPT_PRIORITY = {"revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax",
                                "Revenues",
                                "RevenueFromContractWithCustomerIncludingAssessedTax"]}
QUARTER_END = {"2026Q1": "2026-03-31", "2026Q2": "2026-06-30", "2026Q3": "2026-09-30"}


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(UA)
    return s


def get_submissions(s: requests.Session, cik: int) -> dict:
    f = SUB_CACHE / f"{cik}_submissions.json.gz"
    if f.exists():
        return json.load(gzip.open(f, "rt"))
    r = s.get(SUBMISSIONS.format(cik=cik), timeout=60)
    r.raise_for_status()
    d = r.json()
    with gzip.open(f, "wt") as fh:
        json.dump(d, fh)
    time.sleep(0.15)
    return d


def filing_for(d: dict, report_date: str) -> tuple[str, str] | None:
    r = d["filings"]["recent"]
    for form, rd, acc, doc in zip(r["form"], r["reportDate"], r["accessionNumber"], r["primaryDocument"]):
        if form == "10-Q" and rd == report_date:
            return acc.replace("-", ""), doc
    return None


def parse_contexts(html: str) -> dict:
    out = {}
    for cid, body in re.findall(r"<xbrli:context id=\"([^\"]+)\">(.*?)</xbrli:context>", html, re.S):
        m = re.search(r"<xbrli:startDate>([^<]+)</xbrli:startDate>\s*<xbrli:endDate>([^<]+)</xbrli:endDate>", body, re.S)
        if not m:
            out[cid] = None            # 瞬时（balance）上下文，不用
            continue
        start, end = m.group(1), m.group(2)
        has_dim = bool(re.search(r"<(xbrldi:explicitMember|xbrldi:typedMember)", body))
        out[cid] = (start, end, has_dim)
    return out


def facts_for(html: str, contexts: dict, q_end: str) -> dict:
    """返回 {concept: value}，只取无维度、三个月、期末等于 q_end 的 fact。

    同一 concept 命中多个标签时按 TAG_PRIORITY 取最优先者（并记录实际用的 tag）。
    """
    cand: dict[str, list] = {}
    for m in re.finditer(r"<ix:nonFraction\b([^>]*)>(.*?)</ix:nonFraction>", html, re.S):
        attrs, text = m.group(1), m.group(2)
        nm = re.search(r'\bname="us-gaap:([A-Za-z0-9]+)"', attrs)
        if not nm or nm.group(1) not in TAG2CONCEPT:
            continue
        tag = nm.group(1)
        cid_m = re.search(r'\bcontextRef="([^"]+)"', attrs)
        if not cid_m:
            continue
        ctx = contexts.get(cid_m.group(1))
        if not ctx:
            continue
        start, end, has_dim = ctx
        if has_dim or end != q_end:
            continue
        try:
            days = (pd.Timestamp(end) - pd.Timestamp(start)).days
        except Exception:
            continue
        if not (70 <= days <= 110):
            continue
        raw = re.sub(r"<[^>]+>", "", text).strip().replace(",", "").replace("\u2014", "")
        if raw in ("", "-", "—"):
            continue
        try:
            val = float(raw)
        except ValueError:
            continue
        sc = re.search(r'\bscale="(-?\d+)"', attrs)
        if sc:
            val *= 10 ** int(sc.group(1))
        if re.search(r'\bsign="-"', attrs):
            val = -val
        concept = TAG2CONCEPT[tag]
        pri = TAG_PRIORITY[concept].index(tag) if tag in TAG_PRIORITY[concept] else 9
        cand.setdefault(concept, []).append((pri, tag, val))
    got: dict[str, float] = {}
    for concept, items in cand.items():
        if concept == "revenue":
            # 营收可能同时有"总收入"与"某分项"（如 REIT 的 RevenueFromContractWithCustomer 只是小额分项），
            # 取绝对额最大者 = 总收入；并列时按标签优先级。
            items.sort(key=lambda x: (-abs(x[2]), x[0]))
        else:
            items.sort(key=lambda x: x[0])
        pri, tag, val = items[0]
        got[concept] = val
        got["_tag_" + concept] = tag
    return got


def fetch_doc(s: requests.Session, cik: int, acc: str, doc: str) -> str:
    cache = SUB_CACHE / f"{cik}_{acc}_{doc}"
    if cache.exists():
        return cache.read_text(encoding="utf-8", errors="ignore")
    r = s.get(ARCHIVE.format(cik=cik, acc=acc, doc=doc), timeout=120)
    r.raise_for_status()
    cache.write_text(r.text, encoding="utf-8")
    time.sleep(0.2)
    return r.text


def do_one(s: requests.Session, cik: int, quarters: list[str]) -> list[dict]:
    d = get_submissions(s, cik)
    rows = []
    for q in quarters:
        q_end = QUARTER_END.get(q)
        if not q_end:
            print(f"  跳过 {q}（只支持 2026Q1–Q3）")
            continue
        f = filing_for(d, q_end)
        if not f:
            print(f"  CIK {cik} {q}: 未找到 reportDate={q_end} 的 10-Q")
            continue
        acc, doc = f
        html = fetch_doc(s, cik, acc, doc)
        ctx = parse_contexts(html)
        got = facts_for(html, ctx, q_end)
        if not got:
            print(f"  CIK {cik} {q}: 主文档无 inline XBRL 可解析 fact（{doc}）")
            continue
        for concept, val in got.items():
            if concept.startswith("_"):
                continue
            rows.append({"cik": cik, "concept": concept,
                         "tag": got.get("_tag_" + concept, ""),
                         "start": "", "end": q_end, "days": "", "val": val,
                         "form": "10-Q", "fy": "", "fp": "",
                         "filed": f"{d['filings']['recent']['filingDate'][0]}",
                         "frame": "", "derived": "inline_10q", "quarter": q,
                         "_acc": acc})
    return rows


def find_missing(cq: pd.DataFrame, panel: pd.DataFrame, quarters: list[str]) -> pd.DataFrame:
    sym = panel[["cik", "symbol", "sector"]].drop_duplicates("cik")
    have = cq.drop_duplicates(["cik", "quarter"]) if "cik" in cq else None
    out = []
    for cik, g in cq.groupby("cik"):
        for q in quarters:
            sub = g[g.quarter == q]
            if sub.empty or pd.isna(sub.net_income.iloc[0]):
                out.append({"cik": int(cik), "quarter": q})
    return pd.DataFrame(out).merge(sym, on="cik", how="left")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cik", type=int, action="append")
    ap.add_argument("--quarters", default="2026Q2,2026Q3")
    ap.add_argument("--missing", action="store_true")
    ap.add_argument("--sector", default=None, help="仅与 --missing 配合，按板块过滤")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    quarters = [x.strip() for x in a.quarters.split(",") if x.strip()]
    s = session()

    targets: list[tuple[int, list[str]]] = []
    if a.missing:
        cq = pd.read_csv(ROOT / "company-quarterly.csv")[["cik", "quarter", "net_income"]]
        panel = pd.read_csv(ROOT / "company-panel.csv")
        miss = find_missing(cq, panel, quarters)
        if a.sector:
            miss = miss[miss.sector.astype(str).str.contains(a.sector)]
        for cik, g in miss.groupby("cik"):
            targets.append((int(cik), sorted(g.quarter.tolist())))
        print(f"缺口公司 {miss.cik.nunique()} 家、{len(miss)} 个公司-季度")
    for c in a.cik or []:
        targets.append((c, quarters))

    all_rows = []
    for cik, qs in targets:
        print(f"→ CIK {cik} {qs}")
        rows = do_one(s, cik, qs)
        for r in rows:
            print(f"   {r['quarter']} {r['concept']:16s} {r['val']/1e6:12,.1f} M  ({r['tag']})")
        all_rows += rows

    if not all_rows:
        print("没有可写入的行")
        return 0
    df = pd.DataFrame(all_rows)
    if a.dry_run:
        print(f"\n[dry-run] 将写入 {len(df)} 行")
        return 0
    out = RAW / "sec_quarterly.csv"
    old = pd.read_csv(out)
    new = pd.concat([old, df.drop(columns=[c for c in ["_acc"] if c in df])], ignore_index=True)
    new.to_csv(out, index=False)
    print(f"\n已写入 {out}：{len(old)} → {len(new)} 行（新增 {len(df)}）")
    print("下一步：python3 data/scripts/build_tables.py 重建衍生表")
    return 0


if __name__ == "__main__":
    sys.exit(main())
