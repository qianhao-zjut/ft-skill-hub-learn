#!/usr/bin/env python3
"""拉取 29 家房地产板块公司的 FY2025 10-K 与 2026 年 10-Q 主文档（用于公司披露 Nareit FFO 调节表解析）。

缓存位置复用 data/raw/filings_html/（与 fill_ni_from_filings.py 同一套 submissions 分页与 _html_ok 校验）。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fill_ni_from_filings as fmf  # noqa: E402
import pull_10q_inline as p10  # noqa: E402


def get_sub_uncached(s: requests.Session, cik: int) -> dict:
    f = fmf.HTML_CACHE / f"{cik}_sub_full.json.gz"
    if f.exists():
        import gzip, json
        return json.load(gzip.open(f, "rt", encoding="utf-8"))
    # get_sub 在文件不存在时会请求并写入（仅写它自己的文件名逻辑一致）
    return fmf.get_sub(s, cik)


def main() -> int:
    panel = pd.read_csv(ROOT / "data" / "company-panel.csv")
    reit = panel[panel.sector_code == 60].sort_values("mcap", ascending=False)
    s = requests.Session()
    s.headers.update({"User-Agent": p10.UA["User-Agent"] if isinstance(p10.UA, dict) else "gics-us research maomao research@example.com"})

    n_dl = 0
    for _, r in reit.iterrows():
        cik = int(r.cik)
        try:
            sub = get_sub_uncached(s, cik)
        except Exception as e:
            print(f"{r.symbol} {cik} submissions failed: {e}", flush=True)
            continue
        rec = sub["filings"]["recent"]
        rows = []
        for form, rd, acc, doc, fd in zip(rec["form"], rec["reportDate"], rec["accessionNumber"],
                                           rec["primaryDocument"], rec["filingDate"]):
            if form not in ("10-K", "10-Q") or not rd or not doc:
                continue
            want = (form == "10-K" and "2025-11-01" <= rd <= "2026-03-31") or (form == "10-Q" and "2026-03-01" <= rd <= "2026-11-15")
            if want:
                rows.append((form, rd, acc.replace("-", ""), doc, fd))
        # 同一 (form, reportDate) 只取最新 filingDate
        by_k = {}
        for x in rows:
            if x[:2] not in by_k or x[4] > by_k[x[:2]][4]:
                by_k[x[:2]] = x
        got = []
        for form, rd, acc_nodash, doc, fd in sorted(by_k.values(), key=lambda x: x[1]):
            before = (fmf.HTML_CACHE / f"{cik}_{acc_nodash}.html.gz").exists()
            try:
                t = fmf.fetch_html_gz(s, cik, acc_nodash, doc)
                got.append(f"{form}@{rd}({'cached' if before else 'new'},len={len(t)//1024}KB)")
                if not before:
                    n_dl += 1
            except Exception as e:
                got.append(f"{form}@{rd}(ERR:{e})")
        print(f"{r.symbol:5s} {cik}: " + "; ".join(got), flush=True)
        time.sleep(0.15)
    print(f"done, newly downloaded {n_dl} docs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
