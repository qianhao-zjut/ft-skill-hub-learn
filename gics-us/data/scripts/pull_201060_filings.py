#!/usr/bin/env python3
"""采集 201060 Machinery（19 家）定期报告与业绩 8-K EX-99（第 45 轮，幂等可重跑）。

核心原则：
- 5 个季度槽位（仓库标签 2025Q3..2026Q3）的真实 (start, end) 从 sec_frames_quarterly.csv 与 sec_quarterly.csv 按公司当季净利原值精确匹配，0 遗漏。
- 8-K 窗口 = 该财季 end + 4 天 ～ end + 42 天，自动适配 DE（11/1 期末）、NDSN（10/31 期末）、PH（6/30 财年末）等公司，绝不硬编码日历窗口。
- manifest 合并历史 pool，按 (symbol, win) 选“含 non-GAAP/Adjusted 且解压体积最大”的主稿，候选全量保留在 candidates.csv。
"""
from __future__ import annotations

import gzip
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
HTML_DIR = D / "raw" / "filings_html"
OUT_DIR = D / "raw" / "mach_201060_8k"
HTML_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "gics-us research maomao research@example.com"}

SUBS_NAMES = [
    "Construction Machinery & Heavy Transportation Equipment",
    "Agricultural & Farm Machinery",
    "Industrial Machinery & Supplies & Components",
]
SLOTS = ["2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def get_sub(s: requests.Session, cik: int):
    p = HTML_DIR / f"{cik}_sub_full.json.gz"
    if p.exists():
        try:
            d = json.load(gzip.open(p, "rt"))
            rec = d.get("filings", {}).get("recent", {})
            if rec.get("items") and any(rec["items"]):
                return d
        except Exception:
            pass
    r = s.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", timeout=60)
    r.raise_for_status()
    d = r.json()
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        json.dump(d, fh)
    time.sleep(0.15)
    return d


def fetch_html(s: requests.Session, url: str, path: Path, min_size: int = 10000):
    if path.exists() and path.stat().st_size > min_size // 2:
        try:
            raw = gzip.open(path, "rb").read()
            if len(raw) >= min_size and b"</html>" in raw[-2000:].lower():
                return True, len(raw)
        except Exception:
            pass
    for _ in range(4):
        try:
            r = s.get(url, timeout=120)
            raw = r.content
            low = raw[-3000:].lower()
            if r.status_code == 200 and b"</html>" in low and len(raw) >= min_size:
                with gzip.open(path, "wb") as fh:
                    fh.write(raw)
                time.sleep(0.14)
                return True, len(raw)
        except Exception:
            pass
        time.sleep(1.5)
    return False, 0


def index_items(s: requests.Session, cik: int, acc: str, cache_dir: Path):
    acc_nodash = acc.replace("-", "")
    fp = cache_dir / f"{cik}_{acc}_index.json"
    if fp.exists():
        return json.loads(fp.read_text())
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nodash}/index.json"
    r = s.get(url, timeout=60)
    r.raise_for_status()
    d = r.json()
    fp.write_text(json.dumps(d))
    time.sleep(0.14)
    return d


def main():
    p = pd.read_csv(D / "company-panel.csv")
    cq = pd.read_csv(D / "company-quarterly.csv")
    fr = pd.read_csv(D / "raw" / "sec_frames_quarterly.csv")
    sc = pd.read_csv(D / "raw" / "sec_quarterly.csv")
    sub = p[p.gics_sub_industry.isin(SUBS_NAMES)].copy()
    assert len(sub) == 19, len(sub)

    both = pd.concat([
        fr[["cik", "quarter", "start", "end", "val", "concept"]],
        sc[["cik", "quarter", "start", "end", "val", "concept"]],
    ], ignore_index=True).dropna(subset=["start"]).drop_duplicates()

    periods = {}
    for _, r in sub.iterrows():
        sym, cik = r.symbol, int(r.cik)
        periods[sym] = {}
        for q in SLOTS:
            v = float(cq[(cq.symbol == sym) & (cq.quarter == q)].net_income.iloc[0])
            m = both[(both.cik == cik) & (both.quarter == q) & (both.concept == "net_income") & (abs(both.val - v) < 1)]
            assert len(m) > 0, (sym, q, v)
            # 优先结束日在该槽位合理区间的区间
            m = m.copy()
            m["dur"] = (pd.to_datetime(m["end"]) - pd.to_datetime(m["start"])).dt.days
            m = m[(m.dur >= 80) & (m.dur <= 120)]
            assert len(m) > 0, (sym, q)
            periods[sym][q] = (str(m.iloc[0]["start"])[:10], str(m.iloc[0]["end"])[:10])

    s = requests.Session()
    s.headers.update(UA)
    cand_rows, per_rows = [], []

    for _, r in sub.sort_values("symbol").iterrows():
        sym, cik = r.symbol, int(r.cik)
        rec = get_sub(s, int(cik))["filings"]["recent"]
        cdir = OUT_DIR / sym
        cdir.mkdir(parents=True, exist_ok=True)
        print(f"=== {sym} ({cik}) ===", flush=True)

        # 1) 定期报告：Q3_2026 槽位、Q3_2025 槽位的期末报告 + FY2025 10-K
        targets = []
        for slot in ["2025Q3", "2026Q3"]:
            end_d = periods[sym][slot][1]
            for i, form in enumerate(rec["form"]):
                if form in ("10-Q", "10-K") and rec["reportDate"][i] == end_d:
                    targets.append((f"period_{slot}", form, rec["reportDate"][i], rec["filingDate"][i], rec["accessionNumber"][i], rec["primaryDocument"][i]))
                    break
        for i, form in enumerate(rec["form"]):
            if form == "10-K" and (str(rec["reportDate"][i]).startswith("2025-") or str(rec["reportDate"][i]) in ("2026-01-02", "2026-01-03", "2026-01-04")):
                targets.append(("fy2025_10k", form, rec["reportDate"][i], rec["filingDate"][i], rec["accessionNumber"][i], rec["primaryDocument"][i]))
                break
        for role, form, rdate, fdate, acc, fn in targets:
            acc_n = acc.replace("-", "")
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_n}/{fn}"
            hp = HTML_DIR / f"{cik}_{acc.replace('-', '')}.html.gz"
            ok, _ = fetch_html(s, url, hp, min_size=300000)
            assert ok, f"periodic fetch fail {sym} {role} {url}"
            per_rows.append({"symbol": sym, "cik": cik, "period_role": role, "form": form, "reportDate": rdate,
                             "filingDate": fdate, "acc": acc, "filename": fn, "url": url, "path": str(hp.resolve())})
            print(f"  periodic {role} {form} {rdate} filed {fdate} -> {fn}", flush=True)

        # 2) 业绩 8-K：按财季期末 end + 4 ~ end + 42 天窗口找 Item 2.02
        for slot in SLOTS:
            end_dt = pd.Timestamp(periods[sym][slot][1])
            d0 = (end_dt + pd.Timedelta(days=2)).strftime("%Y-%m-%d")
            d1 = (end_dt + pd.Timedelta(days=55)).strftime("%Y-%m-%d")
            items_arr = rec.get("items") or [""] * len(rec["form"])
            picks = []
            for i, f in enumerate(rec["form"]):
                fd = rec["filingDate"][i]
                if f == "8-K" and d0 <= fd <= d1:
                    its = [x.strip() for x in (items_arr[i] or "").split(",") if x.strip()]
                    if "2.02" in its:
                        picks.append((fd, rec["accessionNumber"][i], rec["primaryDocument"][i], "2.02"))
            mode = "2.02"
            if not picks:
                mode = "7.01_fallback"
                for i, f in enumerate(rec["form"]):
                    fd = rec["filingDate"][i]
                    if f == "8-K" and d0 <= fd <= d1:
                        picks.append((fd, rec["accessionNumber"][i], rec["primaryDocument"][i], "other"))
            assert picks, f"no 8-K in window for {sym} {slot} {d0}..{d1}"
            n_saved = 0
            for fd, acc, prim, _tag in picks[-2:]:
                idx = index_items(s, cik, acc, cdir)
                items_list = idx.get("directory", {}).get("item") or idx.get("directory", {}).get("items") or []
                htm = [it for it in items_list if it.get("name", "").lower().endswith((".htm", ".html")) and "index" not in it.get("name", "").lower()]
                named = [x for x in htm if re.search(r"(99[._-]?1|ex[_-]?99|press|release|earn)", x["name"], re.I)]
                big = sorted(htm, key=lambda x: -int(x.get("size") or 0))
                cand = []
                for it in named + big[:5]:
                    if it["name"] not in [c["name"] for c in cand]:
                        cand.append(it)
                # 最多取 3 个附件
                for it in cand[:3]:
                    fn = it["name"]
                    acc_n = acc.replace("-", "")
                    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_n}/{fn}"
                    safe_fn = re.sub(r"[^A-Za-z0-9_.-]", "_", fn)
                    hp = cdir / f"{cik}_{acc_n}_{safe_fn}.html.gz"
                    ok, usize = fetch_html(s, url, hp, min_size=15000)
                    if not ok:
                        continue
                    n_saved += 1
                    cand_rows.append({"symbol": sym, "cik": cik, "win": slot, "period_start": periods[sym][slot][0],
                                      "period_end": periods[sym][slot][1], "filingDate": fd, "acc": acc,
                                      "filename": fn, "url": url, "usize": usize, "path": str(hp.resolve())})
            print(f"  8K {slot} win {d0}..{d1} mode={mode} saved_rows={n_saved}", flush=True)

    new_c = pd.DataFrame(cand_rows)
    if (OUT_DIR / "candidates.csv").exists():
        old_c = pd.read_csv(OUT_DIR / "candidates.csv")
        pool = pd.concat([old_c, new_c], ignore_index=True).drop_duplicates(subset=["path"])
    else:
        pool = new_c
    pool["path"] = pool["path"].map(lambda x: str(Path(x).resolve()))
    pool = pool[pool["path"].map(lambda x: Path(x).exists())]

    # 对候选正文做打分（含 non-GAAP/Adjusted 优先 + 解压字节大优先），每 (symbol, win) 取第一名写 manifest.csv
    best_rows = []
    for _, r in pool.iterrows():
        txt = gzip.open(r["path"], "rt", encoding="utf-8", errors="ignore").read()
        low = txt.lower()
        has_adj = int(("non-gaap" in low or "non gaap" in low) and ("net income" in low or "net earnings" in low))
        score = has_adj * 1e10 + int(r["usize"])
        best_rows.append((score, r))
    chosen = {}
    for score, r in best_rows:
        key = (r["symbol"], r["win"])
        if key not in chosen or score > chosen[key][0]:
            chosen[key] = (score, r)
    manifest = pd.DataFrame([v[1] for v in chosen.values()]).drop(columns=["score"], errors="ignore").sort_values(["symbol", "win"]).reset_index(drop=True)
    pool.sort_values(["symbol", "win", "usize"], ascending=[True, True, False]).to_csv(OUT_DIR / "candidates.csv", index=False)
    manifest.to_csv(OUT_DIR / "manifest.csv", index=False)

    # 3b) 19 家公司 companyconcept 净利标签缓存（供 build 离线统一归母 TTM）
    CC_DIR = OUT_DIR / "companyconcept"
    CC_DIR.mkdir(parents=True, exist_ok=True)
    for tag in ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"):
        for _, r in sub.iterrows():
            cik_t = int(r.cik)
            fp_cc = CC_DIR / f"{cik_t}_{tag}.json.gz"
            if fp_cc.exists() and fp_cc.stat().st_size > 100:
                continue
            resp = s.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik_t:010d}/us-gaap/{tag}.json", timeout=60)
            if resp.status_code == 200:
                with gzip.open(fp_cc, "wb") as fh:
                    fh.write(resp.content)
            time.sleep(0.15)

    pd_new = pd.DataFrame(per_rows)
    if (OUT_DIR / "periodic_manifest.csv").exists():
        old_p = pd.read_csv(OUT_DIR / "periodic_manifest.csv")
        pd_pool = pd.concat([old_p, pd_new], ignore_index=True).drop_duplicates(subset=["path", "period_role"])
    else:
        pd_pool = pd_new
    pd_pool = pd_pool.sort_values(["symbol", "period_role"]).reset_index(drop=True)
    pd_pool.to_csv(OUT_DIR / "periodic_manifest.csv", index=False)
    print(f"DONE manifest={len(manifest)} (expect {len(sub) * len(SLOTS)}) periodic={len(pd_pool)}", flush=True)
    assert len(manifest) == len(sub) * len(SLOTS), len(manifest)


if __name__ == "__main__":
    main()
