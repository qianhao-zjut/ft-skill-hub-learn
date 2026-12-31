#!/usr/bin/env python3
"""A股42家上市银行资产质量与PB可信度构建脚本（纯标准库、零网络、字节级幂等）。

运行：python3 data/scripts/build_bank_quality.py
只读本地缓存：
  data/raw/bank_quality/f10_{5个报告期}.json  （pull_bank_quality.py 拉取的东财 F10 精确字段）
  data/raw/bank_quality/sml_h1_evidence.json  （42家 2026H1 关注类占比逐家核公告证据与来源URL）
  data/raw/bank_quality/bank_codes.json
  data/raw/val_20261225.json                  （2026-12-25 估值快照 PB_MRQ / PE_TTM / 总市值）

口径规则（严格不混报告期）：
  1. 不良率、拨备覆盖率主口径 = 2026Q3（2026-09-30）及同比 2025Q3、年初 2025年报、上季 2026H1；
  2. 关注类贷款占比、逾期贷款率（逾期额/贷款总额）= 2026H1（2026-06-30，半年报统一披露口径；
     中国银行 H1 逾期额在 F10 接口缺失，逾期率列空并在报告注明 41/42 覆盖，不插补）；
     对 Q3 单独披露了关注率的样本（上海银行 1.85%、苏州银行 0.95%）另设补充字段，不与 H1 混算均值。
  3. 压力测试（同报告期 H1 内部自洽，贷款本金分母约去）：设 H1 不良率 n、关注率 s、拨备覆盖率 c，
     假设关注类中比例 m（20%/30%/40% 三档）迁徙为不良且拨备余额不变：
       压力后不良率 n_stress = n + s*m ；压力后拨备覆盖率 c_stress = c*n / (n + s*m)。
  4. 四档互斥分层（纯资产质量规则、不用 PB 作为输入；按序先判 D、再判 A、再判 C，其余为 B）：
     D 高风险承压：Q3拨备<160% 或 H1关注>=3.5% 或 压测拨备(m=30%)<105%；
     A 优质安全垫：Q3不良<=1.00% 且 Q3拨备>=300% 且 H1关注<=1.35% 且 压测拨备>=200%；
     C 风险暴露观察：Q3不良>=1.30% 或 不良同比升幅>=15bp 或 H1关注>=2.5% 或 关注较上年末升幅>=20bp
                    或 (Q3拨备较H1降幅<=-20pct 且 Q3拨备<200%)；
     B 稳健中性：其余全部。

输出：
  data/2025-2026-bank-asset-quality.csv   42 行明细（含来源 URL 与原始三率、压测与分档）
  data/raw/bank_quality_build.json        汇总统计与全部 Markdown 表格字符串
"""
import csv
import json
import statistics
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1]
RAW_BQ = DATA_DIR / 'raw' / 'bank_quality'
VAL_JSON = DATA_DIR / 'raw' / 'val_20261225.json'
OUT_CSV = DATA_DIR / '2025-2026-bank-asset-quality.csv'
OUT_JSON = DATA_DIR / 'raw' / 'bank_quality_build.json'

PERIODS = ['2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']
SOE = {'601398', '601288', '601939', '601988', '601328', '601658'}
JS = {'000001', '600000', '600015', '600016', '600036', '601166', '601998', '601818', '601916'}
NC = {'002807', '002839', '002958', '600908', '601077', '601128', '601528', '601825', '601860', '603323'}


def bank_type_of(c):
    if c in SOE:
        return '国有大行'
    if c in JS:
        return '股份行'
    if c in NC:
        return '农商行'
    return '城商行'


def tier_rule(npl_q3, npl_q3_yoy_bp, bld_q3, bld_q3_chg_vs_h1, sml_h1, sml_chg_bp, stress_m30_bld):
    if bld_q3 < 160 or sml_h1 >= 3.5 or stress_m30_bld < 105:
        return 'D'
    if npl_q3 <= 1.00 and bld_q3 >= 300 and sml_h1 <= 1.35 and stress_m30_bld >= 200:
        return 'A'
    if (npl_q3 >= 1.30 or npl_q3_yoy_bp >= 15 or sml_h1 >= 2.5 or sml_chg_bp >= 20
            or (bld_q3_chg_vs_h1 <= -20 and bld_q3 < 200)):
        return 'C'
    return 'B'


def med(xs) -> float:
    xs = list(xs)
    assert xs
    return float(statistics.median(xs))


def avg(xs) -> float:
    xs = list(xs)
    assert xs
    return float(sum(xs) / len(xs))


def f2(v, nd=2):
    return '—' if v is None else f'{v:.{nd}f}'


def fp(v, nd=2):
    return '—' if v is None else f'{v:+.{nd}f}'


def main():
    bank_codes = json.loads((RAW_BQ / 'bank_codes.json').read_text(encoding='utf-8'))
    assert len(bank_codes) == 42
    sml = json.loads((RAW_BQ / 'sml_h1_evidence.json').read_text(encoding='utf-8'))
    assert set(sml.keys()) == set(bank_codes) and len(sml) == 42
    fin = json.loads((DATA_DIR / 'raw/fin_is/2026-09-30.json').read_text(encoding='utf-8'))
    assert {c for c, v in fin.items() if v.get('ind') == '银行Ⅱ'} == set(bank_codes)

    f10 = {p: {r['SECURITY_CODE']: r for r in json.loads((RAW_BQ / f'f10_{p}.json').read_text(encoding='utf-8'))['data']} for p in PERIODS}
    val_list = json.loads(VAL_JSON.read_text(encoding='utf-8'))
    val = {r['SECURITY_CODE']: r for r in val_list}

    # 完整性断言
    for p in PERIODS:
        assert len(f10[p]) == 42
        for c in bank_codes:
            assert f10[p][c].get('NONPERLOAN') is not None, f'{c} {p} NPL missing'
            assert f10[p][c].get('BLDKBBL') is not None, f'{c} {p} BLD missing'
    h1 = f10['2026-06-30']
    for c in bank_codes:
        assert h1[c].get('GROSSLOANS') and h1[c]['GROSSLOANS'] > 0

    rows = []
    for c in bank_codes:
        r_h1, r_q3, r_q3y, r_fy25 = h1[c], f10['2026-09-30'][c], f10['2025-09-30'][c], f10['2025-12-31'][c]
        v = val[c]
        n_h1 = r_h1['NONPERLOAN'] / 100.0
        s_h1 = sml[c]['sml_h1'] / 100.0
        c_h1 = r_h1['BLDKBBL'] / 100.0
        stress = {}
        for m in (0.20, 0.30, 0.40):
            n_st = n_h1 + s_h1 * m
            c_st = c_h1 * n_h1 / n_st * 100.0
            stress[m] = (n_st * 100.0, c_st)
        npl_q3 = r_q3['NONPERLOAN']
        npl_q3_yoy_bp = round((npl_q3 - r_q3y['NONPERLOAN']) * 100.0)
        bld_q3 = r_q3['BLDKBBL']
        bld_q3_chg_vs_h1 = round(bld_q3 - r_h1['BLDKBBL'], 2)
        sml_h1_pct = sml[c]['sml_h1']
        sml_chg_bp = round((sml_h1_pct - sml[c]['sml_fy25']) * 100.0)
        t = tier_rule(npl_q3, npl_q3_yoy_bp, bld_q3, bld_q3_chg_vs_h1, sml_h1_pct, sml_chg_bp, stress[0.30][1])
        L_h1 = r_h1['GROSSLOANS']
        ov = r_h1.get('OVERDUE_LOANS')
        overdue_pct = round(ov / L_h1 * 100.0, 4) if ov is not None else None
        rows.append({
            'code': c, 'name': v.get('SECURITY_NAME_ABBR') or r_q3['SECURITY_NAME_ABBR'],
            'bank_type': bank_type_of(c), 'tier': t,
            'mcap_yi': round(v['TOTAL_MARKET_CAP'] / 1e8, 2),
            'pe_ttm': round(v['PE_TTM'], 2) if v.get('PE_TTM') is not None else '',
            'pb_mrq': round(v['PB_MRQ'], 4),
            'npl_25q3_pct': r_q3y['NONPERLOAN'], 'npl_fy25_pct': r_fy25['NONPERLOAN'],
            'npl_h1_26_pct': r_h1['NONPERLOAN'], 'npl_q3_26_pct': npl_q3, 'npl_q3_yoy_bp': npl_q3_yoy_bp,
            'bld_25q3_pct': r_q3y['BLDKBBL'], 'bld_fy25_pct': r_fy25['BLDKBBL'],
            'bld_h1_26_pct': r_h1['BLDKBBL'], 'bld_q3_26_pct': bld_q3,
            'bld_q3_chg_vs_h1_pp': bld_q3_chg_vs_h1,
            'bld_q3_chg_vs_fy25_pp': round(bld_q3 - r_fy25['BLDKBBL'], 2),
            'sml_h1_26_pct': sml_h1_pct, 'sml_fy25_pct': sml[c]['sml_fy25'], 'sml_chg_bp': sml_chg_bp,
            'sml_to_npl_ratio': round(sml_h1_pct / r_h1['NONPERLOAN'], 2),
            'overdue_h1_pct': overdue_pct,
            'sml_q3_disclosed_pct': sml[c].get('sml_q3') if sml[c].get('sml_q3') is not None else '',
            'stress_m20_npl_pct': round(stress[0.20][0], 4), 'stress_m20_bld_pct': round(stress[0.20][1], 2),
            'stress_m30_npl_pct': round(stress[0.30][0], 4), 'stress_m30_bld_pct': round(stress[0.30][1], 2),
            'stress_m40_bld_pct': round(stress[0.40][1], 2),
            'nim_pct': r_q3.get('NET_INTEREST_MARGIN') if r_q3.get('NET_INTEREST_MARGIN') is not None else r_h1.get('NET_INTEREST_MARGIN'),
            'core1_car_pct': r_q3.get('HXYJBCZL') if r_q3.get('HXYJBCZL') is not None else '',
            'np_yoy_9m_pct': round(r_q3['PARENTNETPROFITTZ'], 2) if r_q3.get('PARENTNETPROFITTZ') is not None else '',
            'roe_9m_pct': r_q3.get('ROEJQ') if r_q3.get('ROEJQ') is not None else '',
            'gross_loans_h1_yi': round(L_h1 / 1e8, 2),
            'sml_url': sml[c]['url'], 'sml_note': sml[c]['note'],
        })

    # 固定排序：按分档 A->B->C->D，档内按 PB 升序（代码 tie-break 保证确定性）
    tier_rank = {'A': 0, 'B': 1, 'C': 2, 'D': 3}
    rows.sort(key=lambda r: (tier_rank[r['tier']], r['pb_mrq'], r['code']))
    with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---------- 汇总统计 ----------
    mcs = sum(r['mcap_yi'] for r in rows)
    pb_med = med(r['pb_mrq'] for r in rows)
    pb_wavg = sum(r['mcap_yi'] * r['pb_mrq'] for r in rows) / mcs
    pb_agg = mcs / sum(r['mcap_yi'] / r['pb_mrq'] for r in rows)  # 整体法：Σ市值 / Σ净资产（净资产=市值/PB）
    soe_rows = [r for r in rows if r['bank_type'] == '国有大行']
    soe_mcap = sum(r['mcap_yi'] for r in soe_rows)

    # 四类型汇总（贷款加权不良/关注：用 H1 贷款总额加权 H1 比率；整体法拨备：Σ拨备余额/Σ不良余额）
    type_rows = []
    for t in ('国有大行', '股份行', '城商行', '农商行'):
        sub = [r for r in rows if r['bank_type'] == t]
        L = sum(r['gross_loans_h1_yi'] for r in sub)
        w_npl_h1 = sum(r['gross_loans_h1_yi'] * r['npl_h1_26_pct'] / 100.0 for r in sub) / L * 100.0
        w_sml_h1 = sum(r['gross_loans_h1_yi'] * r['sml_h1_26_pct'] / 100.0 for r in sub) / L * 100.0
        bad_bal = sum(r['gross_loans_h1_yi'] * r['npl_h1_26_pct'] / 100.0 for r in sub)
        prov_bal = sum(r['gross_loans_h1_yi'] * r['npl_h1_26_pct'] / 100.0 * (r['bld_h1_26_pct'] / 100.0) for r in sub)
        w_bld_h1 = prov_bal / bad_bal * 100.0
        type_rows.append({
            'type': t, 'n': len(sub), 'mcap_yi': round(sum(r['mcap_yi'] for r in sub), 2),
            'mcap_wan_yi': round(sum(r['mcap_yi'] for r in sub) / 1e4, 3),
            'share_mcap_pct': round(sum(r['mcap_yi'] for r in sub) / mcs * 100, 2),
            'pb_med': round(med(r['pb_mrq'] for r in sub), 2),
            'pb_agg': round(sum(r['mcap_yi'] for r in sub) / sum(r['mcap_yi'] / r['pb_mrq'] for r in sub), 2),
            'w_npl_h1': round(w_npl_h1, 2), 'w_sml_h1': round(w_sml_h1, 2), 'w_bld_h1': round(w_bld_h1, 1),
            'npl_q3_avg': round(avg(r['npl_q3_26_pct'] for r in sub), 2),
            'bld_q3_avg': round(avg(r['bld_q3_26_pct'] for r in sub), 1),
        })

    # 5 期趋势（简单平均与中位，全 42 家）
    trend = []
    for p in PERIODS:
        b = list(f10[p].values())
        ns = [x['NONPERLOAN'] for x in b]
        bs = [x['BLDKBBL'] for x in b]
        low150 = sorted((x['SECURITY_NAME_ABBR'] for x in b if x['BLDKBBL'] < 150))
        trend.append({'period': p, 'npl_avg': round(avg(ns), 2), 'npl_med': round(med(ns), 2),
                      'bld_avg': round(avg(bs), 1), 'bld_med': round(med(bs), 1),
                      'low150_n': len(low150), 'low150_names': low150})
    assert trend[-1]['low150_n'] == 3 and trend[0]['low150_n'] == 2

    # 四档分层汇总
    tiers_sum = []
    for t, label in [('A', 'A 优质安全垫'), ('B', 'B 稳健中性'), ('C', 'C 风险暴露观察'), ('D', 'D 高风险承压')]:
        sub = [r for r in rows if r['tier'] == t]
        pbs = [r['pb_mrq'] for r in sub]
        tiers_sum.append({
            'tier': t, 'label': label, 'n': len(sub), 'mcap_wan_yi': round(sum(r['mcap_yi'] for r in sub) / 1e4, 3),
            'share_mcap_pct': round(sum(r['mcap_yi'] for r in sub) / mcs * 100, 2),
            'pb_med': round(med(pbs), 2), 'pb_min': round(min(pbs), 2), 'pb_max': round(max(pbs), 2),
            'npl_avg': round(avg(r['npl_q3_26_pct'] for r in sub), 2),
            'sml_avg': round(avg(r['sml_h1_26_pct'] for r in sub), 2),
            'bld_avg': round(avg(r['bld_q3_26_pct'] for r in sub), 1),
            'stress_bld_avg': round(avg(r['stress_m30_bld_pct'] for r in sub), 1),
            'np_yoy_avg': round(avg(r['np_yoy_9m_pct'] for r in sub if isinstance(r['np_yoy_9m_pct'], (int, float))), 2),
        })
    pb_meds = [x['pb_med'] for x in tiers_sum]
    assert pb_meds[0] > pb_meds[1] > pb_meds[2] > pb_meds[3], f'四档 PB 中位未严格单调: {pb_meds}'

    # ---------- Markdown 表格 ----------
    tables = {}
    lines = [
        '| 统计口径 | 数值 | 含义与说明 |',
        '| --- | ---: | --- |',
        f'| 家数中位数 PB（原报告口径） | **{pb_med:.2f} 倍** | 42 家按家数取中位（第 21–22 名附近，落在小市值低 PB 银行密集区） |',
        f'| 整体法 PB（Σ总市值 ÷ Σ净资产） | **{pb_agg:.2f} 倍** | 用市值与 PB 反推各家归母净资产加总（Σ净资产 = Σ(市值/PB)），与整体法 PE 同构 |',
        f'| 市值加权平均 PB | **{pb_wavg:.2f} 倍** | 按总市值加权，国有大行权重高把均值抬高 |',
        f'| 国有大行 PB 中位（6 家） | **{med(r["pb_mrq"] for r in soe_rows):.2f} 倍** | 国有大行总市值 {soe_mcap/1e4:.2f} 万亿，占全部银行总市值 **{soe_mcap/mcs*100:.1f}%** |',
        f'| 全部银行总市值 | **{mcs/1e4:.2f} 万亿元** | 估值快照 2026-12-25（PB_MRQ 字段），与原 401010 报告 17.58 万亿对齐 |',
    ]
    tables['B0'] = '\n'.join(lines)

    lines = ['| 类型 | 家数 | 总市值(万亿) | 市值占比 | PB中位 | 整体法PB | H1贷款加权不良 | H1贷款加权关注 | H1整体法拨备 | Q3平均不良 | Q3平均拨备 |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in type_rows:
        lines.append(f"| {r['type']} | {r['n']} | {r['mcap_wan_yi']:.3f} | {r['share_mcap_pct']:.2f}% | {r['pb_med']:.2f} | {r['pb_agg']:.2f} | {r['w_npl_h1']:.2f}% | {r['w_sml_h1']:.2f}% | {r['w_bld_h1']:.1f}% | {r['npl_q3_avg']:.2f}% | {r['bld_q3_avg']:.0f}% |")
    tables['B1'] = '\n'.join(lines)

    lines = ['| 报告期 | 不良率均值 | 不良率中位 | 拨备覆盖率均值 | 拨备覆盖率中位 | 拨备<150%家数 | 拨备<150%名单 |', '| --- | ---: | ---: | ---: | ---: | ---: | --- |']
    for r in trend:
        lines.append(f"| {r['period']} | {r['npl_avg']:.2f}% | {r['npl_med']:.2f}% | {r['bld_avg']:.1f}% | {r['bld_med']:.1f}% | {r['low150_n']} | {'、'.join(r['low150_names'])} |")
    tables['B_trend'] = '\n'.join(lines)

    lines = [
        '| 分档（纯资产质量规则） | 家数 | 总市值(万亿) | 市值占比 | PB中位 | PB区间 | 平均Q3不良 | 平均H1关注 | 平均Q3拨备 | 压测30%平均拨备 | 平均9M净利同比 |',
        '| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    for t in tiers_sum:
        lines.append(f"| {t['label']} | {t['n']} | {t['mcap_wan_yi']:.3f} | {t['share_mcap_pct']:.2f}% | **{t['pb_med']:.2f}** | {t['pb_min']:.2f}～{t['pb_max']:.2f} | {t['npl_avg']:.2f}% | {t['sml_avg']:.2f}% | {t['bld_avg']:.0f}% | {t['stress_bld_avg']:.0f}% | {t['np_yoy_avg']:+.2f}% |")
    tables['B_tiers'] = '\n'.join(lines)

    # 42 家全量明细（带半年报来源链接）
    lines = [
        '| 分档 | 公司（类型） | PB | Q3不良(同比bp) | H1关注(较上年末bp) | 关注/不良 | H1逾期率 | Q3拨备(较H1pp) | 压测30%拨备 | 9M净利同比 | 来源 |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |',
    ]
    for r in rows:
        ov = f"{r['overdue_h1_pct']:.2f}%" if r['overdue_h1_pct'] is not None else '—'
        lines.append(
            f"| {r['tier']} | {r['name']}（{r['bank_type']}） | {r['pb_mrq']:.2f} | {r['npl_q3_26_pct']:.2f}%({r['npl_q3_yoy_bp']:+d}bp) | "
            f"{r['sml_h1_26_pct']:.2f}%({r['sml_chg_bp']:+d}bp) | {r['sml_to_npl_ratio']:.1f}× | {ov} | "
            f"{r['bld_q3_26_pct']:.1f}%({r['bld_q3_chg_vs_h1_pp']:+.1f}) | {r['stress_m30_bld_pct']:.0f}% | "
            f"{fp(r['np_yoy_9m_pct'] if isinstance(r['np_yoy_9m_pct'], (int, float)) else None, 1)}% | [半年报]({r['sml_url']}) |"
        )
    tables['B_all42'] = '\n'.join(lines)

    # 拨备最低10家 与 关注最高10家 双榜单合一对比或两张小表
    by_bld = sorted(rows, key=lambda r: (r['bld_q3_26_pct'], r['code']))[:10]
    lines = ['| 排名 | 公司 | PB | Q3拨备覆盖率 | 较2025年末变化(pp) | Q3不良率 | H1关注占比 | 9M净利同比 | 压测30%拨备 |', '| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for i, r in enumerate(by_bld, 1):
        lines.append(f"| {i} | {r['name']} | {r['pb_mrq']:.2f} | {r['bld_q3_26_pct']:.2f}% | {r['bld_q3_chg_vs_fy25_pp']:+.2f} | {r['npl_q3_26_pct']:.2f}% | {r['sml_h1_26_pct']:.2f}% | {r['np_yoy_9m_pct']:+.1f}% | {r['stress_m30_bld_pct']:.0f}% |")
    tables['B_low_bld'] = '\n'.join(lines)

    by_sml = sorted(rows, key=lambda r: (-r['sml_h1_26_pct'], r['code']))[:10]
    lines = ['| 排名 | 公司 | PB | H1关注占比 | 较上年末(bp) | 关注/不良倍数 | H1逾期率 | Q3不良率 | Q3拨备 | 压测30%拨备 |', '| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for i, r in enumerate(by_sml, 1):
        ov = f"{r['overdue_h1_pct']:.2f}%" if r['overdue_h1_pct'] is not None else '—'
        lines.append(f"| {i} | {r['name']} | {r['pb_mrq']:.2f} | {r['sml_h1_26_pct']:.2f}% | {r['sml_chg_bp']:+d}bp | {r['sml_to_npl_ratio']:.2f}× | {ov} | {r['npl_q3_26_pct']:.2f}% | {r['bld_q3_26_pct']:.1f}% | {r['stress_m30_bld_pct']:.0f}% |")
    tables['B_high_sml'] = '\n'.join(lines)

    out = {
        'bank_n': len(rows), 'mcap_total_wan_yi': round(mcs / 1e4, 4),
        'pb_med': round(pb_med, 4), 'pb_agg': round(pb_agg, 4), 'pb_wavg': round(pb_wavg, 4),
        'soe_pb_med': round(med(r['pb_mrq'] for r in soe_rows), 2),
        'soe_share_pct': round(soe_mcap / mcs * 100, 2),
        'overdue_coverage_n': sum(1 for r in rows if r['overdue_h1_pct'] is not None),
        'overdue_missing_codes': [r['code'] for r in rows if r['overdue_h1_pct'] is None],
        'q3_sml_disclosed': [(r['code'], r['name'], r['sml_q3_disclosed_pct']) for r in rows if r['sml_q3_disclosed_pct'] != ''],
        'type_rows': type_rows, 'trend': trend, 'tiers_sum': tiers_sum,
        'rows_by_tier_then_pb': rows,
        'tables': tables,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'OK build_bank_quality: 42行CSV -> {OUT_CSV.name}')
    print(f'PB口径: 家数中位={out["pb_med"]}, 整体法={out["pb_agg"]}, 市值加权={out["pb_wavg"]}, 大行中位={out["soe_pb_med"]}')
    print('四档 PB 中位序列:', [x['pb_med'] for x in tiers_sum])


if __name__ == '__main__':
    main()
