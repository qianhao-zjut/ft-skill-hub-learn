#!/usr/bin/env python3
"""采集 201040（Electrical Components & Heavy Electrical Equipment）8 家公司 SEC 主文档与业绩 8-K EX-99（第 44 轮）。

缓存：
- data/raw/filings_html/{cik}_{acc}.html.gz          Q3'26 10-Q 与最新过渡/2025 10-K 主文档
- data/raw/filings_html/{cik}_sub_full.json.gz      submissions（含 items）
- data/raw/elec_eq_8k/                               Q3'26 / Q1'26 / Q4'25 业绩 8-K EX-99
"""
from __future__ import annotations

import gzip
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
HTML_DIR = D / "raw" / "filings_html"
OUT_DIR = D / "raw" / "elec_eq_8k"
HTML_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "gics-us research maomao research@example.com"}

WINDOWS = [
    ("Q3_2026", "2026-10-01", "2026-11-25"),
    ("Q1_2026", "2026-04-01", "2026-05-15"),
    ("Q4_FY2025", "2026-01-15", "2026-03-20"),
    ("FYQ4_2025", "2025-10-25", "2025-11-20"),  # EMR/ROK 9 月财年 Q4'25（仓库 2025Q3 槽位）财报窗口
]


def get_sub(s, cik: int):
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


def fetch_html(s, url: str, path: Path, min_size: int = 10000):
    if path.exists() and path.stat().st_size > min_size:
        return True
    for a in range(4):
        r = s.get(url, timeout=120)
        txt = r.text
        low = txt.lower()
        if r.status_code == 200 and "</html>" in low[-5000:] and ("us-gaap:" in low or "ebitda" in low or "revenue" in low):
            with gzip.open(path, "wt", encoding="utf-8") as fh:
                fh.write(txt)
            time.sleep(0.15)
            return True
        time.sleep(2.0 * (a + 1))
    return False


def main():
    p = pd.read_csv(D / "company-panel.csv")
    names = ["Electrical Components & Equipment", "Heavy Electrical Equipment"]
    sub_df = p[p.gics_sub_industry.isin(names)].sort_values("mcap", ascending=False)
    assert len(sub_df) == 8
    s = requests.Session()
    s.headers.update(UA)
    manifest = []
    periodic_rows = []

    def flush():
        if manifest:
            pd.DataFrame(manifest).drop_duplicates(subset=["path"]).sort_values(["symbol", "win"]).to_csv(OUT_DIR / "manifest.csv", index=False)
        if periodic_rows:
            pd.DataFrame(periodic_rows).drop_duplicates(subset=["path", "period_role"]).to_csv(OUT_DIR / "periodic_manifest.csv", index=False)

    for r in sub_df.itertuples():
        cik, sym = int(r.cik), r.symbol
        sub = get_sub(s, cik)
        rec = sub["filings"]["recent"]
        # Q3'26 定期报告：日历财年公司为 10-Q，9 月财年末公司（如 EMR）为截至 2026-09-30 的 10-K
        q10 = [(rec["form"][i], rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i], rec["reportDate"][i], rec["filingDate"][i])
               for i, f in enumerate(rec["form"])
               if f in ("10-Q", "10-K") and "2026-09-20" <= rec["reportDate"][i] <= "2026-10-05"]
        q10.sort(key=lambda x: 0 if x[0] == "10-Q" else 1)
        assert q10, f"{sym} Q3 periodic report not found"
        form0, acc, prim, rd, fd0 = q10[0]
        hp = HTML_DIR / f"{cik}_{acc}.html.gz"
        ok = fetch_html(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{prim}", hp)
        periodic_rows.append({"symbol": sym, "cik": cik, "period_role": "latest_periodic", "form": form0,
                              "reportDate": rd, "filingDate": fd0, "acc": acc, "path": str(hp.resolve()),
                              "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{prim}"})
        print(f"{sym:5s} {form0} rd={rd} ok={ok}", flush=True)
        flush()

        # 2025 自然/财年末 10-K（FY2025 口径对照与财年变更核查）
        tens = [(rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i], rec["reportDate"][i], rec["filingDate"][i])
                for i, f in enumerate(rec["form"])
                if f == "10-K" and "2025-09-25" <= rec["reportDate"][i] <= "2025-12-31"]
        if tens:
            acc, prim, rd, fd = tens[0]
            hp = HTML_DIR / f"{cik}_{acc}.html.gz"
            ok10 = fetch_html(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{prim}", hp, min_size=50000)
            periodic_rows.append({"symbol": sym, "cik": cik, "period_role": "fy2025_10k", "form": "10-K",
                                  "reportDate": rd, "filingDate": fd, "acc": acc, "path": str(hp.resolve()),
                                  "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{prim}"})
            print(f"{sym:5s} 10-K rd={rd} filed={fd} ok={ok10}", flush=True)
            flush()

        # 8-K EX-99
        items_arr = rec.get("items") or [""] * len(rec["form"])
        for win, d0, d1 in WINDOWS:
            if win == "FYQ4_2025" and sym not in ("EMR", "ROK"):
                continue  # 仅 9/30 财年止的 EMR/ROK 在该 10–11 月窗口有 FY25 Q4 财报；日历年公司在此窗口抓到的是 Q3'25
            picks = []
            for i, f in enumerate(rec["form"]):
                if f == "8-K" and d0 <= rec["filingDate"][i] <= d1 and "2.02" in [x.strip() for x in (items_arr[i] or "").split(",")]:
                    picks.append((rec["filingDate"][i], rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i]))
            picks.sort()
            if not picks:
                print(f"  WARN {sym} no 2.02 8-K in {win}", flush=True)
                continue
            # 检查窗口内最近 3 次 2.02 申报，全部落缓存后统一按解压字节数挑主稿（避免挑到 5KB 封面 EX-99.2 或漏掉晚披露主稿）
            for fd, acc, prim in picks[-3:]:
                idx_cache = OUT_DIR / f"{cik}_{acc}_index.json"
                if idx_cache.exists():
                    idx = json.loads(idx_cache.read_text())
                else:
                    rr = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json", timeout=60)
                    rr.raise_for_status()
                    idx = rr.json()
                    idx_cache.write_text(json.dumps(idx))
                    time.sleep(0.15)
                htm = [it for it in idx["directory"]["item"]
                       if it["name"].lower().endswith((".htm", ".html"))
                       and "index" not in it["name"].lower() and it["name"] != prim
                       and not re.fullmatch(r"r\d+\.htm", it["name"], re.I)]
                named = [it for it in htm if "99" in it["name"]]
                big = sorted(htm, key=lambda x: -int(x.get("size") or 0))
                cand = []
                for it in named + big:
                    if it["name"] not in [c["name"] for c in cand]:
                        cand.append(it)
                    if len(cand) >= 2:
                        break
                for it in cand:
                    fn = it["name"]
                    cp = OUT_DIR / f"{cik}_{acc}_{fn}.html.gz"
                    ok8 = fetch_html(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{fn}", cp)
                    if ok8:
                        manifest.append({"symbol": sym, "cik": cik, "win": win, "filingDate": fd, "acc": acc,
                                         "filename": fn, "path": str(cp.resolve()),
                                         "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{fn}"})
    new_df = pd.DataFrame(manifest)
    if (OUT_DIR / "manifest.csv").exists():
        old_df = pd.read_csv(OUT_DIR / "manifest.csv")
        pool = pd.concat([old_df, new_df], ignore_index=True).drop_duplicates(subset=["path"])
    else:
        pool = new_df
    pool = pool[~((pool.win == "FYQ4_2025") & (~pool.symbol.isin(["EMR", "ROK"])))]
    pool["path"] = pool["path"].map(lambda x: str(Path(x).resolve()))
    def _usize(p):
        try:
            return len(gzip.open(p, "rb").read())
        except Exception:
            return 0
    pool["_usize"] = pool["path"].map(_usize)
    m = pool.sort_values("_usize", ascending=False).drop_duplicates(subset=["symbol", "win"], keep="first").drop(columns=["_usize"]).sort_values(["symbol", "win"]).reset_index(drop=True)
    m.to_csv(OUT_DIR / "manifest.csv", index=False)
    pd.DataFrame(periodic_rows).drop_duplicates(subset=["path", "period_role"]).to_csv(OUT_DIR / "periodic_manifest.csv", index=False)
    print(m.groupby(["symbol", "win"]).size().to_string(), flush=True)


if __name__ == "__main__":
    main()
