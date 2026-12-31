#!/usr/bin/env python3
"""201040 电气设备（20104010 电气部件与设备 6 家 + 20104020 重型电气设备 2 家）行业专表构建（第 44 轮，纯离线缓存）。

输入：
- data/company-panel.csv, data/company-quarterly.csv, data/subindustry-snapshot.csv, data/sector-snapshot.csv
- data/raw/elec_eq_8k/manifest.csv, periodic_manifest.csv（由 pull_201040_filings.py 采集）

口径规则：
1) 全部 8 家 TTM 均为 SEC 连续 4 季 sec_4q（2025Q4–2026Q3 标签窗口），company-quarterly 四季加总与 panel net_income_ttm 逐一相等。
   注意 EMR、ROK 财年止于 9/30：仓库 2025Q4/2026Q1/2026Q2/2026Q3 标签依次对应它们 FY26 的 Q1/Q2/Q3/Q4，因此 TTM = 各自 FY2026 全年；
   它们的 `2026Q3` 同比是**各自财年 Q4 同比**（区间同为 7/1–9/30 或 6/30–9/30），与日历 Q3 公司混合比较时须声明。
2) GEV 正常化 PE（最小干预：只扣 TTM 内两笔已核实巨额一次性，不加回无形资产摊销/重组/分拆成本）：
   - 10-K 税率调节表 `Changes in valuation allowance` 精确税项收益 2,600M（税后性质，无需再乘税率；公司头条宽口径写约 $2.9B，另给敏感性）。
   - Prolec GE 剩余 50% 股权重估税前收益 3,992M：10-Q Note 16 明确为 `nontaxable gain`，税后 = 税前 3,992M 全额扣除。
   - TTM 业务权益买卖净收益行合计 = Q4'25 150M + 9M26 4,481M = 4,631M 税前；扣除 Prolec 3,992M 后残余 639M 税前，
     按税率 0%（低扣税->高税后收益->高正常化PE）至 27.7%（GEV Q3'26 有效税率，低扣税反向）给正常化净利与 PE 区间。
3) 负基期（BE 2025Q3 归母 −2,296 万美元）不给同比百分比，记 NaN 并在正文写“由亏转盈”。其余公司非 GAAP 摊销/SBC 差异仅作对照列，不进主调整。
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
CODE_MAP = {"Electrical Components & Equipment": "20104010", "Heavy Electrical Equipment": "20104020"}
TTM_QS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]
Q8S = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def clean(s: str) -> str:
    return " ".join(str(s).replace("\u200b", "").replace("\xa0", " ").split())


def parse_num(s: str):
    t = clean(s).replace("$", "").replace(",", "").replace(" ", "").strip()
    if t in ("—", "–"):
        return 0.0
    neg = "(" in t or t.startswith("-") or t.endswith("-")
    t = t.replace("(", "").replace(")", "").lstrip("-").rstrip("-")
    if t.endswith("%"):
        t = t[:-1]
    if not re.fullmatch(r"\d+(?:\.\d+)?", t):
        return None
    v = float(t)
    return -v if neg else v


def tr_cells(tr) -> list[str]:
    return [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"], recursive=False)]


def row_vals(tr) -> list[float]:
    raw = tr_cells(tr)
    if not raw:
        return []
    li = next((i for i, c in enumerate(raw) if re.search(r"[A-Za-z●]", c) and c not in ("$", "●")), 0)
    vals = []
    rest = raw[li + 1:]
    i = 0
    while i < len(rest):
        c = rest[i]
        if c == "(" or (c.startswith("(") and not c.endswith(")")):
            buf = c
            i += 1
            while i < len(rest) and ")" not in rest[i]:
                buf += " " + rest[i]
                i += 1
            if i < len(rest):
                buf += " " + rest[i]
            tok = buf
        else:
            tok = c
        # look ahead for '%' standalone sign cell adjacent
        nxt = rest[i + 1] if (i + 1) < len(rest) else ""
        nxt2 = rest[i + 2] if (i + 2) < len(rest) else ""
        nxt_check = nxt if nxt.strip() else nxt2
        if "%" in tok or nxt_check.strip() == "%" or clean(tok) == "%" or "bps" in tok.lower():
            i += 1
            continue
        if re.fullmatch(r"20[12]\d", clean(tok)) or clean(tok) in ("F", "F*"):
            i += 1
            continue
        v = parse_num(tok)
        if v is not None:
            vals.append(v)
        i += 1
    return vals


def find_row(tb, pred):
    for tr in tb.find_all("tr"):
        cs = tr_cells(tr)
        if cs and pred(clean(cs[0]).lower()):
            return tr, cs[0]
    return None, None


def soup_of(path: str):
    return BeautifulSoup(gzip.open(path, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")


def gev_8k_rows(m8, win: str):
    fp = m8[(m8.symbol == "GEV") & (m8.win == win)].path.iloc[0]
    return list(soup_of(fp).find_all("table")), fp


def get_gev_metrics(m8, pm):
    q3_tabs, q3_fp = gev_8k_rows(m8, "Q3_2026")
    q4_tabs, q4_fp = gev_8k_rows(m8, "Q4_FY2025")
    q1_tabs, q1_fp = gev_8k_rows(m8, "Q1_2026")

    def row_in(tabs, pred):
        for tb in tabs:
            if "adjusted ebitda" not in clean(tb.get_text(" ", strip=True)).lower():
                continue
            tr, _ = find_row(tb, pred)
            if tr is not None:
                v = row_vals(tr)
                if len(v) == 4:
                    return v, tb
        raise AssertionError("GEV recon row not found")

    eb_q3, _ = row_in(q3_tabs, lambda l: l.startswith("adjusted ebitda (non-gaap)"))
    g_q3, _ = row_in(q3_tabs, lambda l: "gains" in l and "purchases and sales of business interests" in l)
    eb_q4, q4_tb = row_in(q4_tabs, lambda l: l.startswith("adjusted ebitda (non-gaap)"))
    g_q4, _ = row_in(q4_tabs, lambda l: "gains" in l and "purchases and sales of business interests" in l)

    # GEV Q3 表列序 [Q3'26, Q3'25, 9M26, 9M25]；Q4 表列序 [Q4'25, Q4'24, FY25, FY24]
    q3_adj26, q3_adj25, nine26, nine25 = eb_q3
    q4_adj25, _, fy25_adj = eb_q4[:3]
    ttm_adj_a = q4_adj25 + nine26
    ttm_adj_b = fy25_adj - nine25 + nine26
    assert abs(ttm_adj_a - ttm_adj_b) < 1e-6, (ttm_adj_a, ttm_adj_b)
    # business gains row in table is negative (deduction to add back): convert to positive pre-tax gains
    bg_ttm_pre_m = (-g_q4[0]) + (-g_q3[2])  # 150 + 4481
    # cross-check Q4 pre-tax gain via FY25 − 9M25: g_q4[2]=281, g_q3[3]=-131 => 281 - (-131)? FY25 row value is -281 -> check sign
    # table row value for Q4 col0 was (150) -> -150; FY25 col2 was (281) -> -281, 9M25 col3 was (131) -> -131. So FY25 - 9M25 magnitude = (-281) - (-131) = -150 -> abs diff = 150.
    bg_q4_check = abs((-g_q4[2]) - (-g_q3[3]))
    assert abs(bg_q4_check - (-g_q4[0])) < 1e-6, (bg_q4_check, g_q4)
    assert abs(ttm_adj_a - 5247) < 1e-6 and abs(bg_ttm_pre_m - 4631) < 1e-6

    # 10-K exact valuation allowance rate-rec line
    k_fp = pm[(pm.symbol == "GEV") & (pm.period_role == "fy2025_10k")].path.iloc[0]
    k_tables = soup_of(k_fp).find_all("table")
    va_m = None
    for tb in k_tables:
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "changes in valuation allowance" in tx and "effective tax rate" in tx or ("changes in valuation allowance" in tx and "(2,600)" in tx.replace(" ", "")):
            for tr in tb.find_all("tr"):
                cs = tr_cells(tr)
                if cs and clean(cs[0]).lower() == "changes in valuation allowance":
                    v = row_vals(tr)
                    if v and abs(abs(v[0]) - 2600) < 1:
                        va_m = abs(v[0])
    assert va_m is not None and abs(va_m - 2600) < 1e-6, va_m

    # 10-Q nontaxable Prolec gain & Q3 ETR
    q_fp = pm[(pm.symbol == "GEV") & (pm.period_role == "latest_periodic")].path.iloc[0]
    pq = clean(soup_of(q_fp).get_text(" ", strip=True))
    assert "nontaxable gain on the acquisition of Prolec GE" in pq
    assert "pre-tax gain of $ 3,992 million" in pq
    m_tr = re.search(r"effective tax rate was (27\.7)\s*%", pq)
    assert m_tr is not None
    etr_q3 = float(m_tr.group(1)) / 100.0

    prolec_at_m = 3992.0  # nontaxable => after-tax equals pre-tax
    res_pre_m = bg_ttm_pre_m - prolec_at_m  # 639M
    # 税率区间：t=27.7% 时残余税后最小(462.03M)->总扣除最小->正常化净利最大->PE最低；t=0 时反之
    norm_pe_list, norm_ni_list = [], []
    for t in (etr_q3, 0.0):
        ded_m = va_m + prolec_at_m + res_pre_m * (1 - t)
        norm_ni_m = 10368.0 - ded_m  # 与 panel GEV net_income_ttm 交叉核对在 main 内完成
        norm_ni_list.append(norm_ni_m)
        norm_pe_list.append(None)  # filled with actual mcap in main

    # GEV Q3 segment table (Power / Electrification / Wind GAAP vs organic)
    seg = {}
    for tb in q3_tabs:
        tx = clean(tb.get_text(" ", strip=True)).lower()
        if "power organic (non-gaap)" in tx and "electrification organic (non-gaap)" in tx and "wind organic (non-gaap)" in tx and len(tx) < 8000:
            for label, key in [("power (gaap)", "power_gaap"), ("electrification (gaap)", "elec_gaap"), ("wind (gaap)", "wind_gaap"),
                               ("power organic (non-gaap)", "power_org"), ("electrification organic (non-gaap)", "elec_org")]:
                tr, _ = find_row(tb, lambda l, L=label: l == L)
                if tr is not None:
                    seg[key] = row_vals(tr)
            rows = [(clean(tr_cells(tr)[0]).lower(), row_vals(tr)) for tr in tb.find_all("tr") if tr_cells(tr)]
            for idx, (lab, v) in enumerate(rows):
                if lab == "electrification (gaap)":
                    seg["elec_acq_row"] = rows[idx + 1][1]
                    break
            break
    assert seg.get("power_gaap") and seg.get("elec_gaap") and seg.get("wind_gaap"), seg
    assert abs(seg["elec_acq_row"][0] - 945) < 1e-6 and abs(seg["elec_acq_row"][2] - 212) < 1e-6, seg["elec_acq_row"]

    return {
        "gev_adj_ebitda_q3_26_usd": q3_adj26 * 1e6, "gev_adj_ebitda_q3_25_usd": q3_adj25 * 1e6,
        "gev_adj_ebitda_ttm_usd": ttm_adj_a * 1e6, "gev_adj_ebitda_q3_25_for_yoy_usd": q3_adj25 * 1e6,
        "gev_ttm_business_gains_pre_usd": bg_ttm_pre_m * 1e6,
        "gev_prolec_nontaxable_gain_usd": prolec_at_m * 1e6,
        "gev_tax_val_allow_exact_usd": va_m * 1e6, "gev_tax_benefit_headline_usd": 2.9e9,
        "gev_etr_q3": etr_q3, "gev_res_pre_usd": res_pre_m * 1e6,
        "gev_seg": seg,
        "src_gev_q3_8k": q3_fp, "src_gev_q4_8k": q4_fp, "src_gev_q1_8k": q1_fp,
    }


def get_adj_eps(m8):
    """返回 {symbol: (adj_eps_26, adj_eps_25, note)}，全部做表头/顺序断言。"""
    out = {}
    # ETN [3.68, 3.07, ...] header 2026,2025
    sp = soup_of(m8[(m8.symbol == "ETN") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        tr, _ = find_row(tb, lambda l: l.startswith("adjusted earnings per ordinary share"))
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 4 and abs(v[0] - 3.68) < 1e-6 and abs(v[1] - 3.07) < 1e-6:
                hdr = clean(tb.get_text(" ", strip=True))[:300]
                assert "2026" in hdr and "2025" in hdr and hdr.find("2026") < hdr.find("2025")
                out["ETN"] = (v[0], v[1], "调整后 EPS（剔无形摊销、并购处置与重组税后影响）")
                break
    # EMR header [2025 Q4, 2026 Q4]
    sp = soup_of(m8[(m8.symbol == "EMR") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        tx = clean(tb.get_text(" ", strip=True))
        if "2025 Q4" in tx and "2026 Q4" in tx:
            tr, _ = find_row(tb, lambda l: l.startswith("adjusted earnings per share"))
            if tr is not None:
                v = row_vals(tr)
                if len(v) >= 4 and abs(v[0] - 1.62) < 1e-6 and abs(v[1] - 1.86) < 1e-6:
                    out["EMR"] = (v[1], v[0], "持续经营调整后 EPS（财年 Q4，剔无形摊销/重组等）")
                    break
    # VRT Non-GAAP adjusted row last value is EPS; two tables for 2026 and 2025
    sp = soup_of(m8[(m8.symbol == "VRT") & (m8.win == "Q3_2026")].path.iloc[0])
    vrt_eps = {}
    for tb in sp.find_all("table"):
        tx = clean(tb.get_text(" ", strip=True))
        tr, _ = find_row(tb, lambda l: l.startswith("non-gaap adjusted"))
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 6 and abs(v[-1] - 2.21) < 1e-6 and "2026" in tx[:60]:
                vrt_eps[2026] = v[-1]
            elif len(v) == 6 and abs(v[-1] - 1.24) < 1e-6 and "2025" in tx[:60]:
                vrt_eps[2025] = v[-1]
    assert set(vrt_eps) == {2025, 2026}, vrt_eps
    out["VRT"] = (vrt_eps[2026], vrt_eps[2025], "Non-GAAP 调整后稀释 EPS（剔无形摊销/或有对价/并购费等）")
    # BE [Q3'26, Q2'26, Q3'25]
    sp = soup_of(m8[(m8.symbol == "BE") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        tr, _ = find_row(tb, lambda l: l == "non-gaap eps, diluted")
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 3 and abs(v[0] - 0.94) < 1e-6 and abs(v[2] - 0.15) < 1e-6:
                assert "Q3'25" in clean(tb.get_text(" ", strip=True))
                out["BE"] = (v[0], v[2], "Non-GAAP 稀释 EPS")
                break
    # AME [2.21, 1.89] header 2026,2025
    sp = soup_of(m8[(m8.symbol == "AME") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        tr, _ = find_row(tb, lambda l: l.startswith("adjusted diluted earnings per share"))
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 2 and abs(v[0] - 2.21) < 1e-6:
                out["AME"] = (v[0], v[1], "调整后稀释 EPS（加回税后并购无形摊销与交易成本）")
                break
    # ROK [3.88, 3.34, 13.42, 10.53]
    sp = soup_of(m8[(m8.symbol == "ROK") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        if "total sales" not in clean(tb.get_text(" ", strip=True)).lower():
            continue
        tr, _ = find_row(tb, lambda l: l.startswith("adjusted eps"))
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 4 and abs(v[0] - 3.88) < 1e-6 and abs(v[1] - 3.34) < 1e-6:
                out["ROK"] = (v[0], v[1], "Adjusted EPS（财年 Q4；另加回石棉环保与无形摊销）")
        # ROK Adjusted Income table
    rok_adj_inc = None
    for tb in sp.find_all("table"):
        tr, _ = find_row(tb, lambda l: l == "adjusted income")
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 4 and abs(v[0] - 432) < 1e-6 and abs(v[1] - 377) < 1e-6:
                rok_adj_inc = (v[0] * 1e6, v[1] * 1e6)
    assert rok_adj_inc is not None
    out["_rok_adj_inc"] = rok_adj_inc
    # ROK prior impairment & asbestos pre-tax from P&L table
    rok_imp = rok_asb = None
    for tb in sp.find_all("table"):
        if "total sales" not in clean(tb.get_text(" ", strip=True)).lower():
            continue
        tr_i, _ = find_row(tb, lambda l: l == "impairment of intangible assets")
        tr_a, _ = find_row(tb, lambda l: l == "net legacy asbestos and environmental charges")
        if tr_i is not None and tr_a is not None:
            vi, va = row_vals(tr_i), row_vals(tr_a)
            # table 3 P&L cols [Q4'26, Q4'25, FY26, FY25]
            if len(vi) == 4 and abs(abs(vi[1]) - 224) < 1e-6 and abs(abs(va[1]) - 141) < 1e-6:
                rok_imp, rok_asb = abs(vi[1]) * 1e6, abs(va[1]) * 1e6
    assert rok_imp and rok_asb
    out["_rok_pretax"] = (rok_imp, rok_asb)
    # GNRC
    sp = soup_of(m8[(m8.symbol == "GNRC") & (m8.win == "Q3_2026")].path.iloc[0])
    for tb in sp.find_all("table"):
        tr, _ = find_row(tb, lambda l: l.startswith("adjusted net income attributable to generac holdings inc. per common share"))
        if tr is not None:
            v = row_vals(tr)
            if len(v) == 4 and abs(v[0] - 2.54) < 1e-6 and abs(v[1] - 1.83) < 1e-6:
                out["GNRC"] = (v[0], v[1], "调整后稀释 EPS（公司 Adjusted net income 口径）")
                break
    assert all(k in out for k in ("ETN", "EMR", "VRT", "BE", "AME", "ROK", "GNRC")), list(out)
    return out


def main():
    p = pd.read_csv(D / "company-panel.csv")
    cq = pd.read_csv(D / "company-quarterly.csv")
    s = pd.read_csv(D / "subindustry-snapshot.csv")
    sec_snap = pd.read_csv(D / "sector-snapshot.csv")
    m8 = pd.read_csv(D / "raw" / "elec_eq_8k" / "manifest.csv")
    pm = pd.read_csv(D / "raw" / "elec_eq_8k" / "periodic_manifest.csv")

    sub = p[p.gics_sub_industry.isin(CODE_MAP)].sort_values("mcap", ascending=False).copy()
    assert len(sub) == 8 and set(sub.ttm_src) == {"sec_4q"} and sub.net_income_ttm.notna().all()
    syms = list(sub.symbol)

    # 四季加总 == panel TTM 净利（精确到百万美元级）
    for r in sub.itertuples():
        q4 = cq[(cq.symbol == r.symbol) & (cq.quarter.isin(TTM_QS))].net_income.sum()
        assert abs(q4 - r.net_income_ttm) < 1e6, (r.symbol, q4, r.net_income_ttm)

    gm = get_gev_metrics(m8, pm)
    eps_map = get_adj_eps(m8)
    rok_adj26, rok_adj25 = eps_map["_rok_adj_inc"]
    rok_imp_pre, rok_asb_pre = eps_map["_rok_pretax"]

    gev_ni_ttm_usd = float(sub[sub.symbol == "GEV"].net_income_ttm.iloc[0])
    gev_mcap_usd = float(sub[sub.symbol == "GEV"].mcap.iloc[0])
    tot_mcap = float(sub.mcap.sum())
    tot_ni = float(sub.net_income_ttm.sum())

    # 正常化 PE 区间计算（t=27.7% 给低 PE 端，t=0 给高 PE 端）
    norm_bounds = []
    for t in (gm["gev_etr_q3"], 0.0):
        ded = gm["gev_tax_val_allow_exact_usd"] + gm["gev_prolec_nontaxable_gain_usd"] + gm["gev_res_pre_usd"] * (1 - t)
        gni = gev_ni_ttm_usd - ded
        norm_bounds.append((ded, gni, gev_mcap_usd / gni, tot_mcap / (tot_ni - ded)))
    gev_pe_low, gev_pe_high = sorted([norm_bounds[0][2], norm_bounds[1][2]])
    sec_pe_low, sec_pe_high = sorted([norm_bounds[0][3], norm_bounds[1][3]])
    gev_ni_norm_low = min(norm_bounds[0][1], norm_bounds[1][1])
    gev_ni_norm_high = max(norm_bounds[0][1], norm_bounds[1][1])
    assert 3.0e9 < gev_ni_norm_low < 3.3e9 and 3.3e9 <= gev_ni_norm_high < 3.5e9, (gev_ni_norm_low, gev_ni_norm_high)
    assert gev_ni_norm_low <= gev_ni_norm_high

    # 公司头条 29 亿宽口径敏感性
    sens_bounds = []
    for t in (gm["gev_etr_q3"], 0.0):
        ded = gm["gev_tax_benefit_headline_usd"] + gm["gev_prolec_nontaxable_gain_usd"] + gm["gev_res_pre_usd"] * (1 - t)
        sens_bounds.append(gev_mcap_usd / (gev_ni_ttm_usd - ded))
    gev_pe_sens_low, gev_pe_sens_high = min(sens_bounds), max(sens_bounds)

    rows = []
    tot_dni = (sub.ni_26q3.sum() - sub.ni_25q3.sum())
    for r in sub.itertuples():
        sym = r.symbol
        q3_ni_yoy = (r.ni_26q3 / r.ni_25q3 - 1) if r.ni_25q3 > 0 else np.nan
        if sym == "GEV":
            e25, e26, eyoy, enote = np.nan, np.nan, np.nan, f"不披露调整后EPS；用公司Adjusted EBITDA（Q3 {gm['gev_adj_ebitda_q3_26_usd']/1e8:.2f}亿 vs {gm['gev_adj_ebitda_q3_25_usd']/1e8:.2f}亿美元，{(gm['gev_adj_ebitda_q3_26_usd']/gm['gev_adj_ebitda_q3_25_usd']-1):+.2%}）"
        else:
            e26, e25, enote = eps_map[sym]
            eyoy = e26 / e25 - 1
        row = {
            "symbol": sym, "security": r.security, "cik": int(r.cik),
            "gics_code4": CODE_MAP[r.gics_sub_industry], "gics_sub_industry": r.gics_sub_industry,
            "mcap_usd": r.mcap, "mcap_share_of_201040": r.mcap / tot_mcap,
            "pe_futu": r.pe_futu, "pe_self": r.mcap / r.net_income_ttm, "pb_ratio": r.pb_ratio,
            "ni_ttm_usd": r.net_income_ttm, "rev_ttm_usd": r.revenue_ttm,
            "ni_25q3_usd": r.ni_25q3, "ni_26q3_usd": r.ni_26q3,
            "delta_ni_q3_usd": r.ni_26q3 - r.ni_25q3, "delta_share_of_201040": (r.ni_26q3 - r.ni_25q3) / tot_dni,
            "q3_ni_yoy": q3_ni_yoy, "rev_25q3_usd": r.rev_25q3, "rev_26q3_usd": r.rev_26q3,
            "q3_rev_yoy": r.rev_26q3 / r.rev_25q3 - 1,
            "adj_eps_25": e25, "adj_eps_26": e26, "adj_eps_yoy": eyoy, "non_gaap_note": enote,
        }
        if sym == "GEV":
            row.update({k: v for k, v in gm.items() if k not in ("gev_seg", "src_gev_q3_8k", "src_gev_q4_8k", "src_gev_q1_8k")})
            row.update({"gev_norm_ni_min_usd": gev_ni_norm_low, "gev_norm_ni_max_usd": gev_ni_norm_high,
                        "gev_norm_pe_min": gev_pe_low, "gev_norm_pe_max": gev_pe_high,
                        "gev_norm_pe_sens_headline_min": gev_pe_sens_low, "gev_norm_pe_sens_headline_max": gev_pe_sens_high})
        if sym == "ROK":
            row.update({"rok_adj_income_q3_26_usd": rok_adj26, "rok_adj_income_q3_25_usd": rok_adj25,
                        "rok_adj_income_yoy": rok_adj26 / rok_adj25 - 1,
                        "rok_prior_impairment_pre_usd": rok_imp_pre, "rok_prior_asbestos_pre_usd": rok_asb_pre})
        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(D / "elec-201040.csv", index=False)

    # 子行业与板块汇总输出（供报告直接抄录）
    print("\n=== SUBINDUSTRY SUMMARY ===")
    for name, g in df.groupby("gics_sub_industry"):
        g_sorted = g.sort_values("mcap_usd", ascending=False)
        top = g_sorted.iloc[0]
        rev25, rev26 = g.rev_25q3_usd.sum(), g.rev_26q3_usd.sum()
        sn = s[s.gics_sub_industry == name].iloc[0]
        # 指数权重用市值推算并交叉 raw weight_index（sector 20 权重）
        sec_row = sec_snap[sec_snap.sector_code == 20].iloc[0] if "sector_code" in sec_snap.columns else None
        sec_w = float(sec_row.weight) if sec_row is not None and "weight" in sec_row else np.nan
        print(name, CODE_MAP[name], "n=", len(g), f"mcap_yi={g.mcap_usd.sum()/1e8:.2f}", f"ni_ttm_yi={g.ni_ttm_usd.sum()/1e8:.2f}",
              f"PE={g.mcap_usd.sum()/g.ni_ttm_usd.sum():.2f}", f"snap_ni_yoy={sn.ni_yoy_q3:.4%}", f"rev_yoy={rev26/rev25-1:.4%}",
              f"top1={top.symbol} mcap%={top.mcap_usd/g.mcap_usd.sum()*100:.2f} ni%={top.ni_ttm_usd/g.ni_ttm_usd.sum()*100:.2f}",
              f"raw_widx={sn.weight_index}")
    print("201040 total mcap yi", round(tot_mcap / 1e8, 2), "PE self", round(tot_mcap / tot_ni, 4), "PE futu mcap weighted?",
          "ni_ttm sum yi", round(tot_ni / 1e8, 4), "Q3 ni sum", round(df.ni_25q3_usd.sum() / 1e8, 4), round(df.ni_26q3_usd.sum() / 1e8, 4),
          "rev yoy all", round((df.rev_26q3_usd.sum() / df.rev_25q3_usd.sum() - 1) * 100, 4))

    print("\n=== COMPANY TABLE ===")
    show = df[["symbol", "gics_code4", "mcap_usd", "mcap_share_of_201040", "pe_futu", "pe_self", "pb_ratio", "ni_ttm_usd",
               "q3_rev_yoy", "q3_ni_yoy", "delta_share_of_201040", "adj_eps_25", "adj_eps_26", "adj_eps_yoy"]].copy()
    for c in ("mcap_usd", "ni_ttm_usd"):
        show[c] = (show[c] / 1e8).round(2)
    for c in ("mcap_share_of_201040", "q3_rev_yoy", "q3_ni_yoy", "delta_share_of_201040", "adj_eps_yoy"):
        show[c] = (show[c] * 100).round(2)
    for c in ("pe_futu", "pe_self", "pb_ratio"):
        show[c] = show[c].round(2)
    print(show.to_string(index=False))

    den_low = tot_ni - (gm["gev_tax_val_allow_exact_usd"] + gm["gev_prolec_nontaxable_gain_usd"] + gm["gev_res_pre_usd"] * (1 - gm["gev_etr_q3"]))
    den_high = tot_ni - (gm["gev_tax_val_allow_exact_usd"] + gm["gev_prolec_nontaxable_gain_usd"] + gm["gev_res_pre_usd"])
    share_low = min(gev_ni_norm_low / den_low, gev_ni_norm_high / den_high) * 100
    share_high = max(gev_ni_norm_low / den_low, gev_ni_norm_high / den_high) * 100
    assert 19.0 < share_low < share_high < 23.0, (share_low, share_high)
    print(json.dumps({
        "gev_pe_self": round(gev_mcap_usd / gev_ni_ttm_usd, 4),
        "gev_ni_norm_yi_range": [round(gev_ni_norm_low / 1e8, 2), round(gev_ni_norm_high / 1e8, 2)],
        "gev_norm_pe_range_10k": [round(gev_pe_low, 2), round(gev_pe_high, 2)],
        "gev_norm_pe_range_headline29": [round(gev_pe_sens_low, 2), round(gev_pe_sens_high, 2)],
        "sector_pe_self": round(tot_mcap / tot_ni, 2),
        "sector_norm_pe_range_10k": [round(sec_pe_low, 2), round(sec_pe_high, 2)],
        "ex_gev_7_pe": round((tot_mcap - gev_mcap_usd) / (tot_ni - gev_ni_ttm_usd), 2),
        "gev_mcap_share_pct": round(gev_mcap_usd / tot_mcap * 100, 2),
        "gev_gaap_ni_share_pct": round(gev_ni_ttm_usd / tot_ni * 100, 2),
        "gev_norm_ni_share_pct_range": [round(share_low, 2), round(share_high, 2)],
        "top4_delta_share_pct": round(df.sort_values("delta_ni_q3_usd", ascending=False).head(4).delta_ni_q3_usd.sum() / tot_dni * 100, 2),
    }, ensure_ascii=False, indent=2))

    print("\n=== 8Q SERIES (亿元) ===")
    raw_piv = cq[cq.symbol.isin(syms)].pivot_table(index="symbol", columns="quarter", values="net_income", aggfunc="sum")[Q8S] / 1e8
    raw_piv = raw_piv.loc[syms]
    piv = raw_piv.copy()
    piv.loc["8家合计"] = raw_piv.sum()
    piv.loc["剔GEV后7家"] = raw_piv.drop(index=["GEV"]).sum()
    piv.loc["20104010"] = raw_piv.loc[["ETN", "EMR", "VRT", "BE", "AME", "ROK"]].sum()
    print(piv.round(3).to_string())
    print("nonna counts", cq[cq.symbol.isin(syms) & cq.quarter.isin(Q8S)].groupby("quarter").net_income.count().to_dict())
    rev_piv = cq[cq.symbol.isin(syms)].pivot_table(index="symbol", columns="quarter", values="revenue", aggfunc="sum")[Q8S] / 1e8
    print("8Q rev sum 8yi:", (rev_piv.sum()).round(2).to_dict())

    print("\n=== GEV SEGMENTS RAW ===")
    print(json.dumps(gm["gev_seg"], ensure_ascii=False))


if __name__ == "__main__":
    main()
