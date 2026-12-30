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

import gzip
import json
from pathlib import Path
from typing import Any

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

# 第 36 轮 TTM 加固：从 companyconcept 本地缓存解析连续 4 个财季区间链（支持 16 周财季）。
SEC_FORMS = {"10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT", "10-KT/A", "8-K", "8-K/A"}


def _raw_concept_rows(cik: int, tag: str) -> list[dict]:
    f = RAW / "sec" / f"{cik}_{tag}.json.gz"
    if not f.exists():
        return []
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    best: dict[tuple[str, str], dict] = {}
    for unit, items in (d.get("units") or {}).items():
        if unit != "USD":
            continue
        for it in items:
            if "start" not in it or "end" not in it or it.get("form") not in SEC_FORMS:
                continue
            days = (pd.Timestamp(it["end"]) - pd.Timestamp(it["start"])).days
            if not (60 <= days <= 400):
                continue
            k = (it["start"], it["end"])
            if k not in best or it.get("filed", "") > best[k].get("filed", ""):
                best[k] = it
    out = []
    for it in best.values():
        days = (pd.Timestamp(it["end"]) - pd.Timestamp(it["start"])).days
        out.append({"start": it["start"], "end": it["end"], "days": days,
                    "val": float(it["val"]), "filed": it.get("filed", ""), "tag": tag})
    return out


def clean_sec_ttm_chain(cik: int, sec_ni_rows: list[dict]) -> tuple[float, str, str] | None:
    """拼出贴住最新披露期的 4 个连续财季（总跨度 350–380 天，单季 70–118 天）。

    覆盖零售/食品常见的 16 周财季（FY − 9M 差分，9M 可为 40 周即 240 天）；
    剔除 FDX 这类财年变更产生的 121 天过渡期。拼不出返回 None，不跨洞凑数。
    """
    its = _raw_concept_rows(cik, "NetIncomeLoss") + _raw_concept_rows(cik, "ProfitLoss")
    qrows: list[dict[str, Any]] = [dict(r, prio=0) for r in its if 70 <= r["days"] <= 118]
    for r in sec_ni_rows:
        if 70 <= r["days"] <= 118:
            qrows.append({"start": r["start"], "end": r["end"], "days": r["days"],
                          "val": float(r["val"]), "filed": str(r["filed"]),
                          "tag": r.get("tag", ""), "prio": 2})
    anns = [r for r in its if 340 <= r["days"] <= 380]
    nines = [r for r in its if 240 <= r["days"] <= 290]
    for a in anns:
        cs = [m for m in nines if m["start"] == a["start"] and m["end"] < a["end"]]
        if not cs:
            continue
        m = max(cs, key=lambda x: x["end"])
        start = (pd.Timestamp(m["end"]) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        days = (pd.Timestamp(a["end"]) - pd.Timestamp(start)).days
        if 70 <= days <= 118:
            qrows.append({"start": start, "end": a["end"], "days": days,
                          "val": a["val"] - m["val"], "filed": a["filed"],
                          "tag": "fy_minus_9m", "prio": 1})

    def prio(r):
        p0 = 0 if (r["tag"] == "NetIncomeLoss" and r["prio"] == 0) else r["prio"]
        fd = int(str(r["filed"]).replace("-", "")[:8] or 0)
        return (p0, -fd)

    by_iv: dict[tuple[str, str], dict] = {}
    for r in sorted(qrows, key=prio):
        by_iv.setdefault((r["start"], r["end"]), r)
    rows = sorted(by_iv.values(), key=lambda x: (x["end"], x["start"]))
    ded = []
    for r in rows:
        if ded and abs((pd.Timestamp(r["end"]) - pd.Timestamp(ded[-1]["end"])).days) <= 2 \
                and abs((pd.Timestamp(r["start"]) - pd.Timestamp(ded[-1]["start"])).days) <= 3:
            continue
        ded.append(r)
    if not ded:
        return None
    max_end = max(r["end"] for r in ded)
    rows = [r for r in ded if r["end"] >= "2024-01-01"]
    best: dict[tuple[int, int], tuple[int, list]] = {(1, i): (0, [rows[i]]) for i in range(len(rows))}
    for k in (2, 3, 4):
        for i, r in enumerate(rows):
            for j in range(i):
                if (k - 1, j) not in best:
                    continue
                pen, ch = best[(k - 1, j)]
                gap = (pd.Timestamp(r["start"]) - pd.Timestamp(ch[-1]["end"])).days
                if not (-3 <= gap <= 15):
                    continue
                newpen = pen + abs(gap)
                if (k, i) not in best or newpen < best[(k, i)][0]:
                    best[(k, i)] = (newpen, ch + [r])
    fresh = [ch for (k, _), (_, ch) in best.items() if k == 4
             and (pd.Timestamp(max_end) - pd.Timestamp(ch[-1]["end"])).days <= 5]
    if not fresh:
        return None

    def span(ch):
        gaps = sum(abs((pd.Timestamp(ch[x + 1]["start"]) - pd.Timestamp(ch[x]["end"])).days)
                   for x in range(3))
        return (gaps, -pd.Timestamp(ch[-1]["end"]).toordinal())

    ch = min(fresh, key=span)
    total = sum(x["val"] for x in ch)
    window = f"{ch[0]['start']}~{ch[-1]['end']}"
    ts = pd.Timestamp(ch[-1]["end"])
    qlabel = f"{ts.year}Q{(ts.month - 1) // 3 + 1}"
    return total, window, qlabel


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
    # 只保留标准季度格点标签（排除 frames 文件中的 FY2024/FY2025 年度行，防止污染 TTM tail(4)）
    fr = fr[fr["quarter"].astype(str).str.match(r"^\d{4}Q[1-4]$")]
    fr = fr[fr["cik"].isin(set(df["cik"]))]
    fr["p"] = fr["tag"].map({**prio_n, **prio_r, "OperatingIncomeLoss": 0}).fillna(9)
    fr = fr.sort_values(["cik", "concept", "quarter", "p", "filed"])
    fr = fr.drop_duplicates(["cik", "concept", "quarter"], keep="first")
    wide = fr.pivot_table(index=["cik", "quarter"], columns="concept",
                          values="val", aggfunc="last").reset_index()
    wide.columns.name = None

    sec = pd.read_csv(RAW / "sec_quarterly.csv")
    # 只保留标准季度标签（排除 UNMAPPED 间隙财季行与任何非 YYYYQn 标签，防同一区间跨标签重复合并）
    sec = sec[sec["quarter"].astype(str).str.match(r"^\d{4}Q[1-4]$")]
    sec = sec.sort_values(["derived", "filed"])  # derived 已按字典序; 上游 relabel/pull_sec 已按优先级去重
    # 保证同一 (cik, concept, quarter) 只取 derived 优先级最高且 filed 最新的行
    dprio = {"reported_quarter": 0, "inline_10q": 0, "filing_3m_fill": 0,
             "annual_minus_9m": 1, "filing_q4_fill": 1, "ytd_diff": 2}
    sec["_dp"] = sec["derived"].map(dprio).fillna(3)
    sec = sec.sort_values(["_dp", "filed"], ascending=[True, False]).drop_duplicates(
        ["cik", "concept", "quarter"], keep="first").drop(columns=["_dp"])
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

    # 记录 net_income 实际采用的底层 (start, end) 区间（直接用上面已按相同规则去重、且与 wide 选值一致的 fr / sec 原表），
    # 用于 TTM 真实区间首尾连续护栏（防止“标签连续 ttm_gap==3 但区间重复/断裂”，如 FDX 中间断 31 天）。
    f_iv_map = {(int(r.cik), r.quarter): (r.start, r.end)
                for r in fr[fr["concept"] == "net_income"].itertuples() if pd.notna(r.val)}
    s_iv_map = {(int(r.cik), r.quarter): (r.start, r.end)
                for r in sec[sec["concept"] == "net_income"].itertuples()}
    ivs_s, ivs_e = [], []
    for r in wide.itertuples():
        k = (int(r.cik), r.quarter)
        st, en = f_iv_map[k] if k in f_iv_map else s_iv_map.get(k, (None, None))
        ivs_s.append(st); ivs_e.append(en)
    wide["ni_iv_start"] = ivs_s
    wide["ni_iv_end"] = ivs_e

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
        # 真实区间连续性检查（用相邻季度截止日 end 间隔，兼容 inline_10q 缺 start 列的行）：
        # 相邻季末差须在 75–118 天（同一区间重复占两个标签时差≈0 天；中间断一季差≈180 天），首尾跨度 260–370 天。
        end_strs = [e for e in last4["ni_iv_end"] if isinstance(e, str) and e]
        if len(end_strs) == 4:
            ends = sorted(pd.Timestamp(e) for e in end_strs)
            ediffs = [(ends[i] - ends[i - 1]).days for i in range(1, 4)]
            espan = (ends[-1] - ends[0]).days
            iv_ok = all(75 <= d <= 118 for d in ediffs) and (260 <= espan <= 370)
        else:
            iv_ok = False
        ttm_rows.append({"cik": cik, "quarter": last4["quarter"].iloc[-1],
                         "net_income_ttm": last4["net_income"].sum(),
                         "revenue_ttm": (last4["revenue"].sum()
                                         if last4["revenue"].notna().all() else np.nan),
                         "operating_income_ttm": (last4["operating_income"].sum()
                                                  if last4["operating_income"].notna().all()
                                                  else np.nan),
                         "ttm_gap": qs[-1] - qs[0], "ttm_iv_ok": iv_ok})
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
              "ttm_end", "ttm_gap", "ttm_iv_ok"]].drop_duplicates("cik")

    cur = base.sort_values("weight", ascending=False).drop_duplicates("cik", keep="first")
    cur = cur.merge(ttm, on="cik", how="left")
    cur = cur.merge(q[["2025Q3", "2026Q3"]].rename(
        columns={"2025Q3": "ni_25q3", "2026Q3": "ni_26q3"}), on="cik", how="left")
    cur = cur.merge(r[["2025Q3", "2026Q3"]].rename(
        columns={"2025Q3": "rev_25q3", "2026Q3": "rev_26q3"}), on="cik", how="left")
    cur["mcap_usd_bn"] = cur["mcap"] / 1e9
    # TTM 净利加固（第 36 轮）：只接受 SEC 连续 4 财季；原「最近 4 个非空季」跨洞或
    # 标签陈旧（ttm_end < 2026Q3）时，用区间链重拼；仍拼不齐的置空并从 PE 剔除，
    # 不再用跨 5 季凑 4 季的假 TTM，也不再回退口径不一致的富途 net_profit。
    sec_ni_all = pd.read_csv(RAW / "sec_quarterly.csv")
    sec_ni_all = sec_ni_all[(sec_ni_all["concept"] == "net_income")
                            & (sec_ni_all["form"].isin(SEC_FORMS))]
    sec_ni_map = {int(k): g.to_dict("records") for k, g in sec_ni_all.groupby("cik")}
    ttm_src, ttm_win = [], []
    ni_vals = []
    for _, r in cur.iterrows():
        good = (pd.notna(r["net_income_ttm"]) and r["ttm_gap"] == 3
                and bool(r.get("ttm_iv_ok", True))
                and isinstance(r["ttm_end"], str) and r["ttm_end"] >= "2026Q3")
        if good:
            ttm_src.append("sec_4q")
            ttm_win.append("")
            ni_vals.append(r["net_income_ttm"])
            continue
        res = clean_sec_ttm_chain(int(r["cik"]), sec_ni_map.get(int(r["cik"]), []))
        if res is not None:
            val, win, _qlabel = res
            ttm_src.append("sec_4q_16w_chain")
            ttm_win.append(win)
            ni_vals.append(val)
        else:
            ttm_src.append("unavailable")
            ttm_win.append("")
            ni_vals.append(np.nan)
    cur["net_income_ttm"] = ni_vals
    cur["ttm_src"] = ttm_src
    cur["ttm_window"] = ttm_win
    # 对重拼成功的行同步 ttm_end / ttm_gap（已在上方改 ttm_gap 的行通过 chain 重算）
    for i, r in cur[cur["ttm_src"] == "sec_4q_16w_chain"].iterrows():
        win = r["ttm_window"]
        ts = pd.Timestamp(win.split("~")[1])
        cur.loc[i, "ttm_end"] = f"{ts.year}Q{(ts.month - 1) // 3 + 1}"
        cur.loc[i, "ttm_gap"] = 3
    cur.loc[cur["ttm_src"] == "unavailable", ["ttm_gap", "ttm_end"]] = np.nan
    cur["ttm_ni_bn"] = cur["net_income_ttm"] / 1e9
    cur["ttm_rev_bn"] = cur["revenue_ttm"] / 1e9
    cur["pe_calc"] = np.where(cur["net_income_ttm"] > 0,
                              cur["mcap"] / cur["net_income_ttm"], np.nan)
    cur["pe_futu"] = cur["pe_ttm_ratio"]
    cur["net_income"] = cur["ni_26q3"]
    cur["revenue"] = cur["rev_26q3"]
    panel_cols = ["symbol", "security", "cik", "sector", "sector_code", "gics_sub_industry",
                  "weight", "mcap", "mcap_source", "last_price", "pe_futu", "pb_ratio",
                  "net_income_ttm", "revenue_ttm", "ttm_end", "ttm_gap", "ttm_src",
                  "ttm_window", "ni_25q3", "ni_26q3", "rev_25q3", "rev_26q3"]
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
            "ttm_ni_mcap_cov": (covered["mcap"].sum() / mcap) if mcap else np.nan,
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
        gc = g.dropna(subset=["net_income_ttm"])  # 分子分母同为 TTM 覆盖样本
        sub_rows.append({
            "sector_code": code, "sector": SECTORS[code], "gics_sub_industry": si,
            "companies": len(g), "mcap_bn": g["mcap"].sum() / 1e9,
            "weight_index": df[(df["gics_sub_industry"] == si) &
                               (df["quarter"] == "2026Q3")]["weight"].sum(),
            "ni_ttm_bn": gc["net_income_ttm"].sum(min_count=1) / 1e9,
            "ni_ttm_mcap_cov": (gc["mcap"].sum() / g["mcap"].sum()) if len(g) else np.nan,
            "pe_ttm": (gc["mcap"].sum() / gc["net_income_ttm"].sum(min_count=1)
                       if gc["net_income_ttm"].sum(min_count=1) > 0 else np.nan),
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
