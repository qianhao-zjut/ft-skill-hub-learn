#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 42 轮：离线全量重建 data/raw/sec_quarterly.csv（零网络请求，对齐 SEC 官方 CY...Q frame 标签）。

从本地 companyconcept 缓存（data/raw/sec/{cik}_{tag}.json.gz）直接跑 pull_sec.facts + 新版 to_quarters
（标签规则对齐 SEC frame，9M 差分窗口兼容 36 周=252 天零售财年，16 周 Q4 差分可入格点，窗口外财季记 UNMAPPED），
再保留此前 HTML 补缺/inline 补齐行（inline_10q / filing_q4_fill / filing_3m_fill）中未被标准格点覆盖的部分。
幂等：重复执行结果完全一致。
"""
from pathlib import Path
import gzip
import json
import pandas as pd

from pull_sec import ALLOWED_FORMS, OTHER_TAGS, REV_TAGS, canonical_quarter, facts, to_quarters

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
DPRIO = {"reported_quarter": 0, "inline_10q": 0, "filing_3m_fill": 0,
         "annual_minus_9m": 1, "filing_q4_fill": 1, "ytd_diff": 2}
HTML_DERIVED = {"inline_10q", "filing_q4_fill", "filing_3m_fill"}


def load_local_concept(cik: int, tag: str):
    f = RAW / "sec" / f"{cik}_{tag}.json.gz"
    if not f.exists():
        return None
    return json.loads(gzip.open(f, "rt", encoding="utf-8").read())


def build_offline(prev: pd.DataFrame) -> pd.DataFrame:
    cons = pd.read_csv(RAW / "constituents.csv")
    rows = []
    for r in cons.itertuples():
        cik = int(r.cik)
        picked = None
        for tag in REV_TAGS:
            data = load_local_concept(cik, tag)
            if not data:
                continue
            qs = to_quarters(facts(data))
            if len([q for q in qs if q["quarter"] >= "2024Q1"]) >= 4:
                picked = (tag, qs)
                break
        if picked:
            tag, qs = picked
            for q in qs:
                rows.append({"cik": cik, "symbol": r.symbol, "concept": "revenue", "tag": tag, **q})
            # 补空机制：主标签可能在缓存中缺 10-K 年度累计（如 KEYS 年度值在 Revenues 标签下），
            # 用其他已有本地缓存的营收标签仅补齐分析窗口（2024Q4–2026Q3）内主标签未产出的 canonical 营收季度，优先级最低不覆盖已有值。
            have_rev_q = {q["quarter"] for q in qs if q["quarter"] != "UNMAPPED"}
            for alt_tag in REV_TAGS:
                if alt_tag == tag:
                    continue
                adata = load_local_concept(cik, alt_tag)
                if not adata:
                    continue
                for q in to_quarters(facts(adata)):
                    if q["quarter"] != "UNMAPPED" and "2024Q4" <= q["quarter"] <= "2026Q3" and q["quarter"] not in have_rev_q:
                        rows.append({"cik": cik, "symbol": r.symbol, "concept": "revenue", "tag": alt_tag, **q, "derived": "revenue_alt_tag_fill"})
        for tag in OTHER_TAGS:
            data = load_local_concept(cik, tag)
            if not data:
                continue
            for q in to_quarters(facts(data)):
                rows.append({"cik": cik, "symbol": r.symbol,
                             "concept": "net_income" if tag == "NetIncomeLoss" else "operating_income",
                             "tag": tag, **q})

    df = pd.DataFrame(rows)
    prev = prev[prev["form"].isin(ALLOWED_FORMS)].copy()
    # 关键修复：prev 的旧 quarter 可能是历史 quarter_of 错标，必须先按 canonical_quarter 重新归季，
    # 再用 (cik, concept, 新quarter) 判断离线 df 是否已覆盖，避免旧错标键被当成“离线未覆盖键”保留下来（曾残留 62 行）。
    prev["quarter"] = [canonical_quarter(r) for r in prev.to_dict("records")]
    prev = prev.sort_values("filed", ascending=False).drop_duplicates(["cik", "concept", "quarter", "start", "end"], keep="first")
    have = set(zip(df["cik"], df["concept"], df["quarter"]))
    keep_prev = prev[[(r.cik, r.concept, r.quarter) not in have or r.quarter == "UNMAPPED" or r.derived in HTML_DERIVED
                      for r in prev.itertuples()]]
    comb = pd.concat([df, keep_prev], ignore_index=True)
    comb["_dp"] = comb["derived"].map(DPRIO).fillna(3)
    cpart = comb[comb["quarter"] != "UNMAPPED"].sort_values(
        ["_dp", "filed"], ascending=[True, False]
    ).drop_duplicates(["cik", "concept", "quarter"], keep="first")
    # UNMAPPED 合并离线新生成的与历史保留的，按原始区间去重
    upart = pd.concat([comb[comb["quarter"] == "UNMAPPED"],
                       prev[prev["quarter"] == "UNMAPPED"]], ignore_index=True)
    upart = upart.sort_values("filed", ascending=False).drop_duplicates(
        ["cik", "concept", "start", "end"], keep="first")
    out = pd.concat([cpart.drop(columns=["_dp"]), upart.drop(columns=["_dp"])], ignore_index=True)
    out = out.sort_values(["cik", "concept", "end", "start", "derived"]).reset_index(drop=True)
    return out


def main():
    p = RAW / "sec_quarterly.csv"
    prev = pd.read_csv(p)
    out = build_offline(prev)
    c_out = out[out["quarter"] != "UNMAPPED"]
    assert not c_out.duplicated(["cik", "concept", "quarter"]).any()
    out.to_csv(p, index=False)
    print(f"offline sec_quarterly rebuild: 总 {len(out)} 行（其中 UNMAPPED {len(out) - len(c_out)} 行不进季度格点）")
    recent = c_out[c_out["quarter"].between("2024Q4", "2026Q3")]
    print(recent.groupby(["quarter", "concept"])["symbol"].nunique().unstack().to_string())


if __name__ == "__main__":
    main()
