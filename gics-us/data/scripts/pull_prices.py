#!/usr/bin/env python3
"""拉取成分股 2018-10 至今的日线（前复权），只保留季末收盘价。

用途：构造 2019Q1–2026Q4 的板块 PE 历史序列（价格 × 当前股本 / 当期 TTM 净利）。
输出：data/raw/prices_quarter_end.csv
用法：python3 pull_prices.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, "/Users/admin/.claude/skills/futuapi/scripts")
from common import AuType, KLType, create_quote_context, safe_close  # noqa: E402
import futu  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"

QENDS = pd.to_datetime([
    "2018-12-31", "2019-03-31", "2019-06-30", "2019-09-30", "2019-12-31",
    "2020-03-31", "2020-06-30", "2020-09-30", "2020-12-31",
    "2021-03-31", "2021-06-30", "2021-09-30", "2021-12-31",
    "2022-03-31", "2022-06-30", "2022-09-30", "2022-12-31",
    "2023-03-31", "2023-06-30", "2023-09-30", "2023-12-31",
    "2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31",
    "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31",
    "2026-03-31", "2026-06-30", "2026-09-30", "2026-12-24",
])


def main() -> int:
    cons = pd.read_csv(RAW / "constituents.csv")
    ctx = create_quote_context()
    rows = []
    try:
        for i, r in enumerate(cons.itertuples(), 1):
            key, pages = None, 0
            while True:
                for attempt in range(4):
                    ret, data, key = ctx.request_history_kline(
                        r.futu_code, start="2018-10-01", end="2026-12-31",
                        ktype=KLType.K_DAY, autype=AuType.QFQ,
                        max_count=1000, page_req_key=key)
                    if ret == futu.RET_OK:
                        break
                    if "frequent" in str(data).lower():
                        time.sleep(3)
                        continue
                    print(f"  !! {r.symbol}: {data}", file=sys.stderr)
                    data = None
                    break
                if data is None or data.empty:
                    break
                data["date"] = pd.to_datetime(data["time_key"]).dt.normalize()
                for qend in QENDS:
                    prior = data[data["date"] <= qend]
                    if prior.empty:
                        continue
                    x = prior.iloc[-1]
                    rows.append({"symbol": r.symbol, "date": qend.date(),
                                 "trade_date": x["date"].date(), "close": x["close"]})
                pages += 1
                if not key or pages >= 4:
                    break
                time.sleep(0.15)
            if i % 50 == 0:
                print(f"  {i}/{len(cons)}", flush=True)
            time.sleep(0.1)
    finally:
        safe_close(ctx)
    df = pd.DataFrame(rows)
    df.to_csv(RAW / "prices_quarter_end.csv", index=False)
    print(f"prices: {len(df)} 行, {df['symbol'].nunique()} 家公司, "
          f"{df['date'].nunique()} 个季末")
    missing = sorted(set(cons["symbol"]) - set(df["symbol"]))
    print(f"无价格: {len(missing)} {missing[:20]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
