#!/usr/bin/env python3
"""
Fetch US AI and semiconductor concept stocks daily QFQ K-line data and save one merged Parquet.

Requires Futu OpenD running locally. Defaults:
- plates: US AI concept + US semiconductor concept
- date range: 2024-05-01 to 2026-05-31
- ktype: daily
- adjustment: forward adjusted (QFQ)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path


FUTU_SCRIPT_DIR = Path("/Users/admin/.claude/skills/futuapi/scripts")
sys.path.insert(0, str(FUTU_SCRIPT_DIR))

from common import AuType, KLType, RET_OK, check_ret, create_quote_context, is_empty, safe_close  # noqa: E402


PLATES = {
    "us_ai": ("US.LIST2136", "AI概念"),
    "us_chip": ("US.LIST20077", "半导体"),
}


def ensure_parquet_engine() -> None:
    try:
        import pyarrow  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyarrow"])


def get_plate_members(ctx, plate_key: str, plate_code: str, plate_name: str) -> list[dict[str, str]]:
    ret, data = ctx.get_plate_stock(plate_code)
    check_ret(ret, data, ctx, f"获取板块成分股 {plate_name}")
    if is_empty(data):
        return []

    members = []
    for _, row in data.iterrows():
        members.append(
            {
                "code": str(row.get("code", "")),
                "name": str(row.get("stock_name", "")),
                "source_plate_keys": plate_key,
                "source_plate_codes": plate_code,
                "source_plate_names": plate_name,
            }
        )
    return members


def merge_members(member_groups: list[list[dict[str, str]]]) -> list[dict[str, str]]:
    merged: dict[str, dict[str, str | set[str]]] = {}
    for members in member_groups:
        for member in members:
            code = member["code"]
            if not code:
                continue
            if code not in merged:
                merged[code] = {
                    "code": code,
                    "name": member["name"],
                    "source_plate_keys": set(),
                    "source_plate_codes": set(),
                    "source_plate_names": set(),
                }
            merged[code]["source_plate_keys"].add(member["source_plate_keys"])
            merged[code]["source_plate_codes"].add(member["source_plate_codes"])
            merged[code]["source_plate_names"].add(member["source_plate_names"])

    normalized = []
    for item in merged.values():
        normalized.append(
            {
                "code": str(item["code"]),
                "name": str(item["name"]),
                "source_plate_keys": ";".join(sorted(item["source_plate_keys"])),
                "source_plate_codes": ";".join(sorted(item["source_plate_codes"])),
                "source_plate_names": ";".join(sorted(item["source_plate_names"])),
            }
        )
    return sorted(normalized, key=lambda x: x["code"])


def fetch_history_daily(ctx, member: dict[str, str], start: str, end: str, retry_sleep: int):
    import pandas as pd

    all_pages = []
    page_req_key = None
    while True:
        for attempt in range(4):
            ret, data, next_page_req_key = ctx.request_history_kline(
                member["code"],
                start=start,
                end=end,
                ktype=KLType.K_DAY,
                autype=AuType.QFQ,
                max_count=1000,
                page_req_key=page_req_key,
            )
            if ret == RET_OK:
                page_req_key = next_page_req_key
                break
            message = str(data)
            if "too frequent" not in message.lower() or attempt == 3:
                raise RuntimeError(message)
            print(f"  触发限频，等待 {retry_sleep}s 后重试...")
            time.sleep(retry_sleep)
        if ret != RET_OK:
            raise RuntimeError(str(data))
        if not is_empty(data):
            all_pages.append(data)
        if page_req_key is None:
            break

    if not all_pages:
        return pd.DataFrame()

    frame = pd.concat(all_pages, ignore_index=True)
    frame["code"] = member["code"]
    frame["name"] = member["name"]
    frame["source_plate_keys"] = member["source_plate_keys"]
    frame["source_plate_codes"] = member["source_plate_codes"]
    frame["source_plate_names"] = member["source_plate_names"]
    frame["date"] = pd.to_datetime(frame["time_key"]).dt.date.astype("string")
    frame["rehab"] = "forward"
    frame["ktype"] = "1d"
    return frame


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2024-05-01")
    parser.add_argument("--end", default="2026-05-31")
    parser.add_argument(
        "--output",
        default="data/us_ai_chip_daily_qfq_202405_202605.parquet",
        help="Output Parquet path.",
    )
    parser.add_argument("--retry-sleep", type=int, default=31, help="Seconds to wait after rate limit.")
    parser.add_argument("--symbol-sleep", type=float, default=0.7, help="Seconds to wait between symbols.")
    args = parser.parse_args()

    ensure_parquet_engine()

    ctx = None
    try:
        ctx = create_quote_context()

        member_groups = []
        for plate_key, (plate_code, plate_name) in PLATES.items():
            members = get_plate_members(ctx, plate_key, plate_code, plate_name)
            print(f"{plate_name}({plate_code}) 成分股: {len(members)}")
            member_groups.append(members)

        members = merge_members(member_groups)
        print(f"去重后标的数: {len(members)}")

        import pandas as pd

        output_path = Path(args.output)
        existing_frame = pd.DataFrame()
        existing_codes = set()
        if output_path.exists():
            existing_frame = pd.read_parquet(output_path)
            if "code" in existing_frame:
                existing_codes = set(existing_frame["code"].dropna().astype(str).unique())
            print(f"发现已有输出，断点续跑跳过已完成标的: {len(existing_codes)}")

        frames = [existing_frame] if not existing_frame.empty else []
        failures = []
        for idx, member in enumerate(members, start=1):
            if member["code"] in existing_codes:
                print(f"[{idx}/{len(members)}] 跳过已完成 {member['code']} {member['name']}")
                continue
            print(f"[{idx}/{len(members)}] 获取 {member['code']} {member['name']}")
            try:
                frame = fetch_history_daily(ctx, member, args.start, args.end, args.retry_sleep)
            except Exception as exc:
                failures.append({"code": member["code"], "name": member["name"], "error": str(exc)})
                print(f"  失败: {exc}")
                continue
            if frame.empty:
                print("  无数据")
                continue
            frames.append(frame)
            print(f"  rows={len(frame)}")
            time.sleep(args.symbol_sleep)

        if not frames:
            raise RuntimeError("没有获取到任何 K 线数据")

        result = pd.concat(frames, ignore_index=True)
        if {"code", "time_key"}.issubset(result.columns):
            result = result.drop_duplicates(["code", "time_key"], keep="last")
        result = result.sort_values(["code", "time_key"]).reset_index(drop=True)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        result.to_parquet(output_path, index=False)

        manifest_path = output_path.with_suffix(".manifest.txt")
        manifest_path.write_text(
            "\n".join(
                [
                    f"output={output_path}",
                    f"start={args.start}",
                    f"end={args.end}",
                    "rehab=forward",
                    "ktype=1d",
                    f"symbols={result['code'].nunique()}",
                    f"rows={len(result)}",
                    f"failures={len(failures)}",
                    *[f"failure={item['code']} {item['name']} {item['error']}" for item in failures],
                    "",
                ]
            ),
            encoding="utf-8",
        )
        print(f"已保存: {output_path}")
        print(f"标的数: {result['code'].nunique()}, 行数: {len(result)}, 失败: {len(failures)}")
        print(f"清单: {manifest_path}")
        return 0
    finally:
        safe_close(ctx)


if __name__ == "__main__":
    raise SystemExit(main())
