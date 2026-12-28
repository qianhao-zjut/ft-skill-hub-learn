#!/usr/bin/env python3
"""补齐富途快照缺失的 REIT 市值（富途对 US REIT 不返回市值/PE）。

来源：stockanalysis.com/stocks/{ticker}/statistics/ 页面内嵌 JSON（marketCap / sharesOut / peRatio）。
输出：data/raw/reit_mcap.csv
用法：python3 pull_reit.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

ROW = re.compile(
    r'href="/stocks/[^"]*/([a-z\-]+)/">([^<]+)</a>.{0,120}?title="([\d,\.\-]+)"', re.S)
WANT = {"Market Cap": "marketCap", "Shares Outstanding": "sharesOut",
        "PE Ratio": "peRatio", "PB Ratio": "pbRatio"}


def grab(ticker: str) -> dict:
    url = f"https://stockanalysis.com/stocks/{ticker.lower()}/statistics/"
    html = subprocess.run(["curl", "-sL", "-m", "40", "-A", UA, url],
                          capture_output=True, text=True).stdout
    out = {"ticker": ticker}
    for _slug, label, num in ROW.findall(html):
        label = label.strip()
        if label in WANT and WANT[label] not in out:
            out[WANT[label]] = num.replace(",", "")
    return out


def main() -> int:
    snap = pd.read_csv(RAW / "futu_snapshot.csv")
    cons = pd.read_csv(RAW / "constituents.csv")
    missing = snap[snap["total_market_val"].isna()]["symbol"].tolist()
    print(f"缺失 {len(missing)} 只：{missing}")
    rows = []
    for t in missing:
        rows.append(grab(t))
        time.sleep(1.0)
    df = pd.DataFrame(rows)
    for c in ["marketCap", "sharesOut", "peRatio", "pbRatio"]:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.merge(cons[["symbol", "security", "gics_sector"]],
                  left_on="ticker", right_on="symbol", how="left")
    df.to_csv(RAW / "reit_mcap.csv", index=False)
    cols = [c for c in ["ticker", "security", "marketCap", "sharesOut", "peRatio"] if c in df]
    print(df[cols].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
