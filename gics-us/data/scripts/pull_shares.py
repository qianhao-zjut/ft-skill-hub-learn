"""抓取每个季末的申报股本（dei:EntityCommonStockSharesOutstanding），用于重建历史市值。

与 build_tables.py 里"用当前股本反推历史市值"的区别：股本单位是百万股，
取自各季度 10-Q/10-K 封面页，反映当时的实际股本（含回购、增发）。
"""
import gzip
import json
import os
import sys
import time

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
CACHE = os.path.join(RAW, "dei")
HEADERS = {"User-Agent": "qh-research haoqian@example.com", "Accept-Encoding": "gzip, deflate"}

QUARTERS = []
for y in range(2018, 2027):
    for q in (1, 2, 3, 4):
        if y == 2018 and q < 4:
            continue
        if y == 2026 and q > 3:
            continue
        QUARTERS.append(f"{y}Q{q}")

TAG = "EntityCommonStockSharesOutstanding"


def fetch(period: str) -> list:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{period}.json.gz")
    if os.path.exists(path):
        with gzip.open(path, "rt") as f:
            return json.load(f).get("data", [])
    url = f"https://data.sec.gov/api/xbrl/frames/dei/{TAG}/shares/CY{period}I.json"
    for attempt in range(4):
        try:
            r = requests.get(url, headers=HEADERS, timeout=40)
            if r.status_code == 200:
                data = r.json().get("data", [])
                with gzip.open(path, "wt") as f:
                    json.dump({"data": data}, f)
                return data
            if r.status_code == 404:
                return []
        except Exception as e:  # noqa: BLE001
            print(f"  retry {period}: {e}", file=sys.stderr)
        time.sleep(1.2 * (attempt + 1))
    return []


def main() -> int:
    cons = pd.read_csv(os.path.join(RAW, "constituents.csv"))
    cons["cik"] = cons["cik"].astype(int)
    sample = set(cons["cik"])
    rows = []
    for p in QUARTERS:
        data = fetch(p)
        kept = [d for d in data if int(d["cik"]) in sample]
        for d in kept:
            rows.append({"quarter": p, "cik": int(d["cik"]), "shares": d["val"], "as_of": d["end"]})
        print(f"  {p}: {len(data)} 家全市场, {len(kept)} 家样本")
        time.sleep(0.12)
    df = pd.DataFrame(rows)
    out = os.path.join(RAW, "shares_quarter_end.csv")
    df.to_csv(out, index=False)
    print(f"shares: {len(df)} 行, {df['cik'].nunique()} 家公司, {df['quarter'].nunique()} 个季度 -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
