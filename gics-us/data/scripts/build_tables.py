#!/usr/bin/env python3
"""构建全部可复算表格：公司面板、板块快照、单季序列、PE 历史、子行业集中度。

输入（data/raw/）：constituents.csv, futu_snapshot.csv, reit_mcap.csv,
                   spy_holdings.csv, sec_quarterly.csv, prices_quarter_end.csv
输出（data/）：
  company-panel.csv            逐公司：市值、权重、TTM 营收/净利、季度序列
  sector-snapshot.csv          11 板块：权重、TTM 估值、同比、覆盖率
  sector-quarterly.csv         8 个季度板块营收/净利
  company-quarterly.csv        逐公司逐季营收/净利
  subindustry-snapshot.csv     子行业（GICS Sub-Industry）聚合
  sector-pe-history.csv        2019Q1–2026Q4 板块 PE 序列
  sector-contribution.csv      板块内公司对同比增量的贡献
用法：python3 build_tables.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
OUT = ROOT

SECTORS = {
    "10": "10 能源", "15": "15 原材料", "20": "20 工业", "25": "25 可选消费",
    "30": "30 必需消费", "35": "35 医疗保健", "40": "40 金融",
    "45": "45 信息技术", "50": "50 通信服务", "55": "55 公用事业", "60": "60 房地产",
}
SEC_CODE = {
    "Energy": "10", "Materials": "15", "Industrials": "20",
    "Consumer Discretionary": "25", "Consumer Staples": "30", "Health Care": "35",
    "Financials": "40", "Information Technology": "45",
    "Communication Services": "50", "Utilities": "55", "Real Estate": "60",
}
QUARTERS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4",
            "2026Q1", "2026Q2", "2026Q3"]


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cons = pd.read_csv(RAW / "constituents.csv")
    cons["sector_code"] = cons["gics_sector"].map(SEC_CODE)
    cons["sector"] = cons["sector_code"].map(SECTORS)

    snap = pd.read_csv(RAW / "futu_snapshot.csv")
    reit = pd.read_csv(RAW / "reit_mcap.csv")[["ticker", "marketCap"]]
    snap = snap.merge(reit, left_on="symbol", right_on="ticker", how="left")
    snap["mcap"] = snap["total_market_val"].fillna(snap["marketCap"])
    snap["mcap_source"] = np.where(snap["total_market_val"].notna(),
                                   "futu_snapshot", "stockanalysis_reit")
    # 多类别：同一 CIK 只保留市值最大的一个类别作为公司口径
    df = cons.merge(snap[["symbol", "last_price", "mcap", "mcap_source", "pe_ttm_ratio",
                          "pb_ratio", "net_profit", "issued_shares"]],
                    on="symbol", how="left")
    spy = pd.read_csv(RAW / "spy_holdings.csv")
    spy = spy[spy["ticker"].isin(cons["symbol"])]
    df = df.merge(spy[["ticker", "weight", "shares_held"]],
                  left_on="symbol", right_on="ticker", how="left")
    df["weight"] = df["weight"].fillna(0.0)
    return df, snap, cons, spy


def add_financials(df: pd.DataFrame) -> pd.DataFrame:
    """财务数据：以 SEC Frames（SEC 官方日历季度对齐）为主口径，
    用 companyconcept（含 YTD 差分）补齐 frames 缺失的公司季度。"""
    from collections import defaultdict
    prio_n = {"NetIncomeLoss": 0, "ProfitLoss": 1}
    prio_r = {"RevenueFromContractWithCustomerExcludingAssessedTax": 0, "Revenues": 1,
              "RevenueFromContractWithCustomerIncludingAssessedTax": 2,
              "RevenuesNetOfInterestExpense": 3,
              "RegulatedAndUnregulatedOperatingRevenue": 4}

    fr = pd.read_csv(RAW / "sec_frames_quarterly.csv")
    fr = fr[fr["cik"].isin(set(df["cik"]))]
    fr["p"] = fr["tag"].map({**prio_n, **prio_r, "OperatingIncomeLoss": 0}).fillna(9)
    fr = fr.sort_values(["cik", "concept", "quarter", "p", "filed"])
    fr = fr.drop_duplicates(["cik", "concept", "quarter"], keep="first")
    wide = fr.pivot_table(index=["cik", "quarter"], columns="concept",
                          values="val", aggfunc="last").reset_index()
    wide.columns.name = None

    sec = pd.read_csv(RAW / "sec_quarterly.csv")
    sec = sec.sort_values("filed").drop_duplicates(["cik", "concept", "quarter"], keep="last")
    alt = sec.pivot_table(index=["cik", "quarter"], columns="concept",
                          values="val", aggfunc="last").reset_index()
    alt.columns.name = None
    # 用 companyconcept 补 frames 的空缺
    wide = wide.merge(alt, on=["cik", "quarter"], how="outer",
                      suffixes=("", "_alt"))
    for c in ["revenue", "net_income", "operating_income"]:
        if c not in wide:
            wide[c] = np.nan
    for c in ["revenue", "net_income", "operating_income"]:
        if f"{c}_alt" in wide:
            wide[c] = wide[c].fillna(wide[f"{c}_alt"])
            wide = wide.drop(columns=[f"{c}_alt"])
    wide = wide.dropna(subset=["cik"]).sort_values(["cik", "quarter"])

    # TTM：按公司取"最近四个已披露季度"求和（不跨公司插补）；
    # ttm_gap 记录这四季度在日历上跨了几个季度（3=连续，>3 表示中间有缺口）
    qnum = {"Q1": 0, "Q2": 1, "Q3": 2, "Q4": 3}
    ttm_rows = []
    for cik, g in wide.dropna(subset=["net_income"]).groupby("cik"):
        g = g.sort_values("quarter")
        if len(g) < 4:
            continue
        last4 = g.tail(4)
        qs = [int(x[:4]) * 4 + qnum[x[-2:]] for x in last4["quarter"]]
        ttm_rows.append({"cik": cik, "quarter": last4["quarter"].iloc[-1],
                         "net_income_ttm": last4["net_income"].sum(),
                         "revenue_ttm": (last4["revenue"].sum()
                                         if last4["revenue"].notna().all() else np.nan),
                         "operating_income_ttm": (last4["operating_income"].sum()
                                                  if last4["operating_income"].notna().all()
                                                  else np.nan),
                         "ttm_gap": qs[-1] - qs[0]})
    ttm = pd.DataFrame(ttm_rows)
    df = df.merge(wide, on="cik", how="left")
    df = df.merge(ttm.rename(columns={"quarter": "ttm_end"}), on="cik", how="left")
    return df, wide


def main() -> int:
    df, snap, cons, spy = load()
    base = df.copy()                      # 证券级（503 行）：权重、市值、家数
    df, wide = add_financials(df)

    # ---- 公司面板：以公司（CIK）为唯一口径，全样本 500 家 ----
    q = df.pivot_table(index="cik", columns="quarter", values="net_income", aggfunc="last")
    r = df.pivot_table(index="cik", columns="quarter", values="revenue", aggfunc="last")
    for tbl in (q, r):
        for qq in QUARTERS:
            if qq not in tbl:
                tbl[qq] = np.nan
    ttm = df[["cik", "net_income_ttm", "revenue_ttm", "operating_income_ttm",
              "ttm_end", "ttm_gap"]].drop_duplicates("cik")

    cur = base.sort_values("weight", ascending=False).drop_duplicates("cik", keep="first")
    cur = cur.merge(ttm, on="cik", how="left")
    cur = cur.merge(q[["2025Q3", "2026Q3"]].rename(
        columns={"2025Q3": "ni_25q3", "2026Q3": "ni_26q3"}), on="cik", how="left")
    cur = cur.merge(r[["2025Q3", "2026Q3"]].rename(
        columns={"2025Q3": "rev_25q3", "2026Q3": "rev_26q3"}), on="cik", how="left")
    cur["mcap_usd_bn"] = cur["mcap"] / 1e9
    # TTM 净利：SEC 四季度加总；缺失时回退富途快照的 TTM 净利（同一时点、同一公司）
    cur["ttm_src"] = np.where(cur["net_income_ttm"].notna(), "sec_4q", "futu")
    cur["net_income_ttm"] = cur["net_income_ttm"].fillna(cur["net_profit"])
    cur["revenue_ttm"] = cur["revenue_ttm"]
    cur["ttm_ni_bn"] = cur["net_income_ttm"] / 1e9
    cur["ttm_rev_bn"] = cur["revenue_ttm"] / 1e9
    cur["pe_calc"] = np.where(cur["net_income_ttm"] > 0,
                              cur["mcap"] / cur["net_income_ttm"], np.nan)
    cur["pe_futu"] = cur["pe_ttm_ratio"]
    cur["net_income"] = cur["ni_26q3"]
    cur["revenue"] = cur["rev_26q3"]
    panel_cols = ["symbol", "security", "cik", "sector", "sector_code", "gics_sub_industry",
                  "weight", "mcap", "mcap_source", "last_price", "pe_futu", "pb_ratio",
                  "net_income_ttm", "revenue_ttm", "ttm_end", "ttm_gap",
                  "ni_25q3", "ni_26q3", "rev_25q3", "rev_26q3"]
    panel = cur[panel_cols].copy()
    panel.to_csv(OUT / "company-panel.csv", index=False)

    # ---- 板块快照 ----
    rows = []
    for code, name in SECTORS.items():
        s = cur[cur["sector_code"] == code]           # 有 2026Q3 财务的公司
        uni = base[base["sector_code"] == code]        # 全样本（含暂无财务数据者）
        mcap = uni.sort_values("weight", ascending=False).drop_duplicates(
            "cik")["mcap"].sum()                       # 公司口径总市值（去重股票类别）
        ni_ttm = s["net_income_ttm"].sum(min_count=1)
        rev_ttm = s["revenue_ttm"].sum(min_count=1)
        covered = s.dropna(subset=["net_income_ttm"])
        pe = (covered["mcap"].sum() / ni_ttm) if ni_ttm and ni_ttm > 0 else np.nan
        pos = s[s["pe_calc"].notna() & (s["pe_calc"] > 0)]["pe_calc"]
        m = s.dropna(subset=["ni_25q3", "ni_26q3"])
        ni_yoy = m["ni_26q3"].sum() / m["ni_25q3"].sum() - 1 if m["ni_25q3"].sum() else np.nan
        mr = s.dropna(subset=["rev_25q3", "rev_26q3"])
        rev_yoy = (mr["rev_26q3"].sum() / mr["rev_25q3"].sum() - 1
                   if mr["rev_25q3"].sum() else np.nan)
        rows.append({
            "sector_code": code, "sector": name,
            "companies": uni.drop_duplicates("cik").shape[0],
            "weight_index": uni["weight"].sum() / 100,   # 指数自由流通权重（SPY 持仓）
            "mcap_bn": mcap / 1e9,
            "weight_mcap": np.nan,
            "pe_ttm": pe, "pe_median": pos.median(),
            "ni_ttm_bn": ni_ttm / 1e9, "rev_ttm_bn": rev_ttm / 1e9,
            "ni_yoy_q3": ni_yoy, "rev_yoy_q3": rev_yoy,
            "loss_makers": int((s["net_income_ttm"] < 0).sum()),
            "ni_coverage": m.shape[0] / max(s.shape[0], 1),
            "rev_coverage": mr.shape[0] / max(s.shape[0], 1),
            "ni_coverage_mcap": (s["mcap"].sum() / mcap) if mcap else np.nan,
            "rev_coverage_mcap": (mr["mcap"].sum() / mcap) if mcap else np.nan,
        })
    sect = pd.DataFrame(rows)
    sect["weight_mcap"] = sect["mcap_bn"] / sect["mcap_bn"].sum() * 100
    sect.to_csv(OUT / "sector-snapshot.csv", index=False)
    print(sect[["sector", "companies", "weight_index", "weight_mcap", "pe_ttm",
                "pe_median", "ni_yoy_q3", "rev_yoy_q3", "ni_coverage",
                "rev_coverage"]].to_string(index=False))

    # ---- 单季序列（先按 CIK 去重，避免 GOOG/GOOGL 等双重股权重复计入）----
    dq = df.sort_values("weight", ascending=False).drop_duplicates(["cik", "quarter"])
    qrows = []
    for code, name in SECTORS.items():
        sub = dq[dq["sector_code"] == code]
        for qq in QUARTERS:
            sq = sub[sub["quarter"] == qq]
            qrows.append({
                "sector_code": code, "sector": name, "quarter": qq,
                "companies": sq["cik"].nunique(),
                "companies_ni": int(sq["net_income"].notna().sum()),
                "revenue_bn": sq["revenue"].sum(min_count=1) / 1e9,
                "net_income_bn": sq["net_income"].sum(min_count=1) / 1e9,
                "operating_income_bn": sq["operating_income"].sum(min_count=1) / 1e9,
                "loss_makers": int((sq["net_income"] < 0).sum()),
            })
    qs = pd.DataFrame(qrows)
    qs["ni_qoq"] = qs.groupby("sector")["net_income_bn"].pct_change()

    # 同比用"两期都有数据的公司"配对计算，避免覆盖率变化造成的成分效应
    idx = {(r.sector_code, r.quarter): i for i, r in qs.iterrows()}
    ni_yoy, rev_yoy = {}, {}
    for (code, qq), i in idx.items():
        prev = f"{int(qq[:4]) - 1}Q{qq[-1]}"
        if (code, prev) not in idx:
            continue
        a = dq[(dq["sector_code"] == code) & (dq["quarter"] == qq)][["cik", "net_income", "revenue"]]
        b = dq[(dq["sector_code"] == code) & (dq["quarter"] == prev)][["cik", "net_income", "revenue"]]
        m = a.merge(b, on="cik", suffixes=("", "_p")).dropna(subset=["net_income", "net_income_p"])
        if m["net_income_p"].sum() > 0:
            ni_yoy[i] = m["net_income"].sum() / m["net_income_p"].sum() - 1
        mr = m.dropna(subset=["revenue", "revenue_p"])
        if mr["revenue_p"].sum() > 0:
            rev_yoy[i] = mr["revenue"].sum() / mr["revenue_p"].sum() - 1
    qs["ni_yoy"] = qs.index.map(ni_yoy)
    qs["rev_yoy"] = qs.index.map(rev_yoy)
    qs.to_csv(OUT / "sector-quarterly.csv", index=False)

    # ---- 逐公司逐季 ----
    cq = dq[dq["quarter"].isin(QUARTERS)][
        ["symbol", "security", "cik", "sector", "gics_sub_industry", "quarter",
         "revenue", "net_income", "operating_income"]].copy()
    cq.to_csv(OUT / "company-quarterly.csv", index=False)

    # ---- 子行业聚合 ----
    sub_rows = []
    for (code, si), g in cur.groupby(["sector_code", "gics_sub_industry"]):
        m = g.dropna(subset=["ni_25q3", "ni_26q3"])
        sub_rows.append({
            "sector_code": code, "sector": SECTORS[code], "gics_sub_industry": si,
            "companies": len(g), "mcap_bn": g["mcap"].sum() / 1e9,
            "weight_index": df[(df["gics_sub_industry"] == si) &
                               (df["quarter"] == "2026Q3")]["weight"].sum(),
            "ni_ttm_bn": g["net_income_ttm"].sum(min_count=1) / 1e9,
            "pe_ttm": (g["mcap"].sum() / g["net_income_ttm"].sum(min_count=1)
                       if g["net_income_ttm"].sum(min_count=1) > 0 else np.nan),
            "ni_yoy_q3": (m["ni_26q3"].sum() / m["ni_25q3"].sum() - 1
                          if m["ni_25q3"].sum() else np.nan),
        })
    subdf = pd.DataFrame(sub_rows).sort_values("mcap_bn", ascending=False)
    subdf["mcap_share"] = subdf["mcap_bn"] / subdf["mcap_bn"].sum() * 100
    subdf.to_csv(OUT / "subindustry-snapshot.csv", index=False)

    # ---- 同比增量贡献 ----
    contrib = []
    for code in SECTORS:
        s = cur[cur["sector_code"] == code].dropna(subset=["ni_25q3", "ni_26q3"])
        base = s["ni_25q3"].sum()
        delta = s["ni_26q3"] - s["ni_25q3"]
        for _, x in s.assign(delta=delta).sort_values("delta", ascending=False).iterrows():
            contrib.append({
                "sector_code": code, "sector": SECTORS[code], "symbol": x["symbol"],
                "security": x["security"], "ni_25q3_bn": x["ni_25q3"] / 1e9,
                "ni_26q3_bn": x["ni_26q3"] / 1e9, "delta_bn": x["delta"] / 1e9,
                "share_of_sector_delta": x["delta"] / delta.sum() if delta.sum() else np.nan,
                "share_of_sector_base": x["ni_25q3"] / base if base else np.nan,
                "weight_in_sector": x["weight"] / max(
                    df[(df["sector_code"] == code) &
                       (df["quarter"] == "2026Q3")]["weight"].sum(), 1e-9),
            })
    cdf = pd.DataFrame(contrib)
    cdf.to_csv(OUT / "sector-contribution.csv", index=False)

    # ---- PE 历史 ----
    px = pd.read_csv(RAW / "prices_quarter_end.csv", parse_dates=["date"])
    px["quarter"] = px["date"].dt.to_period("Q").astype(str).str.replace("Q", "Q")
    px["qkey"] = px["date"].dt.year.astype(str) + "Q" + px["date"].dt.quarter.astype(str)
    shares = df.drop_duplicates("cik")[["cik", "symbol", "sector_code", "issued_shares"]]
    mcap_hist = px.merge(shares, on="symbol", how="inner")
    mcap_hist["mcap_hist"] = mcap_hist["close"] * mcap_hist["issued_shares"]
    wide_ni = wide.pivot_table(index="cik", columns="quarter",
                               values="net_income").sort_index(axis=1)
    ttm_hist = wide_ni.rolling(4, axis=1).sum()
    ttm_long = ttm_hist.stack().rename("ni_ttm").reset_index()
    mcap_hist = mcap_hist.merge(ttm_long, left_on=["cik", "qkey"],
                                right_on=["cik", "quarter"], how="left",
                                suffixes=("", "_y"))
    hist = []
    for code in SECTORS:
        s = mcap_hist[mcap_hist["sector_code"] == code]
        for qk, g in s.groupby("qkey"):
            cov = g.dropna(subset=["ni_ttm"])
            ni = cov["ni_ttm"].sum()
            hist.append({"sector_code": code, "sector": SECTORS[code], "quarter": qk,
                         "mcap_bn": g["mcap_hist"].sum() / 1e9,
                         "ni_ttm_bn": ni / 1e9,
                         "pe": cov["mcap_hist"].sum() / ni if ni > 0 else np.nan,
                         "coverage": cov.shape[0] / max(len(g), 1)})
    hdf = pd.DataFrame(hist)
    # 只保留财务覆盖率≥60% 的季末点（2026Q4 尚无财报，避免小分母失真）
    hdf = hdf[(hdf["quarter"] >= "2019Q1") & (hdf["quarter"] <= "2026Q3")
              & (hdf["coverage"] >= 0.6)]
    hdf = hdf.sort_values(["sector_code", "quarter"])
    hdf.to_csv(OUT / "sector-pe-history.csv", index=False)

    print("\nPE 历史覆盖（每个板块季末点数与覆盖率中位）")
    print(hdf.groupby("sector")["coverage"].agg(["count", "median"]).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
