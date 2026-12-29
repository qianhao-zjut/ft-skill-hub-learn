#!/usr/bin/env python3
"""子行业波动率体检 — 跨板块综述「现金流确定性」的配套工具（2026-12-28）

用法：
    python3 data/scripts/synthesis_volatility.py              # 打印全样本相关性 + 波动分位表
    python3 data/scripts/synthesis_volatility.py 352010       # 体检单个子行业代码（可多位）
    python3 data/scripts/synthesis_volatility.py "Biotechnology"   # 或用子行业名

输出：PE、8 季净利/收入/营业利润的变异系数（CV）、同比摆动、在全样本中的波动分位。
只读 data/*.csv，不联网。
"""
import sys
import pandas as pd
import numpy as np

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def load():
    cq = pd.read_csv(D + "company-quarterly.csv")
    si = pd.read_csv(D + "subindustry-snapshot.csv")
    rows = []
    for (sec, sub), grp in cq.groupby(["sector", "gics_sub_industry"]):
        q = grp.drop_duplicates(["symbol", "quarter"])
        ni = (q.groupby("quarter").net_income.sum() / 1e8).reindex(QS)
        rev = (q.groupby("quarter").revenue.sum() / 1e8).reindex(QS)
        oi = (q.groupby("quarter").operating_income.sum() / 1e8).reindex(QS)
        if ni.notna().sum() < 8 or ni.mean() <= 0:
            continue

        def cv(s):
            s2 = s.dropna()
            if len(s2) < 6 or s2.mean() <= 0:
                return np.nan
            return s2.std(ddof=0) / s2.mean()

        yoy = []
        for q2 in ["2025Q1", "2025Q2", "2025Q3", "2026Q1", "2026Q2", "2026Q3"]:
            prev = ("2024" if q2.startswith("2025") else "2025") + q2[4:]
            if pd.notna(ni.get(q2)) and pd.notna(ni.get(prev)) and ni.get(prev) > 0:
                yoy.append(ni[q2] / ni[prev] - 1)
        rows.append({"sector": sec, "subind": sub, "cv_ni": cv(ni), "cv_rev": cv(rev), "cv_oi": cv(oi),
                     "max_yoy_swing": (max(yoy) - min(yoy)) if len(yoy) >= 3 else np.nan,
                     "ni_ttm_bn": ni.sum() / 10})
    df = pd.DataFrame(rows)
    si2 = si.copy()
    si2["key"] = si2.sector + " | " + si2.gics_sub_industry
    df["key"] = df.sector + " | " + df.subind
    df = df.merge(si2[["key", "companies", "mcap_bn", "pe_ttm"]], on="key", how="left")
    df = df[df.mcap_bn.notna()].copy()
    v = df[(df.pe_ttm > 0) & (df.pe_ttm < 100)]
    for c in ["cv_ni", "cv_rev", "cv_oi"]:
        df[c + "_pct"] = df[c].rank(pct=True) * 100
        v = v.assign(**{c + "_pct": v[c].rank(pct=True) * 100})
    return df, v


def show_all(df, v):
    print(f"可用子行业 {len(df)} 个；参与相关性 {len(v)} 个（PE>0 且 <100）\n")
    print("== Spearman(PE, 波动率) ==")
    for c, name in [("cv_ni", "净利 CV"), ("cv_rev", "收入 CV"), ("cv_oi", "营业利润 CV")]:
        s = v.dropna(subset=[c])
        print(f"  {name:10s} rho = {s.pe_ttm.corr(s[c], method='spearman'):+.3f}  n={len(s)}")
    print("\n== 板块内部 Spearman(PE, 净利 CV) ==")
    for sec, g in v.dropna(subset=["cv_ni"]).groupby("sector"):
        if len(g) >= 5:
            print(f"  {sec:8s} n={len(g):2d}  rho={g.pe_ttm.corr(g.cv_ni, method='spearman'):+.3f}")
    print("\n== 按波动三分位的中位 PE ==")
    vv = v.dropna(subset=["cv_ni"]).copy()
    vv["bucket"] = pd.qcut(vv.cv_ni, 3, labels=["低波动", "中波动", "高波动"])
    print(vv.groupby("bucket", observed=True).agg(子行业数=("subind", "count"),
                                                 中位PE=("pe_ttm", "median")).round(2).to_string())
    print("\n== 市值前 25 大子行业 ==")
    top = df.nlargest(25, "mcap_bn")[["sector", "subind", "mcap_bn", "pe_ttm", "cv_rev", "cv_ni", "cv_oi"]]
    print(top.assign(mcap_bn=lambda d: (d.mcap_bn / 1000).round(2), pe_ttm=lambda d: d.pe_ttm.round(2),
                     cv_rev=lambda d: d.cv_rev.round(3), cv_ni=lambda d: d.cv_ni.round(3),
                     cv_oi=lambda d: d.cv_oi.round(3)).to_string(index=False))


def check_one(df, kw):
    CODE_MAP = {
        "453010": "Semiconductors", "451030": "Systems Software|Application Software",
        "452020": "Technology Hardware, Storage & Peripherals", "401010": "Diversified Banks",
        "402030": "Investment Banking & Brokerage|Asset Management|Financial Exchanges",
        "403010": "Insurance", "351020": "Health Care Providers|Health Care Services|Managed Health Care",
        "352020": "Pharmaceuticals", "352010": "Biotechnology", "502010": "Interactive Media",
        "251020": "Automobile Manufacturers", "252010": "Homebuilding|Household Appliances|Leisure Products|Consumer Electronics",
        "253010": "Hotels, Resorts & Cruise Lines", "201010": "Aerospace & Defense",
        "101020": "Oil & Gas Integrated|Oil & Gas Exploration|Refining|Oil & Gas Refining",
        "101010": "Oil & Gas Equipment|Oil & Gas Storage", "302010": "Soft Drinks",
        "151040": "Metals|Gold|Steel|Copper", "601020": "Retail REITs", "551010": "Electric Utilities",
        "255030": "Broadline Retail", "40201060": "Transaction & Payment", "40201030": "Multi-Sector Holdings",
    }
    pat = CODE_MAP.get(kw, kw)
    hits = df[df.subind.str.contains(pat, case=False, na=False) | df.sector.str.contains(kw, case=False, na=False)]
    if hits.empty:
        print(f"[{kw}] 没有匹配的子行业")
        return
    cols = ["sector", "subind", "companies", "mcap_bn", "pe_ttm", "cv_ni", "cv_ni_pct",
            "cv_rev", "cv_rev_pct", "cv_oi", "max_yoy_swing"]
    out = hits[cols].copy()
    for c in ["mcap_bn", "pe_ttm", "cv_ni", "cv_rev", "cv_oi", "max_yoy_swing"]:
        out[c] = out[c].astype(float).round(3)
    for c in ["cv_ni_pct", "cv_rev_pct"]:
        out[c] = out[c].astype(float).round(0)
    print(f"\n== [{kw}] ==")
    print(out.to_string(index=False))
    print("提示：cv_*_pct 是全样本百分位（100=最波动）。PE 高 + 波动分位高 → 先查一次性项目。")


if __name__ == "__main__":
    df, v = load()
    args = sys.argv[1:]
    if not args:
        show_all(df, v)
    else:
        for a in args:
            check_one(df, a)
