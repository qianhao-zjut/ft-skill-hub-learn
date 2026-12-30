#!/usr/bin/env python3
"""REIT 真 FFO：解析公司 8-K EX-99 中披露的 NAREIT FFO 调节表（第 37 轮），取代旧 `净利+D&A` 近似。

口径与铁律：
- 首选公司披露的 Nareit FFO / 归属普通股股东 FFO（含 SPG Real Estate FFO 同义主口径）；
  若某家严格 Nareit 拼不出 TTM，才整家回退到该公司披露的 Core / Normalized FFO，并在 `ffo_basis` 写清；
  同时另存 `norm_or_core_ffo_ttm` 作参考列。
- 每股行、股份数行、指引区间（Estimated/Ending/Low/High/to）一律剔除；紧随 '%' 的百分比变动值剔除。
- 列对齐用「紧凑非空单元格序列」：周期序列长度与金额个数相等才配对；支持 `Month DD`、DD-Mon-YY、
  `Q3 2026`/`YTD 2026`、FY+3M 混合组、`5 个季度 + YTD` 多组表头，以及总额/每股交错列。
- 单位倍率（1 / 1e3 / 1e6）用同表 Net income 行对 SEC 净利「支持票数最多」自动标定。
- TTM 双路径互验：sum(Q4'25..Q3'26) vs (FY25 − 9M25 + 9M26)；分歧率写入 `ttm_4q_vs_9m_diff`。
"""
from __future__ import annotations

import gzip
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
CACHE = D / "raw" / "reit_8k"

MONTH_FULL = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]
MMAP = {m.lower(): i + 1 for i, m in enumerate(MONTH_FULL)}
MMAP.update({m[:3].lower(): i + 1 for i, m in enumerate(MONTH_FULL)})
MMAP["sept"] = 9
MONTH_PAT = r"(?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
QEND_DAY = {3: 31, 6: 30, 9: 30, 12: 31}
FOOTNOTE_RE = re.compile(r"^\(\s*\d{1,2}\s*\)$")


def clean(s: str) -> str:
    return " ".join(s.replace("​", "").replace("\xa0", " ").split())


def parse_num(s: str):
    t = clean(s).replace(",", "").replace("$", "").strip()
    if not t or t in ("-", "—", "–"):
        return None
    neg = False
    if t.startswith("(") and t.endswith(")"):
        neg = True
        t = t[1:-1].strip()
    if t.startswith("-"):
        neg = True
        t = t[1:].strip()
    if not re.fullmatch(r"\d+(?:\.\d+)?", t):
        return None
    v = float(t)
    return -v if neg else v


def is_data_num_cell(s: str) -> bool:
    t = clean(s)
    if FOOTNOTE_RE.fullmatch(t):
        return False
    v = parse_num(t)
    if v is None:
        return False
    digits = re.sub(r"\D", "", t)
    return len(digits) >= 3 or "." in t


def iso_to_q(iso: str) -> str:
    y, m = int(iso[:4]), int(iso[5:7])
    return f"{y}Q{(m - 1) // 3 + 1}"


def month_day_from_text(s: str) -> str | None:
    m = re.search(rf"({MONTH_PAT})\.?\s+(\d{{1,2}})", s.lower())
    if not m:
        return None
    mo = MMAP[m.group(1).rstrip(".")]
    return f"{mo:02d}-{int(m.group(2)):02d}"


def full_iso_from_date_cell(s: str) -> str | None:
    t = clean(s)
    m = re.search(r"\b(\d{1,2})-([A-Za-z]{3})-(\d{2,4})\b", t)
    if m:
        mo = MMAP.get(m.group(2).lower())
        if not mo:
            return None
        yy = int(m.group(3))
        yr = 2000 + yy if yy < 100 else yy
        return f"{yr:04d}-{mo:02d}-{int(m.group(1)):02d}"
    m2 = re.search(rf"({MONTH_PAT})\.?\s+(\d{{1,2}})[,]?\s+(202[2-7])", t.lower())
    if m2:
        mo = MMAP[m2.group(1).rstrip(".")]
        return f"{int(m2.group(3)):04d}-{mo:02d}-{int(m2.group(2)):02d}"
    return None


def dur_of_text(t: str) -> str | None:
    tl = re.sub(r"\s+", " ", t.lower().replace("-", " ")).strip()
    if "change" in tl and "ended" not in tl:
        return None
    if "three months" in tl or "3 months" in tl or "quarter ended" in tl:
        return "3M"
    if "nine months" in tl or "9 months" in tl or "year to date" in tl or tl.strip() == "ytd":
        return "9M"
    if "six months" in tl or "6 months" in tl:
        return "6M"
    if "twelve months" in tl or "12 months" in tl or "last twelve" in tl or re.search(r"\b(ttm|ltm)\b", tl):
        return "12M"
    if "year ended" in tl:
        return "FY"
    return None


def header_periods_for_table(g_rows: list[list[str]], ffo_ri: int) -> list[tuple[str, str]] | None:
    above = g_rows[:ffo_ri]
    dur_items = []
    date_row_md = None
    date_full_list = None
    years = []
    table_md_fallback = None
    inline_qytd_periods = None

    for r in above:
        n_data = sum(1 for c in r if is_data_num_cell(c) and not re.fullmatch(r"202[2-7]", clean(c)))
        if n_data >= 1:
            continue
        texts = [clean(c) for c in r if clean(c) and clean(c) != "$" and not FOOTNOTE_RE.fullmatch(clean(c))]
        if not texts:
            continue
        # 形如 ['FFO Reconciliation', 'Q3 2026', 'Q3 2025', 'YTD 2026', 'YTD 2025']（行首可有标签列）
        first_q = next((i for i, t in enumerate(texts) if re.fullmatch(r"Q[1-4]\s+202[2-7]", t, re.I)), None)
        if first_q is not None:
            tail = texts[first_q:]
            q_tokens = [(t, re.fullmatch(r"Q([1-4])\s+(202[2-7])", t, re.I), re.fullmatch(r"YTD\s+(202[2-7])", t, re.I),
                         re.fullmatch(r"FY\s+(202[2-7])", t, re.I)) for t in tail]
            if sum(1 for _, mq, _, _ in q_tokens if mq) >= 1 and all(mq or my or mf or t.lower() in ("per share", "change", "$ change", "% change") for t, mq, my, mf in q_tokens):
                qs_m = [int(mq.group(1)) * 3 for _, mq, _, _ in q_tokens if mq]
                ref_m = qs_m[-1] if qs_m else 9
                per = []
                for t, mq, my, mf in q_tokens:
                    if mq:
                        m = int(mq.group(1)) * 3
                        per.append(("3M", f"{mq.group(2)}-{m:02d}-{QEND_DAY[m]:02d}"))
                    elif my:
                        per.append(("9M", f"{my.group(1)}-{ref_m:02d}-{QEND_DAY[ref_m]:02d}"))
                    elif mf:
                        per.append(("FY", f"{mf.group(1)}-12-31"))
                if inline_qytd_periods is None:
                    inline_qytd_periods = per
        # 形如 VTR ['Q4', 'Q4', '’25-’24', '2025', '2024']：前 2 列是 Q4（配年份行），后 2 列是 FY 年份
        qs_simple = [t for t in texts if re.fullmatch(r"Q[1-4]", t, re.I)]
        tail_yrs = [int(t) for t in texts[-2:] if re.fullmatch(r"202[2-7]", t)]
        if len(qs_simple) == 2 and qs_simple[0].upper() == qs_simple[1].upper() and len(tail_yrs) == 2 and inline_qytd_periods is None:
            ref_y = years[-2:] if len(years) >= 2 else [2026, 2025]
            m0 = int(qs_simple[0][1]) * 3
            m1 = int(qs_simple[1][1]) * 3
            inline_qytd_periods = [
                ("3M", f"{ref_y[0]}-{m0:02d}-{QEND_DAY[m0]:02d}"),
                ("3M", f"{ref_y[1]}-{m1:02d}-{QEND_DAY[m1]:02d}"),
                ("FY", f"{tail_yrs[0]}-12-31"),
                ("FY", f"{tail_yrs[1]}-12-31"),
            ]

        for t in texts:
            md0 = month_day_from_text(t)
            if md0 and not table_md_fallback:
                table_md_fallback = md0
        yr_cells = [t for t in texts if re.fullmatch(r"202[2-7]", t)]
        if len(yr_cells) >= 2 and not any(month_day_from_text(t) for t in texts):
            years = [int(t) for t in yr_cells]
            continue
        durs_in_row = []
        for t in texts:
            dur = dur_of_text(t)
            if dur:
                durs_in_row.append((dur, month_day_from_text(t), [int(y) for y in re.findall(r"\b(202[2-7])\b", t)]))
        if durs_in_row and len(durs_in_row) >= len(dur_items):
            dur_items = durs_in_row
            continue
        full_dates = [full_iso_from_date_cell(t) for t in texts]
        full_dates = [x for x in full_dates if x]
        if len(full_dates) >= 2 and not durs_in_row:
            date_full_list = full_dates
            date_row_md = [x[5:] for x in full_dates]
        else:
            md_cells = [month_day_from_text(t) for t in texts if month_day_from_text(t)]
            if md_cells:
                date_row_md = md_cells

    # Q3 2026 / YTD 2026 内联周期优先（若 FFO 行就在其下方且行数接近）
    if inline_qytd_periods is not None:
        return inline_qytd_periods
    if not dur_items:
        return None

    nd = len(dur_items)
    if date_full_list and not years:
        groups_dates = [[date_full_list[0]]]
        for d in date_full_list[1:]:
            if d >= groups_dates[-1][-1]:
                groups_dates.append([d])
            else:
                groups_dates[-1].append(d)
        if len(groups_dates) == nd:
            periods = []
            for (dur, _, _), gds in zip(dur_items, groups_dates):
                for iso in gds:
                    periods.append((dur, iso))
            return periods
        if nd == 1:
            return [(dur_items[0][0], iso) for iso in date_full_list]
        return None

    groups_md = []
    for i, (dur, md, y_in_d) in enumerate(dur_items):
        if md:
            groups_md.append(md)
        elif date_row_md and len(date_row_md) == nd:
            groups_md.append(date_row_md[i])
        elif dur == "FY":
            groups_md.append("12-31")
        elif table_md_fallback:
            groups_md.append(table_md_fallback)
        else:
            return None

    # 组内年份：优先年份行按 k=len(years)//nd 切片；若 duration 格自带两个年份（'2026 and 2025'）则用格内年份
    periods = []
    yin = dur_items[0][2] if len(dur_items) == 1 and len(dur_items[0][2]) >= 1 else None
    if yin and len(yin) * nd == len(yin) or (yin and nd == 1):
        for y in yin:
            iso = f"{y}-{groups_md[0]}"
            periods.append((dur_items[0][0], iso))
        return periods
    if not years or len(years) % nd != 0:
        # duration 格内嵌年份兜底：每个 dur 格自己的年份列表按格内年份展开（适用于 'Three Months Ended Sep 30, 2026 and 2025' 多格）
        all_in_d = []
        ok = True
        for i, (dur, _, ylist) in enumerate(dur_items):
            if not ylist:
                ok = False
                break
            for y in ylist:
                all_in_d.append((dur, f"{y}-{groups_md[i]}"))
        return all_in_d if ok and all_in_d else None

    k = len(years) // nd
    for i in range(nd):
        dur = dur_items[i][0]
        md = "12-31" if dur == "FY" and groups_md[i] != "12-31" else groups_md[i]
        for y in years[i * k:(i + 1) * k]:
            periods.append((dur, f"{y}-{md}"))
    return periods


def label_rank(lab: str, allow_core: bool = False, core_prefer: bool = False) -> tuple[int, str] | None:
    l = lab.lower().strip()
    l = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]", "", l).strip()
    l = re.sub(r"(\s*\([a-z0-9]{1,3}\))+\s*$", "", l).strip()
    l = re.sub(r"\s+\d{1,2}$", "", l).strip()
    if any(k in l for k in ("per share", "per diluted", "per common", "per basic", "guidance", "estimated",
                            "payout", "dividend", "yield", "coverage", "margin", "change", "growth",
                            "subtotal", "adjustments to", "reconciliation of", "weighted average",
                            "shares outstanding", "shares used", "from above")):
        return None
    # AFFO 已扣资本开支，不当 FFO 收入；只保留 Core / Normalized FFO 作回退或对照
    if "affo" in l:
        return None
    is_norm_core = ("core ffo" in l or "normalized ffo" in l or "core funds from" in l or "normalized funds from" in l)
    if is_norm_core:
        if core_prefer:
            return (0, "Normalized FFO" if "normaliz" in l else "Core FFO")
        if not allow_core:
            return None
        return (20, "Normalized FFO" if "normaliz" in l else "Core FFO")
    if core_prefer:
        return None
    if "nareit" in l and ("ffo" in l or "funds from operations" in l):
        return (0, "Nareit FFO") if "common" in l else (2, "Nareit FFO")
    if "real estate ffo" in l:
        return (1, "Real Estate FFO")
    if ("funds from operations" in l or "ffo" in l) and "common" in l and "noncontrolling" not in l:
        return (1, "Nareit FFO")
    if "ffo" in l and "attributable to" in l:
        return (2, "Nareit FFO")
    if l in ("ffo", "funds from operations"):
        return (4, "FFO (unqualified)")
    return None


def table_to_grows(tb) -> list[list[str]]:
    trs = tb.find_all("tr")
    g_rows = []
    for tr in trs:
        raw_cells = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"], recursive=False)]
        cells = []
        for idx, c in enumerate(raw_cells):
            if not c or c == "$" or c == ")":
                continue
            nxt = next((x for x in raw_cells[idx + 1:] if x), "")
            prv = next((x for x in reversed(raw_cells[:idx]) if x), "")
            if c == "%" or nxt in ("%", "to") or prv == "to":
                continue
            cells.append(c)
        if any(cells):
            g_rows.append(cells)
    return g_rows


PLAIN_CACHE: dict[str, str] = {}
GROWS_FILE_CACHE: dict[str, list[list[list[str]]]] = {}


def plain_of_file(fpath: str) -> str:
    if fpath not in PLAIN_CACHE:
        PLAIN_CACHE[fpath] = BeautifulSoup(gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read(), "html.parser").get_text(" ", strip=True)
    return PLAIN_CACHE[fpath]


def extract_table_pairs(tb, allow_core: bool = False, core_prefer: bool = False):
    return extract_grows_pairs(table_to_grows(tb), allow_core, core_prefer)


def extract_grows_pairs(g_rows: list[list[str]], allow_core: bool = False, core_prefer: bool = False):
    out_ffo = []
    out_ni = []
    for ri, r in enumerate(g_rows):
        lab_parts = []
        for c in r:
            if is_data_num_cell(c) and not re.fullmatch(r"202[2-7]", c):
                break
            if not FOOTNOTE_RE.fullmatch(c) and c != "$" and c != ")":
                lab_parts.append(c)
        lab = " ".join(dict.fromkeys(lab_parts)).strip()
        vals = [parse_num(c) for c in r if is_data_num_cell(c)]
        vals = [v for v in vals if v is not None]
        if not vals:
            continue
        periods = header_periods_for_table(g_rows, ri)
        if not periods:
            continue
        # 总额与每股交错列：vals 恰为 2 倍且每对首值 >> 次值时，取偶数位
        if len(vals) == 2 * len(periods) and len(periods) >= 2:
            ratios = []
            for i in range(len(periods)):
                a, b = vals[2 * i], vals[2 * i + 1]
                ratios.append(abs(a) / max(abs(b), 1e-9) if b != 0 else 999)
            if all(rt > 6 for rt in ratios):
                vals = vals[::2]
        if len(periods) != len(vals):
            continue
        rk = label_rank(lab, allow_core, core_prefer)
        if rk is not None:
            for p, v in zip(periods, vals):
                out_ffo.append((rk, p, v, lab))
        ll = lab.lower()
        if ("net income" in ll or "net earnings" in ll) and "per share" not in ll and "noncontrolling" not in ll and "subtotal" not in ll:
            for p, v in zip(periods, vals):
                out_ni.append((p, v))
    return out_ffo, out_ni


def grows_for_file(fpath: str, is_local: bool = False) -> list[list[list[str]]]:
    key = f"{is_local}|{fpath}"
    if key in GROWS_FILE_CACHE:
        return GROWS_FILE_CACHE[key]
    out = []
    soup = BeautifulSoup(gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    for tb in soup.find_all("table"):
        if tb.find("table"):
            continue
        tx = clean(tb.get_text(" ", strip=True))
        ok = (len(tx) < 32000 and ("funds from operations" in tx.lower() or "ffo" in tx.lower()) and "net income" in tx.lower()) if is_local else (
            len(tx) <= 32000 and ("funds from operations" in tx.lower() or re.search(r"\bffo\b", tx, re.I)))
        if ok:
            out.append(table_to_grows(tb))
    GROWS_FILE_CACHE[key] = out
    return out


def parse_pld_inline(m_rows: pd.DataFrame, scale_default: float = 1e6):
    """PLD 高亮 Core FFO 在非 table 文本流：从 Q3/Q2/Q1/Q4 各窗口提取当季与累计 Core FFO。"""
    q3m, nine, fy = {}, {}, {}
    pat = re.compile(r"Core FFO attributable to common stockholders/unitholders\*?\s+([\d,]+)\s+([\d,]+)(?:\s+([\d,]+)\s+([\d,]+))?")
    for win, qcur, qprev in [("Q3_2026", "2026Q3", "2025Q3"), ("Q2_2026", "2026Q2", "2025Q2"), ("Q1_2026", "2026Q1", "2025Q1")]:
        for fpath in m_rows[m_rows.win == win].path.unique():
            m = pat.search(plain_of_file(fpath))
            if m:
                v = [float(x.replace(",", "")) * scale_default for x in m.groups() if x is not None]
                if len(v) >= 2 and v[0] > 100 * scale_default and v[1] > 100 * scale_default:
                    q3m.setdefault(qcur, v[0])
                    q3m.setdefault(qprev, v[1])
                    if win == "Q3_2026" and len(v) >= 4:
                        nine[2026], nine[2025] = v[2], v[3]
                break
    for fpath in m_rows[m_rows.win == "Q4_FY2025"].path.unique():
        m = pat.search(plain_of_file(fpath))
        if m:
            v = [float(x.replace(",", "")) * scale_default for x in m.groups() if x is not None]
            if len(v) == 4:
                if v[0] + v[1] < v[2] + v[3]:
                    q3m.setdefault("2025Q4", v[0])
                    fy[2025] = v[2]
                else:
                    q3m.setdefault("2025Q4", v[2])
                    fy[2025] = v[0]
            elif len(v) == 2 and v[0] > 5e8:
                fy[2025] = v[0]
            break
    return q3m, nine, fy


def load_sec_ni_ref():
    cq = pd.read_csv(D / "company-quarterly.csv")
    q = cq[cq.quarter.isin(["2025Q1", "2025Q2", "2025Q3", "2026Q1", "2026Q2", "2026Q3"])]
    return {(r.symbol, r.quarter): r.net_income for r in q.itertuples() if pd.notna(r.net_income)}


def parse_irm_text_quarters(g: pd.DataFrame) -> list[tuple]:
    out = []
    hdr = re.compile(r"to FFO and AFFO\s+(Q[1-4]\s+202\d)\s+(Q[1-4]\s+202\d)\s+.*?(Q[1-4]\s+202\d)\s+Y/Y.*?FFO \(Nareit\)\s*\$([\d,]+)\s*\$([\d,]+)[^$]*?\$\s*([\d,]+)")
    for fpath in set(g.path.unique()):
        plain = plain_of_file(fpath)
        if "Dollars in thousands" not in plain:
            continue
        for mt in hdr.finditer(plain):
            qtags = [mt.group(1), mt.group(2), mt.group(3)]
            vals = [float(mt.group(4).replace(",", "")) * 1e3,
                    float(mt.group(5).replace(",", "")) * 1e3,
                    float(mt.group(6).replace(",", "")) * 1e3]
            for qt, v in zip(qtags, vals):
                m = int(qt[1]) * 3
                yr = int(qt[3:])
                iso = f"{yr}-{m:02d}-{QEND_DAY[m]:02d}"
                if v > 10e6:
                    out.append((0, "3M", iso, v, "Nareit FFO", "FFO (Nareit) [text]"))
    return out


def local_filing_files(cik: int) -> list[str]:
    fdir = D / "raw" / "filings_html"
    if not fdir.exists():
        return []
    return [str(fp) for fp in sorted(fdir.glob(f"{int(cik)}_*.html.gz")) if "sub_full" not in fp.name]


def compute_mode(sym: str, cik: int, g: pd.DataFrame, sec_ni: dict, allow_core: bool, core_prefer: bool = False,
                 use_filings: bool = False):
    raw_items = []
    scale_votes = {1.0: [], 1e3: [], 1e6: []}
    table_list = []
    for fpath in set(g.path.unique()):
        table_list.extend(grows_for_file(fpath, False))
    if use_filings:
        for fp in local_filing_files(cik):
            table_list.extend(grows_for_file(fp, True))
    for gr in table_list:
        _, ni_pairs = extract_grows_pairs(gr, allow_core=False)
        for (dur, iso), val in ni_pairs:
            if dur == "3M":
                ref = sec_ni.get((sym, iso_to_q(iso)))
                if ref and abs(ref) > 1e7 and val:
                    for mult in (1.0, 1e3, 1e6):
                        ratio = (mult * val) / ref
                        if 0.65 < ratio < 1.35:
                            scale_votes[mult].append(abs(math.log(ratio)))
    best_mult = max(scale_votes.items(), key=lambda kv: (len(kv[1]), -sum(kv[1])))
    scale = best_mult[0] if best_mult[1] else 1e3

    for gr in table_list:
        ffo_pairs, _ = extract_grows_pairs(gr, allow_core=allow_core, core_prefer=core_prefer)
        for rk_t, (dur, iso), val, lab in ffo_pairs:
            raw_items.append((rk_t[0], dur, iso, val * scale, rk_t[1], lab))
    if not core_prefer:
        raw_items.extend(parse_irm_text_quarters(g))

    grouped = {}
    for rk, dur, iso, usd, labtype, lab in raw_items:
        if abs(usd) < 1e6 or abs(usd) > 150e9:
            continue
        grouped.setdefault((dur, iso), []).append((rk, usd, labtype, lab))

    chosen = {}
    for key, lst in grouped.items():
        base_rk = min(x[0] for x in lst)
        primary = [x for x in lst if x[0] == base_rk]
        vals = sorted(x[1] for x in primary)
        med = vals[len(vals) // 2]
        close = [x for x in primary if med == 0 or abs(x[1] / med - 1) < 0.025]
        best = (close or primary)[0]
        chosen[key] = (best[1], best[2], best[3], best[0])

    q3m = {iso_to_q(iso): v[0] for (dur, iso), v in chosen.items() if dur == "3M"}
    fy = {int(iso[:4]): v[0] for (dur, iso), v in chosen.items() if dur in ("FY", "12M") and iso[5:7] == "12"}
    nine = {int(iso[:4]): v[0] for (dur, iso), v in chosen.items() if dur == "9M" and iso[5:7] in ("09", "10")}
    six = {int(iso[:4]): v[0] for (dur, iso), v in chosen.items() if dur == "6M" and iso[5:7] == "06"}
    if pd.isna(q3m.get("2026Q1", np.nan)) and 2026 in six and pd.notna(q3m.get("2026Q2", np.nan)):
        q3m["2026Q1"] = six[2026] - q3m["2026Q2"]
    if sym == "PLD" and not core_prefer:
        iq, inine, ify = parse_pld_inline(g, scale_default=1e6)
        for k, v in iq.items():
            q3m.setdefault(k, v)
        for k, v in inine.items():
            nine.setdefault(k, v)
        for k, v in ify.items():
            fy.setdefault(k, v)
    if core_prefer and sym == "PLD":
        iq, inine, ify = parse_pld_inline(g, scale_default=1e6)
        q3m.update(iq); nine.update(inine); fy.update(ify)

    q4_25 = q3m.get("2025Q4", np.nan)
    q4_src = "reported_3M" if pd.notna(q4_25) else "missing"
    if pd.isna(q4_25) and 2025 in fy and all(k in q3m for k in ("2025Q1", "2025Q2", "2025Q3")):
        q4_25 = fy[2025] - sum(q3m[k] for k in ("2025Q1", "2025Q2", "2025Q3"))
        q4_src = "FY25_minus_3Q"
    elif pd.isna(q4_25) and 2025 in fy and 2025 in nine:
        q4_25 = fy[2025] - nine[2025]
        q4_src = "FY25_minus_9M25"

    cur_qs = [q3m.get(k, np.nan) for k in ("2026Q1", "2026Q2", "2026Q3")]
    q123 = sum(cur_qs) if all(pd.notna(x) for x in cur_qs) else np.nan
    q123_9m_diff = ((q123 - nine[2026]) / abs(nine[2026])) if (pd.notna(q123) and 2026 in nine and nine[2026] != 0) else np.nan
    ttm_4q = (q4_25 + sum(cur_qs)) if (pd.notna(q4_25) and all(pd.notna(x) for x in cur_qs)) else np.nan
    ttm_9m = (fy[2025] - nine[2025] + nine[2026]) if (2025 in fy and 2025 in nine and 2026 in nine) else np.nan
    # 护栏：1–3Q 之和偏离公司披露 9M >3%，或两条 TTM 路径相差 >3%，视为期间/口径错配，拒用
    guard_bad = (pd.notna(q123_9m_diff) and abs(q123_9m_diff) > 0.03)
    cross_diff = ((ttm_4q - ttm_9m) / abs(ttm_4q)) if (pd.notna(ttm_4q) and pd.notna(ttm_9m) and ttm_4q != 0) else np.nan
    if pd.notna(cross_diff) and abs(cross_diff) > 0.03:
        guard_bad = True
    ttm = np.nan if guard_bad else (ttm_4q if pd.notna(ttm_4q) else ttm_9m)
    method = "guard_rejected" if guard_bad and (pd.notna(ttm_4q) or pd.notna(ttm_9m)) else (
        "sum_4Q" if pd.notna(ttm_4q) else ("FY_minus_9M_plus_9M" if pd.notna(ttm_9m) else "missing"))
    # basis：以实际参与 TTM 的季度行标签类型为准（优先看 3M 主季度）
    q_keys = [k for k in [("3M", "2025-12-31"), ("3M", "2026-03-31"), ("3M", "2026-06-30"), ("3M", "2026-09-30")] if k in chosen]
    basis_cnt = {}
    for k in q_keys:
        b = chosen[k][1]
        basis_cnt[b] = basis_cnt.get(b, 0) + 1
    basis = max(basis_cnt.items(), key=lambda kv: kv[1])[0] if basis_cnt else (max(basis_cnt, default="") or "/".join(sorted({v[1] for v in chosen.values()})))

    return {
        "ttm": ttm, "ttm_4q": ttm_4q, "ttm_9m": ttm_9m, "method": method, "q4_src": q4_src,
        "q4_25": q4_25, "q1": q3m.get("2026Q1", np.nan), "q2": q3m.get("2026Q2", np.nan), "q3": q3m.get("2026Q3", np.nan),
        "q3_25": q3m.get("2025Q3", np.nan), "fy25": fy.get(2025, np.nan), "cross_diff": cross_diff,
        "q123_9m_diff": q123_9m_diff,
        "scale": scale, "basis": basis, "n_q": sum(1 for x in [q4_25] + cur_qs if pd.notna(x)),
    }


def main():
    panel = pd.read_csv(D / "company-panel.csv")
    reit = panel[panel.sector_code == 60].sort_values("mcap", ascending=False)
    sec_ni = load_sec_ni_ref()
    m = pd.read_csv(CACHE / "manifest.csv")

    rows_out = []
    for r in reit.itertuples():
        g = m[m.cik == r.cik]
        strict = compute_mode(r.symbol, int(r.cik), g, sec_ni, allow_core=False)
        corep = compute_mode(r.symbol, int(r.cik), g, sec_ni, allow_core=False, core_prefer=True)
        strict_f = compute_mode(r.symbol, int(r.cik), g, sec_ni, allow_core=False, use_filings=True)
        corep_f = compute_mode(r.symbol, int(r.cik), g, sec_ni, allow_core=False, core_prefer=True, use_filings=True)
        candidates = [strict, corep, strict_f, corep_f]
        use = next((c for c in candidates if pd.notna(c["ttm"])), strict)
        used_core_fallback = use is not strict and use is not strict_f
        basis_use = "Core FFO" if (r.symbol == "PLD" and use["basis"] not in ("Normalized FFO", "Core FFO")) else use["basis"]
        ref_corep = corep if pd.notna(corep["ttm"]) else corep_f
        rows_out.append({
            "symbol": r.symbol, "cik": int(r.cik), "gics_sub_industry": r.gics_sub_industry,
            "mcap": r.mcap, "net_income_ttm": r.net_income_ttm,
            "ffo_25q3": use["q3_25"], "ffo_25q4": use["q4_25"], "ffo_26q1": use["q1"],
            "ffo_26q2": use["q2"], "ffo_26q3": use["q3"],
            "ffo_fy25": use["fy25"], "ffo_ttm": use["ttm"], "ffo_ttm_9m_path": use["ttm_9m"],
            "ttm_method": use["method"], "q4_src": use["q4_src"], "ffo_basis": basis_use,
            "core_fallback_used": used_core_fallback,
            "norm_or_core_ffo_ttm": ref_corep["ttm"],
            "ttm_4q_vs_9m_diff": use["cross_diff"], "q123_vs_9m_diff": use["q123_9m_diff"], "scale_used": use["scale"],
            "p_ffo": (r.mcap / use["ttm"]) if (pd.notna(use["ttm"]) and use["ttm"] > 0) else np.nan,
            "pe": (r.mcap / r.net_income_ttm) if (pd.notna(r.net_income_ttm) and r.net_income_ttm > 0) else np.nan,
            "n_quarters_3m": use["n_q"],
        })

    out = pd.DataFrame(rows_out)
    out.to_csv(D / "reit-ffo.csv", index=False)
    ok = out[out.ffo_ttm.notna()]
    both = out[out.ttm_4q_vs_9m_diff.notna()]
    consistent = both[both.ttm_4q_vs_9m_diff.abs() < 0.02]
    print(f"真 FFO TTM 覆盖 {len(ok)}/29 家，市值占比 {ok.mcap.sum()/out.mcap.sum()*100:.2f}%")
    print(f"两路径互验：可互验 {len(both)} 家，<2% 一致 {len(consistent)} 家")
    if len(ok):
        print(f"覆盖样本 P/FFO = {ok.mcap.sum()/ok.ffo_ttm.sum():.2f}；对照覆盖 PE = {ok.mcap.sum()/ok.net_income_ttm.sum():.2f}")
    print(out.assign(ni=lambda d: (d.net_income_ttm / 1e8).round(1), ffo=lambda d: (d.ffo_ttm / 1e8).round(1),
                     nffo=lambda d: (d.norm_or_core_ffo_ttm / 1e8).round(1),
                     pe=lambda d: d.pe.round(1), pf=lambda d: d.p_ffo.round(2), diffpct=lambda d: (d.ttm_4q_vs_9m_diff * 100).round(2))
          [["symbol", "n_quarters_3m", "ttm_method", "ni", "ffo", "nffo", "pe", "pf", "diffpct", "ffo_basis"]].to_string(index=False))


if __name__ == "__main__":
    main()
