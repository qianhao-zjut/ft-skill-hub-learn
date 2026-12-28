#!/usr/bin/env python3
"""拉取 S&P 500 指数与 11 个板块 SPDR ETF 的日线，计算区间涨跌。

输出：data/raw/index_etf_returns.csv
用法：python3 pull_index.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, "/Users/admin/.claude/skills/futuapi/scripts")
from common import AuType, KLType, create_quote_context, safe_close  # noqa: E402
import futu  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"

TICKERS = {
    "US..SPX": "S&P 500 指数", "US.SPY": "SPY", "US.XLK": "45 信息技术",
    "US.XLF": "40 金融", "US.XLV": "35 医疗保健", "US.XLY": "25 可选消费",
    "US.XLP": "30 必需消费", "US.XLI": "20 工业", "US.XLE": "10 能源",
    "US.XLB": "15 原材料", "US.XLU": "55 公用事业", "US.XLRE": "60 房地产",
    "US.XLC": "50 通信服务", "US.SMH": "半导体 SMH",
}


def main() -> int:
    ctx = create_quote_context()
    rows = []
    try:
        for code, label in TICKERS.items():
            ret, data, _ = ctx.request_history_kline(
                code, start="2024-12-01", end="2026-12-31", ktype=KLType.K_DAY,
                autype=AuType.QFQ, max_count=1000)
            if ret != futu.RET_OK or data.empty:
                print(f"  !! {code}: {data}")
                continue
            d = data.copy()
            d["date"] = pd.to_datetime(d["time_key"])
            d = d.sort_values("date").set_index("date")["close"]
            last = d.iloc[-1]
            out = {"code": code, "label": label, "last_date": str(d.index[-1].date()),
                   "last": last}
            for days, tag in [(21, "1m"), (63, "3m"), (252, "12m")]:
                if len(d) > days:
                    out[f"ret_{tag}"] = last / d.iloc[-days - 1] - 1
            # 年初至今
            ytd = d[d.index >= "2026-01-01"]
            if len(ytd) > 0:
                out["ret_ytd"] = last / d[d.index < "2026-01-01"].iloc[-1] - 1
            rows.append(out)
    finally:
        safe_close(ctx)
    df = pd.DataFrame(rows)
    df.to_csv(RAW / "index_etf_returns.csv", index=False)
    print(df.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
