"""REIT 估值：P/CFO（市值 ÷ TTM 经营性现金流）+ 公司披露真 FFO（第 37 轮接入 reit-ffo.csv）。

真 FFO 由 build_reit_ffo.py 从 8-K EX-99（必要时回退 10-Q/10-K 与非表格文本流）提取公司披露的
Nareit FFO（优先）/ Core 或 Normalized FFO（仅严格口径凑不齐 TTM 时整家回退，见 ffo_basis），
经四季和与 FY−9M+9M 双路径互验及 >3% 护栏校验，不做近似、不插补。
旧列 `ffo_proxy`（净利+D&A，未扣处置收益，且部分 TTM 失真）仅留作历史对照，不再用于估值结论。
P/CFO 保持 29/29 满覆盖，作为跨公司统一补充口径。
"""
import gzip
import json
import os
import time

import pandas as pd
import requests

ROOT = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us"
CACHE = os.path.join(ROOT, "data", "raw", "cfo")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "research qianhao@example.com"}
TAGS = ["NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
QS = ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]


def quarter_of(end: str) -> str:
    return f"{int(end[:4])}Q{(int(end[5:7]) - 1) // 3 + 1}"


def get(cik: int, tag: str) -> dict:
    path = os.path.join(CACHE, f"{cik}_{tag}.json.gz")
    if os.path.exists(path):
        with gzip.open(path, "rt") as f:
            return json.load(f)
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json"
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=30)
        except Exception:
            time.sleep(2)
            continue
        if r.status_code == 200:
            d = r.json()
        elif r.status_code == 404:
            d = {}
        else:
            time.sleep(1 + i)
            continue
        with gzip.open(path, "wt") as f:
            json.dump(d, f)
        return d
    return {}


def quarterize(units: list) -> dict:
    """单季化：优先取 3 个月区间；否则按"同一会计年度起点"的累计数依次差分。"""
    three, ytd = {}, {}
    for u in units:
        if "start" not in u or u.get("form") == "5":
            continue
        days = (pd.Timestamp(u["end"]) - pd.Timestamp(u["start"])).days
        if 80 <= days <= 100:
            prev = three.get(u["end"])
            three[u["end"]] = max(prev, float(u["val"])) if prev is not None else float(u["val"])
        elif days > 100:
            ytd.setdefault(u["start"], []).append((u["end"], float(u["val"]), days))
    out = {q: v for q, v in ((quarter_of(e), v) for e, v in three.items())}

    def prev_q(q: str) -> str:
        y, k = int(q[:4]), int(q[-1])
        return f"{y - 1}Q4" if k == 1 else f"{y}Q{k - 1}"

    for _, arr in ytd.items():
        arr.sort()  # 按 end 升序
        prev_val = None
        for end, val, days in arr:
            q = quarter_of(end)
            if q in out:  # 已有 3 个月口径，优先
                prev_val = val
                continue
            if prev_val is None:
                if days <= 100:  # 该年第一档就是单季（Q1）
                    out[q] = val
                elif prev_q(q) in out:  # 6M 累计减去已有的 Q1
                    out[q] = val - out[prev_q(q)]
            else:
                out[q] = val - prev_val
            prev_val = val
    return out


panel = pd.read_csv(os.path.join(ROOT, "data", "company-panel.csv"))
reit = panel[panel.sector.str.contains("房地产")].copy()
rows = []
for _, r in reit.iterrows():
    merged, tag_used = {}, None
    for tag in reversed(TAGS):  # 次要标签先写入，主标签覆盖
        d = get(int(r.cik), tag)
        units = d.get("units", {}).get("USD", [])
        if not units:
            continue
        q = quarterize(units)
        merged.update(q)
        tag_used = tag_used or tag
    vals = [merged.get(x) for x in QS]
    covered = sum(1 for v in vals if v is not None)
    cfo_ttm = sum(vals) if covered == 4 else None
    rows.append({"symbol": r.symbol, "cik": int(r.cik), "gics_sub_industry": r.gics_sub_industry,
                 "mcap": r.mcap, "net_income_ttm": r.net_income_ttm, "cfo_tag": tag_used,
                 "cfo_covered": covered, "cfo_ttm": cfo_ttm})

out = pd.DataFrame(rows)
out["pe"] = out.mcap / out.net_income_ttm
out["p_cfo"] = out.mcap / out.cfo_ttm

# FFO 近似（第 29 轮）：FFO ≈ 净利 + D&A，未扣处置收益。D&A 只在 company-ebitda.csv 有 TTM 时可用，
# 覆盖率远低于 CFO（实测 16/29），列出来是为了校准 P/CFO 与 P/FFO 的差，不用于替代 P/CFO。
eb = os.path.join(ROOT, "data", "company-ebitda.csv")
if os.path.exists(eb):
    e = pd.read_csv(eb)[["symbol", "da_ttm"]]
    out = out.merge(e, on="symbol", how="left")
    out["ffo_proxy"] = out.net_income_ttm + out.da_ttm
    out["p_ffo_proxy"] = out.mcap / out.ffo_proxy
out = out.sort_values("mcap", ascending=False)
ffo_csv = os.path.join(ROOT, "data", "reit-ffo.csv")
if os.path.exists(ffo_csv):
    f = pd.read_csv(ffo_csv)[["symbol", "ffo_ttm", "ffo_basis", "p_ffo", "norm_or_core_ffo_ttm",
                              "ttm_method", "ttm_4q_vs_9m_diff", "q123_vs_9m_diff"]].rename(
        columns={"ffo_ttm": "ffo_ttm_true", "p_ffo": "p_ffo_true", "ttm_4q_vs_9m_diff": "ffo_cross_diff"})
    out = out.merge(f, on="symbol", how="left")
out.to_csv(os.path.join(ROOT, "data", "reit-valuation.csv"), index=False)

ok = out[out.cfo_ttm.notna() & (out.cfo_ttm > 0)]
print(f"CFO 覆盖 {len(ok)}/{len(out)} 家；市值 {ok.mcap.sum()/1e9:.0f}B / {out.mcap.sum()/1e9:.0f}B")
print(out.assign(mcap=lambda d: (d.mcap / 1e9).round(0), ni=lambda d: (d.net_income_ttm / 1e9).round(2),
                 cfo=lambda d: (d.cfo_ttm / 1e9).round(2), pe=lambda d: d.pe.round(1),
                 pf=lambda d: d.p_cfo.round(1))
      [["symbol", "gics_sub_industry", "mcap", "ni", "cfo", "pe", "pf"]].to_string(index=False))
if len(ok):
    print(f"\n板块整体：P/CFO {ok.mcap.sum()/ok.cfo_ttm.sum():.2f}；对照 PE {ok.mcap.sum()/ok.net_income_ttm.sum():.2f}")
    ff = out[out.ffo_proxy.notna() & (out.ffo_proxy > 0)]
    if len(ff):
        print(f"FFO 近似（净利+D&A，未扣处置收益）：{len(ff)}/{len(out)} 家、{ff.mcap.sum()/out.mcap.sum()*100:.0f}% 市值；"
              f"板块 P/FFO {ff.mcap.sum()/ff.ffo_proxy.sum():.2f} vs P/CFO {ff.mcap.sum()/ff.cfo_ttm.sum():.2f}")
        print(ff.assign(cfo=lambda d: (d.cfo_ttm/1e9).round(1), ffo=lambda d: (d.ffo_proxy/1e9).round(1),
                        pcfo=lambda d: d.p_cfo.round(1), pffo=lambda d: d.p_ffo_proxy.round(1))
                [["symbol", "gics_sub_industry", "cfo", "ffo", "pcfo", "pffo"]].to_string(index=False))
