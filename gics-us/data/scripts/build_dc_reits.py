"""第 40 轮：数据中心 REIT（60108050）估值与运营专表构建（离线可复跑）。

来源：本地缓存 8-K EX-99（data/raw/reit_8k/）与 10-Q 主文档（data/raw/filings_html/），以及第 37 轮 reit-ffo.csv、reit-valuation.csv。
输出：data/dc-reits.csv（EQIX、DLR 两行）。
"""
import re
from pathlib import Path
import gzip
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
FDIR = D / "raw" / "filings_html"
TTM_QS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def row_tokens_floats(tr):
    """从整行文本按从左到右顺序切出数值 token（容忍括号拆 td、千分位、尾部 x、显式破折号占位）。"""
    txt = tr.get_text(" ", strip=True).replace("\u200b", "")
    lab = label_of(tr)
    if lab:
        txt = txt.replace(lab, "", 1)  # 剥掉首列标签（含 (2) 之类脚注号），避免把标签脚注当金额
    toks = re.findall(r"\(\s*[\d,.]+\s*\)|\d[\d,]*(?:\.\d+)?x?|—|-", txt)
    out = []
    for tk in toks:
        t = tk.strip()
        if t in ("—", "-"):
            out.append(0.0)
            continue
        neg = t.startswith("(")
        clean = t.strip("() ").replace(",", "").rstrip("x")
        try:
            v = float(clean)
            out.append(-v if neg else v)
        except ValueError:
            continue
    return out


def label_of(tr):
    cells = [" ".join(td.get_text(" ", strip=True).replace("\u200b", " ").split()) for td in tr.find_all(["td", "th"])]
    cells = [c for c in cells if c not in ("", "$")]
    return cells[0] if cells else ""


def eqix_4q():
    m = pd.read_csv(D / "raw" / "reit_8k" / "manifest.csv")
    q3f = Path(m[(m.symbol == "EQIX") & (m.win == "Q3_2026")].iloc[0].path)
    q1f = Path(m[(m.symbol == "EQIX") & (m.win == "Q1_2026")].iloc[0].path)
    affo, adj_ebitda, rcapex, sbc = {}, {}, {}, {}

    def parse_main(fpath, hdr3):
        s = BeautifulSoup(gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
        for tb in s.find_all("table"):
            if tb.find("table"):
                continue
            t = " ".join(tb.get_text(" ", strip=True).split())
            if "AFFO (9)(10)" in t and "Revenues" in t:
                for tr in tb.find_all("tr"):
                    lab = label_of(tr)
                    vals = [v for v in row_tokens_floats(tr) if v > 100][:3]
                    if lab.startswith("AFFO (") and len(vals) == 3:
                        for qk, v in zip(hdr3, vals):
                            if qk in TTM_QS:
                                affo[qk] = v * 1e6
                    elif lab.startswith("Adjusted EBITDA (") and len(vals) == 3:
                        for qk, v in zip(hdr3, vals):
                            if qk in TTM_QS:
                                adj_ebitda[qk] = v * 1e6

    parse_main(q3f, ["2026Q3", "2026Q2", "2025Q3"])
    parse_main(q1f, ["2026Q1", "2025Q4", "2025Q3"])

    # FFO→AFFO 调节表提 recurring capex 与 SBC（单位百万美元）
    for fpath, qpair in [(q3f, ("2026Q3", "2026Q2")), (q1f, ("2026Q1", "2025Q4"))]:
        s = BeautifulSoup(gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
        for tb in s.find_all("table"):
            t = tb.get_text(" ", strip=True)
            if "Non-real estate depreciation expense" in t and "Impairment charges" in t:
                for tr in tb.find_all("tr"):
                    lab = label_of(tr)
                    vals = row_tokens_floats(tr)
                    if lab.startswith("Recurring capital expenditures") and len(vals) >= 2:
                        rcapex[qpair[0]], rcapex[qpair[1]] = abs(vals[0]) * 1e6, abs(vals[1]) * 1e6
                    elif lab.startswith("Stock-based compensation expense") and len(vals) >= 2:
                        sbc[qpair[0]], sbc[qpair[1]] = vals[0] * 1e6, vals[1] * 1e6
                break
    assert affo == {"2026Q3": 1156e6, "2026Q2": 1168e6, "2026Q1": 1065e6, "2025Q4": 877e6}, f"EQIX affo {affo}"
    assert sum(adj_ebitda.values()) == 5148e6, f"EQIX adj ebitda {adj_ebitda}"
    assert len(rcapex) == 4 and len(sbc) == 4, f"EQIX rcapex/sbc {rcapex} {sbc}"
    return affo, adj_ebitda, rcapex, sbc


def dlr_5q():
    m = pd.read_csv(D / "raw" / "reit_8k" / "manifest.csv")
    p = Path(m[(m.symbol == "DLR") & (m.win == "Q3_2026") & m.filename.str.contains("ex99d1")].iloc[0].path)
    s = BeautifulSoup(gzip.open(p, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    qs5 = ["2026Q3", "2026Q2", "2026Q1", "2025Q4", "2025Q3"]
    # 金额行原单位为千美元，每股/倍数行原单位为美元或 x；统一只存“原表数值”，由 main 显式换算
    specs = [
        ("ffo_k", lambda l: l == "Funds From Operations"),
        ("core_ffo_ex_k", lambda l: l == "Core Funds From Operations (excluding net promote)"),
        ("net_promote_k", lambda l: l.startswith("Net promote")),
        ("affo_k", lambda l: l.startswith("Adjusted Funds From Operations (")),
        ("rcapex_k", lambda l: l.startswith("Recurring capital expenditures")),
        ("sbc_k", lambda l: l.startswith("Non-cash stock-based compensation expense")),
        ("adj_ebitda_k", lambda l: l.startswith("Adjusted EBITDA")),
        ("leverage_x", lambda l: l.startswith("Net Debt-to-Adjusted EBITDA")),
        ("affo_ps", lambda l: l.startswith("AFFO per share - diluted")),
        ("core_ffo_ex_ps", lambda l: l.startswith("Core FFO per share (excluding net promote) - diluted")),
        ("div_ps", lambda l: l.startswith("Dividends per share and common unit")),
    ]
    out = {}
    for tb in s.find_all("table"):
        if tb.find("table"):
            continue
        for tr in tb.find_all("tr"):
            lab = label_of(tr)
            for key, cond in specs:
                if key not in out and cond(lab):
                    vals = row_tokens_floats(tr)
                    if len(vals) >= 5:
                        cand = vals[:5]
                        # 排除误匹配：金额行要求主值绝对额 >100 千美元；比率/每股行要求合理范围
                        if key.endswith("_k") and key != "net_promote_k" and abs(cand[0]) < 100:
                            continue
                        out[key] = dict(zip(qs5, cand))
    for k, _ in specs:
        assert k in out, f"DLR metric missing {k}"
    assert abs(out["net_promote_k"]["2026Q2"] + 187871) < 0.01 and out["net_promote_k"]["2026Q3"] == 0
    assert abs(out["leverage_x"]["2026Q3"] - 5.2) < 0.01
    return out


def bs_val(cik_file, label):
    soup = BeautifulSoup(gzip.open(FDIR / cik_file, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")
    target = label.lower().rstrip(":")
    for tb in soup.find_all("table"):
        if tb.find("table"):
            continue
        t = tb.get_text(" ", strip=True).lower()
        if "total assets" not in t or "total liabilities" not in t or "goodwill" not in t:
            continue
        for tr in tb.find_all("tr"):
            lab0 = label_of(tr).lower().rstrip(":")
            if lab0 == target:
                vals = row_tokens_floats(tr)
                if vals:
                    return vals[0]
    raise RuntimeError(f"BS label not found: {label} in {cik_file}")


def main():
    ffo_df = pd.read_csv(D / "reit-ffo.csv")
    rv = pd.read_csv(D / "reit-valuation.csv")
    panel = pd.read_csv(D / "company-panel.csv")

    eq_affo, eq_ebitda, eq_rcapex, eq_sbc = eqix_4q()
    dl = dlr_5q()
    eq_f = "1101239_000110123926000180.html.gz"
    dl_f = "1297996_000110465926120710.html.gz"

    # EQIX 债务（百万美元，含融资租赁剔经营租赁）
    eq_d_m = sum(bs_val(eq_f, l) for l in [
        "Current portion of finance lease liabilities", "Current portion of mortgage and loans payable",
        "Current portion of senior notes", "Finance lease liabilities, less current portion",
        "Mortgage and loans payable, less current portion", "Senior notes, less current portion"])
    eq_cash_m = bs_val(eq_f, "Cash and cash equivalents")
    eq_nci_m = bs_val(eq_f, "Redeemable non-controlling interest")
    assert eq_d_m == 25025 and eq_cash_m == 2362, (eq_d_m, eq_cash_m)

    # DLR 债务（千美元）
    dl_d_k = sum(bs_val(dl_f, l) for l in [
        "Global revolving credit facilities, net", "Unsecured term loans, net",
        "Unsecured senior notes, net", "Secured and other debt, net"])
    dl_cash_k = bs_val(dl_f, "Cash and cash equivalents")
    dl_nci_k = bs_val(dl_f, "Noncontrolling interests") + bs_val(dl_f, "Redeemable noncontrolling interests")
    assert dl_d_k == 19494615 and dl_cash_k == 802903, (dl_d_k, dl_cash_k)
    dl_pref_liq_k = 755000.0  # 10-Q Preferred Stock 行注明 $755,000 清算优先权

    rows = []
    for sym, cik in [("EQIX", 1101239), ("DLR", 1297996)]:
        pr = panel[panel.symbol == sym].iloc[0]
        fr = ffo_df[ffo_df.symbol == sym].iloc[0]
        rvr = rv[rv.symbol == sym].iloc[0]
        mcap = float(pr.mcap)
        ffo_nareit = float(fr.ffo_ttm)
        if sym == "EQIX":
            affo_ttm = sum(eq_affo.values())
            affo_norm = affo_ttm  # EQIX 合资 fee 仅披露剔除后同比百分比，不给虚构扣减额；用每股指引锚交叉对照
            core_ex_ttm = None
            sbc_ttm = sum(eq_sbc.values())
            rcapex_ttm = sum(eq_rcapex.values())
            adj_ebitda_ttm = sum(eq_ebitda.values())
            debt, cash, pref, nci = eq_d_m * 1e6, eq_cash_m * 1e6, 0.0, eq_nci_m * 1e6
            company_lev = None  # 自算净债/Adj EBITDA 列展示
            shares = 98988000.0
            guide_mid = (43.71 + 44.11) / 2  # 43.91
            nonrec_capex_guide_low, nonrec_capex_guide_high = 4710e6, 5690e6
            fy_guide_low, fy_guide_high = 4340e6, 4380e6
            nonrec_note = "Non-recurring capex FY26 指引 $4.71–5.69B（47.1–56.9 亿美元，不含 xScale 与土地/地产收购），约为 recurring capex TTM（2.88 亿美元）的 18 倍"
        else:
            affo_ttm = sum(dl["affo_k"][q] for q in TTM_QS) * 1e3
            promote_usd = -sum(dl["net_promote_k"][q] for q in TTM_QS) * 1e3  # 正 187.871M
            affo_norm = affo_ttm - promote_usd
            core_ex_ttm = sum(dl["core_ffo_ex_k"][q] for q in TTM_QS) * 1e3
            assert abs(core_ex_ttm - float(fr.norm_or_core_ffo_ttm)) < 1000
            sbc_ttm = sum(dl["sbc_k"][q] for q in TTM_QS) * 1e3
            rcapex_ttm = -sum(dl["rcapex_k"][q] for q in TTM_QS) * 1e3
            adj_ebitda_ttm = sum(dl["adj_ebitda_k"][q] for q in TTM_QS) * 1e3
            debt, cash, pref, nci = dl_d_k * 1e3, dl_cash_k * 1e3, dl_pref_liq_k * 1e3, dl_nci_k * 1e3
            company_lev = dl["leverage_x"]["2026Q3"]  # 5.2
            shares = 374888000.0
            guide_mid = (8.30 + 8.35) / 2  # 8.325
            fy_guide_low, fy_guide_high = None, None
            nonrec_capex_guide_low = nonrec_capex_guide_high = None
            nonrec_note = "批发型为主，backlog 100% 口径 25 亿美元 / DLR 份额 18 亿美元创纪录；新签至起租加权平均滞后 17 个月"
            assert abs(affo_ttm - 2718722000.0) < 1, affo_ttm

        # 交叉核对 Nareit FFO 解析一致性
        if sym == "DLR":
            ffo_check = sum(dl["ffo_k"][q] for q in TTM_QS) * 1e3
            assert abs(ffo_check - ffo_nareit) < 1

        ev_usd = mcap + debt - cash + pref + nci
        price_self = mcap / shares
        rows.append({
            "symbol": sym, "cik": cik, "sub_industry_code": "60108050",
            "gics_sub_industry": "Data Center REITs", "bs_date": "2026-09-30",
            "mcap_usd": mcap, "common_shares": shares, "price_usd": price_self,
            "pe_self": mcap / float(pr.net_income_ttm), "ni_ttm_usd": float(pr.net_income_ttm),
            "ffo_ttm_nareit_usd": ffo_nareit, "p_ffo_nareit": mcap / ffo_nareit,
            "core_ffo_ex_promote_ttm_usd": core_ex_ttm,
            "p_core_ffo_ex_promote": (mcap / core_ex_ttm) if core_ex_ttm else None,
            "affo_ttm_usd": affo_ttm, "p_affo_reported": mcap / affo_ttm,
            "promote_in_ttm_usd": (-sum(dl["net_promote_k"][q] for q in TTM_QS) * 1e3) if sym == "DLR" else 0.0,
            "affo_ttm_norm_usd": affo_norm, "p_affo_norm": mcap / affo_norm,
            "sbc_ttm_usd": sbc_ttm, "affo_after_sbc_usd": affo_norm - sbc_ttm,
            "p_affo_after_sbc": mcap / (affo_norm - sbc_ttm),
            "recurring_capex_ttm_usd": rcapex_ttm, "recurring_capex_pct_of_affo_norm": rcapex_ttm / affo_norm * 100,
            "cfo_ttm_usd": float(rvr.cfo_ttm), "p_cfo": mcap / float(rvr.cfo_ttm),
            "total_debt_usd": debt, "cash_usd": cash, "preferred_liq_usd": pref, "nci_claim_usd": nci,
            "net_debt_usd": debt - cash, "ev_incl_nci_usd": ev_usd,
            "adj_ebitda_ttm_usd": adj_ebitda_ttm, "ev_adj_ebitda": ev_usd / adj_ebitda_ttm,
            "company_reported_net_lev_x": company_lev,
            "self_net_debt_to_adj_ebitda_x": (debt - cash) / adj_ebitda_ttm,
            "guidance_per_share_mid": guide_mid, "p_guidance_per_share": price_self / guide_mid,
            "fy_guide_affo_low_usd": fy_guide_low, "fy_guide_affo_high_usd": fy_guide_high,
            "nonrec_capex_guide_low_usd": nonrec_capex_guide_low, "nonrec_capex_guide_high_usd": nonrec_capex_guide_high,
            "ttm_div_ps_annualized_usd": (1.22 * 4) if sym == "DLR" else None,
            "notes_capex_or_backlog": nonrec_note,
        })

    out = pd.DataFrame(rows)
    out.to_csv(D / "dc-reits.csv", index=False)
    pd.set_option("display.max_columns", 60)
    print(out.T.to_string())

    msum = out.mcap_usd.sum()
    print("\n=== 2 家合并整体法 ===")
    for label, num, den in [
        ("PE_self", out.mcap_usd.sum(), out.ni_ttm_usd.sum()),
        ("P/FFO(Nareit)", msum, out.ffo_ttm_nareit_usd.sum()),
        ("P/AFFO 表观", msum, out.affo_ttm_usd.sum()),
        ("P/AFFO 正常化(DLR剔promote)", msum, out.affo_ttm_norm_usd.sum()),
        ("P/AFFO 再扣 SBC", msum, out.affo_after_sbc_usd.sum()),
        ("P/CFO", msum, out.cfo_ttm_usd.sum()),
        ("EV/Adj EBITDA", out.ev_incl_nci_usd.sum(), out.adj_ebitda_ttm_usd.sum()),
    ]:
        print(f"{label}: {num/den:.4f} -> {num/den:.2f}")

    print("\n=== 房地产子行业整体对照（reit-valuation.csv） ===")
    for sub_name, g in rv.groupby("gics_sub_industry"):
        pe = g.mcap.sum() / g.net_income_ttm.sum()
        pg = g[g.ffo_ttm_true.notna()]
        pffo = pg.mcap.sum() / pg.ffo_ttm_true.sum() if len(pg) else float("nan")
        pcfo = g.mcap.sum() / g.cfo_ttm.sum()
        print(f"{sub_name:38s} n={len(g):2d} ffo_cov={len(pg)} P/FFO={pffo:.2f} P/CFO={pcfo:.2f} PE={pe:.2f} mcap_亿={g.mcap.sum()/1e8:.1f}")


if __name__ == "__main__":
    main()
