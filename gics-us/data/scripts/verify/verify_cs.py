import pandas as pd

D = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/data/"
p = pd.read_csv(D + "company-panel.csv")
cs = p[p.sector.str.contains("通信")]
im = cs[cs.gics_sub_industry == "Interactive Media & Services"]
pc = pd.read_csv(D + "sector-pe-percentile.csv").set_index("sector")
checks = {
    "板块 PE": (round(cs[cs.net_income_ttm.notna()].mcap.sum() / cs.net_income_ttm.sum(), 2), 17.3),
    "板块 TTM 净利(亿)": (round(cs.net_income_ttm.sum() / 1e8, 0), 4087),
    "互动媒体市值(万亿)": (round(im.mcap.sum() / 1e12, 2), 5.51),
    "互动媒体占板块": (round(im.mcap.sum() / cs.mcap.sum(), 3), 0.775),
    "互动媒体 PE": (round(im[im.net_income_ttm.notna()].mcap.sum() / im.net_income_ttm.sum(), 2), 17.65),
    "Alphabet PE": (round(im[im.symbol == "GOOGL"].mcap.sum() / im[im.symbol == "GOOGL"].net_income_ttm.sum(), 1), 15.3),
    "通信 7 年分位": (pc.loc["50 通信服务", "pct_rank"], 10.0),
}
for k, (got, exp) in checks.items():
    ok = abs(float(got) - float(exp)) <= max(0.02, abs(float(exp)) * 0.01)
    print(f"{'OK ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
