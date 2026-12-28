#!/usr/bin/env python3
"""拉取标普 500 成分股与 GICS 分类，以及 SPY 每日持仓权重（指数自由流通权重代理）。

输出：
  data/raw/constituents.csv     成分股 + GICS 板块/子行业 + CIK
  data/raw/spy_holdings.csv     SPY 持仓权重（State Street 官方日频文件）

用法：python3 pull_constituents.py
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]          # gics-us/data
RAW = ROOT / "raw"
RAW.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")
WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
SPY = ("https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/"
       "etfs/us/holdings-daily-us-en-spy.xlsx")


def curl(url: str, out: Path) -> None:
    subprocess.run(["curl", "-sL", "-m", "90", "-A", UA, url, "-o", str(out)], check=True)


def main() -> int:
    html = RAW / "sp500_wiki.html"
    curl(WIKI, html)
    tables = pd.read_html(io.StringIO(html.read_text(encoding="utf-8", errors="ignore")))
    df = tables[0].copy()
    df = df.rename(columns={
        "Symbol": "symbol", "Security": "security", "GICS Sector": "gics_sector",
        "GICS Sub-Industry": "gics_sub_industry", "Headquarters Location": "hq",
        "Date added": "date_added", "CIK": "cik", "Founded": "founded",
    })
    df["cik"] = df["cik"].astype(int)
    # Futu 代码：BRK.B -> US.BRK.B
    df["futu_code"] = "US." + df["symbol"].str.replace(".", ".", regex=False)
    df.to_csv(RAW / "constituents.csv", index=False)
    print(f"constituents: {len(df)} 行, {df['gics_sector'].nunique()} 个板块")
    print(df["gics_sector"].value_counts().to_string())

    xlsx = RAW / "spy_holdings.xlsx"
    curl(SPY, xlsx)
    raw = pd.read_excel(xlsx, sheet_name=0, header=None)
    asof = str(raw.iloc[2, 1]).strip()                     # As of 23-Dec-2026
    hold = raw.iloc[5:].copy()
    hold.columns = ["name", "ticker", "identifier", "sedol", "weight", "sector",
                    "shares_held", "currency"]
    hold = hold[hold["ticker"].notna()].copy()
    hold["weight"] = pd.to_numeric(hold["weight"], errors="coerce")
    hold["shares_held"] = pd.to_numeric(hold["shares_held"], errors="coerce")
    hold = hold[hold["weight"].notna() & (hold["weight"] > 0)]
    hold["as_of"] = asof
    hold.to_csv(RAW / "spy_holdings.csv", index=False)
    print(f"spy_holdings: {len(hold)} 行, 权重合计 {hold['weight'].sum():.4f}%, as of {asof}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
