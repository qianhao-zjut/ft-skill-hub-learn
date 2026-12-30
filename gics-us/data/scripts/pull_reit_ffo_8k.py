#!/usr/bin/env python3
"""拉取房地产板块 29 家公司四季业绩 8-K（Item 2.02）的 EX-99 新闻稿/补充附件，供 Nareit FFO 调节表解析。

四个窗口（filingDate）：
  Q4_FY2025: 2026-01-10 ~ 2026-03-15
  Q1_2026:   2026-04-10 ~ 2026-05-25
  Q2_2026:   2026-07-01 ~ 2026-08-25
  Q3_2026:   2026-10-01 ~ 2026-11-25
每个窗口只取第一个 Item 2.02 8-K；从 index.json 中挑候选 EX-99 HTML（排除 8-K 封面与 R*.htm），
缓存到 data/raw/reit_8k/ 并写 manifest.csv（供 build_reit_ffo.py 离线复跑，不插补）。
"""
from __future__ import annotations

import gzip
import io
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "raw" / "reit_8k"
CACHE.mkdir(parents=True, exist_ok=True)
import re

UA = {"User-Agent": "gics-us research maomao research@example.com"}

WINDOWS = [
    ("Q4_FY2025", "2026-01-10", "2026-03-15"),
    ("Q1_2026", "2026-04-10", "2026-05-25"),
    ("Q2_2026", "2026-07-01", "2026-08-25"),
    ("Q3_2026", "2026-10-01", "2026-11-30"),
]


def fetch_bytes(s: requests.Session, url: str) -> bytes:
    for attempt in range(4):
        try:
            r = s.get(url, timeout=90)
            if r.status_code == 200:
                time.sleep(0.12)
                return r.content
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fetch failed: {url}")


def fetch_text(s: requests.Session, url: str, cache: Path) -> str:
    if cache.exists():
        with gzip.open(cache, "rt", encoding="utf-8", errors="ignore") as fh:
            t = fh.read()
        if "</html>" in t[-2000:].lower() and len(t) > 15000:
            return t
    raw = fetch_bytes(s, url)
    t = raw.decode("utf-8", errors="ignore")
    if "</html>" not in t[-5000:].lower():
        t = raw.decode("latin1", errors="ignore")
    with gzip.open(cache, "wt", encoding="utf-8") as fh:
        fh.write(t)
    return t


def main() -> int:
    panel = pd.read_csv(ROOT / "data" / "company-panel.csv")
    reit = panel[panel.sector_code == 60].sort_values("mcap", ascending=False)
    s = requests.Session()
    s.headers.update(UA)
    manifest = []

    for _, r in reit.iterrows():
        cik = int(r.cik)
        sub_cache = CACHE / f"{cik}_sub.json.gz"
        if sub_cache.exists():
            sub = json.load(gzip.open(sub_cache, "rt"))
        else:
            raw = fetch_bytes(s, f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
            sub = json.loads(raw)
            with gzip.open(sub_cache, "wt") as fh:
                json.dump(sub, fh)
        rec = sub["filings"]["recent"]
        summary = []
        for win, d0, d1 in WINDOWS:
            picks_202, picks_701 = [], []
            items_arr = rec.get("items") or [""] * len(rec["form"])
            for i in range(len(rec["form"])):
                if rec["form"][i] != "8-K":
                    continue
                fd = rec["filingDate"][i]
                if not (d0 <= fd <= d1):
                    continue
                items = items_arr[i] or ""
                tup = (fd, rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i])
                if "2.02" in items.split(","):
                    picks_202.append(tup)
                elif "7.01" in items.split(","):
                    picks_701.append(tup)
            if picks_202:
                picks_202.sort()
                # 窗口内若有多个（如预披露 + 正式季报），选最晚一次
                use_picks = picks_202[-1:]
            else:
                # 无 2.02 时才回退 7.01：全部纳入（含首尾），避免最晚的非财报公告挤掉真正的季报发布
                picks_701.sort()
                use_picks = picks_701[-8:]
            for fd, acc, prim in use_picks:
                idx_cache = CACHE / f"{cik}_{acc}_index.json"
                if idx_cache.exists():
                    idx = json.loads(idx_cache.read_text())
                else:
                    idx = json.loads(fetch_bytes(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"))
                    idx_cache.write_text(json.dumps(idx))
                items_list = idx["directory"]["item"]
                all_htm = []
                for it in items_list:
                    fn_l = it["name"].lower()
                    if not fn_l.endswith((".htm", ".html")):
                        continue
                    if "index" in fn_l or it["name"] == prim or re.fullmatch(r"r\d+\.htm", fn_l):
                        continue
                    all_htm.append(it)
                named99 = [it for it in all_htm if "99" in it["name"]]
                by_size = sorted(all_htm, key=lambda x: -int(x.get("size") or 0))
                cand = []
                for it in named99 + by_size:
                    if it["name"] not in [c["name"] for c in cand]:
                        cand.append(it)
                    if len(cand) >= 4:
                        break
                ok_files = 0
                for it in cand:
                    fn = it["name"]
                    cpath = CACHE / f"{cik}_{acc}_{fn}.html.gz"
                    try:
                        fetch_text(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{fn}", cpath)
                        manifest.append({"symbol": r.symbol, "cik": cik, "win": win, "filingDate": fd,
                                         "accession": acc, "filename": fn, "path": str(cpath)})
                        ok_files += 1
                    except Exception as e:
                        print(f"  ERR {r.symbol} {win} {fn}: {e}", flush=True)
                summary.append(f"{win}@{fd}({ok_files}f)")
        print(f"{r.symbol:5s}: " + "; ".join(summary), flush=True)

    pd.DataFrame(manifest).to_csv(CACHE / "manifest.csv", index=False)
    print(f"manifest rows: {len(manifest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
