#!/usr/bin/env python3
"""油服（GICS 101010：SLB/BKR/HAL）真 EV/Adjusted EBITDA 构建（第 43 轮，纯离线缓存复跑）。

输入（由 pull_oilfield_ev.py 采集并缓存）：
- data/raw/filings_html/{cik}_{acc}.html.gz   2026-09-30 期 10-Q，另含 HAL FY2025 10-K
- data/raw/oilfield_8k/manifest.csv           Q4'25 / Q1'26(BKR交叉锚) / Q2'26 / Q3'26 业绩 8-K EX-99

口径要点：
1) 资产负债表统一 2026-09-30；总债务为资产负债表互斥行加总（流动/短期借款 + 非流动长期债），不含经营租赁；
   现金主口径只扣非受限现金等价物（SLB 的 Short-term investments 9.30 亿美元单列敏感性，且与 SLB 10-Q 自报净债表精确核对）。
2) NCI 匹配：三家 Adjusted EBITDA 调节表均从归股东净利加回 NCI 得合并净利（即 EBITDA 含少数股东份额），统一配 EV_incl_nci。
3) Adjusted EBITDA TTM 三路径互验（阈值 0.5%）：
   - SLB：A = Q4直披+9M直披；B = FY25−9M25+9M26；C = Q4+Q1+Q2+Q3 四个直接披露单季之和。
   - BKR：Q4/Q1/Q2/Q3 调节表均只列 3M 列（Q4 表另含 12M 列），A/C = 四个跨文件直披单季之和；
     B = FY25−(Q1'25+Q2'25+Q3'25 直披)+9M26 单季和；另做 4 组跨文件重叠列一致性硬断言。
   - HAL：2026Q3 才首次披露 Adjusted EBITDA（Q4'25/Q2'26 新闻稿无此行）。
     9M26/9M25/Q2'26/Q3'26 直披自 Q3'26 新闻稿；Q1'26 = 9M26−Q2'26−Q3'26；
     FY25 Adjusted EBITDA 按 2025 10-K 原行严格依 Q3'26 官方公式重建：
       (合并净利+净利息+所得税+D&A) [即 EBITDA] + 经营性 Impairments and other charges + Other,net 中阿根廷投资减值(2,300万美元)。
4) 另算同定义未调整 EBITDA_base（合并净利+所得税+净利息+D&A）TTM 作对照：SLB 的 Adjusted EBITDA 在 TTM 内加回了约 9.13 亿美元 charges & credits。
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
BS_DATE = "2026-09-30"


def clean(s: str) -> str:
    return " ".join(str(s).replace("\u200b", "").replace("\xa0", " ").split())


def parse_num(s: str):
    t = clean(s).replace("$", "").replace(",", "").replace(" ", "").strip()
    if t in ("—", "–"):
        return 0.0
    if t in ("", "-"):
        return None
    neg = "(" in t and ")" in t
    t = t.replace("(", "").replace(")", "")
    if t.endswith("%"):
        t = t[:-1]
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", t):
        return None
    v = float(t)
    return -v if neg else v


def tr_cells(tr) -> list[str]:
    return [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"], recursive=False)]


def row_values(tr) -> list[float]:
    """从 <tr> 提取金额序列：跳过 $、%邻接单元格、年份列，合并跨 td 的括号负数。"""
    raw = tr_cells(tr)
    if not raw:
        return []
    # 找首个非纯数字标签单元格的位置
    lab_idx = 0
    for i, c in enumerate(raw):
        if re.search(r"[A-Za-z]", c) and clean(c) not in ("$",):
            lab_idx = i
            break
    vals = []
    rest = raw[lab_idx + 1:]
    # 合并 "( 1,230 )" 跨格与 "(1,230" 后跟 ")" 的情况
    merged = []
    i = 0
    while i < len(rest):
        c = rest[i]
        if c == "(":
            buf = "("
            i += 1
            while i < len(rest) and ")" not in rest[i]:
                buf += " " + rest[i]
                i += 1
            if i < len(rest):
                buf += " " + rest[i]
            merged.append((buf, i, rest))
            i += 1
            continue
        if c.startswith("(") and not c.endswith(")"):
            buf = c
            i += 1
            while i < len(rest) and ")" not in rest[i]:
                buf += " " + rest[i]
                i += 1
            if i < len(rest):
                buf += " " + rest[i]
            merged.append((buf, i, rest))
            i += 1
            continue
        merged.append((c, i, rest))
        i += 1
    for item, idx, arr in merged:
        nxt = arr[idx + 1].strip() if idx + 1 < len(arr) else ""
        prv = arr[idx - 1].strip() if idx > 0 else ""
        if "%" in item or "%" in nxt or "bps" in item.lower() or "n/m" in item.lower():
            continue
        if re.fullmatch(r"20[12]\d", clean(item)):
            continue
        v = parse_num(item)
        if v is not None:
            vals.append(v)
    return vals


def find_row(tb, pred):
    for tr in tb.find_all("tr"):
        cs = tr_cells(tr)
        if cs and pred(clean(cs[0]).lower()):
            return tr, cs[0]
    return None, None


def load_tables(html_path: Path) -> list:
    soup = BeautifulSoup(gzip.open(html_path, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    return [tb for tb in soup.find_all("table") if not tb.find("table")]


def find_10q_path(cik: int) -> Path:
    import glob as _glob
    files = sorted(_glob.glob(str(D / "raw" / "filings_html" / f"{cik}_*.html.gz")))
    cand = []
    for f in files:
        if "sub_full" in f:
            continue
        if cik == 45012 and "000015" in f:  # HAL 2025 10-K 单独使用
            continue
        txt = gzip.open(f, "rt", encoding="utf-8", errors="ignore").read().lower()
        if "september 30" in txt or "sept. 30" in txt:
            cand.append((Path(f).stat().st_mtime, Path(f)))
    assert cand, f"10-Q cache missing for {cik}"
    # 通过 manifest 外的明确 accession 优先匹配
    known_acc = {87347: "000119312526435577", 1701605: "000170160526000035", 45012: "000004501226000074"}[cik]
    exact = [p for _, p in cand if known_acc in p.name]
    assert exact, f"known 10-Q acc {known_acc} not cached for {cik}"
    return exact[0]


def parse_bs(cik: int) -> dict:
    tables = load_tables(find_10q_path(cik))
    bs = None
    for tb in tables:
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "current assets" in tx and "liabilities" in tx and len(tx) < 12000 and "noncontrolling" in tx:
            if "cash" in tx and ("long-term debt" in tx or "long-term debt" in tx):
                bs = tb
                break
    assert bs is not None, f"BS table not found {cik}"
    rows = []
    for tr in bs.find_all("tr"):
        cs = tr_cells(tr)
        # 标签取首个含字母的单元格（SLB 的 Total Assets 行标签可能首格为空）
        lab_cells = [c for c in cs if re.search(r"[A-Za-z]", c) and c not in ("$",) and "Stated" not in c and "Millions" not in c and "September" not in c]
        if not lab_cells:
            continue
        lab = clean(lab_cells[0]).lower().rstrip(":")
        vals = row_values(tr)
        rows.append((lab, vals[0] if vals else None))

    def get(prefix_or_exact: str, prefix=False):
        for lab, v in rows:
            if (lab.startswith(prefix_or_exact) if prefix else lab == prefix_or_exact):
                assert v is not None, f"{cik} null row {lab}"
                return v
        return None

    if cik == 87347:
        cur_d = get("short-term borrowings and current portion of long-term debt")
        lt_d = get("long-term debt")
        cash = get("cash")
        sti = get("short-term investments")
        nci = get("noncontrolling interests")
        assert None not in (cur_d, lt_d, cash, sti, nci), (cur_d, lt_d, cash, sti, nci)
        # SLB 10-Q Components of Liquidity 官方净债表交叉核验
        liq_net_debt = None
        for tb in tables:
            if "components of liquidity" in clean(tb.get_text(" ", strip=True)).lower():
                tr, _ = find_row(tb, lambda l: l.startswith("net debt"))
                if tr is not None:
                    liq_net_debt = abs(row_values(tr)[0])
                    break
        official_nd = cur_d + lt_d - cash - sti
        assert liq_net_debt is not None and abs(liq_net_debt - official_nd) < 0.01, (liq_net_debt, official_nd)
        debt, cash_only, sti_m = cur_d + lt_d, cash, sti
    elif cik == 1701605:
        cur_d = get("short-term debt")
        lt_d = get("long-term debt")
        cash = get("cash and cash equivalents")
        sti = 0.0
        nci = get("noncontrolling interests")
        assert None not in (cur_d, lt_d, cash, nci)
        debt = cur_d + lt_d
        # Note 10 债务附注 Total debt 行交叉核对（18,264 百万）
        note_total = None
        for tb in tables:
            t = clean(tb.get_text(" ", strip=True)).lower()
            if "2026 term loans" in t and "total long-term debt" in t:
                tr, _ = find_row(tb, lambda l: l.startswith("total debt"))
                note_total = row_values(tr)[0]
        assert note_total is not None and abs(note_total - debt) < 0.01, (note_total, debt)
        official_nd = None
        cash_only = cash
    else:  # HAL
        cur_d = get("current maturities of long-term debt")
        lt_d = get("long-term debt")
        cash = get("cash and equivalents")
        sti = 0.0
        nci = get("noncontrolling interest in consolidated", prefix=True)
        assert None not in (cur_d, lt_d, cash, nci)
        debt = cur_d + lt_d
        official_nd = None
        cash_only = cash

    # 债务规模护栏（百万美元）与 10-Q 期间确认
    assert 5000 < debt < 30000 and 1000 < cash_only < 10000 and 0 < nci < 2000
    return {
        "bs_date": BS_DATE,
        "total_debt_usd": debt * 1e6, "cash_usd": cash_only * 1e6,
        "short_term_invest_usd": sti * 1e6,
        "net_debt_usd": (debt - cash_only) * 1e6,
        "slb_official_net_debt_usd": official_nd * 1e6 if official_nd is not None else np.nan,
        "preferred_claim_usd": 0.0, "nci_claim_usd": nci * 1e6,
    }


def load_8k_map() -> dict:
    m = pd.read_csv(D / "raw" / "oilfield_8k" / "manifest.csv")
    out = {}
    for (sym, win), g in m.groupby(["symbol", "win"]):
        # 同一窗口如有多份只保留一份（本仓库每个 symbol+win 恰一份候选）
        paths = sorted(set(g.path))
        assert len(paths) == 1, (sym, win, paths)
        out[(sym, win)] = Path(paths[0])
    return out


def recon_table(tables, sym: str, mode: str):
    """定位非 GAAP 调节主表（含税前/净利、D&A 和 Adjusted EBITDA 行）。"""
    for tb in tables:
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "depreciation" not in tx or "adjusted ebitda" not in tx:
            continue
        if sym == "SLB":
            tr, _ = find_row(tb, lambda l: l == "adjusted ebitda")
            has_base = find_row(tb, lambda l: l == "income before taxes")[0] is not None
        else:
            tr, _ = find_row(tb, lambda l: l.startswith("adjusted ebitda"))
            has_base = find_row(tb, lambda l: "net income" in l and "attributable" in l)[0] is not None
        if tr is None or not has_base:
            continue
        vals = row_values(tr)
        if mode == "slb_3m" and len(vals) == 3:
            return tb, vals
        if mode == "slb_9m" and len(vals) == 2 and vals[0] < 10000:
            # 进一步用表头含 Nine Months 或值与 nine 交叉确认
            hdr = " ".join(clean(r.get_text(" ", strip=True)) for r in tb.find_all("tr")[:4]).lower()
            if "nine months" in hdr or "september" in hdr:
                # Q4 12M 表表头只有 2025/2024，9M 表头含 Nine Months
                if "nine months" in hdr:
                    return tb, vals
        if mode == "slb_fy" and len(vals) == 2 and vals[0] > 8000:
            return tb, vals
        if sym == "BKR" and mode == "bkr_3m" and len(vals) == 3:
            return tb, vals
        if sym == "BKR" and mode == "bkr_5col" and len(vals) == 5:
            return tb, vals
        if sym == "HAL" and mode == "hal_5col" and len(vals) == 5:
            if find_row(tb, lambda l: l.startswith("ebitda (a)"))[0] is not None:
                return tb, vals
    raise AssertionError(f"recon table not found {sym} {mode}")


def slb_ebitda_base(tb) -> list[float]:
    ebt = row_values(find_row(tb, lambda l: l == "income before taxes")[0])
    da = row_values(find_row(tb, lambda l: l.startswith("depreciation and amortization"))[0])
    ie = row_values(find_row(tb, lambda l: l == "interest expense")[0])
    ii = row_values(find_row(tb, lambda l: l == "interest income")[0])
    assert len(ebt) == len(da) == len(ie) == len(ii) == 3
    return [ebt[i] + da[i] + ie[i] + ii[i] for i in range(3)]


def bkr_ebitda_base(tb) -> list[float]:
    def g(pred):
        tr, lab = find_row(tb, pred)
        assert tr is not None, f"BKR row missing {pred}"
        v = row_values(tr)
        assert len(v) in (3, 5), (lab, v)
        return v[:3] if len(v) == 3 else [v[0], np.nan, np.nan]
    # Q4 5 列表前三列是 Q4'25/Q3'25/Q4'24，只用第 0 列；其他 3 列表用各自列号（下面单独组装）
    ni = row_values(find_row(tb, lambda l: l.startswith("net income attributable to baker hughes"))[0])
    nci = row_values(find_row(tb, lambda l: l.startswith("net income attributable to noncontrolling"))[0])
    tax_tr, tax_lab = find_row(tb, lambda l: l.startswith("provision") and "income taxes" in l)
    tax = row_values(tax_tr)
    ie = row_values(find_row(tb, lambda l: l.startswith("interest expense, net"))[0])
    da = row_values(find_row(tb, lambda l: l.startswith("depreciation & amortization"))[0])
    n = len(ni)
    assert len(nci) == len(tax) == len(ie) == len(da) == n
    return [ni[i] + nci[i] + tax[i] + ie[i] + da[i] for i in range(n)]


def compute_adj_ebitda(sym: str, m8: dict) -> dict:
    if sym == "SLB":
        q3_tb, q3v = recon_table(load_tables(m8[(sym, "Q3_2026")]), sym, "slb_3m")
        _, ninev = recon_table(load_tables(m8[(sym, "Q3_2026")]), sym, "slb_9m")
        q2_tb, q2v = recon_table(load_tables(m8[(sym, "Q2_2026")]), sym, "slb_3m")
        _, fyv = recon_table(load_tables(m8[(sym, "Q4_FY2025")]), sym, "slb_fy")
        q4_tb, q4v = recon_table(load_tables(m8[(sym, "Q4_FY2025")]), sym, "slb_3m")
        q3_26, q2_26, q3_25 = q3v
        nine26, nine25 = ninev
        q1_26 = q2v[1]
        q2_26_b = q2v[0]
        q4_25, fy25 = q4v[0], fyv[0]
        assert abs((q1_26 + q2_26_b + q3_26) - nine26) < 0.01
        assert abs(q2_26_b - q2_26) < 0.01 and abs(q3_25 - q4v[1]) < 0.01
        pathA = q4_25 + nine26
        pathB = fy25 - nine25 + nine26
        pathC = q4_25 + q1_26 + q2_26_b + q3_26
        eb_base_ttm_m = slb_ebitda_base(q4_tb)[0] + slb_ebitda_base(q2_tb)[1] + slb_ebitda_base(q2_tb)[0] + slb_ebitda_base(q3_tb)[0]
        note = "SLB Adjusted EBITDA = 税前利润+D&A+利息费用−利息收入+Charges & credits（合并口径含 NCI，起点加回 NCI）"
        extra = {"q4_25_direct": q4_25, "q1_26_direct": q1_26, "q2_26_direct": q2_26, "q3_26_direct": q3_26,
                 "fy25_adj": fy25, "nine25_adj": nine25, "nine26_adj": nine26}
    elif sym == "BKR":
        q1_tb, q1v = recon_table(load_tables(m8[(sym, "Q1_2026")]), sym, "bkr_3m")
        q2_tb, q2v = recon_table(load_tables(m8[(sym, "Q2_2026")]), sym, "bkr_3m")
        q3_tb, q3v = recon_table(load_tables(m8[(sym, "Q3_2026")]), sym, "bkr_3m")
        q4_tb, q4v = recon_table(load_tables(m8[(sym, "Q4_FY2025")]), sym, "bkr_5col")
        q1_26, q4_25_cross, q1_25 = q1v
        q2_26, q1_26_cross, q2_25 = q2v
        q3_26, q2_26_cross, q3_25 = q3v
        q4_25, q3_25_cross, _, fy25, _ = q4v
        assert abs(q4_25 - q4_25_cross) < 0.01 and abs(q1_26 - q1_26_cross) < 0.01
        assert abs(q2_26 - q2_26_cross) < 0.01 and abs(q3_25 - q3_25_cross) < 0.01
        nine25 = q1_25 + q2_25 + q3_25
        nine26 = q1_26 + q2_26 + q3_26
        pathA = q4_25 + nine26
        pathB = fy25 - nine25 + nine26
        pathC = q4_25 + q1_26 + q2_26 + q3_26
        eb_base_ttm_m = bkr_ebitda_base(q4_tb)[0] + bkr_ebitda_base(q1_tb)[0] + bkr_ebitda_base(q2_tb)[0] + bkr_ebitda_base(q3_tb)[0]
        note = "BKR Adjusted EBITDA = 合并净利+净利息+D&A 并剔除重组/处置/公允价值/交易费用等（含 NCI）"
        extra = {"q4_25_direct": q4_25, "q1_26_direct": q1_26, "q2_26_direct": q2_26, "q3_26_direct": q3_26,
                 "fy25_adj": fy25, "nine25_adj": nine25, "nine26_adj": nine26}
    else:
        htables = load_tables(m8[(sym, "Q3_2026")])
        htb, hv = recon_table(htables, sym, "hal_5col")
        # hv 列顺序实测为 [Q3'26, Q3'25, Q2'26, 9M'26, 9M'25]
        q3_26, q3_25, q2_26, nine26, nine25 = hv
        eb_row = row_values(find_row(htb, lambda l: l.startswith("ebitda (a)"))[0])
        oth_row = row_values(find_row(htb, lambda l: l.startswith("other, net"))[0])
        imp_row = row_values(find_row(htb, lambda l: l.startswith("impairments and other charges"))[0])
        assert len(eb_row) == len(oth_row) == len(imp_row) == 5
        for i in range(5):
            assert abs(eb_row[i] + oth_row[i] + imp_row[i] - hv[i]) < 0.01, (i, eb_row[i], oth_row[i], imp_row[i], hv[i])
        # HAL 2025 10-K 原行重建 FY25 Adjusted EBITDA
        hal10k = D / "raw" / "filings_html" / "45012_000004501226000015.html.gz"
        ktables = load_tables(hal10k)
        inc_tb = None
        for tb in ktables:
            t = clean(tb.get_text(" ", strip=True)).lower()
            if "impairments and other charges" in t and "income before income taxes" in t and "cost of services" in t:
                inc_tb = tb
                break
        assert inc_tb is not None
        ni_fy = row_values(find_row(inc_tb, lambda l: l == "net income")[0])[0]
        ie_fy = abs(row_values(find_row(inc_tb, lambda l: l.startswith("interest expense, net"))[0])[0])
        tax_fy = abs(row_values(find_row(inc_tb, lambda l: l.startswith("income tax provision"))[0])[0])
        imp_fy = abs(row_values(find_row(inc_tb, lambda l: l == "impairments and other charges")[0])[0])
        seg_tb = None
        for tb in ktables:
            if "total depreciation, depletion, and amortization" in clean(tb.get_text(" ", strip=True)).lower():
                seg_tb = tb
                break
        da_fy = row_values(find_row(seg_tb, lambda l: l.startswith("total depreciation, depletion, and amortization"))[0])[0]
        # 10-K 附注 c 明确 FY25 阿根廷投资减值 $23M（与 9M25 表 Other, net (b)=23 核对一致，Q4 增量为 0）
        plain10k = clean(BeautifulSoup(gzip.open(hal10k, "rt", encoding="utf-8", errors="ignore").read(), "html.parser").get_text(" ", strip=True))
        mm = re.search(r"charge of \$(\d+) million due to the impairment of an investment in Argentina", plain10k)
        oth_imp_fy = float(mm.group(1)) if mm else np.nan
        assert oth_imp_fy == oth_row[4] == 23.0, (oth_imp_fy, oth_row[4])
        fy25_eb_base = ni_fy + ie_fy + tax_fy + da_fy
        fy25 = fy25_eb_base + imp_fy + oth_imp_fy
        q4_25 = fy25 - nine25
        q1_26 = nine26 - q2_26 - q3_26
        pathA = q4_25 + nine26
        pathB = fy25 - nine25 + nine26
        pathC = q4_25 + q1_26 + q2_26 + q3_26
        # 显式：FY25 EBITDA_base − 9M25 EBITDA_base(2248) + 9M26 EBITDA_base(2882)
        eb_base_ttm_m = fy25_eb_base - eb_row[4] + eb_row[3]
        note = "HAL Adjusted EBITDA（2026Q3 首披）= 合并 EBITDA + 经营性减值及其他费用净额 + Other,net 中投资减值；FY25 由 10-K 同公式重建，Q4'25=FY25−9M25"
        extra = {"q4_25_direct": np.nan, "q1_26_direct": np.nan, "q2_26_direct": q2_26, "q3_26_direct": q3_26,
                 "fy25_adj": fy25, "nine25_adj": nine25, "nine26_adj": nine26,
                 "hal_fy25_ebitda_base": fy25_eb_base}

    mx_v, mn_v = max(pathA, pathB, pathC), min(pathA, pathB, pathC)
    spread = (mx_v - mn_v) / abs(mn_v)
    assert mn_v > 100 and spread <= 0.005, (sym, pathA, pathB, pathC, spread)
    ttm_m = (pathA + pathB + pathC) / 3.0
    return {
        **{k: (v * 1e6 if pd.notna(v) else np.nan) for k, v in extra.items()},
        "adj_ebitda_ttm_usd": ttm_m * 1e6,
        "adj_ttm_pathA_usd": pathA * 1e6, "adj_ttm_pathB_usd": pathB * 1e6, "adj_ttm_pathC_usd": pathC * 1e6,
        "adj_ttm_max_diff": spread,
        "base_ebitda_ttm_usd": eb_base_ttm_m * 1e6,
        "adj_less_base_ttm_usd": (ttm_m - eb_base_ttm_m) * 1e6,
        "ebitda_basis_note": note,
    }


def bkr_chart_proforma() -> dict:
    p10 = find_10q_path(1701605)
    tables = load_tables(p10)
    pf_tb = None
    for tb in tables:
        t = clean(tb.get_text(" ", strip=True)).lower()
        if "23,295" in t and "net income attributable to baker hughes company" in t:
            pf_tb = tb
            break
    assert pf_tb is not None
    rev_pf = row_values(find_row(pf_tb, lambda l: l == "total revenue")[0])
    ni_pf = row_values(find_row(pf_tb, lambda l: l.startswith("net income attributable to baker hughes"))[0])
    # 4 列 [Q3'26, Q3'25, 9M'26, 9M'25]
    assert len(rev_pf) == 4 and len(ni_pf) == 4
    cq = pd.read_csv(D / "company-quarterly.csv")
    sub = cq[(cq.symbol == "BKR") & (cq.quarter.isin(["2026Q1", "2026Q2", "2026Q3"]))].sort_values("quarter")
    assert len(sub) == 3 and sub.net_income.notna().all() and sub.revenue.notna().all()
    gaap_9m_rev = float(sub.revenue.sum())
    gaap_9m_ni = float(sub.net_income.sum())
    p = pd.read_csv(D / "company-panel.csv")
    bkr_p = p[p.symbol == "BKR"].iloc[0]
    # 用 GAAP TTM + (备考9M26 − GAAP 9M26) 近似备考 TTM 营收/归母净利（明示含备考调整项）
    pf_ttm_rev = float(bkr_p.revenue_ttm) + (rev_pf[2] * 1e6 - gaap_9m_rev)
    pf_ttm_ni = float(bkr_p.net_income_ttm) + (ni_pf[2] * 1e6 - gaap_9m_ni)
    return {
        "chart_consideration_usd": 14.8e9,
        "chart_acq_date": "2026-07-16",
        "chart_q3_segment_ebitda_usd": 156e6,  # Q3'26 新闻稿分部表直披 Chart Segment EBITDA（并表约2.5个月）
        "pf_9m26_rev_usd": rev_pf[2] * 1e6, "gaap_9m26_rev_usd": gaap_9m_rev,
        "pf_9m26_ni_usd": ni_pf[2] * 1e6, "gaap_9m26_ni_usd": gaap_9m_ni,
        "pf_ttm_rev_usd": pf_ttm_rev, "pf_ttm_ni_usd": pf_ttm_ni,
        "pf_ttm_pe": float(bkr_p.mcap) / pf_ttm_ni,
    }


def main():
    m8 = load_8k_map()
    p = pd.read_csv(D / "company-panel.csv")
    sub = p[p.gics_sub_industry == "Oil & Gas Equipment & Services"].sort_values("mcap", ascending=False)
    rows = []
    for r in sub.itertuples():
        bsv = parse_bs(int(r.cik))
        adj = compute_adj_ebitda(r.symbol, m8)
        mcap = float(r.mcap)
        ev_ex = mcap + bsv["net_debt_usd"] + bsv["preferred_claim_usd"]
        ev_incl = ev_ex + bsv["nci_claim_usd"]
        # 三家 Adj EBITDA 均含 NCI（调节表加回 NCI），配 EV_incl_nci
        ev_m = ev_incl
        adj_ttm = adj["adj_ebitda_ttm_usd"]
        base_ttm = adj["base_ebitda_ttm_usd"]
        rows.append({
            "symbol": r.symbol, "security": r.security, "cik": int(r.cik),
            "gics_sub_industry": r.gics_sub_industry, "mcap_usd": mcap,
            "pe_self": mcap / float(r.net_income_ttm), "ni_ttm_usd": float(r.net_income_ttm),
            **bsv, "ev_ex_nci_usd": ev_ex, "ev_incl_nci_usd": ev_incl, "ev_matched_usd": ev_m,
            "nci_basis_of_ebitda": "incl_nci",
            **adj,
            "ev_adj_ebitda": ev_m / adj_ttm,
            "ev_adj_deduct_sti": (ev_m - bsv["short_term_invest_usd"]) / adj_ttm,
            "ev_base_ebitda": ev_m / base_ttm,
            "net_debt_to_adj_ebitda": bsv["net_debt_usd"] / adj_ttm,
            "slb_official_net_debt_to_adj": bsv["slb_official_net_debt_usd"] / adj_ttm if r.symbol == "SLB" else np.nan,
        })
    df = pd.DataFrame(rows)
    # BKR Chart 并购与备考敏感性并入对应行
    bkr_pf = bkr_chart_proforma()
    for k, v in bkr_pf.items():
        df.loc[df.symbol == "BKR", k] = v
    df["mcap_weight_pct"] = df.mcap_usd / df.mcap_usd.sum() * 100
    df.to_csv(D / "oilfield-ev.csv", index=False)

    tot_ev, tot_adj = df.ev_matched_usd.sum(), df.adj_ebitda_ttm_usd.sum()
    tot_mcap, tot_ni = df.mcap_usd.sum(), df.ni_ttm_usd.sum()
    summary = {
        "n": len(df), "bs_date_all_0930": int((df.bs_date == BS_DATE).sum()),
        "tot_mcap_yi": tot_mcap / 1e8, "tot_net_debt_yi": df.net_debt_usd.sum() / 1e8,
        "tot_nci_yi": df.nci_claim_usd.sum() / 1e8, "tot_ev_yi": tot_ev / 1e8,
        "tot_adj_yi": tot_adj / 1e8, "tot_base_eb_yi": df.base_ebitda_ttm_usd.sum() / 1e8,
        "ev_adj_all": tot_ev / tot_adj, "ev_base_eb_all": tot_ev / df.base_ebitda_ttm_usd.sum(),
        "pe_all": tot_mcap / tot_ni, "mcap_to_adj_all": tot_mcap / tot_adj,
        "nd_plus_nci_share_ev": (df.net_debt_usd.sum() + df.nci_claim_usd.sum()) / df.ev_incl_nci_usd.sum(),
        "max_3path_diff": float(df.adj_ttm_max_diff.max()),
    }
    print("SUMMARY_JSON:", json.dumps(summary, ensure_ascii=False, indent=2))
    show = df[["symbol", "pe_self", "total_debt_usd", "cash_usd", "short_term_invest_usd", "net_debt_usd", "nci_claim_usd",
               "adj_ebitda_ttm_usd", "base_ebitda_ttm_usd", "adj_ttm_max_diff", "ev_adj_ebitda", "ev_adj_deduct_sti",
               "ev_base_ebitda", "net_debt_to_adj_ebitda"]].copy()
    for c in ["total_debt_usd", "cash_usd", "short_term_invest_usd", "net_debt_usd", "nci_claim_usd", "adj_ebitda_ttm_usd", "base_ebitda_ttm_usd"]:
        show[c] = (show[c] / 1e8).round(2)
    for c in ["pe_self", "ev_adj_ebitda", "ev_adj_deduct_sti", "ev_base_ebitda", "net_debt_to_adj_ebitda"]:
        show[c] = show[c].round(2)
    show["adj_ttm_max_diff"] = (show["adj_ttm_max_diff"] * 100).round(4)
    print(show.to_string(index=False))
    print("BKR_PF:", json.dumps({k: (round(v / 1e8, 2) if isinstance(v, float) and abs(v) > 1e6 else v) for k, v in bkr_pf.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
