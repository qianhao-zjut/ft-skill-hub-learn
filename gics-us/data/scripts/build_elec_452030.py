#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build data/elec-452030.csv for GICS 452030 (Electronic Equipment, Instruments & Components).

Offline build from cached SEC 10-K/10-Q HTML (data/raw/filings_html) and repo CSVs.
Key principle: fiscal windows are verified per company; repo '2026Q3' labels map to
different fiscal quarters (calendar Q3, FY26 Q4 for TEL/KEYS, missing FY26 Q4 for JBL).
Does not modify any upstream CSV.
"""
import gzip
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
FDIR = DATA / "raw" / "filings_html"

SUB_CODE = {
    "Electronic Equipment & Instruments": "45203010",
    "Electronic Components": "45203015",
    "Electronic Manufacturing Services": "45203020",
    "Technology Distributors": "45203030",
}

# Exact file cache keys (downloaded from SEC; see data/sources.md section 13)
FILES = {
    ("APH", "q3"): "820313_000110465926120646.html.gz",
    ("GLW", "q3"): "24741_000002474126000279.html.gz",
    ("COHR", "q3"): "820318_000082031826000023.html.gz",
    ("ROP", "q3"): "882835_000088283526000047.html.gz",
    ("CDW", "q3"): "1402057_000140205726000114.html.gz",
    ("TDY", "q3"): "1094285_000109428526000059.html.gz",
    ("ZBRA", "q3"): "877212_000162828026069444.html.gz",
    ("FLEX", "q3"): "866374_000086637426000042.html.gz",
    ("KEYS", "fy"): "1601046_000160104626000049.html.gz",
    ("KEYS", "q3"): "1601046_000160104626000036.html.gz",
    ("JBL", "fy"): "898293_000162828026067038.html.gz",
    ("JBL", "q3"): "898293_000162828026046138.html.gz",
    ("TEL", "fy"): "1385157_000110465926124497.html.gz",
    ("TEL", "q3"): "1385157_000110465926086509.html.gz",
}


def cell_text(td):
    return " ".join(td.get_text(" ", strip=True).split())


def row_label_and_vals(tr, exact_label, ncol):
    cells = [cell_text(td) for td in tr.find_all(["td", "th"])]
    cells = [c for c in cells if c not in ("", "$")]
    if not cells or cells[0] != exact_label:
        return None
    full = " ".join(tr.get_text(" ", strip=True).split())
    # strip the exact label prefix once (cells[0] is first cell)
    pos = full.find(exact_label)
    assert pos >= 0, exact_label
    rem = full[pos + len(exact_label):]
    # remove textual parentheticals like (Note 11), (gain), (loss) BEFORE numeric paren conversion
    rem = re.sub(r"\([A-Za-z][^()]*\)", " ", rem)
    for _ in range(4):
        rem_new = re.sub(r"\(\s*([+-]?[\d,.]+)\s*\)", r" -\1 ", rem)
        if rem_new == rem:
            break
        rem = rem_new
    assert "(" not in rem and ")" not in rem, f"unparsed parens in {exact_label}: {rem}"
    rem = rem.replace("—", " 0 ")
    vals = [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*(?:\.\d+)?", rem)]
    assert len(vals) == ncol, f"{exact_label}: expected {ncol} vals, got {vals}"
    return vals


class TableReader:
    def __init__(self, filename, required_labels, anchor_label, ncol, scale):
        html = gzip.open(FDIR / filename, "rt", encoding="utf-8", errors="ignore").read()
        from bs4 import BeautifulSoup
        s = BeautifulSoup(html, "html.parser")
        candidates = []
        for tb in s.find_all("table"):
            if tb.find("table"):
                continue
            labels = []
            for tr in tb.find_all("tr"):
                cs = [cell_text(td) for td in tr.find_all(["td", "th"])]
                cs = [c for c in cs if c not in ("", "$")]
                if cs:
                    labels.append(cs[0])
            if anchor_label in labels and all(l in labels for l in required_labels):
                candidates.append(tb)
        assert candidates, f"no IS table for {filename} anchor={anchor_label}"
        # keep tables where the anchor row actually parses to expected ncol numeric vals
        self.scale = scale
        self.ncol = ncol
        valid = []
        for tb in candidates:
            try:
                self.rows = tb.find_all("tr")
                _ = self.get(anchor_label, ncol)
                valid.append(tb)
            except AssertionError:
                continue
        assert valid, f"no parsable IS table for {filename} anchor={anchor_label}"
        self.tb = valid[0]
        self.rows = self.tb.find_all("tr")

    def get(self, label, ncol=None):
        ncol = ncol or self.ncol
        for tr in self.rows:
            v = row_label_and_vals(tr, label, ncol)
            if v is not None:
                return [x * self.scale for x in v]
        raise AssertionError(f"label not found: {label}")


def main():
    panel = pd.read_csv(DATA / "company-panel.csv")
    q = pd.read_csv(DATA / "company-quarterly.csv")
    sub = panel[panel.gics_sub_industry.isin(SUB_CODE)].copy()

    # Build per-company readers (units converted to USD millions internally)
    r = {
        "APH": TableReader(FILES[("APH", "q3")], ["Net sales", "Operating income", "Income before income taxes"], "Net income attributable to Amphenol Corporation", 4, 1.0),
        "GLW": TableReader(FILES[("GLW", "q3")], ["Net sales", "Operating income", "Income before income taxes"], "Net income attributable to Corning Incorporated", 4, 1.0),
        "COHR": TableReader(FILES[("COHR", "q3")], ["Revenues", "Cost of goods sold", "Research and development", "Selling, general and administrative", "Earnings Before Income Taxes", "Less: Dividends on Preferred Stock", "Gain on sale of business"], "Basic Earnings Per Share", 2, 1e-3),
        "ROP": TableReader(FILES[("ROP", "q3")], ["Net revenues", "Income from operations", "Earnings before income taxes"], "Net earnings", 4, 1.0),
        "CDW": TableReader(FILES[("CDW", "q3")], ["Net sales", "Operating income", "Income before income taxes"], "Net income", 4, 1.0),
        "TDY": TableReader(FILES[("TDY", "q3")], ["Net sales", "Operating income (loss)", "Income (loss) before income taxes"], "Net income (loss) attributable to Teledyne", 4, 1.0),
        "ZBRA": TableReader(FILES[("ZBRA", "q3")], ["Total Net sales", "Operating income", "Income before income tax"], "Net income", 4, 1.0),
        "FLEX": TableReader(FILES[("FLEX", "q3")], ["Net sales", "Operating income", "Income before income taxes"], "Net income", 4, 1.0),
    }

    # Standard 3M/3M companies -> extract current & prior 3M directly
    # std_map tuple: lrev, loi, lebt, lni(parent), qend, desc, ltax_exact_label, tax_parens_negative, lni_total
    std_map = {
        "APH": ("Net sales", "Operating income", "Income before income taxes", "Net income attributable to Amphenol Corporation", "2026-09-30", "日历2026Q3", "Provision for income taxes", True, "Net income"),
        "GLW": ("Net sales", "Operating income", "Income before income taxes", "Net income attributable to Corning Incorporated", "2026-09-30", "日历2026Q3", "Provision for income taxes (Note 11)", True, "Net income"),
        "ROP": ("Net revenues", "Income from operations", "Earnings before income taxes", "Net earnings", "2026-09-30", "日历2026Q3", "Income taxes", False, "Net earnings"),
        "CDW": ("Net sales", "Operating income", "Income before income taxes", "Net income", "2026-09-30", "日历2026Q3", "Income tax expense", True, "Net income"),
        "TDY": ("Net sales", "Operating income (loss)", "Income (loss) before income taxes", "Net income (loss) attributable to Teledyne", "2026-09-27", "13周财季2026Q3(9/27止)", "Provision (benefit) for income taxes", False, "Net income (loss) including noncontrolling interest"),
        "ZBRA": ("Total Net sales", "Operating income", "Income before income tax", "Net income", "2026-10-03", "13周财季截至10/3", "Income tax expense", False, "Net income"),
        "FLEX": ("Net sales", "Operating income", "Income before income taxes", "Net income", "2026-09-25", "FY27Q2(9/25止)", "Provision for income taxes", False, "Net income"),
    }
    recs = {}
    for sym, (lrev, loi, lebt, lni, qend, desc, ltax, tneg, ltot) in std_map.items():
        rd = r[sym]
        rv, oi, eb, ni = rd.get(lrev), rd.get(loi), rd.get(lebt), rd.get(lni)
        tv, nt = rd.get(ltax), rd.get(ltot)
        # convert reported tax line to positive-expense sign convention (benefit => negative expense)
        t26 = (-tv[0] if tneg else tv[0]) * 1e6
        t25 = (-tv[1] if tneg else tv[1]) * 1e6
        # exact identity: EBT - tax expense = net income including NCI (within $50k rounding for decimal tables)
        assert abs(eb[0] * 1e6 - t26 - nt[0] * 1e6) < 5e4, (sym, eb[0], t26 / 1e6, nt[0])
        assert abs(eb[1] * 1e6 - t25 - nt[1] * 1e6) < 5e4, (sym, eb[1], t25 / 1e6, nt[1])
        recs[sym] = dict(
            rev_26_usd=rv[0] * 1e6, rev_25_usd=rv[1] * 1e6,
            oi_26_usd=oi[0] * 1e6, oi_25_usd=oi[1] * 1e6,
            ebt_26_usd=eb[0] * 1e6, ebt_25_usd=eb[1] * 1e6,
            tax_26_usd=t26, tax_25_usd=t25,
            ni_26_usd=ni[0] * 1e6, ni_25_usd=ni[1] * 1e6,
            q_end_26=qend, q_end_25_prior_fiscal_desc=desc, window_note=desc,
            core_oi_26_usd=oi[0] * 1e6, core_oi_25_usd=oi[1] * 1e6,
            oneoff_note="GAAP主业口径（未另剔重组等小额项）",
        )

    # COHR (in $K -> $M via scale 1e-3; 2 columns [3M26, 3M25])
    c = r["COHR"]
    crv, ccogs, crd, csga = c.get("Revenues"), c.get("Cost of goods sold"), c.get("Research and development"), c.get("Selling, general and administrative")
    core_oi = [(crv[i] - ccogs[i] - crd[i] - csga[i]) * 1e6 for i in (0, 1)]
    # cross-check GAAP IS table identity: EBT - tax = Net Earnings
    eb, nitot, nip = c.get("Earnings Before Income Taxes"), c.get("Net Earnings"), c.get("Net Earnings Attributable to Coherent Corp.")
    assert abs((eb[0] - nitot[0]) - (-22.847)) < 1e-6
    assert abs((eb[1] - nitot[1]) - (-8.310)) < 1e-6
    pd_div = c.get("Less: Dividends on Preferred Stock")
    assert abs(pd_div[0] - 0.0) < 1e-9 and abs(pd_div[1] - 33.479) < 1e-6
    sale_gain = c.get("Gain on sale of business")
    # GAAP IS shows '( 115,211 )' in parens -> parsed -115.211 ($M); prior-year pre-tax gain = -parsed = +115.211
    prior_sale_gain_usd = -sale_gain[1] * 1e6
    assert abs(prior_sale_gain_usd - 115.211e6) < 1.0
    recs["COHR"] = dict(
        rev_26_usd=crv[0] * 1e6, rev_25_usd=crv[1] * 1e6,
        oi_26_usd=core_oi[0], oi_25_usd=core_oi[1],
        ebt_26_usd=eb[0] * 1e6, ebt_25_usd=eb[1] * 1e6,
        tax_26_usd=(eb[0] - nitot[0]) * 1e6, tax_25_usd=(eb[1] - nitot[1]) * 1e6,
        ni_26_usd=nip[0] * 1e6, ni_25_usd=nip[1] * 1e6,
        q_end_26="2026-09-30", q_end_25_prior_fiscal_desc="FY27Q1(7-9月)",
        window_note="FY27Q1(7-9月, 截至9/30)",
        core_oi_26_usd=core_oi[0], core_oi_25_usd=core_oi[1],
        oneoff_note=f"上年含卖业务税前收益{prior_sale_gain_usd/1e8:.5f}亿、优先股股息{pd_div[1]:.3f}百万今年归零",
    )

    # FY minus 9M companies: TEL, KEYS, JBL (all use 10-K FY cols [FY26, FY25, FY24] and 10-Q 9M cols index 2,3)
    fy_cfg = {
        "TEL": ("Net sales", "Operating income", "Income from continuing operations before income taxes", "Net income", None, "2026-09-25", "FY26Q4(9/25止, 7-9月)"),
        "KEYS": ("Total revenue", "Income from operations", "Income from continuing operations before taxes", "Net income", "Income from continuing operations, net of income taxes", "2026-10-31", "FY26Q4(10/31止, 8-10月)"),
        "JBL": ("Net revenue", "Operating income", "Income before income tax", "Net income attributable to Jabil Inc.", None, "2026-08-31", "FY26Q4(8/31止, 6-8月)"),
    }
    extra = {}
    for sym, (lrev, loi, lebt, lni, lnic, qend, desc) in fy_cfg.items():
        lebt_q = "Income before taxes" if sym == "KEYS" else lebt
        req_extra = ["Provision for income taxes"] if sym == "KEYS" else []
        fy = TableReader(FILES[(sym, "fy")], [lrev, loi, lebt] + req_extra, lni, 3, 1.0)
        q3 = TableReader(FILES[(sym, "q3")], [lrev, loi, lebt_q] + req_extra, lni, 4, 1.0)
        fv_rv, fv_oi, fv_ni = fy.get(lrev), fy.get(loi), fy.get(lni)
        q9_rv, q9_oi, q9_ni = q3.get(lrev), q3.get(loi), q3.get(lni)
        # EBT & tax: KEYS 10-K income tax provision row for exact ETR; others use EBT - NI
        if sym == "KEYS":
            # FY26 10-K has continuing EBT & tax provision; NI total includes disc ops (-1M FY26, -19M FY25)
            fv_eb, q9_eb = fy.get(lebt), q3.get(lebt_q)
            ebt_26, ebt_25 = (fv_eb[0] - q9_eb[2]) * 1e6, (fv_eb[1] - q9_eb[3]) * 1e6
            lt = fy.get("Provision for income taxes")
            qt = q3.get("Provision for income taxes")
            tax_26 = (lt[0] - qt[2]) * 1e6
            tax_25 = (lt[1] - qt[3]) * 1e6
            # total NI diff (includes tiny disc-ops) is recs ni_26; assert EBT_cont - tax close to total NI diff within disc-ops
            ni_tot_26 = (fv_ni[0] - q9_ni[2]) * 1e6
            assert abs((ebt_26 - tax_26) - ni_tot_26) <= 1.5e6
            extra["KEYS_fy_etr"] = fv_eb and (lt[0] / fv_eb[0])
            extra["KEYS_fy25_etr"] = lt[1] / fv_eb[1]
            extra["KEYS_ebt_fy26_usd"] = fv_eb[0] * 1e6
        else:
            fv_eb, q9_eb = fy.get(lebt), q3.get(lebt_q)
            ebt_26, ebt_25 = (fv_eb[0] - q9_eb[2]) * 1e6, (fv_eb[1] - q9_eb[3]) * 1e6
            # Exact income-tax expense row (avoid EBT - parent NI which mixes NCI / disc-ops into tax)
            if sym == "TEL":
                lt10k = fy.get("Income tax (expense) benefit")
                lt10q = q3.get("Income tax expense")
                # both printed in parens as negative expense on statement -> expense magnitude = -val
                tax_26, tax_25 = (-lt10k[0] - (-lt10q[2])) * 1e6, (-lt10k[1] - (-lt10q[3])) * 1e6
                nic_fy = fy.get("Income from continuing operations")
                nic_q = q3.get("Income from continuing operations")
                assert abs(ebt_26 - tax_26 - (nic_fy[0] - nic_q[2]) * 1e6) < 5e4, (sym, ebt_26, tax_26)
                assert abs(ebt_25 - tax_25 - (nic_fy[1] - nic_q[3]) * 1e6) < 5e4, (sym, ebt_25, tax_25)
            else:  # JBL: positive tax expense row 'Income tax expense'
                lt10k = fy.get("Income tax expense")
                lt10q = q3.get("Income tax expense")
                tax_26, tax_25 = (lt10k[0] - lt10q[2]) * 1e6, (lt10k[1] - lt10q[3]) * 1e6
                nit_fy = fy.get("Net income")
                nit_q = q3.get("Net income")
                assert abs(ebt_26 - tax_26 - (nit_fy[0] - nit_q[2]) * 1e6) < 5e4, (sym, ebt_26, tax_26, nit_fy[0])
                assert abs(ebt_25 - tax_25 - (nit_fy[1] - nit_q[3]) * 1e6) < 5e4, (sym, ebt_25, tax_25, nit_fy[1])
        recs[sym] = dict(
            rev_26_usd=(fv_rv[0] - q9_rv[2]) * 1e6, rev_25_usd=(fv_rv[1] - q9_rv[3]) * 1e6,
            oi_26_usd=(fv_oi[0] - q9_oi[2]) * 1e6, oi_25_usd=(fv_oi[1] - q9_oi[3]) * 1e6,
            ebt_26_usd=ebt_26, ebt_25_usd=ebt_25,
            tax_26_usd=tax_26, tax_25_usd=tax_25,
            ni_26_usd=(fv_ni[0] - q9_ni[2]) * 1e6, ni_25_usd=(fv_ni[1] - q9_ni[3]) * 1e6,
            q_end_26=qend, q_end_25_prior_fiscal_desc=desc, window_note=desc,
            core_oi_26_usd=(fv_oi[0] - q9_oi[2]) * 1e6, core_oi_25_usd=(fv_oi[1] - q9_oi[3]) * 1e6,
            oneoff_note="10-K全年减10-Q前9月差分补全",
        )
    # JBL core OI adding back restructuring + divestiture loss (positive = expense/loss)
    fy_j = TableReader(FILES[("JBL", "fy")], ["Restructuring, severance and related charges"], "Loss (gain) from the divestiture of businesses", 3, 1.0)
    q3_j = TableReader(FILES[("JBL", "q3")], ["Restructuring, severance and related charges"], "Loss (gain) from the divestiture of businesses", 4, 1.0)
    rst_q = [(fy_j.get("Restructuring, severance and related charges")[i] - q3_j.get("Restructuring, severance and related charges")[i + 2]) for i in (0, 1)]
    div_q = [(fy_j.get("Loss (gain) from the divestiture of businesses")[i] - q3_j.get("Loss (gain) from the divestiture of businesses")[i + 2]) for i in (0, 1)]
    assert abs(rst_q[0] - 9.0) < 1e-6 and abs(rst_q[1] - 37.0) < 1e-6
    assert abs(div_q[0] - 0.0) < 1e-6 and abs(div_q[1] - 98.0) < 1e-6
    recs["JBL"]["core_oi_26_usd"] += (rst_q[0] + div_q[0]) * 1e6
    recs["JBL"]["core_oi_25_usd"] += (rst_q[1] + div_q[1]) * 1e6
    recs["JBL"]["oneoff_note"] = "核心OI加回重组(9M vs 37M差分9 vs 37百万)与剥离损失差分(0 vs 98百万)；上年Q4剥离损失98百万压低基数"

    # Cross-check repo labels: NI26/NI25 match repo for all except JBL (missing 26Q3 & mislabeled 25Q3=146M)
    q_lookup = q.set_index(["symbol", "quarter"])
    rows = []
    for p in sub.itertuples():
        d = recs[p.symbol]
        sym = p.symbol
        ni_repo_26 = q_lookup.loc[(sym, "2026Q3"), "net_income"] if (sym, "2026Q3") in q_lookup.index else float("nan")
        ni_repo_25 = q_lookup.loc[(sym, "2025Q3"), "net_income"] if (sym, "2025Q3") in q_lookup.index else float("nan")
        rev_repo_26 = q_lookup.loc[(sym, "2026Q3"), "revenue"] if (sym, "2026Q3") in q_lookup.index else float("nan")
        rev_repo_25 = q_lookup.loc[(sym, "2025Q3"), "revenue"] if (sym, "2025Q3") in q_lookup.index else float("nan")
        if sym != "JBL":
            assert abs(ni_repo_26 - d["ni_26_usd"]) < 1e6, (sym, ni_repo_26, d["ni_26_usd"])
            assert abs(ni_repo_25 - d["ni_25_usd"]) < 1e6, (sym, ni_repo_25, d["ni_25_usd"])
        if sym not in ("JBL", "KEYS"):
            assert abs(rev_repo_26 - d["rev_26_usd"]) < 1e6, (sym, rev_repo_26, d["rev_26_usd"])
            assert abs(rev_repo_25 - d["rev_25_usd"]) < 1e6, (sym, rev_repo_25, d["rev_25_usd"])
        if sym == "KEYS":
            # KEYS repo NI matches FY-9M diff; KEYS repo rev is NaN
            assert pd.isna(rev_repo_26) and pd.isna(rev_repo_25)
        if sym == "JBL":
            assert ni_repo_25 == 146e6 and pd.isna(ni_repo_26)
            # JBL TTM must equal FY26 归母净利 (1,042M)
            assert abs(p.net_income_ttm - 1042e6) < 1.0
        if sym == "TEL":
            assert abs(p.net_income_ttm - 3253e6) < 1.0

        m = dict(d)
        m.update(dict(
            symbol=sym, security=p.security, cik=int(p.cik),
            sub_industry_code=SUB_CODE[p.gics_sub_industry], gics_sub_industry=p.gics_sub_industry,
            mcap_usd=float(p.mcap), weight=float(p.weight), pb_ratio=float(p.pb_ratio) if pd.notna(p.pb_ratio) else float("nan"),
            pe_futu=float(p.pe_futu) if pd.notna(p.pe_futu) else float("nan"),
            ni_ttm_usd=float(p.net_income_ttm), ttm_src=p.ttm_src,
            self_pe_ttm=float(p.mcap) / float(p.net_income_ttm),
            repo_rev_25q3_usd=rev_repo_25, repo_rev_26q3_usd=rev_repo_26,
            repo_ni_25q3_usd=ni_repo_25, repo_ni_26q3_usd=ni_repo_26,
        ))
        # computed metrics
        m["rev_yoy_pct"] = (m["rev_26_usd"] / m["rev_25_usd"] - 1) * 100
        m["ni_yoy_pct"] = (m["ni_26_usd"] / m["ni_25_usd"] - 1) * 100
        m["oi_yoy_pct"] = (m["oi_26_usd"] / m["oi_25_usd"] - 1) * 100
        m["core_oi_yoy_pct"] = (m["core_oi_26_usd"] / m["core_oi_25_usd"] - 1) * 100
        m["om_26_pct"] = m["oi_26_usd"] / m["rev_26_usd"] * 100
        m["om_25_pct"] = m["oi_25_usd"] / m["rev_25_usd"] * 100
        m["etr_26_pct"] = m["tax_26_usd"] / m["ebt_26_usd"] * 100
        m["etr_25_pct"] = m["tax_25_usd"] / m["ebt_25_usd"] * 100
        rows.append(m)

    df = pd.DataFrame(rows)
    # Company-specific extra columns (NaN for non-applicable rows, documented)
    df["rop_eq_gain_9m_usd"] = float("nan")
    df["rop_norm_ni_low_usd"] = float("nan")
    df["rop_norm_ni_high_usd"] = float("nan")
    df["norm_pe_low"] = float("nan")
    df["norm_pe_high"] = float("nan")
    df["pref_div_25_usd"] = float("nan")
    df["pref_div_26_usd"] = float("nan")
    df["ni_common_25_usd"] = float("nan")
    df["ni_common_26_usd"] = float("nan")
    df["sale_gain_25_pre_tax_usd"] = float("nan")

    # ROP normalization (TTM after-tax removal of 9M equity investment gain of $1,058.7M)
    rop_eq_gain_9m = 1058.7e6
    # verify against ROP IS reader
    rr = r["ROP"].get("Equity investment (gain) loss, net")
    assert abs((-rr[2]) * 1e6 - rop_eq_gain_9m) < 1.0
    idx = df.symbol == "ROP"
    ni_ttm_rop = df.loc[idx, "ni_ttm_usd"].iloc[0]
    # low normal PE endpoint: smaller after-tax removal (21% tax shield on gain) -> higher normal NI -> lower PE
    removal_aftertax_21 = rop_eq_gain_9m * (1 - 0.21)
    # high normal PE endpoint: removal net of disclosed ~$150M cash income taxes on transaction -> larger after-tax removal -> lower normal NI -> higher PE
    removal_aftertax_cashtax = rop_eq_gain_9m - 150.0e6
    # Method A: 21% tax shield -> larger normal NI -> lower PE; Method B: net of $150M cash tax -> smaller normal NI -> higher PE
    norm_ni_a = ni_ttm_rop - removal_aftertax_21       # 17.54127 亿美元
    norm_ni_b = ni_ttm_rop - removal_aftertax_cashtax  # 16.81800 亿美元
    assert norm_ni_a > norm_ni_b
    mcap_rop = df.loc[idx, "mcap_usd"].iloc[0]
    df.loc[idx, "rop_eq_gain_9m_usd"] = rop_eq_gain_9m
    df.loc[idx, "rop_norm_ni_low_usd"] = norm_ni_b
    df.loc[idx, "rop_norm_ni_high_usd"] = norm_ni_a
    df.loc[idx, "norm_pe_low"] = mcap_rop / norm_ni_a
    df.loc[idx, "norm_pe_high"] = mcap_rop / norm_ni_b
    df.loc[idx, "oneoff_note"] = "TTM含9M Indicor股权投资税前收益10.587亿(主要确认于26Q2)；正常化PE按21%税盾或公司披露1.5亿现金税扣减"

    # KEYS tax normalization sensitivity (FY26 full-year continuing EBT at FY25 reported 19.7% ETR)
    idxk = df.symbol == "KEYS"
    ebt_fy26 = extra["KEYS_ebt_fy26_usd"]
    ni_fy26_norm_tax = ebt_fy26 * (1 - extra["KEYS_fy25_etr"])
    mcap_keys = df.loc[idxk, "mcap_usd"].iloc[0]
    df.loc[idxk, "norm_pe_high"] = mcap_keys / ni_fy26_norm_tax
    df.loc[idxk, "norm_pe_low"] = df.loc[idxk, "self_pe_ttm"]
    # add note via separate column to not overwrite
    df["key_tax_sens_note"] = ""
    df.loc[idxk, "key_tax_sens_note"] = f"FY26有效税率{extra['KEYS_fy_etr']*100:.2f}% vs FY25 {extra['KEYS_fy25_etr']*100:.2f}%(10-K披露新加坡税务和解利好)；按上年税率折算FY26持续经营净利{ni_fy26_norm_tax/1e8:.2f}亿美元"

    # COHR preferred dividends & common-available NI
    idxc = df.symbol == "COHR"
    df.loc[idxc, "pref_div_25_usd"] = 33.479e6
    df.loc[idxc, "pref_div_26_usd"] = 0.0
    df.loc[idxc, "ni_common_25_usd"] = recs["COHR"]["ni_25_usd"] - 33.479e6
    df.loc[idxc, "ni_common_26_usd"] = recs["COHR"]["ni_26_usd"]
    df.loc[idxc, "sale_gain_25_pre_tax_usd"] = prior_sale_gain_usd

    out = DATA / "elec-452030.csv"
    df.to_csv(out, index=False)
    print(f"Wrote {out} rows={len(df)} cols={len(df.columns)}")
    show = ["symbol", "sub_industry_code", "q_end_26", "self_pe_ttm", "rev_yoy_pct", "ni_yoy_pct", "core_oi_yoy_pct", "etr_26_pct", "etr_25_pct"]
    print(df[show].to_string(index=False))

    # Print aggregate summaries for report writing
    print("\n=== Aggregate by group ===")
    groups = [(k, g) for k, g in df.groupby("gics_sub_industry")] + [("ALL11", df)]
    for name, g in groups:
        mcap = g.mcap_usd.sum()
        ni_ttm = g.ni_ttm_usd.sum()
        pe = mcap / ni_ttm
        # full-window paired (using complete fiscal Q from 10-K/10-Q for all in group)
        rev_y = (g.rev_26_usd.sum() / g.rev_25_usd.sum() - 1) * 100
        ni_y = (g.ni_26_usd.sum() / g.ni_25_usd.sum() - 1) * 100
        oi_y = (g.oi_26_usd.sum() / g.oi_25_usd.sum() - 1) * 100
        core_y = (g.core_oi_26_usd.sum() / g.core_oi_25_usd.sum() - 1) * 100
        # repo-label paired (only non-null both repo_ni_25q3 & repo_ni_26q3)
        pr = g[g.repo_ni_25q3_usd.notna() & g.repo_ni_26q3_usd.notna()]
        rp_ni_y = (pr.repo_ni_26q3_usd.sum() / pr.repo_ni_25q3_usd.sum() - 1) * 100
        prv = g[g.repo_rev_25q3_usd.notna() & g.repo_rev_26q3_usd.notna()]
        rp_rev_y = (prv.repo_rev_26q3_usd.sum() / prv.repo_rev_25q3_usd.sum() - 1) * 100
        print(f"{name:36s} n={len(g):2d} mcap={mcap/1e9:.3f}bn PE={pe:.2f} medPE={g.self_pe_ttm.median():.2f} repo_pair_n_NI={len(pr)} repo_pair_NI_yoy={rp_ni_y:.2f}% full_NI_yoy={ni_y:.2f}% | repo_rev_pair_n={len(prv)} repo_pair_rev_yoy={rp_rev_y:.2f}% full_rev_yoy={rev_y:.2f}% | full_OI_yoy={oi_y:.2f}% full_core_OI_yoy={core_y:.2f}% w_sum={g.weight.sum():.4f}")


if __name__ == "__main__":
    main()
