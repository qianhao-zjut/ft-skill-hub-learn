import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
ind = p[p.sector.str.contains("工业")]
ad = ind[ind.gics_sub_industry == "Aerospace & Defense"]
cq = pd.read_csv(D + "company-quarterly.csv")
qs = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
sub = cq[(cq.symbol.isin(set(ad.symbol))) & cq.quarter.isin(qs)].drop_duplicates(["symbol", "quarter"])
print("A&D 子行业单季净利(亿):")
print((sub.groupby("quarter").net_income.sum() / 1e8).round(0).to_string())
print("逐家 2026Q3 净利(亿):")
print((sub[sub.quarter == "2026Q3"].set_index("symbol").net_income / 1e8).round(2).sort_values(ascending=False).to_string())

sq = pd.read_csv(D + "sector-quarterly.csv")
print("\n工业板块季度净利(亿):", (sq[sq.sector.str.contains("工业")].set_index("quarter").net_income_bn * 10).round(0).to_dict())

base, cur = 46.35, 49.59
base_adj = base + 5.22 - 6.09
cur_adj = cur + 3.02 + 1.16
print(f"\n调整：基期 {base_adj:.2f} → 当期 {cur_adj:.2f} = {(cur_adj/base_adj-1)*100:.1f}%")
print(f"只剔 Uber 与波音：基期 {base+5.22-6.09:.2f}，当期 {cur:.2f} = {(cur/(base+5.22-6.09)-1)*100:.1f}%")
