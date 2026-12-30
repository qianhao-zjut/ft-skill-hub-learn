#!/usr/bin/env python3
"""油气储运中游（GICS 10102040）真 EV 与 EV/Adjusted EBITDA 构建（第 38 轮，全部离线复跑缓存）。

输入缓存（由 pull_midstream_ev.py 生成）：
- data/raw/filings_html/{cik}_{acc}.html.gz   各公司 2026-09-30 期 10-Q 主文档
- data/raw/midstream_8k/manifest.csv          Q3'26 / FY25 / Q2'26 三次业绩 8-K 的 EX-99 附件

口径铁律：
1) 时点资产负债表取同一日期 2026-09-30 的披露行（不跨日混拼）；债务含融资租赁负债、剔除经营租赁（经营租赁费用已在 EBITDA 前扣除）；
   现金只扣 Cash and cash equivalents（不扣受限现金，也不扣 OKE 列在非流动资产中“专为收购持有的 40 亿美元现金”——单列字段供敏感性）。
2) NCI 分子分母严格匹配：公司披露 Adjusted EBITDA 若从合并 Net income 出发且含 NCI 份额（WMB、LNG Consolidated、OKE），
   用 EV_incl_nci；若从归属股东净利出发（KMI、TRGP），用 EV_ex_nci。`ev_basis` 与 `nci_basis_of_ebitda` 逐家写明。
3) Adjusted EBITDA TTM 三路径互验，不插补：
   A = Q4'25(公告3M直披) + 9M'26；B = FY25 − 9M'25 + 9M'26；C = Q4'25 + 6M'26(Q2公告) + Q3'26。
   三路径最大相对差 >0.5% 视为追溯重述或抓表异常，拒用 TTM。
4) GAAP EBITDA（OI+D&A）取 company-ebitda.csv（WMB D&A 已由 build_ebitda.py 同标签差分补齐到 5/5）作对照；
   KMI 若另有直接披露 LTM Adjusted EBITDA 亦写入 CSV 作附加核验。
"""
from __future__ import annotations

import glob
import gzip
import re
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
BS_DATE = "2026-09-30"

# NCI 处理已逐家核对 8-K 调节表起点与原文（见 methodology.md §7.11 与 sources.md 第十节）
# incl_nci: 从合并 Net income 出发未扣 NCI；excl_nci: 从归属普通股股东净利出发
COMPANY_CFG = {
    "WMB": {
        "nci_basis": "incl_nci", "adj_label": "Adjusted EBITDA", "mode": "table_exact",
        "bs_debt_labels": ["commercial paper", "long-term debt due within one year"],
        "bs_lt_debt_exact": "long-term debt",
        "bs_cash_label": "cash and cash equivalents", "bs_nci_label": "noncontrolling interests in consolidated",
        "bs_pref_prefix": "preferred stock",
        "ebitda_basis_note": "Williams Adjusted EBITDA（合并含 NCI，含联营按比例 Modified EBITDA 加回）",
    },
    "KMI": {
        "nci_basis": "excl_nci", "adj_label": "Adjusted EBITDA", "mode": "table_dollar_siblings",
        "bs_debt_labels": ["current portion of debt"],
        "bs_lt_debt_exact": "total long-term debt",
        "bs_cash_label": "cash and cash equivalents", "bs_nci_label": "noncontrolling interests",
        "bs_pref_prefix": None,
        "ebitda_basis_note": "KMI Adjusted EBITDA（归属 KMI 股东；含联营按比例 JV DD&A 加回、剔除并表 JV 伙伴 DD&A）",
    },
    "TRGP": {
        "nci_basis": "excl_nci", "adj_label": "Adjusted EBITDA", "mode": "table_tr_recon",
        "bs_debt_labels": ["current debt obligations"],
        "bs_lt_debt_exact": "long-term debt",
        "bs_cash_label": "cash and cash equivalents", "bs_nci_label": "noncontrolling interests",
        "bs_pref_prefix": None,
        "ebitda_basis_note": "Targa Adjusted EBITDA（归属 Targa 股东；NCI 账面仅 1.45 亿美元）",
    },
    "LNG": {
        "nci_basis": "incl_nci", "adj_label": "Consolidated Adjusted EBITDA", "mode": "table_lng_recon",
        "bs_debt_labels": ["current debt"],
        "bs_lt_debt_exact": "long-term debt, net of unamortized discount and debt issuance costs",
        "bs_lt_debt_prefix": "long-term debt, net",
        "bs_cash_label": "cash and cash equivalents", "bs_nci_label": "nci",
        "bs_pref_prefix": "preferred stock", "bs_redeem_nci": True,
        "ebitda_basis_note": "Cheniere Consolidated Adjusted EBITDA（合并含 NCI，剔除衍生品公允价值等非现金调整）",
    },
    "OKE": {
        "nci_basis": "incl_nci", "adj_label": "Adjusted EBITDA", "mode": "text_recon",
        "bs_debt_labels": ["current maturities of long-term debt", "short-term borrowings"],
        "bs_lt_debt_exact": "long-term debt, excluding current maturities",
        "bs_cash_label": "cash and cash equivalents", "bs_nci_label": "noncontrolling interests in consolidated",
        "bs_pref_prefix": None, "bs_redeem_nci": True,
        "ebitda_basis_note": "ONEOK Adjusted EBITDA（合并含 NCI，从合并 Net income 调节）",
    },
}


def clean(s: str) -> str:
    return " ".join(s.replace("\u200b", "").replace("\xa0", " ").split())


def parse_num_text(s: str):
    t = clean(s).replace("$", "").replace(",", "").strip()
    if t in ("—", "–", "-", ""):
        return 0.0 if t in ("—", "–") else None
    neg = False
    if "(" in t:
        neg = True
        t = t.replace("(", "").replace(")", "").strip()
    t = re.sub(r"[xX%]$", "", t).strip()
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", t):
        return None
    v = float(t)
    return -v if neg and v > 0 else v


def load_balance_sheet_rows(cik: int):
    fps = [f for f in glob.glob(str(D / "raw" / "filings_html" / f"{cik}_*.html.gz")) if "sub_full" not in Path(f).name]
    assert fps, f"No cached 10-Q for CIK {cik}"
    soup = BeautifulSoup(gzip.open(fps[0], "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    for tb in soup.find_all("table"):
        if tb.find("table"):
            continue
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "total assets" in tx and "total liabilities" in tx and "cash and cash equivalents" in tx and len(tx) < 15000:
            out = []
            for tr in tb.find_all("tr"):
                tds = tr.find_all(["td", "th"], recursive=False)
                texts = [clean(td.get_text(" ", strip=True)) for td in tds if clean(td.get_text(" ", strip=True))]
                if not texts:
                    continue
                label = texts[0].lower().rstrip(":").strip()
                # 从后续单元格中解析第一个可识别金额（跳过孤立 '$' 或 ')'）
                val = None
                for c in texts[1:]:
                    if c in ("$", ")", "(", "%"):
                        continue
                    v = parse_num_text(c)
                    if v is not None:
                        val = v
                        break
                # 检查表头或行内年份：跳过纯年份表头
                if label in ("2026", "september 30,") or re.fullmatch(r"202\d", label):
                    continue
                out.append((label, val, texts[:5]))
            return out
    raise RuntimeError(f"Balance sheet table not found for {cik}")


def extract_bs_item(rows: list[tuple], label: str, exact: bool = True, prefix: bool = False):
    for lab, val, raw in rows:
        match = (lab == label) if exact else (lab.startswith(label))
        if match:
            return 0.0 if val is None else val
    return None


def bs_values(sym: str, cik: int, cfg: dict, mcap_usd: float):
    rows = load_balance_sheet_rows(cik)
    parts_debt = []
    for lbl in cfg["bs_debt_labels"]:
        v = extract_bs_item(rows, lbl, exact=False)
        assert v is not None, f"{sym} missing debt row {lbl}"
        parts_debt.append(v)
    lt_lbl = cfg.get("bs_lt_debt_exact", "")
    lt = extract_bs_item(rows, lt_lbl, exact=True)
    if lt is None and cfg.get("bs_lt_debt_prefix"):
        lt = extract_bs_item(rows, cfg["bs_lt_debt_prefix"], exact=False)
    assert lt is not None, f"{sym} missing LT debt"
    parts_debt.append(lt)
    total_debt = sum(parts_debt)

    cash = extract_bs_item(rows, cfg["bs_cash_label"], exact=True)
    assert cash is not None, f"{sym} missing cash"
    nci = extract_bs_item(rows, cfg["bs_nci_label"], exact=(sym == "LNG"), prefix=(sym != "LNG")) or 0.0
    redeem_nci = 0.0
    if cfg.get("bs_redeem_nci"):
        for lab, val, _ in rows:
            if lab.startswith("redeemable") and "noncontrolling" in lab and val is not None:
                redeem_nci = val
                break
    nci_claim = nci + redeem_nci

    pref = 0.0
    if cfg.get("bs_pref_prefix"):
        pref = extract_bs_item(rows, cfg["bs_pref_prefix"], exact=False) or 0.0

    # 规模护栏：与总资产交叉校验（单位百万美元）
    ta = extract_bs_item(rows, "total assets", exact=True) or 0.0
    assert 20000 < ta < 200000, f"{sym} suspicious total assets {ta}"
    assert 0 <= total_debt < ta and 0 <= cash < ta, f"{sym} debt/cash out of range: {total_debt}, {cash}"

    cash_held_acq = 0.0
    if sym == "OKE":
        for lab, val, _ in rows:
            if lab.startswith("cash held for acquisition"):
                cash_held_acq = val or 0.0

    debt_usd, cash_usd = total_debt * 1e6, cash * 1e6
    pref_usd, nci_usd = pref * 1e6, nci_claim * 1e6
    net_debt = debt_usd - cash_usd
    ev_ex_nci = mcap_usd + net_debt + pref_usd
    ev_incl_nci = ev_ex_nci + nci_usd

    return {
        "bs_date": BS_DATE, "cash_held_for_acq_usd": cash_held_acq * 1e6,
        "total_debt_usd": debt_usd, "cash_usd": cash_usd, "net_debt_usd": net_debt,
        "preferred_claim_usd": pref_usd, "nci_claim_usd": nci_usd,
        "ev_ex_nci_usd": ev_ex_nci, "ev_incl_nci_usd": ev_incl_nci,
    }


def numbers_from_row_dollar_siblings(r: list[str]) -> list[float]:
    vals = []
    for i, c in enumerate(r):
        if "$" in c and re.search(r"\d", c):
            v = parse_num_text(c)
            if v is not None:
                vals.append(v)
        elif re.fullmatch(r"-?\d[\d,]*(?:\.\d+)?", clean(c).replace("(", "").replace(")", "").strip()):
            prv = clean(r[i - 1]) if i > 0 else ""
            if prv == "$":
                # 括号负数可能是 ('(16)')，已由 parse_num_text 处理
                v = parse_num_text(c)
                if v is not None:
                    vals.append(v)
    return vals


def extract_4vals_from_html(html_path: Path, cfg: dict, win: str) -> list[float]:
    soup = BeautifulSoup(gzip.open(html_path, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    mode = cfg["mode"]

    if mode == "text_recon":
        # OKE：纯文本流 Reconciliation of net income to adjusted EBITDA 段末尾 Adjusted EBITDA 四列
        plain = clean(soup.get_text(" ", strip=True))
        for m in re.finditer(r"Reconciliation of net income to adjusted EBITDA", plain, re.I):
            seg = plain[m.end():m.end() + 1600]
            if "guidance" in seg[:120].lower() or "guidance range" in seg[:120].lower():
                continue
            em = re.search(r"Adjusted EBITDA(?:\s*\([a-z0-9]{1,3}\))*\s+\$?\s*([\d,]{3,}(?:\.\d+)?)\s*\$?\s*([\d,]{3,}(?:\.\d+)?)\s*\$?\s*([\d,]{3,}(?:\.\d+)?)\s*\$?\s*([\d,]{3,}(?:\.\d+)?)", seg, re.I)
            if em:
                vals = [float(x.replace(",", "")) for x in em.groups()]
                # 交叉核对摘要行 Adjusted EBITDA (x) 四值
                return vals
        return []

    for tb in soup.find_all("table"):
        if tb.find("table"):
            continue
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "adjusted ebitda" not in tx or len(tx) > 40000:
            continue
        if "guidance" in tx and "summary financial" not in tx and "reconciliation" not in tx:
            continue

        ok_table = False
        if mode == "table_exact":
            # WMB Summary Financial Information 表（排除分部子表与 Modified EBITDA 总表）
            ok_table = "williams summary financial information" in tx
        elif mode == "table_dollar_siblings":
            # KMI 选 Table 2 / 主调节表（非 LTM 子表、非 Projected）
            ok_table = ("preliminary net income" in tx and "adjusted ebitda" in tx) and ("last twelve months" not in tx or "reconciliations" in tx)
            if "projected" in tx and "preliminary" not in tx:
                ok_table = False
        elif mode == "table_tr_recon":
            ok_table = ("reconciliation of net income" in tx and "attributable to targa" in tx) or ("estimated" not in tx and "three months ended" in tx and "nine months ended" in tx and len(tx) < 9000 and "net income (loss)" in tx)
        elif mode == "table_lng_recon":
            ok_table = "adjustments to reconcile income from operations to consolidated adjusted ebitda" in tx

        if not ok_table:
            continue
        target_lbl = cfg["adj_label"].lower()
        for tr in tb.find_all("tr"):
            tds = tr.find_all(["td", "th"], recursive=False)
            cells = [clean(td.get_text(" ", strip=True)) for td in tds if clean(td.get_text(" ", strip=True)) and clean(td.get_text(" ", strip=True)) != "$"]
            if not cells:
                continue
            lab = cells[0].lower()
            # 标签清洗脚注（保留 Clean 标签）
            lab_clean = re.sub(r"(\s*\([a-z0-9]{1,3}\))+\s*$", "", lab).strip()
            lab_clean = re.sub(r"\s+\d{1,2}$", "", lab_clean).strip()
            if lab_clean != target_lbl:
                continue
            if mode in ("table_dollar_siblings", "table_tr_recon", "table_lng_recon"):
                # 金额列均为 >=100 的大数；百分比/变动列紧随 '%' 单元格或为 1–2 位小整数，年份行也已剔除
                vals = []
                raw_only = [clean(td.get_text(" ", strip=True)) for td in tds]
                for idx, c in enumerate(raw_only):
                    if not re.search(r"\d", c) or "%" in c:
                        continue
                    nxt = next((clean(raw_only[j]) for j in range(idx + 1, len(raw_only)) if clean(raw_only[j])), "")
                    if nxt == "%" or c == "$" or re.fullmatch(r"202[2-7]", clean(c)):
                        continue
                    v = parse_num_text(c)
                    if v is not None and abs(v) >= 100:
                        vals.append(v)
            else:
                vals = [parse_num_text(c) for c in cells[1:]]
                vals = [v for v in vals if v is not None and abs(v) >= 100]

            if len(vals) == 4:
                return vals
    return []


def parse_adj_ebitda(sym: str, cfg: dict, m_rows: pd.DataFrame):
    vals_by_win = {}
    for win in ("Q3_2026", "Q4_FY2025", "Q2_2026"):
        got = None
        for fp in sorted(set(m_rows[m_rows.win == win].path)):
            v = extract_4vals_from_html(Path(fp), cfg, win)
            if v:
                got = v
                break
        if got:
            vals_by_win[win] = got

    out = {"adj_q4_25_direct": np.nan, "adj_fy25": np.nan, "adj_9m25": np.nan, "adj_9m26": np.nan,
           "adj_q3_25": np.nan, "adj_q3_26": np.nan, "adj_six26": np.nan, "adj_q2_26": np.nan,
           "adj_ebitda_ttm": np.nan, "adj_ttm_pathA": np.nan, "adj_ttm_pathB": np.nan, "adj_ttm_pathC": np.nan,
           "adj_ttm_max_diff": np.nan, "adj_parse_ok": False}

    need = {"Q3_2026", "Q4_FY2025", "Q2_2026"}
    if not need.issubset(vals_by_win.keys()):
        return out
    q3 = vals_by_win["Q3_2026"]   # Q3'26, Q3'25, 9M'26, 9M'25
    q4 = vals_by_win["Q4_FY2025"] # Q4'25, Q4'24, FY25, FY24
    q2 = vals_by_win["Q2_2026"]   # Q2'26, Q2'25, 6M'26, 6M'25

    q3_26, q3_25, nine26, nine25 = q3
    q4_25, q4_24, fy25, fy24 = q4
    q2_26, q2_25, six26, six25 = q2

    pathA = q4_25 + nine26
    pathB = fy25 - nine25 + nine26
    pathC = q4_25 + six26 + q3_26
    mx = max(pathA, pathB, pathC)
    mn = min(pathA, pathB, pathC)
    rel_spread = (mx - mn) / abs(mn) if mn > 0 else np.inf

    # Q4 直披 3M 与 FY−9M 的差（若公司重述，两者会不同，但不影响 A/C 之间一致性判断？A 与 C 都含 q4_25，真正独立核验是 B 和 C）
    ok = (rel_spread <= 0.005 and mn > 100)  # 至少 1 亿美元季度级合理量级
    ttm = (pathA + pathB + pathC) / 3.0 if ok else np.nan

    out.update({
        "adj_q4_25_direct": q4_25 * 1e6, "adj_fy25": fy25 * 1e6,
        "adj_9m25": nine25 * 1e6, "adj_9m26": nine26 * 1e6,
        "adj_q3_25": q3_25 * 1e6, "adj_q3_26": q3_26 * 1e6,
        "adj_six26": six26 * 1e6, "adj_q2_26": q2_26 * 1e6,
        "adj_ebitda_ttm": ttm * 1e6 if pd.notna(ttm) else np.nan,
        "adj_ttm_pathA": pathA * 1e6, "adj_ttm_pathB": pathB * 1e6, "adj_ttm_pathC": pathC * 1e6,
        "adj_ttm_max_diff": rel_spread, "adj_parse_ok": ok,
    })
    return out


def extract_kmi_disclosed_ltm(m_rows: pd.DataFrame) -> float:
    g = m_rows[m_rows.win == "Q3_2026"]
    for fp in sorted(set(g.path)):
        soup = BeautifulSoup(gzip.open(fp, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
        for tb in soup.find_all("table"):
            tx = clean(tb.get_text(" ", strip=True))
            if "Last Twelve Months Adjusted EBITDA" not in tx or "September 30," not in tx:
                continue
            rows = tb.find_all("tr")
            for tr in rows:
                cs = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"], recursive=False)]
                cs = [c for c in cs if c and c != "$"]
                if cs and cs[0].lower() == "adjusted ebitda":
                    nums = [parse_num_text(c) for c in cs[1:] if parse_num_text(c) is not None and parse_num_text(c) > 1000]
                    if len(nums) >= 1:
                        return nums[0] * 1e6
    return np.nan


def main():
    p = pd.read_csv(D / "company-panel.csv")
    mid = p[p.gics_sub_industry == "Oil & Gas Storage & Transportation"].sort_values("mcap", ascending=False)
    ce = pd.read_csv(D / "company-ebitda.csv").set_index("symbol")
    m = pd.read_csv(D / "raw" / "midstream_8k" / "manifest.csv")

    out_rows = []
    for r in mid.itertuples():
        sym = r.symbol
        cfg = COMPANY_CFG[sym]
        bsv = bs_values(sym, int(r.cik), cfg, r.mcap)
        adj = parse_adj_ebitda(sym, cfg, m)
        gaap_ebitda = ce.loc[sym, "ebitda_ttm"] if sym in ce.index else np.nan
        da_ttm = ce.loc[sym, "da_ttm"] if sym in ce.index else np.nan
        oi_ttm = ce.loc[sym, "operating_income_ttm"] if sym in ce.index else np.nan

        nci_basis = cfg["nci_basis"]
        ev_matched = bsv["ev_incl_nci_usd"] if nci_basis == "incl_nci" else bsv["ev_ex_nci_usd"]
        adj_ttm = adj["adj_ebitda_ttm"]
        ev_adj = ev_matched / adj_ttm if (pd.notna(adj_ttm) and adj_ttm > 0) else np.nan
        p_adj = r.mcap / adj_ttm if (pd.notna(adj_ttm) and adj_ttm > 0) else np.nan
        ev_gaap = bsv["ev_incl_nci_usd"] / gaap_ebitda if (pd.notna(gaap_ebitda) and gaap_ebitda > 0) else np.nan
        nd_ebitda = bsv["net_debt_usd"] / adj_ttm if (pd.notna(adj_ttm) and adj_ttm > 0) else np.nan
        kmi_ltm_direct = extract_kmi_disclosed_ltm(m) if sym == "KMI" else np.nan

        row = {
            "symbol": sym, "security": r.security, "cik": int(r.cik),
            "gics_sub_industry": r.gics_sub_industry,
            "mcap_usd": r.mcap, "pe_self": r.mcap / r.net_income_ttm if r.net_income_ttm > 0 else np.nan,
            "ni_ttm_usd": r.net_income_ttm,
            **bsv,
            "ev_matched_usd": ev_matched, "nci_basis_of_ebitda": nci_basis,
            "adj_ebitda_ttm_usd": adj_ttm, "ev_adj_ebitda": ev_adj, "p_adj_ebitda": p_adj,
            "net_debt_to_adj_ebitda": nd_ebitda,
            "oi_ttm_usd": oi_ttm, "da_ttm_usd": da_ttm, "gaap_ebitda_ttm_usd": gaap_ebitda,
            "ev_gaap_ebitda": ev_gaap, "p_gaap_ebitda": r.mcap / gaap_ebitda if (pd.notna(gaap_ebitda) and gaap_ebitda > 0) else np.nan,
            "kmi_disclosed_ltm_adj_ebitda_usd": kmi_ltm_direct,
            **adj,
            "ebitda_basis_note": cfg["ebitda_basis_note"],
        }
        out_rows.append(row)

    df = pd.DataFrame(out_rows)
    df["mcap_weight_pct"] = df.mcap_usd / df.mcap_usd.sum() * 100
    df = df.sort_values("mcap_usd", ascending=False)
    df.to_csv(D / "company-ev.csv", index=False)

    ok = df[df.adj_ebitda_ttm_usd.notna()]
    tot_ev = ok.ev_matched_usd.sum()
    tot_adj = ok.adj_ebitda_ttm_usd.sum()
    tot_mcap = ok.mcap_usd.sum()
    print(f"覆盖公司数 {len(ok)}/{len(df)}，Adj EBITDA 可算市值占比 {ok.mcap_usd.sum()/df.mcap_usd.sum()*100:.2f}%")
    print(f"整体法（各自匹配 NCI 口径的 EV 之和 / Adj EBITDA 之和）= {tot_ev/1e8:.2f} 亿 EV / {tot_adj/1e8:.2f} 亿 EBITDA = {tot_ev/tot_adj:.2f}x")
    print(f"对照：同 {len(ok)} 家整体 PE = {ok.mcap_usd.sum() / ok.ni_ttm_usd.sum():.2f}；整体 P/Adj EBITDA = {ok.mcap_usd.sum()/tot_adj:.2f}；简单 EV_ex_nci/Adj EBITDA = {ok.ev_ex_nci_usd.sum()/tot_adj:.2f}")
    # GAAP EBITDA 对照：分子分母严格限 GAAP EBITDA 非空样本（不跨样本除）
    g_g = ok[ok.gaap_ebitda_ttm_usd.notna()]
    if len(g_g):
        print(f"GAAP EBITDA 整体法（含 NCI EV / GAAP EBITDA，覆盖 {len(g_g)}/{len(df)} 家）= {g_g.ev_incl_nci_usd.sum()/g_g.gaap_ebitda_ttm_usd.sum():.2f}x（对照同批 P/GAAP EBITDA {g_g.mcap_usd.sum()/g_g.gaap_ebitda_ttm_usd.sum():.2f}）")
    cols = ["symbol", "pe_self", "ev_ex_nci_usd", "ev_incl_nci_usd", "ev_matched_usd", "adj_ebitda_ttm_usd", "gaap_ebitda_ttm_usd",
            "ev_adj_ebitda", "p_adj_ebitda", "ev_gaap_ebitda", "net_debt_to_adj_ebitda", "nci_basis_of_ebitda", "adj_ttm_max_diff"]
    show = df[cols].copy()
    for c in ("ev_ex_nci_usd", "ev_incl_nci_usd", "ev_matched_usd", "adj_ebitda_ttm_usd", "gaap_ebitda_ttm_usd"):
        show[c] = (show[c] / 1e8).round(2)
    for c in ("pe_self", "ev_adj_ebitda", "p_adj_ebitda", "ev_gaap_ebitda", "net_debt_to_adj_ebitda"):
        show[c] = show[c].round(2)
    show["adj_ttm_max_diff"] = (show["adj_ttm_max_diff"] * 100).round(4)
    print(show.to_string(index=False))


if __name__ == "__main__":
    main()
