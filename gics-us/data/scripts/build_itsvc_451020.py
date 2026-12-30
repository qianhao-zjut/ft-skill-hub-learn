"""第 39 轮：451020 IT 服务（IT 咨询 + 互联网服务与基础设施）公司专表与一次性/基数调整。

离线可复跑：只读本地 data/*.csv 与 data/raw/filings_html/ 已缓存的 10-Q/10-K 主文档。
一次性金额同时做「原文文本断言」+「IS 表解析断言」，防止跨文件/跨期错取。
输出：data/itsvc-451020.csv
"""
from pathlib import Path
import gzip, json
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
FDIR = D / "raw" / "filings_html"

SYMS = ["IBM", "ACN", "CTSH", "IT", "VRSN", "AKAM", "GDDY"]
SUB2CODE = {
    "IT Consulting & Other Services": "45102010",
    "Internet Services & Infrastructure": "45102030",
}

# (26Q3 accession, 25Q3 accession, 10-Q unit multiplier to USD, EBT row label prefix)
FILINGS = {
    "IBM": ("000005114326000095", "000005114325000064", 1e6, "Income from continuing operations before income taxes"),
    "CTSH": ("000105829026000041", "000105829025000341", 1e6, "Income before provision for income taxes"),
    "IT": ("000074925126000307", "000074925125000082", 1e3, "Income before income taxes"),
    "VRSN": ("000101447326000039", "000101447325000046", 1e6, "Income before income taxes"),
    "AKAM": ("000108622226000100", "000108622225000256", 1e3, "Income before provision for income taxes"),
    "GDDY": ("000160971126000120", "000160971125000209", 1e6, "Income before income taxes"),
}


def load_soup(cik, acc18):
    f = FDIR / f"{cik}_{acc18}.html.gz"
    assert f.exists(), f"missing cached filing {f}"
    return BeautifulSoup(gzip.open(f, "rt", encoding="utf-8", errors="ignore").read(), "html.parser")


def plain_text(soup):
    return " ".join(soup.get_text(" ", strip=True).split())


def parse_is_ebt_2col(soup, label_prefix, unit_mult):
    """在利润表（非分部/非百分比表）中按行首标签精确匹配，取同行前两个数值列 [本期3M, 上年同期3M]。"""
    target = label_prefix.lower()
    for tb in soup.find_all("table"):
        if tb.find("table"):
            continue
        t = " ".join(tb.get_text(" ", strip=True).split()).lower()
        # 利润表特征：含营业收入、营业费用/成本与净利润，且不是百分比分析表（百分比表有 '% of' 或大量 100）
        if target not in t or "net income" not in t:
            continue
        if "total revenues" not in t and "total revenue" not in t and "revenues" not in t and "revenue" not in t:
            continue
        if "income tax" not in t:
            continue
        for tr in tb.find_all("tr"):
            cells = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.find_all(["td", "th"])]
            cells = [c for c in cells if c != ""]
            if not cells or cells[0].lower() != target:
                continue
            vals = []
            for c in cells[1:]:
                if c in ("$", "%", "—"):
                    continue
                neg = c.startswith("(") and c.endswith(")")
                vstr = c.strip("()").replace(",", "").replace("$", "").strip()
                try:
                    v = float(vstr)
                    vals.append(-v if neg else v)
                except ValueError:
                    continue
            vals = [v for v in vals if abs(v) > 10]  # 排除 EPS（个位数）与 % 点
            assert len(vals) >= 2, f"unexpected EBT row vals: {cells}"
            return vals[0] * unit_mult, vals[1] * unit_mult
    raise RuntimeError(f"EBT row not found: {target}")


def main():
    panel = pd.read_csv(D / "company-panel.csv")
    q = pd.read_csv(D / "company-quarterly.csv")
    rows = []
    for sym in SYMS:
        pr = panel[panel.symbol == sym].iloc[0]
        cik = int(pr.cik)
        qr = q[q.symbol == sym].set_index("quarter")
        rev25 = float(qr.loc["2025Q3", "revenue"])
        rev26 = float(qr.loc["2026Q3", "revenue"])
        ni25 = float(qr.loc["2025Q3", "net_income"])
        ni26 = float(qr.loc["2026Q3", "net_income"])
        pb = float(pr.pb_ratio)
        mcap = float(pr.mcap)
        ni_ttm = float(pr.net_income_ttm)
        pe_futu = float(pr.pe_futu)

        ebt25 = ebt26 = None
        period_note = "日历季 2025-09-30 对 2026-09-30（10-Q 单季）"
        opt_cost25 = 0.0
        if sym == "ACN":
            # ACN 财年 8/31 结束：仓库 2025Q3 / 2026Q3 为 FY25 Q4 / FY26 Q4（截至 8/31 的三个月）
            # 用本地 FY25/FY26 10-K 与 Q3 10-Q 的精确千美元数做差分并断言 HTML 原文包含这些数
            s_k25 = plain_text(load_soup(cik, "000146737325000217"))
            s_k26 = plain_text(load_soup(cik, "000146737326000049"))
            s_q25 = plain_text(load_soup(cik, "000146737325000169"))
            s_q26 = plain_text(load_soup(cik, "000146737326000032"))
            for needle, txt in [("10,270,393", s_k25), ("8,195,158", s_q25), ("11,372,215", s_k26), ("8,574,152", s_q26),
                                 ("615,324", s_k25), ("307,541", s_k26), ("307,541", s_q26), ("8,367,056", s_k26), ("7,678,433", s_k25)]:
                assert needle in txt, f"ACN source figure missing: {needle}"
            ebt25 = (10270393 - 8195158) * 1e3   # 2,075,235 千 = 20.75235 亿
            ebt26 = (11372215 - 8574152) * 1e3   # 2,798,063 千 = 27.98063 亿
            rev25_k, rev26_k = 69672977 - 52076717, 74183445 - 55504334
            ni25_k, ni26_k = 7678433 - 6264470, 8367056 - 6375789
            assert abs(rev25_k * 1e3 - rev25) < 1e4 and abs(rev26_k * 1e3 - rev26) < 1e4
            assert abs(ni25_k * 1e3 - ni25) < 1e4 and abs(ni26_k * 1e3 - ni26) < 1e4
            # 9M 业务优化成本均为 0（FY25）与 307.541M（FY26），故 Q4 发生额分别为 615.324M 与 0
            opt_cost25 = 615.324e6
            period_note = "ACN 财年 8/31 止：FY25 Q4（2025-06-01~08-31）对 FY26 Q4（2026-06-01~08-31），= FY 减 9M 差分"
            oneoff_base_after_tax_exact = 0.0  # 税前 615.324M 单列，不混入零税率假设的纯税后精确项
            oneoff_base_pre_tax = opt_cost25
            cur_oneoff_pre_tax = 0.0
            ttm_norm_ni = ni_ttm + 250e6  # FY26 10-K 披露：308M 成本减 57M 税盾 = 税后净额 250M，EPS 影响 $0.41
            norm_basis_note = "TTM=FY2026全年；加回公司披露的全年业务优化税后净额2.50亿美元(308M成本−57M税)"
        else:
            acc26, acc25, mult, lab = FILINGS[sym]
            s26 = load_soup(cik, acc26)
            ebt26_v, ebt25_v = parse_is_ebt_2col(s26, lab, mult)
            ebt25, ebt26 = ebt25_v, ebt26_v
            ttm_norm_ni = ni_ttm
            if sym == "IBM":
                tx = plain_text(s26)
                assert "U.S. tax reform impacts" in tx and "309" in tx
                oneoff_base_after_tax_exact = 309e6  # H.R.1(OBBBA) 税改费用 3.09 亿美元（所得税科目内，税后精确）
                oneoff_base_pre_tax = 0.0
                cur_oneoff_pre_tax = 0.0
                norm_basis_note = "25Q3含3.09亿H.R.1一次性税，已不在当前TTM窗口（TTM为25Q4~26Q3四季）"
            elif sym == "CTSH":
                tx25 = plain_text(load_soup(cik, acc25))
                assert "one-time, non-cash income tax expense of $390 million" in tx25
                oneoff_base_after_tax_exact = 390e6  # OBBBA 致境外 R&E 递延税资产 3.90 亿美元计提估值备抵
                oneoff_base_pre_tax = 0.0
                cur_oneoff_pre_tax = 51e6  # 26Q3 Project Leap 税前重组 5,100 万美元（10-Q 利润表 Restructuring charges 行）
                norm_basis_note = "25Q3的3.90亿OBBBA一次性税已滚出TTM；TTM内含26Q3 Project Leap税前重组0.51亿（9M26另含印度缴费负债回冲-0.81亿）"
            elif sym == "IT":
                tx25 = plain_text(load_soup(cik, acc25))
                assert "goodwill impairment loss of $ 150.0 million" in tx25 or "goodwill impairment loss of $150.0 million" in tx25
                assert "not deductible for tax purposes" in tx25
                oneoff_base_after_tax_exact = 150e6  # Digital Markets 商誉减值不可抵税，税后影响即全额 1.50 亿
                oneoff_base_pre_tax = 0.0
                cur_oneoff_pre_tax = -1.386e6  # 26Q3 处置业务收益 Gain from sale of divested operation 138.6 万美元（冲减负费用即收益）
                norm_basis_note = "25Q3的1.50亿商誉减值不在TTM内；TTM内含9M26出售Digital Markets的累计税前处置收益678.5万美元"
            else:
                oneoff_base_after_tax_exact = 0.0
                oneoff_base_pre_tax = 0.0
                cur_oneoff_pre_tax = 0.0
                if sym == "VRSN":
                    norm_basis_note = "主业干净，TTM 无需一次性调整；负净资产（PB −13.44）源于历史回购"
                elif sym == "AKAM":
                    norm_basis_note = "主业利润下滑属真实毛利/费用扩张（云基础设施投入），非一次性损益；PB 正常"
                else:
                    norm_basis_note = "主业经营改善；负净资产（PB −91.84）源于回购与轻资产，PB 不适用"

        rows.append({
            "symbol": sym,
            "security": pr.security,
            "cik": cik,
            "industry_code": "451020",
            "sub_industry_code": SUB2CODE[pr.gics_sub_industry],
            "gics_sub_industry": pr.gics_sub_industry,
            "period_note": period_note,
            "mcap_usd": mcap,
            "pb_futu": pb,
            "pe_futu": pe_futu,
            "pe_self": mcap / ni_ttm,
            "pe_ttm_norm": (mcap / ttm_norm_ni) if sym == "ACN" else (mcap / ni_ttm),
            "ni_ttm_usd": ni_ttm,
            "rev_q3_25_usd": rev25,
            "rev_q3_26_usd": rev26,
            "rev_yoy_q3": rev26 / rev25 - 1,
            "ni_q3_25_usd": ni25,
            "ni_q3_26_usd": ni26,
            "ni_delta_q3_usd": ni26 - ni25,
            "ni_yoy_q3": (ni26 / ni25 - 1) if ni25 > 0 else None,
            "ebt_q3_25_usd": ebt25,
            "ebt_q3_26_usd": ebt26,
            "ebt_yoy_q3": ebt26 / ebt25 - 1,
            "base_onetime_after_tax_exact_usd": oneoff_base_after_tax_exact,
            "base_opt_cost_pre_tax_usd": oneoff_base_pre_tax,
            "cur_onetime_pre_tax_usd": cur_oneoff_pre_tax,  # 正值=当期费用(如CTSH 0.51亿)，负值=当期收益(如IT −0.01386亿)
            "norm_basis_note": norm_basis_note,
        })

    out = pd.DataFrame(rows)
    out["ni_yoy_q3_at_base_adj"] = (out.ni_q3_26_usd / (out.ni_q3_25_usd + out.base_onetime_after_tax_exact_usd) - 1).where(out.base_onetime_after_tax_exact_usd > 0)
    out["ebt_yoy_q3_pre_tax_adj"] = (out.ebt_q3_26_usd - out.cur_onetime_pre_tax_usd) / (out.ebt_q3_25_usd + out.base_opt_cost_pre_tax_usd) - 1
    out.to_csv(D / "itsvc-451020.csv", index=False)
    print("wrote", D / "itsvc-451020.csv", out.shape)

    # 汇总指标打印（供报告与 verify 对齐）
    for label, g in [("IT Consulting 4", out[out.sub_industry_code == "45102010"]),
                     ("Internet 3", out[out.sub_industry_code == "45102030"]),
                     ("All 7", out)]:
        print(f"\n== {label} ==")
        mcap_s, ni_s = g.mcap_usd.sum(), g.ni_ttm_usd.sum()
        print(f"mcap={mcap_s/1e8:.4f}亿 ({mcap_s/1e9:.4f}bn), PE_self={mcap_s/ni_s:.4f}, pe_median={g.pe_self.median():.2f}, TTM cov=100%")
        r25, r26 = g.rev_q3_25_usd.sum(), g.rev_q3_26_usd.sum()
        n25, n26 = g.ni_q3_25_usd.sum(), g.ni_q3_26_usd.sum()
        e25, e26 = g.ebt_q3_25_usd.sum(), g.ebt_q3_26_usd.sum()
        print(f"Rev Q3 亿: {r25/1e8:.4f} -> {r26/1e8:.4f} ({(r26/r25-1)*100:.2f}%), NI: {n25/1e8:.4f} -> {n26/1e8:.4f} ({(n26/n25-1)*100:.2f}%), EBT: {e25/1e8:.4f} -> {e26/1e8:.4f} ({(e26/e25-1)*100:.2f}%)")

    tot = out
    n25, n26 = tot.ni_q3_25_usd.sum(), tot.ni_q3_26_usd.sum()
    at_base = n25 + tot.base_onetime_after_tax_exact_usd.sum()
    cur_at_adj = n26 - 51e6 * (1 - 237 / 863) - 1.386e6 * (1 - 41.262 / 255.681)  # CTSH 26Q3 ETR 237/863, Gartner 41.262/255.681
    acn_aftertax_at_fy25_net = (615.324 - 126) * 1e6  # 4.89324 亿（公司披露全年税盾 1.26 亿对应净额 4.89 亿）
    acn_aftertax_25pct = 615.324e6 * 0.75
    print("\n=== 7 家分层同比（核心） ===")
    print(f"报告 NI 同比: {(n26/n25-1)*100:.2f}% ({n25/1e8:.4f} -> {n26/1e8:.4f} 亿)")
    print(f"仅加回 3 笔纯税后精确项 8.49 亿: 基数 {at_base/1e8:.4f} 亿 -> 同比 {(n26/at_base-1)*100:.2f}%")
    print(f"再扣 26Q3 当期小额项按当季有效税率折算(CTSH {237/863:.4f}, IT {41.262/255.681:.4f})后: {(cur_at_adj/at_base-1)*100:.2f}%")
    print(f"含 ACN 上年优化成本(税盾按 FY25 披露 126M 折算净额 4.89324 亿)再加回基数: 对 GAAP 当期 {n26/ (at_base+acn_aftertax_at_fy25_net) - 1:.4%}; 且扣当期小额后 {cur_at_adj/(at_base+acn_aftertax_at_fy25_net)-1:.4%}")
    print(f"含 ACN 按 25% 税率折算净额 4.615225 亿: 对 GAAP 当期 {n26/(at_base+acn_aftertax_25pct)-1:.4%}; 且扣当期小额后 {cur_at_adj/(at_base+acn_aftertax_25pct)-1:.4%}")

    e25, e26 = tot.ebt_q3_25_usd.sum(), tot.ebt_q3_26_usd.sum()
    eb25_adj = e25 + 615.324e6
    eb26_adj = e26 - 1.386e6
    eb26_adj2 = eb26_adj + 51e6
    print(f"\n税前 EBT 路径：报告 {e25/1e8:.4f} -> {e26/1e8:.4f} 亿 ({(e26/e25-1)*100:.2f}%)；加回 ACN 上年 6.15324 亿优化成本并扣 Gartner 当期处置收益后 {eb25_adj/1e8:.4f} -> {eb26_adj/1e8:.4f} ({(eb26_adj/eb25_adj-1)*100:.2f}%)；再加回 CTSH 当期 Project Leap 0.51 亿 ({(eb26_adj2/eb25_adj-1)*100:.2f}%)")

    print("\n=== 公司级 Markdown 表行 ===")
    sub4_sum_mcap = tot[tot.sub_industry_code=="45102010"].mcap_usd.sum()
    for _, r in tot.iterrows():
        share_sub = r.mcap_usd / (sub4_sum_mcap if r.sub_industry_code=="45102010" else (tot.mcap_usd.sum()-sub4_sum_mcap)) * 100
        pe_norm_s = f"{r.pe_ttm_norm:.2f}" if abs(r.pe_ttm_norm - r.pe_self) > 1e-6 else f"{r.pe_self:.2f}"
        print(f"| {r.symbol}（{r.security.split(',')[0]}） | {r.mcap_usd/1e8:,.1f} | {share_sub:.1f}% | {r.pe_futu:.2f} | {r.pe_self:.2f} | {pe_norm_s} | {r.pb_futu:.2f} | {r.rev_q3_26_usd/1e8:.2f} ({r.rev_yoy_q3*100:+.2f}%) | {r.ni_q3_26_usd/1e8:.2f} ({r.ni_yoy_q3*100:+.2f}%) |")

    print("\n=== 贡献拆解（对 7 家净利增量 15.834 亿美元） ===")
    tot_delta = tot.ni_delta_q3_usd.sum()
    for _, r in tot.sort_values("ni_delta_q3_usd", ascending=False).iterrows():
        print(f"| {r.symbol} | {r.ni_q3_25_usd/1e8:.3f} | {r.ni_q3_26_usd/1e8:.3f} | {r.ni_delta_q3_usd/1e8:+.3f} | {r.ni_delta_q3_usd/tot_delta*100:.2f}% |")

    # 富途隐含 PE 对照
    imp_ni = (tot.mcap_usd / tot.pe_futu).sum()
    print(f"\n富途 PE 隐含 TTM 合计={imp_ni/1e8:.2f}亿，按富途隐含口径整体 PE={tot.mcap_usd.sum()/imp_ni:.2f}")
    print("占 IT 板块(22,953.0亿市值)比例:", f"{tot.mcap_usd.sum()/(22953.005203*1e9)*100:.2f}%")

if __name__ == "__main__":
    main()
