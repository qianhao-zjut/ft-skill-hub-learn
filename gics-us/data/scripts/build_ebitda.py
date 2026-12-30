#!/usr/bin/env python3
"""把 frames 里的折旧摊销（D&A）与资本开支汇总成公司级 TTM，并给出 EBITDA。

口径
- D&A / capex 来自现金流量表，10-Q 里大量只报 YTD（9 个月）。**只取跨度 60–110 天的事实**，
  避免把 9 个月累计值当成单季；YTD-only 的公司在这张表里就是缺口（不插补）。
- D&A 标签优先级：DepreciationDepletionAndAmortization > DepreciationAmortizationAndAccretionNet
  > DepreciationAndAmortization > DepreciationAmortizationAndOther。
- capex 标签：PaymentsToAcquirePropertyPlantAndEquipment > PaymentsToAcquireProductiveAssets。
- EBITDA = 营业利润 TTM + D&A TTM（营业利润取 company-quarterly，缺失则该家不给 EBITDA）。
  金融类（40/60 以外）不适用，表里保留但不进板块汇总。

输出
- data/company-ebitda.csv     公司级：symbol/sector/quarter 明细 + TTM
- data/ebitda-snapshot.csv    板块 × 子行业：EBITDA、利润率、capex/EBITDA、覆盖率

用法：python3 build_ebitda.py
"""
from __future__ import annotations

import os
import gzip
import json
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data")

QS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]
DA_PRIORITY = ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
               "DepreciationAndAmortization", "DepreciationAmortizationAndOther"]
CAPEX_PRIORITY = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]


def load_frames() -> pd.DataFrame:
    fr = pd.read_csv(os.path.join(D, "raw", "sec_frames_quarterly.csv"))
    fr = fr[fr.concept.isin(["da", "capex"])].copy()
    fr["start"] = pd.to_datetime(fr.start, errors="coerce")
    fr["end"] = pd.to_datetime(fr.end, errors="coerce")
    fr["span"] = (fr.end - fr.start).dt.days
    fr["pri"] = fr.tag.map(lambda t: DA_PRIORITY.index(t) if t in DA_PRIORITY else
                           (CAPEX_PRIORITY.index(t) + 10 if t in CAPEX_PRIORITY else 99))
    # 年度帧（FY2024/FY2025）与季度帧分开存：Q4 = 年报 − 前 9 个月
    annual = fr[fr.quarter.str.startswith("FY") & fr.span.between(330, 400)]
    q = fr[~fr.quarter.str.startswith("FY") & fr.span.between(60, 110)]
    annual = (annual.sort_values(["cik", "concept", "quarter", "pri", "filed"])
                    .drop_duplicates(["cik", "concept", "quarter"], keep="first"))
    q = (q.sort_values(["cik", "concept", "quarter", "pri", "filed"])
           .drop_duplicates(["cik", "concept", "quarter"], keep="first"))
    return annual, q


def ttm_block(q: pd.DataFrame, annual: pd.DataFrame) -> pd.DataFrame:
    """季度帧 + 「年报 − 9M」补 Q4，得到每个 cik/concept 的 TTM。"""
    wide = q.pivot_table(index=["cik", "quarter"], columns="concept", values="val", aggfunc="first")
    out = []
    for (cik, concept), _ in wide.stack().reset_index().groupby(["cik", "concept"]):
        if concept not in ("da", "capex"):
            continue
        s = wide[concept].loc[cik] if concept in wide.columns and cik in wide[concept].index else pd.Series(dtype=float)
        a = annual[(annual.cik == cik) & (annual.concept == concept)]
        fy25 = a[a.quarter == "FY2025"].val
        q1, q2, q3 = s.get("2025Q1"), s.get("2025Q2"), s.get("2025Q3")
        q4 = None
        if len(fy25) and all(pd.notna(x) for x in (q1, q2, q3)):
            q4 = float(fy25.iloc[0]) - (q1 + q2 + q3)
            if q4 < 0:          # 差分出负数说明标签口径不一致，宁缺
                q4 = None
        cur = [s.get(x) for x in ("2026Q1", "2026Q2", "2026Q3")]
        if q4 is not None and all(pd.notna(x) for x in cur):
            val, src = q4 + sum(cur), "q4_diff+3q"
        elif all(pd.notna(s.get(x)) for x in ("2025Q4", "2026Q1", "2026Q2", "2026Q3")):
            val, src = s.get("2025Q4") + sum(cur), "4q"
        else:
            val, src = float("nan"), "missing"
        out.append({"cik": cik, "concept": concept, "val_ttm": val, "ttm_src": src})
    return pd.DataFrame(out)


def fill_midstream_da_from_ytd(co: pd.DataFrame) -> pd.DataFrame:
    """第 38 轮：只对中游 10102040 中原 D&A TTM 为空的行（WMB）补同标签 YTD 差分。

    严格限定子行业与「原为 NaN」的行，绝不改动现有 145 家有值公司的数，不外溢到其他子行业。
    公式：TTM D&A = FY25(同起点,330–380d) − 9M25(255–290d) + 9M26(255–290d)；
    数据只取本地缓存 data/raw/sec/{cik}_DepreciationDepletionAndAmortization.json.gz 的申报原值，不插补。
    """
    tag = "DepreciationDepletionAndAmortization"
    forms = {"10-Q", "10-K", "10-Q/A", "10-K/A"}
    for idx, r in co[(co.gics_sub_industry == "Oil & Gas Storage & Transportation") & co.da_ttm.isna()].iterrows():
        fp = os.path.join(D, "raw", "sec", f"{int(r.cik)}_{tag}.json.gz")
        if not os.path.exists(fp):
            continue
        data = json.load(gzip.open(fp, "rt", encoding="utf-8"))
        rows = data.get("units", {}).get("USD", [])
        by_se = {}
        for u in rows:
            if u.get("form") not in forms or "start" not in u:
                continue
            days = (pd.Timestamp(u["end"]) - pd.Timestamp(u["start"])).days
            key = (u["start"], u["end"], days)
            # 同一区间保留最新 filed 的值
            prev = by_se.get(key)
            if prev is None or u.get("filed", "") >= prev[1]:
                by_se[key] = (float(u["val"]), u.get("filed", ""), days)
        fy25 = [v for (s, e, d), (v, _, _) in by_se.items() if s == "2025-01-01" and 330 <= d <= 380]
        n25 = [v for (s, e, d), (v, _, _) in by_se.items() if s == "2025-01-01" and 255 <= d <= 290]
        n26 = [v for (s, e, d), (v, _, _) in by_se.items() if s == "2026-01-01" and 255 <= d <= 290]
        n25_html, n26_html = None, None
        if not n26:
            # 聚合接口区间不全时回本地 10-Q 主文档现金流表（同一 ix 标签名），并用 9M'25 与 companyconcept 交叉核对
            import glob
            from bs4 import BeautifulSoup
            fps = [f for f in glob.glob(os.path.join(D, "raw", "filings_html", f"{int(r.cik)}_*.html.gz")) if "sub_full" not in f]
            for fpath in fps:
                soup = BeautifulSoup(gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
                for tb in soup.find_all("table"):
                    if tb.find("table"):
                        continue
                    tx = " ".join(tb.get_text(" ", strip=True).split()).lower()
                    if "operating activities" not in tx or "nine months" not in tx:
                        continue
                    for tr in tb.find_all("tr"):
                        tags = {ix.get("name") for ix in tr.find_all(lambda t: t.name and t.name.endswith("nonfraction"))}
                        if "us-gaap:DepreciationDepletionAndAmortization" not in tags:
                            continue
                        vals = []
                        for td in tr.find_all(["td", "th"]):
                            t = " ".join(td.get_text(" ", strip=True).split())
                            if t in ("$", "%", ")", "") or t == "—":
                                if t == "—":
                                    vals.append(0.0)
                                continue
                            tt = t.replace(",", "").replace("$", "").strip()
                            neg = tt.startswith("(")
                            tt = tt.strip("()")
                            try:
                                vv = float(tt)
                                vals.append(-vv if neg else vv)
                            except ValueError:
                                continue
                        if len(vals) >= 2:
                            n26_html, n25_html = vals[0] * 1e6, vals[1] * 1e6
                            break
                    if n26_html is not None:
                        break
            if n26_html is not None and n25:
                # 9M'25 交叉核对：两处来源相对差 <1% 才采信该行的 9M'26
                if abs(n25_html / n25[0] - 1) < 0.01:
                    n26 = [n26_html]
        if fy25 and n25 and n26:
            da_val = fy25[0] - n25[0] + n26[0]
            if 0 < da_val < 2.0 * fy25[0]:
                co.at[idx, "da_ttm"] = da_val
                co.at[idx, "da_ttm_src"] = "ytd_same_tag_diff_fill"
                oi_v = co.at[idx, "operating_income_ttm"]
                co.at[idx, "ebitda_ttm"] = oi_v + da_val if pd.notna(oi_v) else float("nan")
    return co


def build() -> None:
    panel = pd.read_csv(os.path.join(D, "company-panel.csv"), dtype={"cik": "Int64"})
    cq = pd.read_csv(os.path.join(D, "company-quarterly.csv"))
    annual, q = load_frames()
    ttm = ttm_block(q, annual)
    da_ttm = ttm[ttm.concept == "da"].set_index("cik").val_ttm
    capex_ttm = ttm[ttm.concept == "capex"].set_index("cik").val_ttm
    src = ttm[ttm.concept == "da"].set_index("cik").ttm_src

    oi = (cq[cq.quarter.isin(QS)]
          .drop_duplicates(["symbol", "quarter"])
          .pivot_table(index="symbol", columns="quarter", values="operating_income"))
    ren = (cq[cq.quarter.isin(QS)]
           .drop_duplicates(["symbol", "quarter"])
           .pivot_table(index="symbol", columns="quarter", values="revenue"))

    rows = []
    for r in panel.itertuples():
        da_v = da_ttm.get(r.cik, float("nan"))
        cap_v = capex_ttm.get(r.cik, float("nan"))
        oi_ttm = oi.loc[r.symbol].sum(min_count=4) if r.symbol in oi.index else float("nan")
        rev_ttm = ren.loc[r.symbol].sum(min_count=4) if r.symbol in ren.index else float("nan")
        ebitda = oi_ttm + da_v if pd.notna(oi_ttm) and pd.notna(da_v) else float("nan")
        rows.append({
            "symbol": r.symbol, "security": r.security, "cik": r.cik,
            "sector_code": str(r.sector)[:2], "sector": r.sector,
            "gics_sub_industry": r.gics_sub_industry, "mcap": r.mcap,
            "da_ttm": da_v, "capex_ttm": cap_v, "operating_income_ttm": oi_ttm,
            "ebitda_ttm": ebitda, "revenue_ttm": rev_ttm,
            "da_ttm_src": src.get(r.cik, "missing"),
        })
    co = pd.DataFrame(rows)
    co = fill_midstream_da_from_ytd(co)
    co["ebitda_margin"] = (co.ebitda_ttm / co.revenue_ttm).round(4)
    co["capex_to_ebitda"] = (co.capex_ttm / co.ebitda_ttm).round(4)
    co["da_to_ebitda"] = (co.da_ttm / co.ebitda_ttm).round(4)
    co.to_csv(os.path.join(D, "company-ebitda.csv"), index=False)

    # 板块 / 子行业汇总（只在有 EBITDA 的公司上算，覆盖率必须一起报）
    def agg(g: pd.DataFrame) -> pd.Series:
        ok = g[g.ebitda_ttm.notna()]
        return pd.Series({
            "companies": len(g), "with_ebitda": len(ok),
            "coverage_mcap": round(ok.mcap.sum() / g.mcap.sum(), 4) if g.mcap.sum() else None,
            "mcap_bn": round(g.mcap.sum() / 1e9, 1),
            "ebitda_bn": round(ok.ebitda_ttm.sum() / 1e9, 1),
            "revenue_bn": round(ok.revenue_ttm.sum() / 1e9, 1),
            "ebitda_margin": round(ok.ebitda_ttm.sum() / ok.revenue_ttm.sum(), 4) if ok.revenue_ttm.sum() else None,
            "capex_bn": round(ok.capex_ttm.sum() / 1e9, 1) if ok.capex_ttm.notna().any() else None,
            "capex_to_ebitda": round(ok.capex_ttm.sum() / ok.ebitda_ttm.sum(), 4) if ok.capex_ttm.notna().any() and ok.ebitda_ttm.sum() else None,
            "da_to_ebitda": round(ok.da_ttm.sum() / ok.ebitda_ttm.sum(), 4) if ok.ebitda_ttm.sum() else None,
        })

    sec = co.groupby(["sector_code", "sector"]).apply(agg, include_groups=False).reset_index()
    sub = co.groupby(["sector_code", "gics_sub_industry"]).apply(agg, include_groups=False).reset_index()
    sec.to_csv(os.path.join(D, "ebitda-snapshot.csv"), index=False)
    sub.to_csv(os.path.join(D, "ebitda-subindustry.csv"), index=False)

    print(f"公司级：{len(co)} 家；有 D&A TTM {int(co.da_ttm.notna().sum())} 家、"
          f"有 capex TTM {int(co.capex_ttm.notna().sum())} 家、有 EBITDA {int(co.ebitda_ttm.notna().sum())} 家")
    print("\n=== 板块 EBITDA ===")
    print(sec[["sector", "companies", "with_ebitda", "coverage_mcap", "ebitda_bn", "ebitda_margin",
               "capex_to_ebitda", "da_to_ebitda"]].to_string(index=False))
    print("\n=== 子行业覆盖率最低的 8 个（报告里引用 EBITDA 前先看这个）===")
    print(sub[sub.companies >= 3].nsmallest(8, "coverage_mcap")[
        ["sector_code", "gics_sub_industry", "companies", "with_ebitda", "coverage_mcap"]].to_string(index=False))


if __name__ == "__main__":
    build()
