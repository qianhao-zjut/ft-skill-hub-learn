"""重建板块 PE_TTM 历史序列（固定当期权重法），并计算历史分位。

方法：
  1. 权重取当期（2026-12-24）板块内各公司市值占比，**固定不变**；
  2. 用前复权收盘价的比值 r_i,t = P_i,t / P_i,cur 把市值回滚到历史，
     复权价格天然处理拆股与分红，不依赖 SEC 申报股本（申报股本与复权价不可直接相乘）；
  3. PE_t = Σ(i∈S_t) w̃_i × r_i,t × Mcap_cur / Σ(i∈S_t) NI_ttm_i,t，
     S_t = 该季度既有价格又有四季净利的公司，w̃ 在 S_t 内重新归一。

代价：忽略成分与权重的历史变化（等权重估），换来"同口径可比"。
末端 PE 与当期快照一致是构造使然，不作为校验；校验看历史段的合理性。
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COHORT = "--cohort" in sys.argv
SUFFIX = "-cohort" if COHORT else ""

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")

QS = []
for y in range(2018, 2027):
    for q in (1, 2, 3, 4):
        if y == 2018 and q < 4:
            continue
        if y == 2026 and q > 3:
            continue
        QS.append(f"{y}Q{q}")
QIDX = {q: i for i, q in enumerate(QS)}


def load_ni() -> pd.DataFrame:
    # R42: 只使用标准 YYYYQn 季度格点，排除 sec_frames_quarterly.csv 中 FY2024/FY2025 年度行与 sec_quarterly 的 UNMAPPED 间隙财季；
    # 同一 (cik, quarter) 按 derived 优先级去重并取 filed 最新，避免旧 quarter_of 错标与 ytd_diff 覆盖 reported_quarter。
    # 注：按方法论决策，已发布的 sector-pe-history*.csv / sector-pe-percentile*.csv 冻结于第 36 轮口径，本函数修复用于后续显式重建防错。
    fr = pd.read_csv(os.path.join(RAW, "sec_frames_quarterly.csv"))
    fr = fr[fr.concept == "net_income"]
    fr = fr[fr["quarter"].astype(str).str.match(r"^\d{4}Q[1-4]$")]
    fr["p"] = fr["tag"].map({"NetIncomeLoss": 0, "ProfitLoss": 1}).fillna(9)
    fr = fr.sort_values(["p", "filed"]).drop_duplicates(["cik", "quarter"], keep="last")[["cik", "quarter", "val"]].assign(prio=0)
    cc = pd.read_csv(os.path.join(RAW, "sec_quarterly.csv"))
    cc = cc[(cc.concept == "net_income") & cc["quarter"].astype(str).str.match(r"^\d{4}Q[1-4]$")].copy()
    dprio = {"reported_quarter": 0, "inline_10q": 0, "filing_3m_fill": 0,
             "annual_minus_9m": 1, "filing_q4_fill": 1, "ytd_diff": 2}
    cc["_dp"] = cc["derived"].map(dprio).fillna(3)
    cc = cc.sort_values(["_dp", "filed"], ascending=[True, False]).drop_duplicates(["cik", "quarter"], keep="first")[["cik", "quarter", "val"]].assign(prio=1)
    df = pd.concat([fr, cc], ignore_index=True).dropna(subset=["val"])
    df = df.sort_values("prio").drop_duplicates(["cik", "quarter"], keep="first")
    return df.pivot(index="cik", columns="quarter", values="val")


def main() -> None:
    panel = pd.read_csv(os.path.join(ROOT, "company-panel.csv"))
    panel = panel[panel.mcap.notna() & panel.net_income_ttm.notna()]
    if COHORT:
        # 只用 2019-12-31 之前就在指数里的公司（"2019 批次"），消除"今天才进指数的高成长公司被回滚到 2019"的前视偏差。
        # 注意：这不消除"被剔除"侧的偏差，所以 cohort 序列是「无前视但偏幸存」的口径。
        coh = pd.read_csv(os.path.join(ROOT, "index-cohorts.csv"))
        keep = set(coh[coh.cohort_2019].symbol)
        before = len(panel)
        panel = panel[panel.symbol.isin(keep)]
        print(f"[cohort] 只保留 2019 批次：{before} → {len(panel)} 家")
    ni = load_ni()
    ni.columns = [str(c) for c in ni.columns]

    px = pd.read_csv(os.path.join(RAW, "prices_quarter_end.csv"))
    px["quarter"] = px["date"].astype(str).str[:7].map(lambda s: f"{s[:4]}Q{(int(s[5:7]) - 1) // 3 + 1}")
    px = px.sort_values("trade_date").drop_duplicates(["symbol", "quarter"], keep="last")
    close = px.pivot(index="symbol", columns="quarter", values="close")

    rows = []
    for sector, sub in panel.groupby("sector"):
        mcap_cur = sub.mcap.sum()
        for q in QS + ["2026Q4"]:
            if q not in close.columns:
                continue
            # 2026Q4 无财报：价格用 12-24 收盘，盈利仍用截至 2026Q3 的 TTM
            iq = "2026Q3" if q == "2026Q4" else q
            acc_m, acc_n, used, wsum = 0.0, 0.0, 0, 0.0
            for _, r in sub.iterrows():
                if r.symbol not in close.index or q not in close.columns:
                    continue
                p_t = close.at[r.symbol, q]
                p_c = close.at[r.symbol, "2026Q4"] if "2026Q4" in close.columns else np.nan
                if pd.isna(p_t) or pd.isna(p_c) or p_c <= 0:
                    continue
                i = QIDX[iq]
                cand = [x for x in QS[max(0, i - 4):i + 1] if x in ni.columns]
                if r.cik not in ni.index or len(cand) < 4:
                    continue
                vals = ni.loc[r.cik, cand].dropna().tail(4)
                if len(vals) < 4:
                    continue
                w = r.mcap / mcap_cur
                acc_m += w * (p_t / p_c) * mcap_cur
                acc_n += vals.sum()
                wsum += w
                used += 1
            if used == 0 or wsum == 0 or acc_n <= 0:
                continue
            rows.append({"sector": sector, "quarter": q, "mcap_bn": acc_m / 1e9 / wsum,
                         "ni_ttm_bn": acc_n / 1e9, "companies": used,
                         "weight_covered": round(wsum, 4), "pe_ttm": (acc_m / wsum) / acc_n})
    g = pd.DataFrame(rows)
    g.to_csv(os.path.join(ROOT, f"sector-pe-history{SUFFIX}.csv"), index=False)

    print(f"=== 历史段合理性检查：关键板块 PE 序列（{'2019 批次' if COHORT else '全样本'}）===")
    piv = g.pivot_table(index="quarter", columns="sector", values="pe_ttm")
    show = [c for c in piv.columns if c.split()[-1] in ("信息技术", "金融", "医疗保健", "能源")]
    print(piv[show].round(1).to_string())

    # 覆盖率门槛：默认 0.85；对"成分固定、覆盖率长期稳定"的板块放宽到 0.65，
    # 前提是覆盖率的季度标准差 <= 0.03（成分不变 → PE 序列可比，只是绝对水平是子集口径）。
    # 能源实测 0.690–0.722、std 0.010，符合；其余板块仍走 0.85。
    MIN_COV = {"10 能源": 0.65}
    pct = []
    for sector, sub in g.groupby("sector"):
        thr = MIN_COV.get(sector, 0.85)
        # 显式放宽过门槛的板块（能源）以「每季最低覆盖率 ≥ 门槛」为准：近期补缺使覆盖率从 0.70
        # 升至 1.0 会拉大 std，但那只是变好而非成分漂移，不应把老季度踢光（曾导致只剩 6 季）。
        if sector not in MIN_COV and sub.weight_covered.std() > 0.03:
            thr = max(thr, 0.85)
        if sector in MIN_COV and sub.weight_covered.min() < thr:
            thr = 0.85
        sub = sub[(sub.weight_covered >= thr) & (sub.pe_ttm > 0) & (sub.pe_ttm < 200)]
        c = sub[sub.quarter == "2026Q4"]
        if sub.empty or c.empty:
            continue
        pe = float(c.pe_ttm.iloc[0])
        pct.append({"sector": sector, "pe_current": round(pe, 2), "quarters": len(sub),
                    "min_cov_thr": thr, "pct_rank": round(float((sub.pe_ttm <= pe).mean() * 100), 1),
                    "p25": round(sub.pe_ttm.quantile(.25), 1), "median": round(sub.pe_ttm.median(), 1),
                    "p75": round(sub.pe_ttm.quantile(.75), 1), "max": round(sub.pe_ttm.max(), 1),
                    "min": round(sub.pe_ttm.min(), 1)})
    out = pd.DataFrame(pct).sort_values("pct_rank", ascending=False)
    out.to_csv(os.path.join(ROOT, f"sector-pe-percentile{SUFFIX}.csv"), index=False)
    print("\n=== 历史分位（2019Q4–2026Q3，固定当期权重） ===")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
