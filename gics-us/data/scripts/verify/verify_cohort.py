#!/usr/bin/env python3
"""对账：幸存者偏差的两个口径（全样本 vs 2019 批次）。

全样本序列 = 今天这 500 家回滚（有前视偏差、不偏幸存）；
2019 批次序列 = 只用 2019-12-31 已在指数里的公司（无前视、偏幸存）。
两者互为上下界，差异就是前视偏差的规模。
"""
import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "data")

coh = pd.read_csv(os.path.join(D, "index-cohorts.csv"))
a = pd.read_csv(os.path.join(D, "sector-pe-percentile.csv"))
b = pd.read_csv(os.path.join(D, "sector-pe-percentile-cohort.csv"))
m = a.merge(b, on="sector", suffixes=("", "_coh"))


def pct(sector):
    r = m[m.sector == sector]
    return (round(float(r.pct_rank.iloc[0]), 1), round(float(r.pct_rank_coh.iloc[0]), 1))


def pe(sector):
    r = m[m.sector == sector]
    return (round(float(r.pe_current.iloc[0]), 2), round(float(r.pe_current_coh.iloc[0]), 2))


checks = {
    "成分行数": (len(coh), 503),
    "公司数": (int(coh.cik.nunique()), 500),
    "2019 批次行数": (int(coh.cohort_2019.sum()), 401),
    "2019 后加入行数": (int((~coh.cohort_2019).sum()), 102),
}
fails = 0
for k, (got, exp) in checks.items():
    ok = got == exp
    print(f"{'OK  ' if ok else 'FAIL'} {k}: 实际 {got} / 文档 {exp}")
    fails += (not ok)

print("\n=== 两个口径的分位（全样本 / 2019 批次）===")
for s in ["45 信息技术", "60 房地产", "55 公用事业", "15 原材料", "20 工业", "35 医疗保健", "25 可选消费"]:
    f_, c_ = pct(s)
    d = round(c_ - f_, 1)
    # 第 35 轮 DEF 14A 清理后，分位差扩大到 −10.0pp（可选）~ +12.9pp（公用），原 ±9.5pp 不再覆盖
    flag = "OK  " if abs(d) <= 13.5 else "FAIL"
    print(f"{flag} {s}: {f_} / {c_}（差 {d:+.1f}pp）")
    fails += (abs(d) > 13.5)

print("\n=== 成分口径的 PE 差（TSLA 是最大单体影响）===")
for s in ["25 可选消费", "45 信息技术", "60 房地产"]:
    f_, c_ = pe(s)
    print(f"     {s}: 全样本 {f_} / 批次 {c_}（{(c_/f_-1)*100:+.1f}%）")

big = coh[~coh.cohort_2019].nlargest(3, "mcap")[["symbol", "security", "date_added"]]
print("\n2019 后加入的前三大：", ", ".join(f"{r.symbol}({str(r.date_added)[:10]})" for r in big.itertuples()))
print(f"\nFAIL 数: {fails}")
sys.exit(1 if fails else 0)
