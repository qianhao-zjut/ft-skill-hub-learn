#!/usr/bin/env python3
"""采集油气储运中游（Oil & Gas Storage & Transportation，GICS 10102040）EV/EBITDA 所需原始数据。

缓存到仓库既有目录（离线 build 可复跑）：
- data/raw/sec/{cik}_{tag}.json.gz          SEC companyconcept（债务、租赁、现金、NCI、优先股、D&A、OI）
- data/raw/filings_html/{cik}_sub_full.json.gz  SEC submissions
- data/raw/filings_html/{cik}_{acc}.html.gz     最新一份覆盖共同资产负债表日的 10-Q 主文档
"""
from __future__ import annotations

import gzip
import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
SEC_DIR = D / "raw" / "sec"
HTML_DIR = D / "raw" / "filings_html"
SEC_DIR.mkdir(parents=True, exist_ok=True)
HTML_DIR.mkdir(parents=True, exist_ok=True)
import re
from bs4 import BeautifulSoup

UA = {"User-Agent": "gics-us research maomao research@example.com"}

EBITDA_8K_WINDOWS = [
    ("Q3_2026", "2026-10-01", "2026-11-25"),
    ("Q4_FY2025", "2026-01-15", "2026-03-15"),
    ("Q2_2026", "2026-07-01", "2026-08-25"),
]


def pull_8k_ex99(s: requests.Session, rec: dict, cik: int, symbol: str) -> list[dict]:
    """拉取 Q3'26 / FY25 / Q2'26 正式季报 8-K（Item 2.02）的 EX-99 附件到 data/raw/midstream_8k/。"""
    out_dir = D / "raw" / "midstream_8k"
    out_dir.mkdir(parents=True, exist_ok=True)
    new_rows: list[dict] = []

    for win, d0, d1 in EBITDA_8K_WINDOWS:
        picks = []
        items_arr = rec.get("items") or [""] * len(rec["form"])
        for i, f in enumerate(rec["form"]):
            if f != "8-K" or not (d0 <= rec["filingDate"][i] <= d1):
                continue
            items = items_arr[i] or ""
            tup = (rec["filingDate"][i], rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i])
            if "2.02" in items.split(","):
                picks.append((0, tup))
            elif win == "Q2_2026" and ("7.01" in items.split(",") or "8.01" in items.split(",")):
                picks.append((1, tup))
        picks.sort(key=lambda x: (x[0], x[1]))
        # 优先 2.02；有 2.02 则取最晚一次，无 2.02 取该窗口候选逐一检查内容
        if picks and picks[0][0] == 0:
            use = [p[1] for p in picks if p[0] == 0][-1:]
        else:
            use = [p[1] for p in picks][-6:]
        for fd, acc, prim in use:
            idx_cache = out_dir / f"{cik}_{acc}_index.json"
            if idx_cache.exists():
                idx = json.loads(idx_cache.read_text())
            else:
                r = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json", timeout=60)
                idx = r.json()
                idx_cache.write_text(json.dumps(idx))
                time.sleep(0.12)
            items_list = idx["directory"]["item"]
            htm = [it for it in items_list
                   if it["name"].lower().endswith((".htm", ".html"))
                   and "index" not in it["name"].lower() and it["name"] != prim
                   and not re.fullmatch(r"r\d+\.htm", it["name"], re.I)]
            named = [it for it in htm if "99" in it["name"]]
            big = sorted(htm, key=lambda x: -int(x.get("size") or 0))
            cand = []
            for it in named + big:
                if it["name"] not in [c["name"] for c in cand]:
                    cand.append(it)
                if len(cand) >= 3:
                    break
            for it in cand:
                fn = it["name"]
                cp = out_dir / f"{cik}_{acc}_{fn}.html.gz"
                if cp.exists() and cp.stat().st_size > 10000:
                    pass
                else:
                    rr = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{fn}", timeout=90)
                    if rr.status_code == 200 and "</html>" in rr.text[-3000:].lower():
                        with gzip.open(cp, "wt", encoding="utf-8") as fh:
                            fh.write(rr.text)
                    time.sleep(0.12)
                if cp.exists():
                    # 非 2.02 回退候选须正文含 Adjusted EBITDA 且为对应季度报告，防收进纯并购公告
                    if win == "Q2_2026" and acc not in [p[1][1] for p in picks if p[0] == 0]:
                        raw_txt = gzip.open(cp, "rt", encoding="utf-8", errors="ignore").read()
                        txt_plain = BeautifulSoup(raw_txt, "html.parser").get_text(" ", strip=True)
                        if not ("Adjusted EBITDA" in txt_plain and ("second-quarter" in txt_plain.lower() or "three months ended june" in txt_plain.lower())):
                            continue
                    new_rows.append({"symbol": symbol, "cik": cik, "win": win, "filingDate": fd,
                                     "acc": acc, "filename": fn, "path": str(cp)})
    return new_rows

TAGS = [
    # 债务（非流动/流动/短期借款/融资租赁）
    "LongTermDebtNoncurrent", "LongTermDebtCurrent", "LongTermDebt",
    "DebtCurrent", "ShortTermBorrowings", "OtherShortTermBorrowings", "CommercialPaper",
    "FinanceLeaseLiabilityCurrent", "FinanceLeaseLiabilityNoncurrent", "FinanceLeaseLiability",
    "UnsecuredDebt", "SecuredDebt", "SeniorNotes",
    # 现金与短期投资
    "CashAndCashEquivalentsAtCarryingValue", "ShortTermInvestments",
    # 非控股权益与优先股
    "MinorityInterest", "RedeemableNoncontrollingInterestEquityCarryingAmount",
    "PreferredStockValue", "PreferredStockCarryingAmount", "PreferredStockLiquidationPreferenceValue",
    # D&A（含现金流 YTD 口径，供只报 YTD 的公司同标签差分）
    "DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
    "DepreciationAndAmortization", "DepreciationAmortizationAndOther",
    "OperatingIncomeLoss",
]


def get_json_cache(s: requests.Session, url: str, path: Path):
    if path.exists():
        try:
            d = json.load(gzip.open(path, "rt", encoding="utf-8"))
            if d:
                return d
        except Exception:
            pass
    for attempt in range(4):
        try:
            r = s.get(url, timeout=45)
            if r.status_code == 404:
                return {}
            if r.status_code == 200:
                d = r.json()
                with gzip.open(path, "wt", encoding="utf-8") as fh:
                    json.dump(d, fh)
                time.sleep(0.12)
                return d
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return {}


def main():
    p = pd.read_csv(D / "company-panel.csv")
    mid = p[p.gics_sub_industry == "Oil & Gas Storage & Transportation"].sort_values("mcap", ascending=False)
    s = requests.Session()
    s.headers.update(UA)

    all_8k_rows = []
    for r in mid.itertuples():
        cik = int(r.cik)
        sub_path = HTML_DIR / f"{cik}_sub_full.json.gz"
        sub = None
        if sub_path.exists():
            try:
                sub = json.load(gzip.open(sub_path, "rt"))
            except Exception:
                sub = None
        if sub is None or "filings" not in sub:
            sub = get_json_cache(s, f"https://data.sec.gov/submissions/CIK{cik:010d}.json", sub_path)
        rec = sub["filings"]["recent"]

        # 找最近一期 10-Q（reportDate 2026-07 ~ 2026-12，覆盖 9M26）并下载主文档 HTML
        q10 = None
        for i, f in enumerate(rec["form"]):
            if f == "10-Q" and "2026-07-01" <= rec["reportDate"][i] <= "2026-12-31":
                q10 = (rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i], rec["reportDate"][i])
                break
        ok_da = 0
        found_tags = []
        for tag in TAGS:
            d = get_json_cache(s, f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json",
                               SEC_DIR / f"{cik}_{tag}.json.gz")
            units = d.get("units", {}).get("USD", []) if d else []
            recent = [u for u in units if u.get("end", "") >= "2025-12-01" and u.get("form") in ("10-Q", "10-K")]
            if recent:
                found_tags.append(tag)
            if "Depreciation" in tag and recent:
                ok_da += 1
        html_ok = False
        if q10:
            hp = HTML_DIR / f"{cik}_{q10[0]}.html.gz"
            if hp.exists() and hp.stat().st_size > 20000:
                html_ok = True
            else:
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{q10[0]}/{q10[1]}"
                for attempt in range(4):
                    rr = s.get(url, timeout=90)
                    if rr.status_code == 200 and "</html>" in rr.text[-3000:].lower():
                        with gzip.open(hp, "wt", encoding="utf-8") as fh:
                            fh.write(rr.text)
                        html_ok = True
                        time.sleep(0.15)
                        break
                    time.sleep(1.5 * (attempt + 1))
        rec_full = rec
        if not any((x or "") for x in (rec.get("items") or [])):
            r_sub = s.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", timeout=60)
            if r_sub.status_code == 200:
                full_sub = r_sub.json()
                rec_full = full_sub["filings"]["recent"]
                # 回写含有效 items 的 submissions，后续可完全离线重跑
                with gzip.open(sub_path, "wt", encoding="utf-8") as fh:
                    json.dump(full_sub, fh)
                time.sleep(0.12)
        all_8k_rows.extend(pull_8k_ex99(s, rec_full, cik, r.symbol))
        print(f"{r.symbol:5s} CIK {cik:7d} 10-Q {q10[2] if q10 else None} html={html_ok} found_tags({len(found_tags)}): {','.join(found_tags)}", flush=True)

    man_path = D / "raw" / "midstream_8k" / "manifest.csv"
    pd.DataFrame(all_8k_rows).drop_duplicates(subset=["path"]).to_csv(man_path, index=False)
    print(f"8-K manifest rows written: {len(all_8k_rows)}")


if __name__ == "__main__":
    main()
