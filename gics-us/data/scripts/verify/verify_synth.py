"""跨板块综述「现金流确定性」对账 — 2026-12-28（第 24 篇）"""
import subprocess
import pandas as pd
import numpy as np

BASE = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us/"
D = BASE + "data/"
QS = ["2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

df = None
v = None
# 复用体检脚本的 load()，保证两处口径一致
import importlib.util
spec = importlib.util.spec_from_file_location("sv", D + "scripts/synthesis_volatility.py")
sv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sv)
df, v = sv.load()

def rho(col):
    s = v.dropna(subset=[col])
    return round(s.pe_ttm.corr(s[col], method="spearman"), 3), len(s)

rho_ni, n_ni = rho("cv_ni")
rho_rev, n_rev = rho("cv_rev")
rho_oi, n_oi = rho("cv_oi")

vv = v.dropna(subset=["cv_ni"]).copy()
vv["b"] = pd.qcut(vv.cv_ni, 3, labels=["低", "中", "高"])
med = vv.groupby("b", observed=True).pe_ttm.median()

def sector_rho(sec, col):
    g = v[(v.sector.astype(str).str.startswith(sec))].dropna(subset=[col])
    if len(g) < 5:
        return None, len(g)
    return round(g.pe_ttm.corr(g[col], method="spearman"), 3), len(g)

# 2026-12-29 第 35 轮 DEF 14A 清理与主文档补缺后同步期望值
checks = {
    "可用子行业数": (len(df), 125),
    "参与相关性样本": (len(v), 121),
    "Spearman(PE, 净利CV)": (rho_ni, -0.138),
    "净利CV 样本": (n_ni, 121),
    "Spearman(PE, 收入CV)": (rho_rev, -0.000),
    "Spearman(PE, 营业利润CV)": (rho_oi, -0.197),
    "营业利润CV 样本": (n_oi, 101),
    "低波动组中位PE": (round(float(med.iloc[0]), 2), 24.98),
    "中波动组中位PE": (round(float(med.iloc[1]), 2), 23.55),
    "高波动组中位PE": (round(float(med.iloc[2]), 2), 20.3),
    "能源 rho(净利CV)": (sector_rho("10", "cv_ni")[0], -0.500),
    "能源 rho(收入CV)": (sector_rho("10", "cv_rev")[0], -0.600),
    "公用事业 rho(净利CV)": (sector_rho("55", "cv_ni")[0], -0.500),
    "可选消费 rho(净利CV)": (sector_rho("25", "cv_ni")[0], -0.466),
    "金融 rho(收入CV)": (sector_rho("40", "cv_rev")[0], 0.424),
    "金融 rho(净利CV)": (sector_rho("40", "cv_ni")[0], -0.156),
    "通信 rho(收入CV)": (sector_rho("50", "cv_rev")[0], 0.643),
    "医疗 rho(净利CV)": (sector_rho("35", "cv_ni")[0], 0.103),
    "房地产 rho(净利CV)": (sector_rho("60", "cv_ni")[0], -0.056),
    "原材料 rho(净利CV)": (sector_rho("15", "cv_ni")[0], 0.690),
    "信息技术 rho(净利CV)": (sector_rho("45", "cv_ni")[0], 0.077),
    "必需消费 rho(净利CV)": (sector_rho("30", "cv_ni")[0], -0.188),
}

bad = 0
for k, (got, exp) in checks.items():
    ok = (got is not None) and abs(float(got) - float(exp)) <= max(0.006, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

print("\n子行业数（可用/参与相关）:", len(df), "/", len(v))
print("波动三分位中位 PE:", [round(float(x), 2) for x in med.values])
print("板块内部 rho(净利CV):",
      {s: sector_rho(s, "cv_ni")[0] for s in ["10", "15", "20", "25", "30", "35", "40", "45", "50", "55", "60"]})

# 报告里引用的跨篇数字抽查（从 CSV 复核）
p = pd.read_csv(D + "company-panel.csv")
si = pd.read_csv(D + "subindustry-snapshot.csv")
def pe_of(name):
    row = si[si.gics_sub_industry.str.contains(name, case=False, na=False)]
    return round(float(row.pe_ttm.iloc[0]), 2) if len(row) else None
cross = {
    "财险 PE": (pe_of("Property & Casualty"), 9.61),
    "保险经纪 PE": (pe_of("Insurance Brokers"), 24.24),
    "银行 PE": (pe_of("Diversified Banks"), 11.08),
    "交易所 PE": (pe_of("Financial Exchanges"), 29.41),
    "投行 PE": (pe_of("Investment Banking"), 12.78),
    "炼化 PE": (pe_of("Refining"), 7.48),
    "中游 PE": (pe_of("Storage & Transportation"), 22.19),
    "油服 PE": (pe_of("Equipment & Services"), 17.95),
    "支付 PE": (pe_of("Transaction & Payment"), 35.58),
    "多行业控股 PE": (pe_of("Multi-Sector"), 16.20),
    "生物科技 PE": (pe_of("Biotechnology"), 63.77),
    "制药 PE": (pe_of("Pharmaceuticals"), 40.94),
    "必需消费零售 PE": (pe_of("Consumer Staples Merchandise"), 40.73),
    "综合零售 PE": (pe_of("Broadline"), 21.98),
    "酒店邮轮 PE": (pe_of("Hotels"), 22.44),
}
print()
for k, (got, exp) in cross.items():
    ok = (got is not None) and abs(float(got) - float(exp)) <= max(0.006, abs(float(exp)) * 0.02)
    bad += (not ok)
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")

# 检查报告引用的 23 个报告文件都存在
import os
refs = ["sectors/45-information-technology/453010-semiconductors.md",
        "sectors/45-information-technology/451030-software.md",
        "sectors/45-information-technology/452020-technology-hardware.md",
        "sectors/40-financials/401010-banks.md", "sectors/40-financials/402030-capital-markets.md",
        "sectors/40-financials/403010-insurance.md", "sectors/35-health-care/351020-health-care-providers.md",
        "sectors/35-health-care/352020-pharmaceuticals.md", "sectors/50-communication-services/502010-interactive-media.md",
        "sectors/25-consumer-discretionary/251020-automobiles.md",
        "sectors/25-consumer-discretionary/252010-household-durables.md",
        "sectors/25-consumer-discretionary/253010-hotels-resorts-cruise.md",
        "sectors/20-industrials/201010-aerospace-defense.md", "sectors/10-energy/101020-oil-gas.md",
        "sectors/10-energy/101010-services-and-midstream.md", "sectors/30-consumer-staples/302010-beverages.md",
        "sectors/15-materials/151040-metals-mining.md", "sectors/60-real-estate/601020-retail-reits.md",
        "sectors/55-utilities/551010-electric-utilities.md",
        "sectors/25-consumer-discretionary/255030-broadline-retail.md",
        "sectors/40-financials/40201060-transaction-payment-processing.md",
        "sectors/35-health-care/352010-biotechnology.md",
        "sectors/40-financials/40201030-multi-sector-holdings.md"]
missing = [r for r in refs if not os.path.exists(BASE + r)]
print("\n23 篇引用文件缺失:", missing if missing else "无")
bad += len(missing)

print("\nFAIL 数:", bad)
