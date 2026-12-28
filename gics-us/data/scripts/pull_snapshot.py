#!/usr/bin/env python3
"""通过富途 OpenD 拉取 US 行情快照：总市值、PE_TTM、PB、TTM 净利、股本、收盘价。

输出：data/raw/futu_snapshot.csv
用法：python3 pull_snapshot.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, "/Users/admin/.claude/skills/futuapi/scripts")
from common import create_quote_context, safe_close  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
COLS = ["code", "last_price", "issued_shares", "total_market_val", "net_asset",
        "net_profit", "pe_ttm_ratio", "pe_ratio", "pb_ratio", "earning_per_share",
        "update_time"]


def main() -> int:
    cons = pd.read_csv(RAW / "constituents.csv")
    codes = cons["futu_code"].tolist()
    ctx = create_quote_context()
    frames = []
    try:
        for i in range(0, len(codes), 100):
            batch = codes[i:i + 100]
            for attempt in range(4):
                ret, data = ctx.get_market_snapshot(batch)
                if ret == 0:
                    frames.append(data[[c for c in COLS if c in data.columns]].copy())
                    break
                print(f"batch {i} 失败: {data}，重试 {attempt + 1}", file=sys.stderr)
                time.sleep(3)
            else:
                raise RuntimeError(f"batch {i} 连续失败")
            time.sleep(0.4)
    finally:
        safe_close(ctx)
    snap = pd.concat(frames, ignore_index=True)
    snap["symbol"] = snap["code"].str.replace("US.", "", regex=False)
    snap.to_csv(RAW / "futu_snapshot.csv", index=False)
    print(f"snapshot: {len(snap)} 行")
    print(f"更新时点: {snap['update_time'].mode().iloc[0]}")
    print(f"总市值合计: {snap['total_market_val'].sum() / 1e12:.3f} 万亿美元")
    print(f"缺失: 市值 {snap['total_market_val'].isna().sum()}, "
          f"PE {snap['pe_ttm_ratio'].isna().sum()}, 净利 {snap['net_profit'].isna().sum()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
