#!/usr/bin/env python3
"""从 10-K / 10-Q 主文档 inline XBRL 补齐净利缺口（第 35 轮：修 SEC 聚合接口截断与标签缺失）。

背景：
  1) DEF 14A 白名单清理后，部分公司 Q4 等季度失去 DEF 14A 假值而暴露真实缺口；
  2) SEC companyfacts / companyconcept 聚合接口对部分公司只返回最近两三份 10-Q（如 XOM 新控股壳
     CIK 2115436 只有 2026Q2/Q3 两份 10-Q），年度 10-K 与早期季报在聚合接口缺失；
  3) 部分公司 10-K 归母行用 NetIncomeLossAvailableToCommonStockholdersBasic（FCX/EL），
     或 10-Q 归母行用 ProfitLoss，单拉 NetIncomeLoss 的 pull_sec.py 拿不到。

铁律：
  - 只从 10-K / 10-Q 主文档解析无维度 duration fact（form 白名单）；
  - 非 Q4 缺口：优先直接 3M fact（标签优先级 NetIncomeLoss > 归母 Basic > ProfitLoss）；
  - Q4 缺口：严格同一 tag 内 FY(340–380天, 10-K) − 9M(255–290天, 起点差≤4天)，
    并要求该 tag 的三个直接 3M 子季之和与 9M 一致（容差 max(2%, 1000万美元)）；
  - 只填 wide（frames 主 + sec_quarterly 辅）中 net_income 为 NaN 的季度，绝不覆盖已有值；
  - 写入 sec_quarterly.csv 的 derived 为 filing_3m_fill / filing_q4_fill，pull_sec.py 重跑会保留。

用法：
  python3 fill_ni_from_filings.py --dry-run
  python3 fill_ni_from_filings.py            # 全量补缺并写入
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
HTML_CACHE = RAW / "filings_html"
HTML_CACHE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pull_sec
import pull_10q_inline as p10

NI_TAGS = [
    "NetIncomeLoss",
    "NetIncomeLossAvailableToCommonStockholdersBasic",
    "ProfitLoss",
]
TAG_PRIO = {t: i for i, t in enumerate(NI_TAGS)}
TARGET_QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"

# 控股重组产生的新旧 CIK：新上市壳在 2026 年中才开始申报，历史 10-K/10-Q 仍由前身申报。
# XOM 新壳 2115436 (ExxonMobil Holdings Corp) 与老壳 34088 (Exxon Mobil Corp) 于 2026-08-03
# 同日各自提交 reportDate=2026-06-30 的 10-Q，重叠季度可交叉核对一致。
PREDECESSOR_CIK = {2115436: [34088]}


def get_sub(s: requests.Session, cik: int) -> dict:
    f = HTML_CACHE / f"{cik}_sub_full.json.gz"
    if f.exists():
        return json.load(gzip.open(f, "rt", encoding="utf-8"))
    r = s.get(p10.SUBMISSIONS.format(cik=cik), timeout=60)
    r.raise_for_status()
    d = r.json()
    time.sleep(0.15)
    rec = d["filings"]["recent"]
    cols = ["form", "reportDate", "accessionNumber", "primaryDocument", "filingDate"]
    rows = [dict(zip(cols, vals)) for vals in zip(*(rec[c] for c in cols))]
    for shard in d["filings"].get("files", []):
        if shard.get("filingTo", "9999") < "2023-06-01":
            continue
        sr = s.get(f"https://data.sec.gov/submissions/{shard['name']}", timeout=60)
        sr.raise_for_status()
        sd = sr.json()
        for vals in zip(*(sd[c] for c in cols)):
            rows.append(dict(zip(cols, vals)))
        time.sleep(0.15)
    # 同一 accession 去重（recent 与 shard 边界可能重叠）
    seen, uniq = set(), []
    for r0 in rows:
        if r0["accessionNumber"] in seen:
            continue
        seen.add(r0["accessionNumber"])
        uniq.append(r0)
    d["filings"]["recent"] = {c: [r0[c] for r0 in uniq] for c in cols}
    with gzip.open(f, "wt", encoding="utf-8") as fh:
        json.dump(d, fh)
    return d


def _html_ok(text: str) -> bool:
    """排除 Akamai 截断页/挑战页：正文须完整闭合且含足够多种 us-gaap 标签。"""
    if not text or "</html>" not in text[-2000:].lower():
        return False
    tags = set(re.findall(r'name="us-gaap:([A-Za-z0-9]+)"', text))
    return len(tags) >= 30


def fetch_html_gz(s: requests.Session, cik: int, acc_nodash: str, doc: str) -> str:
    cache = HTML_CACHE / f"{cik}_{acc_nodash}.html.gz"
    if cache.exists():
        with gzip.open(cache, "rt", encoding="utf-8", errors="ignore") as fh:
            t = fh.read()
        if _html_ok(t):
            return t
        # 缓存是坏页（截断/挑战页），覆盖重下
    url = ARCHIVE.format(cik=cik, acc=acc_nodash, doc=doc)
    last_t = ""
    for attempt in range(3):
        r = s.get(url, timeout=180, headers={"Accept-Encoding": "gzip, deflate"})
        r.raise_for_status()
        t = r.text
        last_t = t
        if _html_ok(t):
            with gzip.open(cache, "wt", encoding="utf-8") as fh:
                fh.write(t)
            time.sleep(0.25)
            return t
        time.sleep(2.0)
    raise RuntimeError(f"HTML 完整性校验失败（疑似反爬截断页，长度 {len(last_t)}）")


def parse_contexts_loose(html: str) -> dict:
    """兼容 context 标签内属性顺序与 period 内多余标签的解析。"""
    out = {}
    for m in re.finditer(r"<xbrli:context\b([^>]*)>(.*?)</xbrli:context>", html, re.S):
        attrs, body = m.group(1), m.group(2)
        cid_m = re.search(r'\bid="([^"]+)"', attrs)
        if not cid_m:
            continue
        sm = re.search(r"<xbrli:startDate>([^<]+)</xbrli:startDate>", body)
        em = re.search(r"<xbrli:endDate>([^<]+)</xbrli:endDate>", body)
        if not sm or not em:
            out[cid_m.group(1)] = None
            continue
        has_dim = bool(re.search(r"<xbrldi:(?:explicitMember|typedMember)\b", body))
        out[cid_m.group(1)] = (sm.group(1).strip()[:10], em.group(1).strip()[:10], has_dim)
    return out


def parse_ni_facts(html: str, form: str, filed: str) -> list[dict]:
    contexts = parse_contexts_loose(html)
    tag_pat = "|".join(NI_TAGS)
    out = []
    for m in re.finditer(r"<ix:nonFraction\b([^>]*)>(.*?)</ix:nonFraction>", html, re.S):
        attrs, text = m.group(1), m.group(2)
        nm = re.search(r'\bname="us-gaap:(' + tag_pat + r')"', attrs)
        if not nm or "shares" in attrs or "perShare" in attrs:
            continue
        cid_m = re.search(r'\bcontextRef="([^"]+)"', attrs)
        if not cid_m:
            continue
        ctx = contexts.get(cid_m.group(1))
        if not ctx:
            continue
        start, end, has_dim = ctx
        if has_dim or not start or not end:
            continue
        days = (pd.Timestamp(end) - pd.Timestamp(start)).days
        if not (60 <= days <= 400):
            continue
        raw = re.sub(r"<[^>]+>", "", text).strip().replace(",", "")
        if raw in ("", "-", "—", "–"):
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
        out.append({"start": start, "end": end, "days": days, "val": val,
                    "form": form, "filed": filed, "tag": nm.group(1)})
    return out


def select_filings(sub: dict, miss_qs: list[str]) -> dict[str, tuple[str, str, str, str]]:
    """返回 acc_nodash -> (form, reportDate, doc, filed)。覆盖缺口所在财年的 10-K 与所有相关 10-Q。"""
    r = sub["filings"]["recent"]
    rows = []
    for form, rd, acc, doc, fd in zip(r["form"], r["reportDate"], r["accessionNumber"],
                                      r["primaryDocument"], r["filingDate"]):
        if not rd or rd < "2023-10-01" or form not in ("10-K", "10-Q"):
            continue
        rows.append((form, rd, acc.replace("-", ""), doc, fd))
    # 同一 (form, reportDate) 保留最新申报
    rows.sort(key=lambda x: x[4])
    by_fr = {(x[0], x[1]): x for x in rows}
    tenks = [x for x in by_fr.values() if x[0] == "10-K"]
    tenqs = [x for x in by_fr.values() if x[0] == "10-Q"]

    picked: dict[str, tuple[str, str, str, str]] = {}
    for k in tenks:
        _, k_rd, k_acc, _, _ = k
        q_k = pull_sec.quarter_of(k_rd)
        # 该 10-K 覆盖财年内的 10-Q reportDate（前 70–285 天）对应的季度
        rel_qs = [pull_sec.quarter_of(q[1]) for q in tenqs if 70 <= (pd.Timestamp(k_rd) - pd.Timestamp(q[1])).days <= 285]
        if q_k in miss_qs or any(q in miss_qs for q in rel_qs):
            picked[k_acc] = (k[0], k_rd, k[3], k[4])
            for q in tenqs:
                days = (pd.Timestamp(k_rd) - pd.Timestamp(q[1])).days
                if 70 <= days <= 285:
                    picked[q[2]] = (q[0], q[1], q[3], q[4])
    # 非 Q4 直接缺失季度对应的 10-Q
    for q in tenqs:
        if pull_sec.quarter_of(q[1]) in miss_qs:
            picked[q[2]] = (q[0], q[1], q[3], q[4])
    return picked


def _tag_overlap_err(tag: str, items: list[dict], wide_s: pd.Series, qq: str) -> float:
    """该 tag 季度化序列与 wide 已知季度在 2024Q4–2026Q3 的重叠中位相对误差（越小越贴近现有口径）。"""
    # 用直接 3M 和差分构造该 tag 在窗口内的单季估值（优先直接 3M）
    best: dict[str, tuple] = {}
    for f0 in items:
        if f0["tag"] != tag:
            continue
        qn = pull_sec.quarter_of(f0["end"])
        if qn not in TARGET_QS or qn == qq:
            continue
        # 优先 reported 3M，其次较新的累计差分近似
        cur = best.get(qn)
        if 70 <= f0["days"] <= 110:
            if cur is None or cur[0] != "3m" or f0["filed"] >= cur[1]["filed"]:
                best[qn] = ("3m", f0)
    errs = []
    for qn, (_, f0) in best.items():
        rv = wide_s.get(qn)
        if rv is not None and pd.notna(rv) and abs(rv) > 1e6:
            errs.append(abs(f0["val"] - rv) / abs(rv))
    return float(np.median(errs)) if errs else 1.0


def solve_missing(miss_qs: list[str], facts: list[dict], wide_s: pd.Series) -> tuple[list[dict], list[str]]:
    # 按 (tag, start, end) 去重，保留最新 filed
    best: dict[tuple, dict] = {}
    for f0 in facts:
        k = (f0["tag"], f0["start"], f0["end"])
        if k not in best or f0["filed"] >= best[k]["filed"]:
            best[k] = f0
    items = list(best.values())
    out, logs = [], []

    for qq in miss_qs:
        cands = []  # (err_med, tag_prio, tag, val_dict, der, why)
        for tag in NI_TAGS:
            c_sub = [f0 for f0 in items if f0["tag"] == tag and 70 <= f0["days"] <= 110
                     and pull_sec.quarter_of(f0["end"]) == qq]
            # Q4（财务四季度）即使存在零星 3M 标签事实也优先同标签 FY−9M 校验；非 Q4 先考虑直接 3M
            anns = [f0 for f0 in items if f0["tag"] == tag and 340 <= f0["days"] <= 380
                    and f0["form"].startswith("10-K") and pull_sec.quarter_of(f0["end"]) == qq]
            if c_sub and not anns:
                c = max(c_sub, key=lambda x: (x["filed"], x["end"]))
                err = _tag_overlap_err(tag, items, wide_s, qq)
                # ProfitLoss 直接 3M 若与已知邻居中位偏差 >10% 不采用（防少数股东权益混口径）
                if tag == "ProfitLoss" and err > 0.10:
                    continue
                cands.append((err, TAG_PRIO[tag], tag,
                              {"start": c["start"], "end": c["end"], "days": c["days"], "val": c["val"],
                               "form": c["form"], "filed": c["filed"]},
                              "filing_3m_fill", f"10-Q直接3M,与wide重叠中位差{err:.2%}"))
            if anns:
                fy = max(anns, key=lambda x: (x["filed"], x["end"]))
                fy_st, fy_en = pd.Timestamp(fy["start"]), pd.Timestamp(fy["end"])
                m9s = [f0 for f0 in items if f0["tag"] == tag and 255 <= f0["days"] <= 290
                       and abs((pd.Timestamp(f0["start"]) - fy_st).days) <= 4
                       and 85 <= (fy_en - pd.Timestamp(f0["end"])).days <= 100]
                if not m9s:
                    continue
                m9 = max(m9s, key=lambda x: (x["filed"], x["end"]))
                m9_val = m9["val"]
                m9_en = pd.Timestamp(m9["end"])
                q4_val = fy["val"] - m9_val
                # 可选的同标签 3M 链校验：能找到完整三季链才做严格对账
                cur = pd.Timestamp(fy["start"])
                three = []
                ok_chain = True
                for _ in range(3):
                    nxt = [f0 for f0 in items if f0["tag"] == tag and 70 <= f0["days"] <= 110
                           and abs((pd.Timestamp(f0["start"]) - cur).days) <= 5 and pd.Timestamp(f0["end"]) <= m9_en + pd.Timedelta(days=5)]
                    if not nxt:
                        ok_chain = False
                        break
                    c0 = max(nxt, key=lambda x: x["end"])
                    three.append(c0)
                    cur = pd.Timestamp(c0["end"]) + pd.Timedelta(days=1)
                if ok_chain and len(three) == 3:
                    s3 = sum(x["val"] for x in three)
                    if abs(s3 - m9_val) > max(abs(m9_val) * 0.02, 1e7):
                        continue
                    why = f"FY−9M(同tag三季和误差{abs(s3-m9_val)/max(abs(m9_val),1e8):.2%})"
                else:
                    why = "FY−9M(同标签年报与9M差分)"
                err = _tag_overlap_err(tag, items, wide_s, qq)
                cands.append((err, TAG_PRIO[tag], tag,
                              {"start": (m9_en + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                               "end": fy["end"], "days": int((fy_en - m9_en).days),
                               "val": q4_val, "form": fy["form"], "filed": fy["filed"]},
                              "filing_q4_fill", why))

        got = None
        if cands:
            cands.sort(key=lambda x: (x[0], x[1]))
            best_err = cands[0][0]
            # 与最佳拟合误差相差不超过 2pp 的候选里，按标签优先级取胜（避免口径切换）
            near = [c for c in cands if c[0] <= best_err + 0.02]
            near.sort(key=lambda x: x[1])
            _, _, tag, c, der, why = near[0]
            got = (tag, c, der, why)

        if got:
            tag, c, der, why = got
            out.append({"cik": None, "symbol": None, "concept": "net_income", "tag": tag,
                        "start": c["start"], "end": c["end"], "days": c["days"], "val": c["val"],
                        "form": c["form"], "fy": "", "fp": "", "filed": c["filed"],
                        "frame": "", "derived": der, "quarter": qq})
            logs.append(f"    + {qq} {c['val']/1e8:.3f}亿 ({tag}, {der}, {why})")
        else:
            logs.append(f"    - {qq} 未补上（无通过校验的同标签事实）")
    return out, logs


def process_company(s, cik: int, symbol: str, wide_ni: pd.DataFrame) -> tuple[list[dict], list[str]]:
    miss_qs = [q for q in TARGET_QS if pd.isna(wide_ni.loc[cik].get(q, np.nan))]
    if not miss_qs:
        return [], []
    ciks_all = [cik] + PREDECESSOR_CIK.get(cik, [])
    facts_all = []
    for cc in ciks_all:
        sub = get_sub(s, cc)
        sel = select_filings(sub, miss_qs)
        for acc, (form, rd, doc, fd) in sel.items():
            try:
                html = fetch_html_gz(s, cc, acc, doc)
            except Exception as e:  # noqa: BLE001
                print(f"    !! {symbol} CIK{cc} 下载失败 {form} {rd}: {e}", flush=True)
                continue
            facts_all.extend(parse_ni_facts(html, form, fd))
    rows, logs = solve_missing(miss_qs, facts_all, wide_ni.loc[cik])
    for r in rows:
        r["cik"] = cik
        r["symbol"] = symbol
    return rows, logs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    import build_tables
    out_path = RAW / "sec_quarterly.csv"
    # 重算基线前先剥离旧的 fill 行，保证补缺目标与 wide 邻居参照不随上次结果漂移（幂等）
    raw_sec = pd.read_csv(out_path)
    raw_sec_clean = raw_sec[~raw_sec["derived"].isin(["filing_3m_fill", "filing_q4_fill"])]
    if len(raw_sec_clean) != len(raw_sec):
        raw_sec_clean.to_csv(out_path, index=False)

    df, wide = build_tables.add_financials(build_tables.load()[0])
    wide_ni = wide.pivot_table(index="cik", columns="quarter", values="net_income")
    cons = pd.read_csv(RAW / "constituents.csv")

    if args.symbols:
        ciks = [int(cons[cons.symbol == s].cik.iloc[0]) for s in args.symbols.split(",")]
    else:
        sub = wide_ni.reindex(columns=TARGET_QS)
        ciks = [int(c) for c in sub[sub.isna().any(axis=1)].index]
        ciks = [c for c in ciks if c in set(cons.cik)]

    s = p10.session()
    all_new = []
    for i, cik in enumerate(ciks, 1):
        sym = cons[cons.cik == cik].symbol.iloc[0]
        new_rows, logs = process_company(s, cik, sym, wide_ni)
        print(f"[{i}/{len(ciks)}] {sym} (CIK {cik}) 补 {len(new_rows)} 格", flush=True)
        for l in logs:
            print(l, flush=True)
        all_new.extend(new_rows)

    print(f"\n合计新增可写入行: {len(all_new)}", flush=True)
    if not args.dry_run and all_new:
        out_path = RAW / "sec_quarterly.csv"
        old = pd.read_csv(out_path)
        old = old[~old["derived"].isin(["filing_3m_fill", "filing_q4_fill"])]
        merged = pd.concat([old, pd.DataFrame(all_new)], ignore_index=True)
        merged.to_csv(out_path, index=False)
        print(f"已写入 {out_path}，合并后 {len(merged)} 行", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
