#!/usr/bin/env python3
"""采集油服（GICS 101010，SLB/BKR/HAL）EV/EBITDA 所需原始数据（第 43 轮）。

缓存位置（与中游隔离，避免覆盖中游 manifest）：
- data/raw/filings_html/{cik}_{acc}.html.gz          2026-09-30 期 10-Q 主文档
- data/raw/filings_html/{cik}_sub_full.json.gz      SEC submissions（含 items）
- data/raw/oilfield_8k/                              Q3'26 / Q4'25 / Q2'26 业绩 8-K EX-99
"""
from __future__ import annotations

import gzip
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
SEC_DIR = D / "raw" / "sec"
HTML_DIR = D / "raw" / "filings_html"
OUT_DIR = D / "raw" / "oilfield_8k"
for p in (SEC_DIR, HTML_DIR, OUT_DIR):
    p.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "gics-us research maomao research@example.com"}
WINDOWS = [
    ("Q3_2026", "2026-10-01", "2026-11-25"),
    ("Q4_FY2025", "2026-01-15", "2026-03-15"),
    ("Q2_2026", "2026-07-01", "2026-08-25"),
    ("Q1_2026", "2026-04-01", "2026-05-15"),  # BKR 交叉锚：直接披露 Q1'25 Adjusted EBITDA
]
TAGS = [
    "LongTermDebtNoncurrent", "LongTermDebtCurrent", "LongTermDebt", "DebtCurrent",
    "ShortTermBorrowings", "CommercialPaper", "FinanceLeaseLiabilityCurrent",
    "FinanceLeaseLiabilityNoncurrent", "FinanceLeaseLiability",
    "CashAndCashEquivalentsAtCarryingValue", "ShortTermInvestments",
    "MinorityInterest", "RedeemableNoncontrollingInterestEquityCarryingAmount",
    "PreferredStockValue", "DepreciationDepletionAndAmortization",
    "DepreciationAmortizationAndAccretionNet", "DepreciationAndAmortization",
    "OperatingIncomeLoss",
]


def html_ok(text: str) -> bool:
    t = text.lower()
    return "</html>" in t[-3000:] and (t.count("us-gaap:") >= 30 or "ex-99" in t or "adjusted ebitda" in t)


def get_json(s: requests.Session, url: str, path: Path, refresh: bool = False):
    if path.exists() and not refresh:
        try:
            d = json.load(gzip.open(path, "rt", encoding="utf-8"))
            if d:
                return d
        except Exception:
            pass
    for a in range(4):
        r = s.get(url, timeout=60)
        if r.status_code == 404:
            return {}
        if r.status_code == 200:
            d = r.json()
            with gzip.open(path, "wt", encoding="utf-8") as fh:
                json.dump(d, fh)
            time.sleep(0.15)
            return d
        time.sleep(1.5 * (a + 1))
    return {}


def pull_8k(s: requests.Session, sub: dict, cik: int, sym: str) -> list[dict]:
    rec = sub["filings"]["recent"]
    rows = []
    items_arr = rec.get("items") or [""] * len(rec["form"])
    for win, d0, d1 in WINDOWS:
        picks = []
        for i, f in enumerate(rec["form"]):
            if f != "8-K" or not (d0 <= rec["filingDate"][i] <= d1):
                continue
            items = items_arr[i] or ""
            tup = (rec["filingDate"][i], rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i])
            if "2.02" in [x.strip() for x in items.split(",")]:
                picks.append((0, tup))
            elif "7.01" in items or "8.01" in items:
                picks.append((1, tup))
        picks.sort(key=lambda x: (x[0], x[1]))
        if picks and picks[0][0] == 0:
            use = [p[1] for p in picks if p[0] == 0][-2:]
        else:
            use = [p[1] for p in picks][-6:]
        for fd, acc, prim in use:
            idx_cache = OUT_DIR / f"{cik}_{acc}_index.json"
            if idx_cache.exists():
                idx = json.loads(idx_cache.read_text())
            else:
                r = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json", timeout=60)
                r.raise_for_status()
                idx = r.json()
                idx_cache.write_text(json.dumps(idx))
                time.sleep(0.15)
            htm = [it for it in idx["directory"]["item"]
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
                cp = OUT_DIR / f"{cik}_{acc}_{fn}.html.gz"
                if not cp.exists() or cp.stat().st_size < 10000:
                    rr = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{fn}", timeout=90)
                    if rr.status_code == 200 and html_ok(rr.text):
                        with gzip.open(cp, "wt", encoding="utf-8") as fh:
                            fh.write(rr.text)
                    time.sleep(0.15)
                if cp.exists():
                    raw = gzip.open(cp, "rt", encoding="utf-8", errors="ignore").read()
                    plain = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True).lower()
                    # 非 2.02 或正文核验：必须含 EBITDA 与对应财季语义
                    kw = {"Q3_2026": ("third-quarter", "three months ended september"),
                          "Q4_FY2025": ("fourth-quarter", "three months ended december"),
                          "Q2_2026": ("second-quarter", "three months ended june"),
                          "Q1_2026": ("first-quarter", "three months ended march")}[win]
                    # HAL 2026Q3 才首次引入 Adjusted EBITDA，其 Q4'25/Q2'26 官方季报附件本身无 EBITDA 行，
                    # 这两份仍留存缓存供核对，但不作为含 Adj EBITDA 的调节表候选（构建脚本只读 Q3'26）。
                    # Q1_2026 窗口只为 BKR 采集交叉锚。
                    if sym == "HAL" and win == "Q1_2026":
                        continue
                    if "ebitda" in plain and any(k in plain for k in kw):
                        rows.append({"symbol": sym, "cik": cik, "win": win, "filingDate": fd,
                                     "acc": acc, "filename": fn, "path": str(cp)})
    return rows


def main():
    p = pd.read_csv(D / "company-panel.csv")
    sub_df = p[p.gics_sub_industry == "Oil & Gas Equipment & Services"].sort_values("mcap", ascending=False)
    assert set(sub_df.symbol) == {"SLB", "BKR", "HAL"}
    s = requests.Session()
    s.headers.update(UA)
    all_rows = []
    for r in sub_df.itertuples():
        cik = int(r.cik)
        sub_path = HTML_DIR / f"{cik}_sub_full.json.gz"
        sub = get_json(s, f"https://data.sec.gov/submissions/CIK{cik:010d}.json", sub_path, refresh=False)
        rec = sub["filings"]["recent"]
        # 强制下载 reportDate 在 2026-09-25~2026-10-05 的 10-Q（确保 BS_DATE=2026-09-30）
        q10s = []
        for i, f in enumerate(rec["form"]):
            if f == "10-Q" and "2026-09-20" <= rec["reportDate"][i] <= "2026-10-05":
                q10s.append((rec["accessionNumber"][i].replace("-", ""), rec["primaryDocument"][i], rec["reportDate"][i]))
        for acc, prim, rd in q10s:
            hp = HTML_DIR / f"{cik}_{acc}.html.gz"
            if not hp.exists():
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{prim}"
                for a in range(4):
                    rr = s.get(url, timeout=120)
                    if rr.status_code == 200 and html_ok(rr.text) and "total assets" in rr.text.lower():
                        with gzip.open(hp, "wt", encoding="utf-8") as fh:
                            fh.write(rr.text)
                        break
                    time.sleep(2)
            print(f"{sym if False else r.symbol} 10-Q reportDate={rd} acc={acc} cached={hp.exists() and hp.stat().st_size>50000}", flush=True)
        # HAL 的 FY2025 Adjusted EBITDA 需用 2025 10-K 同公式原行重建，一并缓存（仅 HAL 触发）
        if r.symbol == "HAL":
            for i, f in enumerate(rec["form"]):
                if f == "10-K" and rec["reportDate"][i] == "2025-12-31":
                    acc = rec["accessionNumber"][i].replace("-", "")
                    hp = HTML_DIR / f"{cik}_{acc}.html.gz"
                    if not hp.exists():
                        rr = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{rec['primaryDocument'][i]}", timeout=120)
                        if rr.status_code == 200 and html_ok(rr.text) and "total assets" in rr.text.lower():
                            with gzip.open(hp, "wt", encoding="utf-8") as fh:
                                fh.write(rr.text)
                        time.sleep(0.15)
                    assert hp.exists() and hp.stat().st_size > 100000 and "</html>" in gzip.open(hp, "rt", encoding="utf-8", errors="ignore").read()[-3000:].lower(), "HAL FY2025 10-K cache missing/incomplete"
                    break
        found = []
        for tag in TAGS:
            d = get_json(s, f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json",
                         SEC_DIR / f"{cik}_{tag}.json.gz")
            units = d.get("units", {}).get("USD", []) if d else []
            if any(u.get("end", "") >= "2026-06-30" and u.get("form") in ("10-Q", "10-K") for u in units):
                found.append(tag)
        all_rows.extend(pull_8k(s, sub, cik, r.symbol))
        print(f"{r.symbol:4s} CIK={cik} found_tags({len(found)})={','.join(found)}", flush=True)
    merged = pd.concat([pd.read_csv(OUT_DIR / "manifest.csv"), pd.DataFrame(all_rows)], ignore_index=True) if (OUT_DIR / "manifest.csv").exists() else pd.DataFrame(all_rows)
    merged["path"] = merged["path"].map(lambda x: str(Path(x).resolve()))
    merged = merged.drop_duplicates(subset=["path"]).sort_values(["symbol", "win"]).reset_index(drop=True)
    merged.to_csv(OUT_DIR / "manifest.csv", index=False)
    print(f"manifest rows={len(merged)}")


if __name__ == "__main__":
    main()
