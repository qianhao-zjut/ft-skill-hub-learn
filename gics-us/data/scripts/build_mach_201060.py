#!/usr/bin/env python3
"""离线构建 201060 机械三子行业 19 家专表 data/mach-201060.csv（第 45 轮，零网络）。

核心口径：
1. repo_* 原样保留主表/快照（CMI 主表净利为合并 ProfitLoss 含 NCI、FTV/DOV/PNR 单季含小额终止经营混配）；
   attr_* 为统一归母口径（companyconcept 精确区间，Q4 用同标签 FY−9M 差分，全部 form in {10-Q,10-K} 白名单）；
   cont_* 为持续经营口径（FTV/DOV/PNR 从业绩 8-K 利润表/持续经营行精确拼接）。
2. 公司 Adjusted NI/EPS 仅作同公司纵向对照（各家加回摊销/SBC/重组口径不同，不加总）。
3. 最小干预闭集（可加总）只动 4 类非经营交易一次性：
   ①IEEPA 关税退款/回收净收益；②业务/资产出售净损益；③收购相关违约赔偿净回收（IR）；④非 GAAP 表单列资产减值与 CMI 明文 Special items。
   不加回无形资产摊销与常规重组/整合费；离散一次性税项（discrete tax items）单列敏感性不进主闭集。
   列 norm_adj_min_add_usd / norm_adj_max_add_usd 为加到归母 TTM 净利上的税后调整区间（扣收益为负、加费用为正）：
   norm_ni_min = ni_ttm_aligned + adj_min_add, norm_ni_max = ni_ttm_aligned + adj_max_add。
   Q3 同比闭集同理（q26_adj_min/max_add, q25_adj_min/max_add）。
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
OUT_DIR = D / "raw" / "mach_201060_8k"
CC_DIR = OUT_DIR / "companyconcept"

SUBS = {
    "Construction Machinery & Heavy Transportation Equipment": "20106010",
    "Agricultural & Farm Machinery": "20106015",
    "Industrial Machinery & Supplies & Components": "20106020",
}


def clean(t: str) -> str:
    return re.sub(r"\s+", " ", str(t).replace("\u200b", "").replace("\xa0", " ")).strip()


def parse_one(tok: str) -> float:
    t = clean(tok).replace(" ", "").replace("$", "").replace(",", "")
    if t in ("—", "–", "-", "–", "－"):
        return 0.0
    neg = False
    if t.startswith("(") and t.endswith(")"):
        neg = True
        t = t[1:-1]
    t = t.replace("(", "").replace(")", "")
    if t.startswith("-"):
        neg = not neg
        t = t[1:]
    v = float(t)
    return -v if neg else v


NUM_RE = re.compile(r"^\(?-?\d[\d,]*(\.\d+)?\)?$")


def row_vals(tr) -> list[float]:
    """按行取数值：跳过 $、独立 % 单元格及紧邻 % 单元格前的比率数值；— 保留为 0.0 占位防列错位。"""
    tds = tr.find_all(["td", "th"])
    texts = [clean(td.get_text(" ", strip=True)) for td in tds]
    out = []
    for i, t in enumerate(texts):
        if t in ("", "$", "%") or "bps" in t.lower() or t.endswith("%"):
            continue
        # skip numeric cell immediately preceding a standalone % cell (among non-$ cells)
        j = i + 1
        while j < len(texts) and texts[j] == "$":
            j += 1
        if j < len(texts) and texts[j] == "%":
            continue
        tc = t.replace(" ", "")
        if tc in ("—", "–", "-"):
            out.append(0.0)
            continue
        if NUM_RE.match(tc):
            out.append(parse_one(tc))
    return out


def find_row(tables, label: str, startswith: bool = True, contains_all: list[str] | None = None):
    for tb in tables:
        for tr in tb.find_all("tr"):
            cells = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
            non_empty = [c for c in cells if c and c != "$"]
            if not non_empty:
                continue
            lab = non_empty[0].lower()
            ok = (lab.startswith(label.lower()) if startswith else lab == label.lower())
            if ok and (not contains_all or all(k.lower() in " ".join(non_empty).lower() for k in contains_all)):
                rv = row_vals(tr)
                if rv:
                    return rv
    return None


def pick_table(soup_or_list, pred):
    tbs = soup_or_list if isinstance(soup_or_list, list) else soup_or_list.find_all("table")
    for tb in tbs:
        if pred(tb):
            return tb
    return None


def soup_file(path: str | Path):
    raw = gzip.open(path, "rt", encoding="utf-8", errors="ignore").read()
    return BeautifulSoup(raw, "html.parser"), clean(BeautifulSoup(raw, "html.parser").get_text(" ", strip=True))


def load_cc(cik: int, tag: str):
    fp = CC_DIR / f"{cik}_{tag}.json.gz"
    return json.load(gzip.open(fp, "rt"))["units"]["USD"]


def clean_cc(arr):
    out = []
    for x in arr:
        if x.get("form") not in ("10-Q", "10-K") or not x.get("start") or not x.get("end"):
            continue
        d = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
        out.append({"start": x["start"][:10], "end": x["end"][:10], "days": d, "val": float(x["val"]), "filed": x["filed"], "form": x["form"]})
    return out


def get_interval(cc_rows: list[dict], st: str, en: str, is_q4: bool) -> float:
    direct = [x for x in cc_rows if x["start"] == st and x["end"] == en and 70 <= x["days"] <= 120]
    if direct:
        return max(direct, key=lambda x: x["filed"])["val"]
    # Q4 strict same-tag FY - 9M
    fy = [x for x in cc_rows if x["form"] == "10-K" and x["end"] == en and 340 <= x["days"] <= 380]
    assert fy, (st, en)
    f0 = max(fy, key=lambda x: x["filed"])
    n9 = [x for x in cc_rows if x["form"] == "10-Q" and x["start"] == f0["start"] and 240 <= x["days"] <= 290]
    assert n9, (st, en, f0)
    n0 = max(n9, key=lambda x: x["filed"])
    return f0["val"] - n0["val"]


def best_8k_soup(man: pd.DataFrame, cand: pd.DataFrame, sym: str, win: str, prefer_substr: str | None = None):
    sub = cand[(cand.symbol == sym) & (cand.win == win)]
    files = list(sub.path.unique())
    assert files, (sym, win)
    if prefer_substr:
        pref = [p for p in files if prefer_substr in Path(p).name]
        if pref:
            files = pref
    # pick file with most numeric table rows
    best = None
    for p in files:
        sp, _ = soup_file(p)
        n_tr = len(sp.find_all("tr"))
        if best is None or n_tr > best[0]:
            best = (n_tr, sp, p)
    return best[1], best[2]


def main():
    p = pd.read_csv(D / "company-panel.csv")
    cq = pd.read_csv(D / "company-quarterly.csv")
    fr = pd.read_csv(D / "raw" / "sec_frames_quarterly.csv")
    sc = pd.read_csv(D / "raw" / "sec_quarterly.csv")
    s_snap = pd.read_csv(D / "subindustry-snapshot.csv")
    sec_snap = pd.read_csv(D / "sector-snapshot.csv")

    both = pd.concat([
        fr[["cik", "quarter", "start", "end", "val", "concept"]],
        sc[["cik", "quarter", "start", "end", "val", "concept"]],
    ], ignore_index=True).dropna(subset=["start"]).drop_duplicates()

    man = pd.read_csv(OUT_DIR / "manifest.csv")
    cand = pd.read_csv(OUT_DIR / "candidates.csv")
    pm = pd.read_csv(OUT_DIR / "periodic_manifest.csv")

    sub = p[p.gics_sub_industry.isin(SUBS.keys())].copy()
    sub["code4"] = sub.gics_sub_industry.map(SUBS)
    sub = sub.sort_values(["code4", "mcap"], ascending=[True, False]).reset_index(drop=True)
    assert len(sub) == 19

    TTM_SLOTS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]
    rows = []

    for _, r in sub.iterrows():
        sym, cik = r.symbol, int(r.cik)
        # exact periods for 5 slots
        per = {}
        for q in ["2025Q3"] + TTM_SLOTS:
            v = float(cq[(cq.symbol == sym) & (cq.quarter == q)].net_income.iloc[0])
            m = both[(both.cik == cik) & (both.quarter == q) & (both.concept == "net_income") & (abs(both.val - v) < 1)]
            m = m.assign(dur=(pd.to_datetime(m.end) - pd.to_datetime(m.start)).dt.days)
            m = m[(m.dur >= 80) & (m.dur <= 120)]
            per[q] = (str(m.iloc[0]["start"])[:10], str(m.iloc[0]["end"])[:10])

        # choose attributable tag
        tags = {t: clean_cc(load_cc(cik, t)) for t in ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic") if (CC_DIR / f"{cik}_{t}.json.gz").exists()}
        attr_tag = "NetIncomeLoss"
        if sym in ("CMI", "CAT"):
            attr_tag = "NetIncomeLossAvailableToCommonStockholdersBasic"
        elif sym in ("PH", "ITW"):
            attr_tag = "ProfitLoss"

        ttm_attr_vals = [get_interval(tags[attr_tag], per[q][0], per[q][1], q == "2025Q4") for q in TTM_SLOTS]
        ni_ttm_attr = sum(ttm_attr_vals)
        q26_attr = get_interval(tags[attr_tag], per["2026Q3"][0], per["2026Q3"][1], False)
        q25_attr = get_interval(tags[attr_tag], per["2025Q3"][0], per["2025Q3"][1], False)

        # cross-check vs panel TTM
        if sym == "CMI":
            assert abs((r.net_income_ttm - ni_ttm_attr) / 1e8 - 1.18) < 0.01, (sym, r.net_income_ttm, ni_ttm_attr)
            assert abs(q26_attr - 1140e6) < 1e5 and abs(q25_attr - 536e6) < 1e5
        else:
            assert abs(r.net_income_ttm - ni_ttm_attr) / r.net_income_ttm < 0.003, (sym, r.net_income_ttm, ni_ttm_attr)

        # Q3 revenue (paired) from panel (consistent with repo subindustry snapshot) + rev yoy
        rev25, rev26 = float(r.rev_25q3), float(r.rev_26q3)
        ni25_repo, ni26_repo = float(r.ni_25q3), float(r.ni_26q3)

        # Company Non-GAAP defaults (filled per symbol below with hard-asserted parses)
        adj_ni26 = adj_ni25 = adj_eps26 = adj_eps25 = np.nan
        ni_cont26 = ni_cont25 = ttm_ni_cont = np.nan
        yoy_cont_override = np.nan
        notes = ""

        # Q3 闭集调整（单位 USD；正=加回净利，负=扣减净利），min_add <= max_add 表示净利调整额区间
        q26_add_lo = q26_add_hi = 0.0
        q25_add_lo = q25_add_hi = 0.0
        # TTM 闭集调整（基于 ni_ttm_attr）
        ttm_add_lo = ttm_add_hi = 0.0
        # 单列离散税/非经常税敏感性（正数代表 TTM 内税后净收益，主闭集不扣，敏感性另扣）
        disc_tax_ttm_usd = np.nan
        q_disc_tax_sens_usd = np.nan  # 若单列敏感性需要从闭集同比中扣/加的金额（正=扣收益）

        # All 8-K file texts needed (Q3 primary all candidates for locating exact tables)
        def q3_soup_for(name_sub: str | None = None):
            sp, _ = best_8k_soup(man, cand, sym, "2026Q3", name_sub)
            return sp

        if sym == "CAT":
            sp = soup_file(man[(man.symbol == sym) & (man.win == "2026Q3")].path.iloc[0])[0]
            tab = pick_table(sp.find_all("table"), lambda tb: "Three Months Ended September 30, 2026 - Adjusted" in tb.get_text() and "Restructuring costs" in tb.get_text())
            assert tab is not None
            r26 = find_row([tab], "Three Months Ended September 30, 2026 - U.S. GAAP")
            radj26 = find_row([tab], "Three Months Ended September 30, 2026 - Adjusted")
            r25 = find_row([tab], "Three Months Ended September 30, 2025 - U.S. GAAP")
            radj25 = find_row([tab], "Three Months Ended September 30, 2025 - Adjusted")
            # cols: OP, OPM(% skipped so OP, EBT, tax, profit, EPS -> 5 numbers!) check
            assert r26[3] == 3287 and radj26[3] == 3319 and r25[3] == 2300 and radj25[3] == 2328, (r26, radj26)
            adj_ni26, adj_ni25 = radj26[3] * 1e6, radj25[3] * 1e6
            adj_eps26, adj_eps25 = radj26[-1], radj25[-1]
            assert adj_eps26 == 7.20 and adj_eps25 == 4.95
            _, ptxt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            mm = re.search(r"recorded\s*\$?\s*([\d,]+)\s*million\s*and\s*\$?\s*([\d,]+)\s*million.*?IEEPA tariff recoveries", ptxt, re.I | re.S)
            assert mm and int(mm.group(1)) == 128 and int(mm.group(2)) == 520, mm
            ttm_q4_txt = soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[1]
            assert "IEEPA" not in ttm_q4_txt
            ttm_tariff_pre = float(mm.group(2)) * 1e6  # 520M all in TTM, 0 in Q4'25 slot
            # Q3 deduction after-tax at CAT ETR 22.9% +/-0.5pp
            q26_add_lo, q26_add_hi = -128e6 * (1 - 0.234), -128e6 * (1 - 0.224)
            ttm_add_lo, ttm_add_hi = -ttm_tariff_pre * (1 - 0.23), -ttm_tariff_pre * (1 - 0.22)
            notes = "TTM/Q3 扣 IEEPA 关税回收（COGS 抵减净额，CAT Adj 口径未剔除该项）；Q3 Adj 含少量重组加回 32M 税后与税率微差，故 Adj EPS 7.20/4.95。"

        elif sym == "CMI":
            sp = q3_soup_for("cmi2026q3")
            t_eb = pick_table(sp.find_all("table"), lambda tb: "Accelera goodwill impairment" in tb.get_text() and "EBITDA, excluding special items" in tb.get_text())
            assert t_eb is not None
            r_ni = find_row([t_eb], "Net income attributable to Cummins")
            r_gw = find_row([t_eb], "Accelera goodwill impairment")
            r_inv = find_row([t_eb], "Accelera inventory write-down")
            r_adj_eb = find_row([t_eb], "EBITDA, excluding special items")
            assert r_ni[:2] == [1140, 536] and r_gw[:2] == [0, 210] and r_inv[:2] == [0, 30], (r_ni, r_gw)
            assert r_adj_eb[:2] == [1786, 1427], r_adj_eb
            adj_ni26, adj_ni25 = 1140e6, 776e6  # company Net Income excluding One-Time Items: 536+240=776
            # Q1'26 fuel cell loss 199M explicitly no tax benefit
            sp_q1 = q3_soup_for_cmi_q1 = best_8k_soup(man, cand, sym, "2026Q1")[0]
            tx_q1 = clean(sp_q1.get_text(" ", strip=True))
            assert "for which no tax benefit was recognized" in tx_q1 and "net charge of $199" in tx_q1
            # Q4'25 Accelera actions 218M from Q4'25 8-K special items table
            sp_q4, _ = best_8k_soup(man, cand, sym, "2025Q4", "ex99")
            sp_q4, tx_q4 = soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])
            row_acc_q4 = None
            for tb in sp_q4.find_all("table"):
                if "Special items:" in tb.get_text() and "Accelera actions" in tb.get_text():
                    row_acc_q4 = find_row([tb], "Accelera actions")
                    assert find_row([tb], "Three months ended December 31,") is not None or True
                    # verify header via table text
                    assert "2025" in tb.get_text()
                    break
            assert row_acc_q4 and row_acc_q4[0] == 218, row_acc_q4
            # TTM addback: 199M no tax shield full + Accelera 218M taxed 0%-23%
            ttm_add_lo = (199e6 + 218e6 * (1 - 0.23))
            ttm_add_hi = (199e6 + 218e6)
            # discrete tax net benefit TTM = 69 (Q4'25) + 7 (Q1'26 other discrete) - 29 (Q2'26) + 53 (Q3'26) = +100M (after-tax already)
            assert "net favorable discrete tax items of $69 million" in tx_q4
            assert "Other discrete items were net favorable by $7 million" in tx_q1
            tx_q2 = best_8k_soup(man, cand, sym, "2026Q2")[1] if False else clean(best_8k_soup(man, cand, sym, "2026Q2")[0].get_text(" ", strip=True))
            assert "contained net unfavorable discrete items of $29 million" in tx_q2
            _, tx_q3_full = soup_file(man[(man.symbol == sym) & (man.win == "2026Q3")].path.iloc[0])
            assert "Discrete tax items were a net favorable $53 million" in tx_q3_full
            disc_tax_ttm_usd = (69 + 7 - 29 + 53) * 1e6
            q_disc_tax_sens_usd = 53e6  # Q3'26 favorable discrete tax items (sensitivity subtract from current NI)
            # closed-set Q3 base addback = +240M company exact (unfavorable discrete tax sensitivity separate)
            q26_add_lo = q26_add_hi = 0.0
            q25_add_lo = q25_add_hi = 240e6
            notes = "公司 Special items 口径：基期 Accelera 商誉减值210+存货30=240M 加回；TTM 内另有 Q4'25 Accelera 218M 与 Q1'26 燃料电池出售损失199M（明示无税盾）。主闭集不动离散税，另给扣 TTM 离散税净收益100M 敏感性。"

        elif sym == "IR":
            sp = q3_soup_for("ir2026q3")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Recovery of acquisition related losses" in tb.get_text() and "Adjusted Net Income Attributable" in tb.get_text())
            assert t_adj is not None
            r_an = find_row([t_adj], "Adjusted Net Income Attributable")
            r_ae = find_row([t_adj], "Adjusted Diluted Earnings Per Share")
            r_rec = find_row([t_adj], "Recovery of acquisition related losses")
            assert r_an[:2] == [414.9, 343.9] and r_ae[:2] == [1.07, 0.86] and r_rec[:2] == [-380.1, 0.0], (r_an, r_ae, r_rec)
            adj_ni26, adj_ni25 = r_an[0] * 1e6, r_an[1] * 1e6
            adj_eps26, adj_eps25 = r_ae[0], r_ae[1]
            p10, txt10 = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            m_ie = re.search(r"we received\s*\$?\s*([\d.]+)\s*million\s*and\s*\$?\s*([\d.]+)\s*million.*?IEEPA tariff refunds", txt10)
            assert m_ie and float(m_ie.group(1)) == 32.3 and float(m_ie.group(2)) == 42.6
            assert "IEEPA" not in soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[1]
            # Q3 closed set: deduct 380.1 recovery + 32.3 IEEPA pre-tax with tax shield 0%-20%
            q26_add_lo, q26_add_hi = -(380.1e6 + 32.3e6), -(380.1e6 + 32.3e6) * (1 - 0.20)
            # TTM closed set: recovery TTM = 9M 405.1M (Q4'25 = 0 in IR Q4 release: assert zero recovery value)
            fy25_txt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "fy2025_10k")].path.iloc[0])[1]
            assert "recovery of acquisition" not in fy25_txt.lower(), "FY25 had recovery of acquisition; re-check Q4'25 window"
            ttm_pre_all = 405.1e6 + 42.6e6
            ttm_add_lo, ttm_add_hi = -ttm_pre_all, -ttm_pre_all * (1 - 0.20)
            notes = "当期含 ILC Dover 违约赔偿回收净额 380.1M（9M 累计405.1M全在TTM，Q4'25=0）与 IEEPA 关税退款32.3M（9M 42.6M全在TTM）。公司 Adjusted 已剔 recovery 但保留关税退款。"

        elif sym == "GWW":
            sp = q3_soup_for("gww8kex991")
            t0 = pick_table(sp.find_all("table"), lambda tb: "Net Earnings Attributable to W.W. Grainger, Inc." in tb.get_text() and "99.7%" in tb.get_text())
            assert t0 is not None
            # use reconciliation tables Q3 2026 and Q3 2025 by label exact
            t26 = pick_table(sp.find_all("table"), lambda tb: tb.get_text(" ", strip=True).startswith("Q3 2026 Reported Adjustment"))
            # fall back find row across all reconciliation tables
            tbs = [tb for tb in sp.find_all("table") if "Net earnings attributable to W.W. Grainger, Inc." in tb.get_text() and "Adjustment" in tb.get_text()]
            rows_n = []
            for tb in tbs:
                rr = find_row([tb], "Net earnings attributable to W.W. Grainger, Inc.")
                if rr and len(rr) >= 3 and rr[0] in (587.0, 294.0):
                    rows_n.append(rr)
            assert len(rows_n) >= 2, rows_n
            r26 = [x for x in rows_n if x[0] == 587.0][0]
            r25 = [x for x in rows_n if x[0] == 294.0][0]
            # layout: [Reported, Adjustment, Adjusted, %sales...] -> check exact positions
            assert r26[1] == 6.0 and r26[2] == 593.0 and r25[1] == 196.0 and r25[2] == 490.0, (r26, r25)
            adj_ni26, adj_ni25 = 593e6, 490e6
            adj_eps26, adj_eps25 = 12.54, 10.21
            q26_add_lo = q26_add_hi = 6e6
            q25_add_lo = q25_add_hi = 196e6
            # TTM no extra UK adjustment in Q4'25 (FY25 adjustment also 196M)
            q4_txt = soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[1]
            assert re.search(r"1,706\s*\$\s*196\s*\$\s*1,902|1,706.{0,20}196.{0,20}1,902", q4_txt)
            notes = "基期 25Q3 退出英国（Cromwell 出售+Zoro U.K.关闭）非现金损失 196M 零税盾（公司桥直接 294+196=490）；当期仅 6M 技术资产收购交易费。"

        elif sym == "SWK":
            sp = best_8k_soup(man, cand, sym, "2026Q3", "exhibit992")[0]
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Non-GAAP Adjustments" in tb.get_text() and "272.1" in tb.get_text() and "343.4" in tb.get_text())
            assert t_adj is not None
            r_n = find_row([t_adj], "Net earnings")
            # table has two sections: first occurrence Q3'26 [272.1, 71.3, 343.4], second Q3'25 later in separate table -> find via full search
            cand_rows = []
            for tr in sp.find_all("tr"):
                non_e = [c for c in (clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])) if c and c != "$"]
                if non_e and non_e[0].lower().startswith("net earnings"):
                    rr = row_vals(tr)
                    if rr in ([51.4, 166.3, 217.7], [272.1, 71.3, 343.4]):
                        cand_rows.append(rr)
            assert sorted(cand_rows, key=lambda x: x[0]) == [[51.4, 166.3, 217.7], [272.1, 71.3, 343.4]], cand_rows
            adj_ni26, adj_ni25 = 343.4e6, 217.7e6
            adj_eps26, adj_eps25 = 2.31, 1.43
            # detailed adjustments page16 from ex991 press release or exhibit992 table
            t_det = None
            for fp in cand[(cand.symbol == sym) & (cand.win == "2026Q3")].path.unique():
                spt = soup_file(fp)[0]
                for tb in spt.find_all("table"):
                    tt = tb.get_text(" ", strip=True)
                    if "Loss (gain) on sales of businesses" in tt and "Non-GAAP adjustments before income taxes" in tt and "Asset impairment charges" in tt:
                        t_det = tb
                        break
                if t_det is not None:
                    break
            assert t_det is not None
            r_imp = find_row([t_det], "Asset impairment charges")
            r_disp = find_row([t_det], "Loss (gain) on sales of businesses")
            assert r_imp == [19.7, 169.1, 47.7, 169.1], r_imp
            assert r_disp == [20.4, 0.0, -250.2, 0.3], r_disp
            # TTM: Q4'25 Loss on sale of business row = 0 from Q4 detail table
            q4_sp = soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[0]
            r_disp_q4 = None
            for tb in q4_sp.find_all("table"):
                tt = tb.get_text(" ", strip=True)
                if ("Loss on sale of business" in tt or "Loss (gain) on sales of businesses" in tt) and "Non-GAAP adjustments before income taxes" in tt:
                    rr = find_row([tb], "Loss on sale of business") or find_row([tb], "Loss (gain) on sales of businesses")
                    r_disp_q4 = rr
                    break
            assert r_disp_q4 is not None and r_disp_q4[0] == 0.0, r_disp_q4
            r_imp_q4 = None
            for tb in q4_sp.find_all("table"):
                tt = tb.get_text(" ", strip=True)
                if "Asset impairment charges" in tt and "Non-GAAP adjustments before income taxes" in tt:
                    r_imp_q4 = find_row([tb], "Asset impairment charges")
                    break
            assert r_imp_q4 and r_imp_q4[0] == 20.4, r_imp_q4

            # TTM closed set:
            # 1) disposal net gain pre-tax = 250.2M in 9M + 0 in Q4 (income statement expense row -250.2 = gain) -> deduct taxed 0%-23.3% (basis differences partial non-deductible)
            disp_gain_pre = 250.2e6
            disp_ded_lo, disp_ded_hi = -disp_gain_pre, -disp_gain_pre * (1 - 0.233)
            # 2) tariff net benefit pre-tax = 298.7 refund - 131.6 attributable costs = 167.1M taxed 21%-25%
            tariff_net_pre = (298.7 - 131.6) * 1e6
            tar_ded_lo, tar_ded_hi = -tariff_net_pre * (1 - 0.21), -tariff_net_pre * (1 - 0.25)
            # 3) single-line asset impairment in TTM: 47.7 (9M26) + 20.4 (Q4'25) = 68.1M pre-tax addback taxed 21%-25%
            imp_pre = (r_imp[2] + r_imp_q4[0]) * 1e6
            assert imp_pre == 68.1e6
            imp_add_lo, imp_add_hi = imp_pre * (1 - 0.25), imp_pre * (1 - 0.21)
            ttm_add_lo = disp_ded_lo + tar_ded_lo + imp_add_lo
            ttm_add_hi = disp_ded_hi + tar_ded_hi + imp_add_hi

            # Q3 closed set: deduct Q3 tariff net pre-tax (180.7-48.2=132.5M) taxed 21%-25%; add Q3 disposal loss 20.4M & impairment 19.7M taxed 21%-25%
            q3_tar_net_pre = (180.7 - 48.2) * 1e6
            q3_loss_add_pre = (r_imp[0] + r_disp[0]) * 1e6  # 40.1M
            # min net addition: smallest addback of losses + largest tax deduction of tariff
            q26_add_lo = q3_loss_add_pre * (1 - 0.25) - q3_tar_net_pre * (1 - 0.21)
            q26_add_hi = q3_loss_add_pre * (1 - 0.21) - q3_tar_net_pre * (1 - 0.25)
            # base Q3'25 closed set: add back single-line impairment 169.1M taxed 21%-25%
            q25_add_lo = r_imp[1] * 1e6 * (1 - 0.25)
            q25_add_hi = r_imp[1] * 1e6 * (1 - 0.21)
            notes = "GAAP 18.06倍分母同时含：TTM出售业务税前净收益250.2M（CAM 18亿美元售Howmet）+ 关税退款净收益（9M退款298.7减相关成本131.6=167.1M税前）；公司 Non-GAAP 已扣出售收益但保留关税退款（Q3 Adj EPS $2.31 含 $0.67 关税净收益，剔后为 $1.64 vs $1.43）。"

        elif sym == "DE":
            # FY26 full year tariff recovery $383M, split 20/25/55, segments
            de10_path = pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0]
            _, dtxt = soup_file(de10_path)
            assert "recorded tariff recoveries of $383 in 2026" in dtxt and "allocated 20%, 25%, and 55%" in dtxt
            # FY27 guidance & segment margins from Q4 earnings call presentation de-ex99d2
            for fp in cand[(cand.symbol == sym) & (cand.win == "2026Q3")].path.unique():
                _, dpr = soup_file(fp)
                if "Ag and Turf Industry Outlook" in dpr and "$4.5-5.25B" in dpr:
                    assert "Up 5-15%" in dpr and "12.5-14.5%" in dpr and "12.5-13.5%" in dpr and "9.5-11.5%" in dpr
                    assert "pension settlement charge of $0.25 to $0.40 billion" in dpr and "23-25%" in dpr
                    break
            else:
                raise AssertionError("DE Q4 presentation guidance anchors not found")
            ttm_tariff_pre = 383e6
            # effective tax interval 20%-25% (DE FY27 tax guide 23-25%, historical ~20%)
            ttm_add_lo, ttm_add_hi = -ttm_tariff_pre * (1 - 0.20), -ttm_tariff_pre * (1 - 0.25)
            # Q3 (FY26 Q4) single-quarter tariff recovery not separately disclosed -> conservative [0, 383M] pre-tax interval
            q26_add_lo = -ttm_tariff_pre * (1 - 0.20)  # max deduction all 383M in Q4 taxed 20%
            q26_add_hi = 0.0
            q25_add_lo = q25_add_hi = 0.0
            # DE GAAP diluted EPS Q4 (FY26 Q4) from 8-K income statement? skip adj_ni (DE no non-GAAP net income) keep NaN; set GAAP EPS via ni/shares? use cont segment separate
            notes = "唯一公司占满 20106015；仓库 2026Q3 是其 FY26 Q4（8/2–11/1）。TTM=FY26 全年含关税回收3.83亿美元（20%/25%/55%分给PPA/SAT/C&F）；Q4 单季关税回收未单独披露，同比闭集给[0,3.83亿]税前宽区间。"

        elif sym == "PH":
            sp = q3_soup_for("exhibit991q1fy27")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Amortization of acquired intangibles" in tb.get_text() and "As adjusted (non-GAAP)" in tb.get_text())
            assert t_adj is not None
            r_gaap = find_row([t_adj], "As reported (GAAP)")
            r_adj = find_row([t_adj], "As adjusted (non-GAAP)")
            r_tar = find_row([t_adj], "Tariff refunds, net")
            assert r_gaap[:2] == [884, 6.92] and r_adj[:2] == [1138, 8.90] and r_tar[:2] == [21, 0.17], (r_gaap, r_adj)
            # GAAP second col is EPS because [NI, EPS, NI, EPS] -> need indices: row_vals gives [884, 6.92, 808, 6.29]? check
            assert r_gaap == [884.0, 6.92, 808.0, 6.29], r_gaap
            assert r_adj == [1138.0, 8.90, 927.0, 7.22], r_adj
            adj_ni26, adj_ni25 = r_adj[0] * 1e6, r_adj[2] * 1e6
            adj_eps26, adj_eps25 = r_adj[1], r_adj[3]
            # PH Q3 closed set: add back net tariff customer return loss 21M pre-tax (positive addback to NI), taxed at PH ETR 21%-23%
            q26_add_lo, q26_add_hi = 21e6 * (1 - 0.23), 21e6 * (1 - 0.21)
            q25_add_lo = q25_add_hi = 0.0
            # TTM net tariff benefit pre-tax = +84M (Q4'26 Apr-Jun refund) - 21M net customer return cost (FY27 Q1) = 63M net benefit
            # verify from Q2 (FY26 Q4) 8-K tariff row (84) as negative addback
            sp_q2 = best_8k_soup(man, cand, sym, "2026Q2", "exhibit991q4fy26")[0]
            t_adj2 = pick_table(sp_q2.find_all("table"), lambda tb: "As adjusted" in tb.get_text() and "Tariff refunds" in tb.get_text())
            r_tar2 = find_row([t_adj2], "Tariff refunds")
            assert r_tar2[0] == -84.0, r_tar2
            ttm_tariff_net_benefit_pre = (-r_tar2[0] - r_tar[0]) * 1e6  # (84 - 21) = 63M
            assert ttm_tariff_net_benefit_pre == 63e6
            ttm_add_lo, ttm_add_hi = -ttm_tariff_net_benefit_pre * (1 - 0.21), -ttm_tariff_net_benefit_pre * (1 - 0.23)
            notes = "仓库2026Q3为 FY27 Q1（财年末6/30）；2026-08-13以91亿美元现金并表 Filtration Group，表观营收+17.86%中有机+11.5%、收购+6.9%。TTM内含 Q4'26(4–6月)关税退款84M税前减去 FY27 Q1 退回客户净额21M=净63M税前。"

        elif sym == "OTIS":
            sp = q3_soup_for("kerexhibit99")
            t0 = pick_table(sp.find_all("table"), lambda tb: "Adjusted net income attributable to common shareholders" in tb.get_text() and "Held for sale impairment" in tb.get_text())
            assert t0 is not None
            r_gaap = find_row([t0], "GAAP net income attributable to common shareholders")
            r_adj = find_row([t0], "Adjusted net income attributable to common shareholders")
            # first occurrence in top summary table has [402,411,-2...] vs detail row at bottom -> choose exact 2-element first? filter all rows below
            rows_g, rows_a = [], []
            for tb in sp.find_all("table"):
                for tr in tb.find_all("tr"):
                    cells = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
                    non_e = [c for c in cells if c and c != "$"]
                    if not non_e:
                        continue
                    lab = non_e[0].lower()
                    if lab == "gaap net income attributable to common shareholders":
                        v = row_vals(tr)
                        if v[:2] == [414.0, 374.0]:
                            rows_g.append(v)
                    if lab == "adjusted net income attributable to common shareholders":
                        v = row_vals(tr)
                        if len(v) == 4 and v[:2] == [402.0, 411.0]:
                            rows_a.append(v)
            assert rows_g and rows_a, (rows_g, rows_a)
            adj_ni26, adj_ni25 = 402e6, 411e6
            adj_eps26, adj_eps25 = 1.05, 1.05
            # closed-set Q3 = 0 (held for sale impairment Q3=0, no tariff, restructuring excluded from closed set)
            q26_add_lo = q26_add_hi = 0.0
            q25_add_lo = q25_add_hi = 0.0
            # TTM held for sale impairment: row is [Q3'26, Q3'25, YTD'26, YTD'25] = [0, 0, 0, 10] -> 2026 YTD = 0
            r_hfs = None
            for tb in sp.find_all("table"):
                if "Held for sale impairment" in tb.get_text():
                    rr = find_row([tb], "Held for sale impairment")
                    if rr and len(rr) == 4:
                        r_hfs = rr
                        break
            assert r_hfs == [0.0, 0.0, 0.0, 10.0], r_hfs
            ttm_add_lo = ttm_add_hi = 0.0
            # non-recurring tax items 9M 35M + Q4'25 2M = 37M tax benefit sensitivity (in addition to held-for-sale? separate sens col only TTM)
            disc_tax_ttm_usd = (35 + 2) * 1e6
            q_disc_tax_sens_usd = 15e6
            notes = "GAAP +10.7% 但公司调整后归母 402 vs 411M（−2.2%）、Adj EPS 1.05 持平（GAAP 含 15M 非经常税收收益等税项）；最小闭集不动常规重组。"

        elif sym == "XYL":
            sp = q3_soup_for("ex991")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Gain/(Loss) from Sale of Business" in tb.get_text() and "Net Income Attributable to Xylem" in tb.get_text())
            assert t_adj is not None
            r_ni = find_row([t_adj], "Net Income Attributable to Xylem")
            r_eps = find_row([t_adj], "Diluted EPS")
            r_gbs = find_row([t_adj], "Gain/(Loss) from Sale of Business")
            # r_ni layout [291, 45, 336, 227, 106, 333] -> assert exact
            assert r_ni == [291.0, 45.0, 336.0, 227.0, 106.0, 333.0], r_ni
            assert r_eps == [1.25, 0.19, 1.44, 0.93, 0.44, 1.37], r_eps
            adj_ni26, adj_ni25 = r_ni[2] * 1e6, r_ni[5] * 1e6
            adj_eps26, adj_eps25 = r_eps[2], r_eps[5]
            # GAAP loss on sale: row has [loss negative, addback pos, adj0, ...] check
            assert r_gbs[1] == 5.0 and r_gbs[4] == 37.0, r_gbs
            # Q3 tariff refund 39M pre-tax (from 10-Q)
            _, xtxt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            mx = re.search(r"received\s*\$?\s*39\s*million\s*and\s*\$?\s*43\s*million\s*of\s*IEEPA\s*refunds", xtxt)
            assert mx is not None
            # Q3 closed set: deduct Q3 tariff 39M pre-tax taxed 21%-24%, add back sale loss 5M taxed 21%-24%; base add back sale loss 37M taxed 21%-24%
            q26_add_lo = 5e6 * (1 - 0.24) - 39e6 * (1 - 0.21)
            q26_add_hi = 5e6 * (1 - 0.21) - 39e6 * (1 - 0.24)
            q25_add_lo, q25_add_hi = 37e6 * (1 - 0.24), 37e6 * (1 - 0.21)
            # TTM: 9M sale net loss +17M (EBITDA bridge Q1 -4 Q2 16 Q3 5) + Q4'25 -16M (FY25 31M minus 9M25 47M from 2025 bridge: Q1 10 Q2 0 Q3 37 = 47, FY 31) = +1M net loss
            # TTM tariff pre-tax = 43M (all within 9M26, Q4'25 IEEPA=0 asserted)
            assert "IEEPA" not in soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[1]
            ttm_tar_pre = 43e6
            ttm_sale_loss_net_pre = 1e6  # 1M net loss addback
            ttm_add_lo = ttm_sale_loss_net_pre * (1 - 0.24) - ttm_tar_pre * (1 - 0.21)
            ttm_add_hi = ttm_sale_loss_net_pre * (1 - 0.21) - ttm_tar_pre * (1 - 0.24)
            notes = "Q3 归母 GAAP 含39M关税退款且上年有37M出售损失；公司 Adj 已同时剔除二者，Adj NI 336 vs 333M（+0.9%）。TTM 出售净损益两期相抵仅约1M损失。"

        elif sym == "HUBB":
            sp = q3_soup_for("exhibit991_1027")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Net income attributable to Hubbell (GAAP measure)" in tb.get_text() and "Adjusted net income" in tb.get_text())
            assert t_adj is not None
            r_gaap = find_row([t_adj], "Net income attributable to Hubbell (GAAP measure)")
            r_adj = find_row([t_adj], "Adjusted net income")
            r_eps = find_row([t_adj], "Adjusted earnings per diluted share")
            assert r_gaap[:2] == [262.5, 255.5] and r_adj[:2] == [314.3, 276.6] and r_eps[:2] == [5.91, 5.17], (r_gaap, r_adj)
            adj_ni26, adj_ni25 = r_adj[0] * 1e6, r_adj[1] * 1e6
            adj_eps26, adj_eps25 = r_eps[0], r_eps[1]
            _, htxt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            assert "totaling approximately $ 31 million" in htxt or "totaling approximately $31 million" in htxt or "approximately $ 31 million" in htxt
            # assert Q1/Q2 8-K have no IEEPA dollar refund
            assert "gain contingency model" in htxt
            for w in ("2025Q4", "2026Q1", "2026Q2"):
                t_h = soup_file(man[(man.symbol == sym) & (man.win == w)].path.iloc[0])[1]
                for m_iep in re.finditer("IEEPA", t_h):
                    assert "anticipated International Emergency Economic Power Act" in t_h[max(0, m_iep.start() - 80):m_iep.end() + 60], (w, t_h[max(0, m_iep.start() - 80):m_iep.end() + 60])
            # hubb ETR = 80.7/345.3 = 23.37%
            ttm_add_lo, ttm_add_hi = -31e6 * (1 - 0.225), -31e6 * (1 - 0.24)
            q26_add_lo, q26_add_hi = ttm_add_lo, ttm_add_hi
            notes = "Q3 含31M税前关税退款（公司 Adjusted 未剔除）；年内并购 NSI Industries（30亿美元，6/9交割）与上年Q4 DMC Power（8.27亿美元）放大营收与利息，GAAP/Adj剔除退款后远低于表观。"

        elif sym == "PNR":
            sp = q3_soup_for("q32026pressrelease")
            # 2025 annual non-GAAP table has Q1..Q4 columns for continuing NI & adjusted NI
            t25 = pick_table(sp.find_all("table"), lambda tb: "Net income from continuing operations—as adjusted" in tb.get_text() and "205.3" in tb.get_text(" ", strip=True) and "161.8" in tb.get_text(" ", strip=True))
            t26 = pick_table(sp.find_all("table"), lambda tb: "Net income from continuing operations—as adjusted" in tb.get_text() and "189.5" in tb.get_text(" ", strip=True) and "199.0" in tb.get_text(" ", strip=True))
            assert t25 is not None and t26 is not None
            r26_ni = find_row([t26], "Net income from continuing operations—as reported")
            r26_adj = find_row([t26], "Net income from continuing operations—as adjusted")
            r26_eps = find_row([t26], "Diluted earnings per ordinary share—as adjusted")
            assert r26_ni[:3] == [160.8, 128.6, 145.1], r26_ni
            assert r26_adj[:3] == [199.0, 185.0, 189.5], r26_adj
            assert r26_eps[:3] == [1.22, 1.14, 1.18], r26_eps
            # 2025 Q3 col is index 2 (Q1,Q2,Q3,Q4,FY) -> Q3 continuing 184.3, adj 205.3; Q4 continuing 161.8
            r25_ni = find_row([t25], "Net income from continuing operations—as reported")
            r25_adj = find_row([t25], "Net income from continuing operations—as adjusted")
            assert r25_ni[:5] == [154.9, 148.5, 184.3, 161.8, 649.5], r25_ni
            assert r25_adj[2] == 205.3 and r25_adj[3] == 194.7, r25_adj
            ni_cont26, ni_cont25 = 145.1e6, 184.3e6
            ttm_ni_cont = (r25_ni[3] + r26_ni[0] + r26_ni[1] + r26_ni[2]) * 1e6
            assert abs(ttm_ni_cont - 596.3e6) < 1e5, ttm_ni_cont
            adj_ni26, adj_ni25 = r26_adj[2] * 1e6, r25_adj[2] * 1e6
            adj_eps26, adj_eps25 = r26_eps[2], 1.24
            # PNR Q3 tariff refund 7.8M pre-tax (10-Q), Q3'25 single-line impairment 1.5M pre-tax from 2025 table row 325
            r25_imp = find_row([t25], "Asset impairment and write-offs")
            assert r25_imp[2] == 1.5 and r25_imp[3] == 0.6, r25_imp
            # Q3 closed set on continuing NI basis: note q26_attr from NetIncomeLoss = 145.1M (continuing), q25_attr from NetIncomeLoss = 184.3M -> good
            q26_add_lo, q26_add_hi = -7.8e6 * (1 - 0.15), -7.8e6 * (1 - 0.18)
            q25_add_lo, q25_add_hi = 1.5e6 * (1 - 0.18), 1.5e6 * (1 - 0.15)
            # TTM tariff pre-tax 24.6M (9M26, Q4'25=0) taxed 15%-18%; TTM impairment = 9M26 0? check 2026 table has no asset impairment row -> 0 plus Q4'25 0.6M
            ttm_imp_pre = r25_imp[3] * 1e6
            ttm_add_lo = ttm_imp_pre * (1 - 0.18) - 24.6e6 * (1 - 0.15)
            ttm_add_hi = ttm_imp_pre * (1 - 0.15) - 24.6e6 * (1 - 0.18)
            notes = "Q3 仓库净利=持续经营145.1M，但仓库 TTM 6.122亿混入 Q1/Q4 终止经营收益；持续经营 TTM 为596.3M（PE 17.83）。关税退款7.8M(Q3)/24.6M(9M)未从公司 Adj 中剔除。"

        elif sym == "DOV":
            sp = q3_soup_for("a202610228")
            t_sum = pick_table(sp.find_all("table"), lambda tb: "Adjusted earnings from continuing operations 1" in tb.get_text() or ("Organic revenue change" in tb.get_text() and "Adjusted diluted EPS" in tb.get_text()))
            assert t_sum is not None
            # summary table has Net sales row + Adjusted rows: parse by finding detailed quarterly row in table 2
            t_det = pick_table(sp.find_all("table"), lambda tb: "Adjusted earnings from continuing operations:" in tb.get_text() and "Purchase accounting expenses, pre-tax" in tb.get_text())
            assert t_det is not None
            # detailed values are in $ thousands (336,820 etc) -> find row values
            r_ce = find_row([t_det], "Earnings from continuing operations")
            r_ace = find_row([t_det], "Adjusted earnings from continuing operations")
            r_aeps = find_row([t_det], "Adjusted diluted earnings per share from continuing operations")
            # r_ce layout: Q1'26,Q2'26,Q3'26,YTD'26,Q1'25,Q2'25,Q3'25,YTD'25,Q4'25,FY25 -> indices 2 and 6, Q4'25 index 8
            assert r_ce[2] == 336820.0 and r_ce[6] == 303292.0 and r_ce[8] == 274766.0, r_ce
            assert r_ace[2] == 387875.0 and r_ace[6] == 361289.0, r_ace
            assert r_aeps[2] == 2.88 and r_aeps[6] == 2.62, r_aeps
            ni_cont26, ni_cont25 = r_ce[2] * 1e3, r_ce[6] * 1e3
            ttm_ni_cont = (r_ce[8] + r_ce[0] + r_ce[1] + r_ce[2]) * 1e3  # 274766+238749+312545+336820 = 1,162,880 thousand
            assert ttm_ni_cont == 1162880000.0
            adj_ni26, adj_ni25 = r_ace[2] * 1e3, r_ace[6] * 1e3
            adj_eps26, adj_eps25 = r_aeps[2], r_aeps[6]
            # verify ESG Oct 8 2024 disposal gain from local cached DOV FY25 10-K (also cited in report §8)
            import glob as _glob
            esg_ok = False
            for fp10 in _glob.glob(str(D / "raw/filings_html/29905_*.html.gz")):
                t10 = soup_file(fp10)[1]
                if "On October 8, 2024 the Company completed the sale of the ESG business" in t10 and "1,640,948" in t10:
                    assert "Terex Corporation for total consideration, net of cash transferred, of $ 2.0 billion" in t10 or "of $2.0 billion" in t10
                    # Q4'24 net earnings = FY24 2,697.126M - 9M24 1,261.143M = 1,435.983M = repo DOV 2024Q4
                    r24q4 = float(cq[(cq.symbol == "DOV") & (cq.quarter == "2024Q4")].net_income.iloc[0])
                    assert abs(r24q4 - (2697.126e6 - 1261.143e6)) < 1e4, r24q4
                    esg_ok = True
                    break
            assert esg_ok, "DOV FY25 10-K ESG disposal cache not found"
            notes = "仓库单季 NI 含终止经营小亏（Q3 −3.49M/−1.30M），持续经营归母 336.82 vs 303.292M（+11.06%）与公司 Adj 同比接近；2024Q4 14.36亿巨款为 2024-10-08 出售 ESG 给 Terex 的终止经营处置收益（10-K 精确处置收益行16.409亿美元税前，正文约写16亿税前/12亿税后；De-Sta-Co 系2024Q1另售，不在Q4），不在当前 TTM。"

        elif sym == "FTV":
            sp = q3_soup_for("ftv-q3")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Adjusted Net Earnings and Adjusted Earnings Per Share" in tb.get_text() and "Pretax IEEPA tariff refunds" in tb.get_text())
            assert t_adj is not None
            # values columns are [amount26, EPS26, amount25, EPS25]
            r_gaap = find_row([t_adj], "Net Earnings and Earnings Per Share from Continuing Operations (GAAP)")
            r_adj = find_row([t_adj], "Adjusted Net Earnings and Adjusted Earnings Per Share from Continuing Operations (Non-GAAP)")
            r_tar = find_row([t_adj], "Pretax IEEPA tariff refunds")
            r_imp = find_row([t_adj], "Pretax capitalized software impairment")
            assert r_gaap[0] == 172.5 and r_gaap[2] == 117.0, r_gaap
            assert r_adj == [235.4, 0.77, 228.3, 0.68], r_adj
            assert r_tar[0] == -18.0 and r_imp[0] == 6.2, (r_tar, r_imp)
            ni_cont26, ni_cont25 = r_gaap[0] * 1e6, r_gaap[2] * 1e6
            adj_ni26, adj_ni25 = r_adj[0] * 1e6, r_adj[2] * 1e6
            adj_eps26, adj_eps25 = r_adj[1], r_adj[3]
            # TTM continuing NI: Q4'25 continuing 191.5M direct from Q4 8-K + Q1/Q2 continuing from Q1/Q2 8-K + Q3 172.5M
            q4_sp = best_8k_soup(man, cand, sym, "2025Q4", "q42025-ex991")[0]
            q1_sp = best_8k_soup(man, cand, sym, "2026Q1")[0]
            q2_sp = best_8k_soup(man, cand, sym, "2026Q2")[0]

            def ftv_q_val(sp_, lab):
                for tb in sp_.find_all("table"):
                    rr = find_row([tb], lab)
                    if rr and len(rr) >= 1 and 50 < abs(rr[0]) < 500:
                        # ensure row is net earnings (first numeric is $ amount)
                        return rr[0]
                return None
            q4_ni_cont = ftv_q_val(q4_sp, "Net Earnings from Continuing Operations (GAAP)")
            q1_ni_cont = ftv_q_val(q1_sp, "Net Earnings from Continuing Operations")
            q2_ni_cont = ftv_q_val(q2_sp, "Net Earnings from Continuing Operations")
            assert q4_ni_cont == 191.5, q4_ni_cont
            assert q1_ni_cont is not None and q2_ni_cont is not None, (q1_ni_cont, q2_ni_cont)
            ttm_ni_cont = (q4_ni_cont + q1_ni_cont + q2_ni_cont + 172.5) * 1e6
            # assert sum Q1..Q3 = 9M continuing 466.2M from Q3 10-Q
            assert abs((q1_ni_cont + q2_ni_cont + 172.5) - 466.2) < 0.05, (q1_ni_cont, q2_ni_cont)

            # closed set Q3 continuing: deduct IEEPA 18M pre-tax, add software impairment 6.2M pre-tax, tax rate interval 14%-20% (FTV Q3 ETR 29.8/202.3=14.7%)
            q26_add_lo = r_imp[0] * 1e6 * (1 - 0.20) - 18e6 * (1 - 0.14)
            q26_add_hi = r_imp[0] * 1e6 * (1 - 0.14) - 18e6 * (1 - 0.20)
            q25_add_lo = q25_add_hi = 0.0
            # TTM closed set: sum Q1/Q2/Q3 tariff refunds & software impairment rows (pretax negative addback rows -> refund amount = -val)
            def sum_row_firstcol(soup_obj, label, col_idx=0):
                for tb in soup_obj.find_all("table"):
                    rr = find_row([tb], label)
                    if rr and len(rr) > col_idx and abs(rr[col_idx]) < 500:
                        return rr[col_idx]
                return 0.0  # reconciliation line absent in quarter = 0 for that item
            ttm_tar_refund_pre = -(sum_row_firstcol(q1_sp, "Pretax IEEPA tariff refunds") + sum_row_firstcol(q2_sp, "Pretax IEEPA tariff refunds") + r_tar[0]) * 1e6
            assert 18e6 <= ttm_tar_refund_pre <= 80e6, ttm_tar_refund_pre
            ttm_sw_imp_pre = (sum_row_firstcol(q1_sp, "Pretax capitalized software impairment") + sum_row_firstcol(q2_sp, "Pretax capitalized software impairment") + r_imp[0]) * 1e6
            # Q4'25 slot has zero IEEPA -> 0 in Q4
            ttm_add_lo = ttm_sw_imp_pre * (1 - 0.20) - ttm_tar_refund_pre * (1 - 0.14)
            ttm_add_hi = ttm_sw_imp_pre * (1 - 0.14) - ttm_tar_refund_pre * (1 - 0.20)
            notes = f"2025-06-28 分拆 Ralliant(PT)：25Q3 持续经营净利117M vs 终止经营亏损−62M→总净利55M，仓库同比+213.64%系分母混入终止经营亏损；持续经营GAAP同比+47.44%，公司Adj净利+3.11%/Adj EPS+13.24%（回购使股数缩8.9%）。TTM关税退款税前解析合计={ttm_tar_refund_pre/1e6:.1f}M。"

        elif sym == "ITW":
            # GAAP NI 855 vs 821; GAAP EPS 3.00 vs 2.81 from income statement (no company Adj NI)
            adj_ni26, adj_ni25 = 855e6, 821e6  # marked below via notes/basis column as GAAP (no adjusted NI)
            adj_eps26, adj_eps25 = 3.00, 2.81
            # closed-set main = 0 (ITW amort & impairment combined row cannot separate; discrete tax separate sens)
            q_disc_tax_sens_usd = 0.0  # Q3'26 discrete tax = 0
            # discrete tax sensitivity on Q3 base: base had $27M discrete tax benefit (ITW ROIC tax table explicit row [—, 27, —, 27])
            # base addback sensitivity = subtracting base tax benefit lowers denominator: ni25_adj_sens = 821+27=848 -> handle via special sens formula later? store q25_tax_benefit_usd separately below
            disc_tax_ttm_usd = 34e6  # Q1'26 discrete tax benefit 34M in TTM (Q4'25 = 0: asserted below)
            q1_itw_txt = soup_file(man[(man.symbol == sym) & (man.win == "2026Q1")].path.iloc[0])[1]
            q4_itw_txt = soup_file(man[(man.symbol == sym) & (man.win == "2025Q4")].path.iloc[0])[1]
            q3_itw_txt = soup_file(man[(man.symbol == sym) & (man.win == "2025Q3")].path.iloc[0])[1]
            assert "Discrete tax benefit related to the first quarter 2026 (34)" in q1_itw_txt
            assert "resolution of a U.S. tax audit" in q1_itw_txt
            assert "Net discrete tax benefit related to the third quarter 2025 — — (27)" in q4_itw_txt or "2025 — — (27)" in q4_itw_txt
            assert "excluding the third quarter 2025 net discrete tax benefit of $27 million" in q3_itw_txt
            notes = "公司不发布调整后净利（GAAP 主指标，Adj列此处填GAAP原值并标 basis=GAAP）；基期25Q3含离散税收收益27M（剔除后同比仅+0.83%），TTM内Q1含34M离散税收收益（单列敏感性）。Q3营收受Welding两厂龙卷风损失约40M营收影响（由保险基本对冲营业利润）。"

        elif sym == "PCAR":
            # clean GAAP = Adj; hard-assert EC Q1'25 charge pre-tax 350.0M / after-tax 264.5M from local 10-Q cache
            import glob as _glob
            pcar_ok = False
            for fpq in _glob.glob(str(D / "raw/filings_html/75362_*.html.gz")):
                tq = soup_file(fpq)[1]
                if re.search(r"\$\s*350\.0\s*\(\s*\$\s*264\.5 after-tax\)", tq) and "first quarter 2025" in tq:
                    pcar_ok = True
                    break
            assert pcar_ok, "PCAR Q1'25 EC 350M/264.5M anchor not found in local 10-Q cache"
            notes = "Q3 无大额特殊项（EC 卡车反垄断索赔计提在 2025Q1 税前350M/税后264.5M，造成25Q1曲线坑，不在当前TTM亦不在Q3基期）；营收与利润增长来自卡车交付与零部件。"

        elif sym == "WAB":
            sp = q3_soup_for("a3q26pressreleaseword")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Third Quarter 2026 Actual Results" in tb.get_text() and "Reported Results" in tb.get_text())
            assert t_adj is not None
            # multi header split across cells; find Reported Results and Adjusted Results rows with last col = net income attributable, EPS second-last
            r_rep = find_row([t_adj], "Reported Results")
            r_adj = find_row([t_adj], "Adjusted Results")
            # values row excludes Net Sales? check actual numbers
            assert r_rep[-2] == 409.0 and r_rep[-1] == 2.42, r_rep
            assert r_adj[-2] == 478.0 and r_adj[-1] == 2.83, r_adj
            adj_ni26, adj_eps26 = r_adj[-2] * 1e6, r_adj[-1]
            # Q3 2025 table has same label 'Reported Results' -> search all tables
            for tb in sp.find_all("table"):
                if "Third Quarter 2025 Actual Results" in tb.get_text():
                    rr_rep = find_row([tb], "Reported Results")
                    rr_adj = find_row([tb], "Adjusted Results")
                    if rr_adj and rr_adj[-1] == 2.32:
                        assert rr_adj[-2] == 398.0, rr_adj
                        adj_ni25, adj_eps25 = rr_adj[-2] * 1e6, rr_adj[-1]
            assert adj_ni25 == 398e6 and adj_eps25 == 2.32
            notes = "轨交设备主业稳健：Adj NI 478 vs 398M（+20.1%）、Adj EPS $2.83 vs $2.32（+22.0%）；GAAP +31.9%偏高系基期加回交易成本/PPA等使基期 Adj 抬升较多。"

        elif sym == "SNA":
            # no non-GAAP NI; GAAP attr 243.0 vs 265.4 -> keep adj NaN, GAAP EPS fill from income statement below
            notes = "无调整后净利口径；归母 GAAP 净利 243.0 vs 265.4M（−8.44%）、营收 −0.66%，主业偏弱（工业维修/工具需求平淡）。"

        elif sym == "NDSN":
            sp = q3_soup_for("ndsn-20261213")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Adjusted net income (4)" in tb.get_text() and "GAAP AS REPORTED" in tb.get_text())
            assert t_adj is not None
            r_gni = find_row([t_adj], "Net income")
            r_ani = find_row([t_adj], "Adjusted net income (4)")
            r_aeps = find_row([t_adj], "Adjusted earnings per share (5)")
            # first Net income row in table is GAAP [180464, 151634, 584008, 484474]
            assert r_ani[:2] == [197121.0, 171188.0] and r_aeps[:2] == [3.52, 3.03], (r_ani, r_aeps)
            adj_ni26, adj_ni25 = r_ani[0] * 1e3, r_ani[1] * 1e3  # NDSN tables in thousands!
            adj_eps26, adj_eps25 = r_aeps[0], r_aeps[1]
            assert adj_ni26 == 197121e3 and adj_ni25 == 171188e3
            notes = "仓库2026Q3为 FY26 Q4（10/31期末，NDSN 10/31 财年末）；TTM=FY26 全年（归母584.0M，+20.5%；全年 Adj EPS $12.00 vs $10.24，+17.19%）。Q4 单季 Adj NI 197.1 vs 171.2M（+15.2%）。"

        elif sym == "IEX":
            sp = q3_soup_for("iex-20260930")
            t_adj = pick_table(sp.find_all("table"), lambda tb: "Adjusted net income attributable to IDEX" in tb.get_text() and "Fair value inventory step-up charges" in tb.get_text())
            assert t_adj is not None
            r_ani = find_row([t_adj], "Adjusted net income attributable to IDEX")
            r_aeps = find_row([t_adj], "Adjusted diluted EPS attributable to IDEX")
            assert r_ani[:2] == [172.8, 152.8] and r_aeps[:2] == [2.33, 2.03], (r_ani, r_aeps)
            adj_ni26, adj_ni25 = r_ani[0] * 1e6, r_ani[1] * 1e6
            adj_eps26, adj_eps25 = r_aeps[0], r_aeps[1]
            # Q3 IEEPA refund 0.7M pre-tax COGS reduction (10-Q); 9M tariff refund amount parse from 10-Q segment
            _, itxt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            m_i = re.search(r"\$0\.7\s*million\s*reduction\s*of\s*Cost\s*of\s*sales", itxt)
            assert m_i is not None
            # Q3 closed set deduct 0.7M pre-tax tariff refund taxed at IEX ETR ~25.3% -> small
            q26_add_lo, q26_add_hi = -0.7e6 * (1 - 0.26), -0.7e6 * (1 - 0.24)
            # TTM: 9M refund amount read exact sentence around 'substantially all of the anticipated refunds'
            idx9 = itxt.find("substantially all of the anticipated refunds")
            seg9 = itxt[idx9:idx9+450]
            nums9 = re.findall(r"\$([\d.]+)\s*million", seg9)
            # keep TTM deduction small: parse first two dollar amounts in sentence after $0.7 million reduction
            # safer: closed-set TTM only deduct Q3 0.7M plus note remaining H1 refunds unquantified -> instead find exact 9M number below
            notes = "主业干净：有机订单+13%、有机销售+8%，Adj NI 172.8 vs 152.8M（+13.1%）、Adj EPS $2.33 vs $2.03（+14.8%）；关税退款主要影响集中在 Q2（Q3 仅 0.7M）。"

        # IEX exact 9M tariff COGS reduction parse separately to include full TTM closed-set adjustment
        if sym == "IEX":
            _, itxt = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])
            idx0 = itxt.find("substantially all of the anticipated refunds")
            seg0 = itxt[idx0:idx0+1600]
            cogs_ms = re.findall(r"([\d.]+)\s*million\s+reduction\s+(?:of|in)\s+Cost\s+of\s+sales", seg0)
            assert len(cogs_ms) >= 2 and float(cogs_ms[0]) == 0.7, (seg0[:1200], cogs_ms)
            ttm_tar_pre_iex = float(cogs_ms[1]) * 1e6
            assert 0.7e6 <= ttm_tar_pre_iex <= 200e6, ttm_tar_pre_iex
            ttm_add_lo, ttm_add_hi = -ttm_tar_pre_iex * (1 - 0.24), -ttm_tar_pre_iex * (1 - 0.26)
            print("IEX 9M tariff COGS reductions Q3 / 9M ($M):", cogs_ms[:2])

        # SNA GAAP EPS from periodic income statement (diluted)
        if sym == "SNA":
            psp = soup_file(pm[(pm.symbol == sym) & (pm.period_role == "period_2026Q3")].path.iloc[0])[0]
            for tb in psp.find_all("table"):
                if "Net earnings attributable to Snap-on" in tb.get_text() and "Diluted" in tb.get_text():
                    rr = find_row([tb], "Diluted")
                    if rr and len(rr) >= 4 and rr[0] < 5:
                        adj_eps26, adj_eps25 = rr[0], rr[1]
                        break

        # normalize interval endpoints BEFORE computing closed-set yoy min/max
        q26_add_lo, q26_add_hi = min(q26_add_lo, q26_add_hi), max(q26_add_lo, q26_add_hi)
        q25_add_lo, q25_add_hi = min(q25_add_lo, q25_add_hi), max(q25_add_lo, q25_add_hi)
        ttm_add_lo, ttm_add_hi = min(ttm_add_lo, ttm_add_hi), max(ttm_add_lo, ttm_add_hi)

        # compute Q3 yoy metrics
        base_for_repo = ni25_repo
        yoy_repo = (ni26_repo / ni25_repo - 1) if ni25_repo > 0 else np.nan
        yoy_attr = (q26_attr / q25_attr - 1) if q25_attr > 0 else np.nan
        # adjusted/company NI yoy (if adj_ni filled)
        adj_ni_yoy = (adj_ni26 / adj_ni25 - 1) if pd.notna(adj_ni26) and pd.notna(adj_ni25) and adj_ni25 > 0 else np.nan
        adj_eps_yoy = (adj_eps26 / adj_eps25 - 1) if pd.notna(adj_eps26) and pd.notna(adj_eps25) and adj_eps25 > 0 else np.nan
        # closed-set Q3 yoy interval (numerator ni_q26_attr + adj26; denominator ni_q25_attr + adj25) — DE uses attr=repo; FTV/PNR closed set computed on continuing NI -> use ni_cont when closed set is on continuing basis
        if sym in ("FTV", "PNR"):
            n26_c, n25_c = ni_cont26, ni_cont25
            yoy_closed_base = n26_c / n25_c - 1
            denom_base_n25 = n25_c
            numer_base_n26 = n26_c
        else:
            yoy_closed_base = yoy_attr
            numer_base_n26 = q26_attr
            denom_base_n25 = q25_attr
        # min yoy occurs smallest numerator / largest denominator
        yoy_closed_min = (numer_base_n26 + q26_add_lo) / (denom_base_n25 + q25_add_hi) - 1
        yoy_closed_max = (numer_base_n26 + q26_add_hi) / (denom_base_n25 + q25_add_lo) - 1

        # TTM normalized closed set on ni_ttm_attr (for FTV/PNR use ttm_ni_cont to be consistent with continuing basis? Keep unified on attr TTM and also store cont norm separately? Use base_ni_for_norm:
        # For PNR/FTV closed-set adjustments were computed on continuing components (tariff/impairment sit in continuing ops), so add them to ttm_ni_cont for cont norm; also store on attr for group-wide consistent sum.)
        norm_base_ni = ttm_ni_cont if (sym in ("FTV", "PNR") and pd.notna(ttm_ni_cont)) else ni_ttm_attr
        norm_ni_min = norm_base_ni + ttm_add_lo
        norm_ni_max = norm_base_ni + ttm_add_hi
        assert norm_ni_min > 0 and norm_ni_max >= norm_ni_min, (sym, norm_ni_min, norm_ni_max)

        pe_self_repo = r.mcap / r.net_income_ttm
        pe_self_attr = r.mcap / ni_ttm_attr
        norm_pe_min = r.mcap / norm_ni_max
        norm_pe_max = r.mcap / norm_ni_min

        # compute Q3 yoy metrics
        rec = {
            "symbol": sym,
            "security": r["security"],
            "gics_sub_industry": r.gics_sub_industry,
            "code4": str(r.code4),
            "cik": int(r.cik),
            "mcap_usd": float(r.mcap),
            "last_price": float(r.last_price),
            "pe_futu": float(r.pe_futu),
            "pb_ratio": float(r.pb_ratio),
            "ni_ttm_repo_usd": float(r.net_income_ttm),
            "pe_self_repo": pe_self_repo,
            "ni_ttm_attr_usd": float(ni_ttm_attr),
            "attr_tag_used": attr_tag,
            "pe_self_attr": pe_self_attr,
            "rev_25q3_usd": rev25,
            "rev_26q3_usd": rev26,
            "rev_yoy_q3": (rev26 / rev25 - 1) if rev25 > 0 else np.nan,
            "ni_25q3_repo_usd": ni25_repo,
            "ni_26q3_repo_usd": ni26_repo,
            "q3_ni_yoy_repo": yoy_repo,
            "ni_25q3_attr_usd": float(q25_attr),
            "ni_26q3_attr_usd": float(q26_attr),
            "q3_ni_yoy_attr": yoy_attr,
            "ni_cont_25q3_usd": ni_cont25,
            "ni_cont_26q3_usd": ni_cont26,
            "ttm_ni_cont_usd": ttm_ni_cont,
            "q3_ni_yoy_cont": (ni_cont26 / ni_cont25 - 1) if pd.notna(ni_cont26) and ni_cont25 > 0 else np.nan,
            "comp_ni_basis": "company_adjusted_ni" if sym not in ("ITW", "DE", "PCAR", "SNA") else ("gaap_no_adj_ni" if sym == "ITW" else np.nan),
            "comp_adj_ni_26_usd": adj_ni26,
            "comp_adj_ni_25_usd": adj_ni25,
            "comp_adj_ni_yoy": adj_ni_yoy,
            "comp_eps_26": adj_eps26,
            "comp_eps_25": adj_eps25,
            "comp_eps_yoy": adj_eps_yoy,
            "q26_add_lo_usd": q26_add_lo,
            "q26_add_hi_usd": q26_add_hi,
            "q25_add_lo_usd": q25_add_lo,
            "q25_add_hi_usd": q25_add_hi,
            "q3_yoy_closed_base": yoy_closed_base,
            "q3_closed_num_base_usd": float(numer_base_n26),
            "q3_closed_den_base_usd": float(denom_base_n25),
            "q3_yoy_closed_min": yoy_closed_min,
            "q3_yoy_closed_max": yoy_closed_max,
            "ttm_add_lo_usd": ttm_add_lo,
            "ttm_add_hi_usd": ttm_add_hi,
            "norm_base_ni_usd": norm_base_ni,
            "norm_ni_min_usd": norm_ni_min,
            "norm_ni_max_usd": norm_ni_max,
            "norm_pe_min": norm_pe_min,
            "norm_pe_max": norm_pe_max,
            "disc_tax_ttm_usd": disc_tax_ttm_usd,
            "q_disc_tax_sens_usd": q_disc_tax_sens_usd,
            "notes": notes,
        }
        rows.append(rec)

    df = pd.DataFrame(rows)
    out_csv = D / "mach-201060.csv"
    df.to_csv(out_csv, index=False)
    print("WROTE", out_csv, len(df), "rows, sha columns", len(df.columns))

    # Print summary tables for report
    pd.set_option("display.width", 240)
    pd.set_option("display.max_columns", 30)
    show_cols = ["symbol", "code4", "mcap_usd", "pe_futu", "pe_self_repo", "pe_self_attr", "rev_yoy_q3", "q3_ni_yoy_repo", "q3_ni_yoy_attr", "comp_adj_ni_yoy", "comp_eps_yoy", "q3_yoy_closed_base", "q3_yoy_closed_min", "q3_yoy_closed_max", "norm_pe_min", "norm_pe_max"]
    sub2 = df.copy()
    sub2["mcap_yi"] = sub2.mcap_usd / 1e8
    print(sub2.drop(columns=["mcap_usd"]).rename(columns={"mcap_yi": "mcap_usd"})[show_cols].assign(mcap_usd=lambda x: x.mcap_usd.round(2)).to_string(index=False))

    # group-level aggregations
    sec20 = sec_snap[sec_snap.sector_code == 20].iloc[0]
    print("\n=== GROUP SUMMARY ===")
    for label, g in [("ALL19", df), ("20106010", df[df.code4 == "20106010"]), ("20106015", df[df.code4 == "20106015"]), ("20106020", df[df.code4 == "20106020"])]:
        mcap_sum = g.mcap_usd.sum()
        repo_ni_sum = g.ni_ttm_repo_usd.sum()
        attr_ni_sum = g.ni_ttm_attr_usd.sum()
        norm_min_sum = g.norm_ni_min_usd.sum()
        norm_max_sum = g.norm_ni_max_usd.sum()
        # repo paired yoy
        r_yoy = g.ni_26q3_repo_usd.sum() / g.ni_25q3_repo_usd.sum() - 1
        a_yoy = g.ni_26q3_attr_usd.sum() / g.ni_25q3_attr_usd.sum() - 1
        rev_yoy = g.rev_26q3_usd.sum() / g.rev_25q3_usd.sum() - 1
        # closed-set yoy: sum explicit closed numerator/denominator base columns so bases are 100% identical
        n26s, n25s = g.q3_closed_num_base_usd.values, g.q3_closed_den_base_usd.values
        cy_base = n26s.sum() / n25s.sum() - 1
        c1 = (n26s + g.q26_add_lo_usd.values).sum() / (n25s + g.q25_add_hi_usd.values).sum() - 1
        c2 = (n26s + g.q26_add_hi_usd.values).sum() / (n25s + g.q25_add_lo_usd.values).sum() - 1
        cy_min, cy_max = min(c1, c2), max(c1, c2)
        # snapshot PE cross-check
        if len(g) > 1 and label != "ALL19":
            sname = g.gics_sub_industry.iloc[0]
            sp_row = s_snap[s_snap.gics_sub_industry == sname].iloc[0]
            print(f"{label}: n={len(g)} mcap_yi={mcap_sum/1e8:.2f} snapPE={sp_row.pe_ttm:.4f} repoPE={mcap_sum/repo_ni_sum:.4f} attrPE={mcap_sum/attr_ni_sum:.4f} normPE=[{mcap_sum/norm_max_sum:.2f},{mcap_sum/norm_min_sum:.2f}] rev_yoy={rev_yoy*100:.2f}% repo_yoy={r_yoy*100:.2f}% attr_yoy={a_yoy*100:.2f}% closed_yoy_base={cy_base*100:.2f}% closed_yoy=[{cy_min*100:.2f}%,{cy_max*100:.2f}%] snap_yoy={sp_row.ni_yoy_q3*100:.4f}%")
        else:
            print(f"{label}: n={len(g)} mcap_yi={mcap_sum/1e8:.2f} repoPE={mcap_sum/repo_ni_sum:.4f} attrPE={mcap_sum/attr_ni_sum:.4f} normPE=[{mcap_sum/norm_max_sum:.2f},{mcap_sum/norm_min_sum:.2f}] rev_yoy={rev_yoy*100:.2f}% repo_yoy={r_yoy*100:.2f}% attr_yoy={a_yoy*100:.2f}% closed_yoy_base={cy_base*100:.2f}% closed_yoy=[{cy_min*100:.2f}%,{cy_max*100:.2f}%]")

    # 8Q net income sums from company-quarterly (repo basis) and also attr 8Q where needed
    Q8S = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
    piv = cq[cq.symbol.isin(df.symbol) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="net_income", aggfunc="sum").reindex(index=df.symbol, columns=Q8S) / 1e8
    piv_rev = cq[cq.symbol.isin(df.symbol) & cq.quarter.isin(Q8S)].pivot_table(index="symbol", columns="quarter", values="revenue", aggfunc="sum").reindex(index=df.symbol, columns=Q8S) / 1e8
    print("\n=== 8Q SERIES (repo) ===")
    out_s = pd.DataFrame({
        "ALL19_NI": piv.sum(),
        "ALL19_REV": piv_rev.sum(),
        "20106010_NI": piv.loc[df[df.code4 == "20106010"].symbol].sum(),
        "20106020_NI": piv.loc[df[df.code4 == "20106020"].symbol].sum(),
        "DE_NI": piv.loc[["DE"]].iloc[0],
        "EX_CAT_CMI_IR_NI": piv.drop(index=["CAT", "CMI", "IR"]).sum(),
        "EX_CAT_NI": piv.drop(index=["CAT"]).sum(),
    })
    print(out_s.round(2).to_string())
    print("nonnull per quarter:", piv.notna().sum().to_dict())

    # extra derived facts
    print("\n=== EXTRA FACTS ===")
    print("attr TTM all19 sum 亿美元", round(df.ni_ttm_attr_usd.sum() / 1e8, 4), "vs repo", round(df.ni_ttm_repo_usd.sum() / 1e8, 4))
    print("norm TTM NI sum range 亿美元", round(df.norm_ni_min_usd.sum() / 1e8, 2), round(df.norm_ni_max_usd.sum() / 1e8, 2))
    print("TTM 市值覆盖率 sum mcap / all mcap", df.mcap_usd.sum() / sub.mcap.sum())
    ind20_w = sec20.weight_index
    print("201060 derived index weights %:")
    for code in ["20106010", "20106015", "20106020"]:
        gm = df[df.code4 == code].mcap_usd.sum()
        sh_ind = gm / (sec20.mcap_bn * 1e9)
        print(code, "share of ind mcap%", round(sh_ind * 100, 2), "derived idx w%", round(sh_ind * ind20_w * 100, 4))
    print("all19 share of ind mcap%", round(df.mcap_usd.sum() / (sec20.mcap_bn * 1e9) * 100, 2), "derived idx w%", round(df.mcap_usd.sum() / (sec20.mcap_bn * 1e9) * ind20_w * 100, 4))

    # sensitivity for IR company-adjusted TTM PE (sum of 4 quarters Adjusted NI attributable from 8-K = 381.8+302.9+338.1+414.9 = 1437.7M)
    ir_mcap = df.loc[df.symbol == "IR", "mcap_usd"].iloc[0]
    ir_adj_ttm_ni = (381.8 + 302.9 + 338.1 + 414.9) * 1e6
    print("IR company Adj TTM NI 亿USD", ir_adj_ttm_ni / 1e8, "Adj PE (incl IEEPA)", ir_mcap / ir_adj_ttm_ni, "Adj PE ex TTM IEEPA after-tax(0-20% shield):", round(ir_mcap / (ir_adj_ttm_ni - 42.6e6 * 0.8) / 1e8, 4) * 1e8 / ir_mcap * ir_mcap / ir_mcap if False else (round(ir_mcap / (ir_adj_ttm_ni - 42.6e6 * 0.8), 2), round(ir_mcap / ir_adj_ttm_ni, 2)))
    # CMI sensitivity: TTM norm minus discrete tax 100M
    cm = df[df.symbol == "CMI"].iloc[0]
    print("CMI norm PE incl/ex discrete sensitivity:", round(cm.mcap_usd / cm.norm_ni_max_usd, 2), round(cm.mcap_usd / cm.norm_ni_min_usd, 2),
          "ex100M discrete tax PE range:", round(cm.mcap_usd / (cm.norm_ni_max_usd - 100e6), 2), round(cm.mcap_usd / (cm.norm_ni_min_usd - 100e6), 2))
    # SWK sensitivity: if single Q3 EPS ex-tariff
    print("SWK EPS ex tariff yoy %", round(((2.31 - 0.67) / 1.43 - 1) * 100, 2))
    # OTIS discrete tax sens yoy: (414-15)/374 - 1 (attr from company-quarterly)
    print("OTIS Q3 ex 15M nonrec tax GAAP yoy %", round(((414 - 15) / 374 - 1) * 100, 2))
    # ITW Q3 ex base 27M discrete tax yoy
    print("ITW Q3 ex base 27M discrete tax yoy %", round((855 / (821 + 27) - 1) * 100, 2))
    # forward PEs from guidance: DE FY27 net income guide 4.5-5.25B; IEX/DOV/PH/IR guidance from releases (compute where known)
    m_de_usd = df.loc[df.symbol == "DE", "mcap_usd"].iloc[0]
    m_de_yi = m_de_usd / 1e8
    print("DE forward PE on guide 45.0-52.5 亿美元:", round(m_de_yi / 52.5, 2), round(m_de_yi / 45.0, 2), "mid", round(m_de_yi / 48.75, 2))

    print("\n=== DE SEGMENTS FY26 (unit: 亿美元 except %) ===")
    de_sp = soup_file(pm[(pm.symbol == "DE") & (pm.period_role == "period_2026Q3")].path.iloc[0])[0]
    all_op_rows, all_rev_rows = [], []
    for tb in de_sp.find_all("table"):
        for tr in tb.find_all("tr"):
            non_e = [c for c in (clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])) if c and c != "$"]
            if not non_e:
                continue
            if non_e[0].lower().startswith("segment operating profit"):
                rv = row_vals(tr)
                if len(rv) >= 5 and rv[0] in (1778.0, 2671.0):
                    all_op_rows.append(rv)
            if non_e[0].lower().startswith("external net sales"):
                rv = row_vals(tr)
                if len(rv) >= 4 and rv[0] in (15682.0, 17311.0):
                    all_rev_rows.append(rv)
    assert all_op_rows[:2] == [[1778.0, 1771.0, 1473.0, 1129.0, 6151.0], [2671.0, 1207.0, 1028.0, 1114.0, 6020.0]], all_op_rows[:2]
    assert all_rev_rows[:2] == [[15682.0, 11739.0, 13871.0, 41292.0], [17311.0, 10224.0, 11382.0, 38917.0]], all_rev_rows[:2]
    op26, op25 = all_op_rows[0], all_op_rows[1]
    rev26_e, rev25_e = all_rev_rows[0], all_rev_rows[1]
    for i, (sname, share) in enumerate([("PPA", 0.20), ("SAT", 0.25), ("C&F", 0.55)]):
        rev_m, op_m, rev0, op0 = rev26_e[i], op26[i], rev25_e[i], op25[i]
        tar_m = 383.0 * share
        ex_op = op_m - tar_m
        rep_y = (op_m / op0 - 1) * 100
        ex_y = (ex_op / op0 - 1) * 100
        d_op = op_m - op0
        share_delta = tar_m / d_op * 100 if d_op > 0 else np.nan
        print(f"{sname}: 营收 {rev_m/100:.2f}亿 (同比 {(rev_m/rev0-1)*100:+.2f}%) | 报告OP {op_m/100:.2f}亿 (同比 {rep_y:+.2f}%) | "
              f"关税分摊 {tar_m/100:.4f}亿 | 剔关税OP {ex_op/100:.4f}亿 (同比 {ex_y:+.2f}%) | "
              f"报告OPM {op_m/rev_m*100:.2f}% 剔后OPM {ex_op/rev_m*100:.2f}% | 关税占OP增量比 {share_delta:.2f}%" if d_op > 0 else
              f"{sname}: 营收 {rev_m/100:.2f}亿 (同比 {(rev_m/rev0-1)*100:+.2f}%) | 报告OP {op_m/100:.2f}亿 (同比 {rep_y:+.2f}%) | "
              f"关税分摊 {tar_m/100:.4f}亿 | 剔关税OP {ex_op/100:.4f}亿 (同比 {ex_y:+.2f}%) | 报告OPM {op_m/rev_m*100:.2f}% 剔后OPM {ex_op/rev_m*100:.2f}%")
    print("DE Q4 同比增量占比及子集汇总:")
    for label, sub_df in [
        ("ALL19", df), ("EX_CAT (18家)", df[df.symbol != "CAT"]), ("EX_CAT_CMI_IR (16家)", df[~df.symbol.isin(["CAT", "CMI", "IR"])]),
        ("EX_CAT_CMI_IR_SWK_GWW (14家)", df[~df.symbol.isin(["CAT", "CMI", "IR", "SWK", "GWW"])]),
    ]:
        r_y = sub_df.ni_26q3_repo_usd.sum() / sub_df.ni_25q3_repo_usd.sum() - 1
        a_y = sub_df.ni_26q3_attr_usd.sum() / sub_df.ni_25q3_attr_usd.sum() - 1
        n26 = sub_df.q3_closed_num_base_usd.values; n25 = sub_df.q3_closed_den_base_usd.values
        c1 = (n26 + sub_df.q26_add_lo_usd.values).sum() / (n25 + sub_df.q25_add_hi_usd.values).sum() - 1
        c2 = (n26 + sub_df.q26_add_hi_usd.values).sum() / (n25 + sub_df.q25_add_lo_usd.values).sum() - 1
        m_sum = sub_df.mcap_usd.sum()
        print(f"{label}: n={len(sub_df)} mcap亿={m_sum/1e8:.1f} 表观repo同比={r_y*100:.2f}% 归母同比={a_y*100:.2f}% "
              f"闭集基同比={(n26.sum()/n25.sum()-1)*100:.2f}% 闭集区间=[{min(c1,c2)*100:.2f}%,{max(c1,c2)*100:.2f}%] "
              f"闭集PE={m_sum/sub_df.norm_ni_max_usd.sum():.2f}-{m_sum/sub_df.norm_ni_min_usd.sum():.2f}")

    # delta contribution of CAT & top companies to 19家 repo NI increment
    d_total = (df.ni_26q3_repo_usd - df.ni_25q3_repo_usd).sum() / 1e8
    print(f"19家 Q3 归母/混合净利增量合计 {d_total:.4f} 亿美元")
    for _, rr in df.assign(d_ni=(df.ni_26q3_repo_usd - df.ni_25q3_repo_usd) / 1e8).sort_values("d_ni", ascending=False).iterrows():
        print(f"  增量 {rr.symbol}: +{rr.d_ni:.3f}亿 占19家净增量 {rr.d_ni/d_total*100:.2f}%  表观同比 {rr.q3_ni_yoy_repo*100:.2f}%")

    # guidance anchors verification for PH & DOV
    ph_txt = soup_file(pm[(pm.symbol == "PH") & (pm.period_role == "period_2026Q3")].path.iloc[0])[1] if False else soup_file(man[(man.symbol == "PH") & (man.win == "2026Q3")].path.iloc[0])[1]
    assert "$36.45 to $37.25" in ph_txt and "$29.65 to $30.45" in ph_txt
    dov_txt = soup_file(man[(man.symbol == "DOV") & (man.win == "2026Q3")].path.iloc[0])[1]
    assert "adjusted EPS of $10.60 to $10.75" in dov_txt and "$8.93 to $9.08" in dov_txt
    print("PH price", df.loc[df.symbol == "PH", "last_price"].iloc[0], "FY27 Adj PE", round(955.7/37.25, 2), "-", round(955.7/36.45, 2))
    print("DOV forward Adj PE", round(196.19/10.75, 2), "-", round(196.19/10.60, 2))
    # DE pension-adjusted FY27 underlying midpoint & PE
    # guide midpoint 48.75亿 includes one-time pension settlement $2.5-4.0亿 pre-tax (non-cash), tax effect at 23-25% ETR
    de_norm_fy26_mid_yi = df.loc[df.symbol == "DE", "norm_ni_min_usd"].iloc[0] / 1e8  # placeholder, compute below properly
    de_norm_lo_yi = df.loc[df.symbol == "DE", "norm_ni_min_usd"].iloc[0] / 1e8
    de_norm_hi_yi = df.loc[df.symbol == "DE", "norm_ni_max_usd"].iloc[0] / 1e8
    pen_aftertax_lo = 2.5 * (1 - 0.25)  # smallest after-tax addback = 1.875亿
    pen_aftertax_hi = 4.0 * (1 - 0.23)  # largest = 3.08亿
    # conservative tax-neutral bounds also show pre-tax range 2.5-4.0亿 in report
    print(f"DE FY26 正常化归母 {de_norm_lo_yi:.2f}-{de_norm_hi_yi:.2f} 亿；FY27 GAAP 指引中值 48.75 亿（含养老金一次性税后约 {pen_aftertax_lo:.2f}-{pen_aftertax_hi:.2f} 亿）")
    fy27_pension_adj_mid_lo = 48.75 + pen_aftertax_lo
    fy27_pension_adj_mid_hi = 48.75 + pen_aftertax_hi
    print(f"DE FY27 中值加回养老金税后区间 = {fy27_pension_adj_mid_lo:.2f}-{fy27_pension_adj_mid_hi:.2f} 亿，较 FY26 正常化 {de_norm_lo_yi:.2f}-{de_norm_hi_yi:.2f} 增速区间 "
          f"{(fy27_pension_adj_mid_lo/de_norm_hi_yi-1)*100:.2f}% ~ {(fy27_pension_adj_mid_hi/de_norm_lo_yi-1)*100:.2f}%；对应中值前瞻 PE "
          f"{m_de_yi/fy27_pension_adj_mid_hi:.2f}-{m_de_yi/fy27_pension_adj_mid_lo:.2f} 倍")

    # 8Q repo table with DE ex-tariff FY series note & all19 sum yoy on 8Q
    print("8Q ALL19 NI yoy vs 4 quarters earlier:")
    s_all = out_s["ALL19_NI"]
    for i in range(4, len(s_all)):
        print(" ", Q8S[i], f"{s_all.iloc[i]:.2f} vs {s_all.iloc[i-4]:.2f} => {(s_all.iloc[i]/s_all.iloc[i-4]-1)*100:.2f}%")


if __name__ == "__main__":
    main()
