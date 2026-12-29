#!/usr/bin/env python3
"""把 data/one-off-items.csv 汇总成板块级调整表（data/one-off-summary.csv）。

设计要点
- CSV 里金额单位是**百万美元**，带符号；`basis=level` 是当季绝对额，`basis=delta` 是同比差额
  （delta 只用于说明趋势扭曲，**不参与**"剔除后同比"的计算，否则会把差额重复计入）。
- `aftertax_usd_mn` 为空的行只做定性登记，不给调整数（宁缺不算）。
- 剔除后同比只在**当期与上年同期都有已知 level 金额**时可算；否则输出 `无法定量`。
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data")

CATS = {"减值", "投资重估", "收购IPR&D", "诉讼", "重组", "处置", "衍生品", "税项", "监管", "巨灾", "并表", "其他"}


def load():
    oo = pd.read_csv(os.path.join(D, "one-off-items.csv"), dtype={"sector_code": str, "symbol": str})
    oo["aftertax_usd_mn"] = pd.to_numeric(oo.aftertax_usd_mn, errors="coerce")
    oo["pretax_usd_mn"] = pd.to_numeric(oo.pretax_usd_mn, errors="coerce")
    oo["tax_rate"] = pd.to_numeric(oo.tax_rate, errors="coerce")
    sq = pd.read_csv(os.path.join(D, "sector-quarterly.csv"), dtype={"sector_code": str})
    sb = pd.read_csv(os.path.join(D, "sector-snapshot.csv"), dtype={"sector_code": str})
    return oo, sq, sb


def build():
    oo, sq, sb = load()

    # 补算：有税前与税率、没有税后 → 现算（并在 amount_basis 里已是 computed）
    need = oo.aftertax_usd_mn.isna() & oo.pretax_usd_mn.notna() & oo.tax_rate.notna()
    oo.loc[need, "aftertax_usd_mn"] = (oo.loc[need, "pretax_usd_mn"] * (1 - oo.loc[need, "tax_rate"])).round(1)

    lvl = oo[(oo.basis == "level") & oo.aftertax_usd_mn.notna()]

    # 板块 × 季度 汇总
    agg = (lvl.groupby(["sector_code", "quarter"])
              .agg(items=("id", "size"), aftertax_mn=("aftertax_usd_mn", "sum"))
              .reset_index())
    ni = sq.set_index(["sector_code", "quarter"]).net_income_bn * 1000  # 十亿 → 百万
    agg["ni_mn"] = [ni.get((r.sector_code, r.quarter)) for r in agg.itertuples()]
    agg["share_of_ni_%"] = (agg.aftertax_mn / agg.ni_mn * 100).round(1)
    name = sb.set_index("sector_code").sector
    agg["sector"] = agg.sector_code.map(name)
    agg = agg[["sector_code", "sector", "quarter", "items", "aftertax_mn", "ni_mn", "share_of_ni_%"]]
    agg.to_csv(os.path.join(D, "one-off-by-sector-quarter.csv"), index=False)

    # 剔除后同比（2026Q3 vs 2025Q3）
    rows = []
    for code in sorted(set(oo.sector_code)):
        cur = lvl[(lvl.sector_code == code) & (lvl.quarter == "2026Q3")].aftertax_usd_mn.sum()
        prev = lvl[(lvl.sector_code == code) & (lvl.quarter == "2025Q3")].aftertax_usd_mn.sum()
        n_cur = ni.get((code, "2026Q3"))
        n_prev = ni.get((code, "2025Q3"))
        unknown = len(oo[(oo.sector_code == code) & (oo.quarter.isin(["2026Q3", "2025Q3"]))
                         & (oo.aftertax_usd_mn.isna())])
        if pd.isna(n_cur) or pd.isna(n_prev) or n_prev == 0:
            adj, note = None, "缺季度净利"
        elif cur == 0 and prev == 0:
            adj, note = None, "本期与上年同期均无已量化的一次性项目"
        else:
            adj = ((n_cur - cur) / (n_prev - prev) - 1) * 100
            side = []
            if cur:
                side.append(f"剔当期 {cur / 100:+.2f} 亿")
            if prev:
                side.append(f"加回上年 {prev / 100:+.2f} 亿")
            note = "；".join(side) + ("；上年基数效应未量化" if unknown else "")
        rows.append({"sector_code": code, "sector": name.get(code),
                     "ni_q3_2026_mn": round(n_cur, 0) if pd.notna(n_cur) else None,
                     "adj_q3_2026_mn": round(cur, 0),
                     "ni_q3_2025_mn": round(n_prev, 0) if pd.notna(n_prev) else None,
                     "adj_q3_2025_mn": round(prev, 0),
                     "reported_yoy_%": round((n_cur / n_prev - 1) * 100, 1) if pd.notna(n_cur) and pd.notna(n_prev) and n_prev else None,
                     "adjusted_yoy_%": round(adj, 1) if adj is not None else None,
                     "unquantified_rows": unknown, "note": note})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(D, "one-off-summary.csv"), index=False)

    print(f"一次性项目登记：{len(oo)} 行（有金额 {int(oo.aftertax_usd_mn.notna().sum())} 行、"
          f"仅定性 {int(oo.aftertax_usd_mn.isna().sum())} 行）；类别 {len(set(oo.category))} 个\n")
    print("=== 板块 × 季度（只含 level 且有金额）===")
    print(agg.sort_values(["sector_code", "quarter"]).to_string(index=False))
    print("\n=== 2026Q3 vs 2025Q3 剔除后同比 ===")
    print(out.to_string(index=False))
    miss = oo[oo.aftertax_usd_mn.isna()]
    if len(miss):
        print(f"\n=== 仅定性登记（{len(miss)} 行，不得当调整数使用）===")
        print(miss[["id", "symbol", "quarter", "category", "item"]].to_string(index=False))


if __name__ == "__main__":
    build()
