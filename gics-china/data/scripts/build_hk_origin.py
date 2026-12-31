#!/usr/bin/env python3
"""港股中资/港资/外资拆分构建脚本（纯标准库、零网络、字节级幂等）。

运行：python3 data/scripts/build_hk_origin.py
对账纪律：先验证基准（2,765 家、总市值、11 个板块的 n/mcap/PE）与原始 hk_agg.json 完全一致（补回未写回 state 的腾讯 45→50 覆盖），
再进行人群拆分，绝不改变原板块划分。

输出：
  data/2026-12-25-hk-origin-summary.csv     5 个口径 × 12 行（11 板块 + 全市场合计）共 60 行
  data/2026-12-25-hk-company-origin.csv     全部 2,765 家逐公司归属明细（含微盘未逐核尾部单列）
  data/raw/hk_origin_build.json             汇总指标 + 报告 Markdown 表格字符串
"""
import csv
import json
import math
import statistics
from pathlib import Path

import hk_origin_data as hod

DATA_DIR = Path(__file__).resolve().parents[1]
RAW = DATA_DIR / 'raw'
OUT_SUM_CSV = DATA_DIR / '2026-12-25-hk-origin-summary.csv'
OUT_COMP_CSV = DATA_DIR / '2026-12-25-hk-company-origin.csv'
OUT_JSON = RAW / 'hk_origin_build.json'

SECS = [
    ('10', '能源'), ('15', '原材料'), ('20', '工业'), ('25', '可选消费'), ('30', '必需消费'),
    ('35', '医疗保健'), ('40', '金融'), ('45', '信息技术'), ('50', '通信服务'), ('55', '公用事业'), ('60', '房地产'),
]
SEC_NAME = dict(SECS)


def clean_float(v):
    if v is None:
        return None
    try:
        f = float(v)
    except Exception:
        return None
    return f if math.isfinite(f) else None


def agg_stats(rs):
    """与 hk_agg.py 完全一致的整体法 PE：Σmcap / Σ(mcap/pe)（pe 为 None/0 跳过，负 PE 负贡献）。"""
    m = sum(r['mcap'] for r in rs)
    earn = sum(r['mcap'] / r['pe'] for r in rs if r['pe'] not in (None, 0))
    pe = m / earn if earn > 0 else None
    pes = [r['pe'] for r in rs if r['pe'] and r['pe'] > 0]
    pbs = [r['pb'] for r in rs if r['pb'] and r['pb'] > 0]
    loss = sum(1 for r in rs if r['pe'] is not None and r['pe'] < 0)
    return {
        'n': len(rs), 'mcap': m, 'pe': pe,
        'pe_med': statistics.median(pes) if pes else None,
        'pb_med': statistics.median(pbs) if pbs else None,
        'loss': loss,
    }


def fp(v, nd=2):
    return '—' if v is None else f'{v:.{nd}f}'


def load_universe():
    st = json.loads((RAW / 'hk_state.json').read_text(encoding='utf-8'))
    sn = json.loads((RAW / 'hk_snap.json').read_text(encoding='utf-8'))
    c2s, c2n = st['code2sec'], st['code2name']
    rows, nan_codes = [], []
    for code, sec in c2s.items():
        d = sn.get(code)
        mc = clean_float(d.get('mcap')) if d else None
        if mc is None or mc <= 0:
            nan_codes.append((code, c2n.get(code, ''), mc))
            continue
        rows.append({
            'code': code, 'name': c2n.get(code, ''), 'sec': hod.SECTOR_OVERRIDE.get(code, sec),
            'sec_raw': sec, 'mcap': mc, 'pe': clean_float(d.get('pe')), 'pb': clean_float(d.get('pb')),
        })
    rows.sort(key=lambda r: (-r['mcap'], r['code']))

    # 基准硬对账
    agg = json.loads((RAW / 'hk_agg.json').read_text(encoding='utf-8'))
    assert len(rows) == agg['n'] == 2765, f'base n mismatch: {len(rows)} vs {agg["n"]}'
    assert abs(sum(r['mcap'] for r in rows) - agg['total']) < 1.0
    for k, _ in SECS:
        sub = [r for r in rows if r['sec'] == k]
        a = agg['sectors'][k]
        assert len(sub) == a['n'], f'sec {k} n mismatch {len(sub)} vs {a["n"]}'
        stt = agg_stats(sub)
        assert abs(stt['mcap'] / 1e12 - a['mcap']) < 1e-9, f'sec {k} mcap mismatch'
        if stt['pe'] is None:
            assert a['pe'] is None
        else:
            assert abs(stt['pe'] - a['pe']) < 1e-9, f'sec {k} pe mismatch'
    return rows, nan_codes, agg


def assign_origin(rows):
    big = [r for r in rows if r['mcap'] >= hod.MANUAL_MCAP_FLOOR_HKD]
    assert len(big) == 690, f'big count {len(big)} != 690'
    big_set = {r['code'] for r in big}
    hk_set, fg_set = set(hod.HK_CAP_MANUAL), set(hod.FOREIGN_MANUAL)
    assert not (hk_set & fg_set), 'HK_CAP & FOREIGN overlap'
    assert hk_set | fg_set <= big_set, f'non-CN codes not in big690: {(hk_set|fg_set)-big_set}'
    assert len(hk_set) == 61 and len(fg_set) == 29, (len(hk_set), len(fg_set))

    for r in rows:
        c = r['code']
        if c in hk_set:
            r['grp'], r['tier'], r['reason'] = '港资(已逐核)', '人工逐核(>=50亿)', hod.HK_CAP_MANUAL[c]
        elif c in fg_set:
            r['grp'], r['tier'], r['reason'] = '外资(已逐核)', '人工逐核(>=50亿)', hod.FOREIGN_MANUAL[c]
        elif c in big_set:
            r['grp'], r['tier'] = '中资(已逐核)', '人工逐核(>=50亿)'
            r['reason'] = hod.CN_SPECIAL_NOTES.get(c, '内地国资控股或内地企业家/创始家族实控（H股/红筹/内地民企，已含于690家人工通读池）')
        else:
            r['grp'], r['tier'] = '微盘未逐核(<50亿)', '单列未逐核(<50亿)'
            r['reason'] = '市值低于50亿港元门槛，未逐家审实控人；单列桶避免虚增精确度'


def main():
    rows, nan_codes, agg = load_universe()
    assign_origin(rows)
    full_m = sum(r['mcap'] for r in rows)

    scopes = [
        ('all_hk', '全港股基准(2,765家)', [r for r in rows]),
        ('cn_strict', '狭义中资(已逐核600家,内部归一化)', [r for r in rows if r['grp'] == '中资(已逐核)']),
        ('cn_hk', '中资+港资(已逐核661家,内部归一化)', [r for r in rows if r['grp'] in ('中资(已逐核)', '港资(已逐核)')]),
        ('ex5_norm', '只剔旧5家金融外资(2,760家,内部归一化)', [r for r in rows if r['code'] not in set(hod.OLD_SENSITIVITY_EXCLUDE5)]),
        ('tail', '微盘未逐核尾部(<50亿,内部归一化)', [r for r in rows if r['grp'] == '微盘未逐核(<50亿)']),
    ]

    a_sec_csv = {r['gics_code']: r for r in csv.DictReader((DATA_DIR / '2026-12-25-a-share-gics-sectors.csv').open(encoding='utf-8'))}

    summary_rows = []
    scope_stats = {}
    for sk, sname, sub_rows in scopes:
        sm = sum(r['mcap'] for r in sub_rows)
        scope_stats[sk] = {'name': sname, 'n': len(sub_rows), 'mcap_yi': round(sm / 1e8, 2), 'mcap_wan_yi': round(sm / 1e12, 4),
                           'share_of_full_pct': round(sm / full_m * 100, 4), 'sectors': {}}
        for gcode, gname in SECS + [('ALL', '全市场合计')]:
            sub = sub_rows if gcode == 'ALL' else [r for r in sub_rows if r['sec'] == gcode]
            stt = agg_stats(sub)
            w_in = stt['mcap'] / sm * 100 if sm > 0 else None
            w_full = stt['mcap'] / full_m * 100
            row = {
                'scope_key': sk, 'scope_name': sname, 'gics_code': gcode, 'gics_name': gname,
                'n': stt['n'], 'mcap_yi': round(stt['mcap'] / 1e8, 2),
                'weight_in_scope_pct': round(w_in, 4) if w_in is not None else '',
                'weight_of_full_hk_pct': round(w_full, 4),
                'pe_agg': round(stt['pe'], 2) if stt['pe'] is not None else '',
                'pe_median': round(stt['pe_med'], 2) if stt['pe_med'] is not None else '',
                'pb_median': round(stt['pb_med'], 3) if stt['pb_med'] is not None else '',
                'loss_n': stt['loss'],
            }
            summary_rows.append(row)
            if gcode != 'ALL':
                scope_stats[sk]['sectors'][gcode] = row
            else:
                scope_stats[sk]['all'] = row
        # 内部归一化权重之和必须精确=100
        s_w = sum(scope_stats[sk]['sectors'][c]['weight_in_scope_pct'] for c, _ in SECS)
        assert abs(s_w - 100.0) < 0.005, f'{sk} internal weight sum {s_w}'

    # 狭义中资股四互斥桶汇总
    grp_order = ['中资(已逐核)', '港资(已逐核)', '外资(已逐核)', '微盘未逐核(<50亿)']
    grp_stats = []
    for g in grp_order:
        sub = [r for r in rows if r['grp'] == g]
        stt = agg_stats(sub)
        grp_stats.append({'grp': g, 'n': stt['n'], 'mcap_yi': round(stt['mcap'] / 1e8, 2), 'mcap_wan_yi': round(stt['mcap'] / 1e12, 4),
                          'w_pct': round(stt['mcap'] / full_m * 100, 4), 'pe': stt['pe'], 'pb_med': stt['pb_med'], 'loss': stt['loss']})
    assert sum(g['n'] for g in grp_stats) == 2765
    assert abs(sum(g['mcap_yi'] for g in grp_stats) - sum(r['mcap'] for r in rows) / 1e8) < 0.05

    cn_m = sum(r['mcap'] for r in rows if r['grp'] == '中资(已逐核)')
    tail_m = sum(r['mcap'] for r in rows if r['grp'] == '微盘未逐核(<50亿)')
    cn_share_lo = cn_m / full_m * 100
    cn_share_hi = (cn_m + tail_m) / full_m * 100  # 尾部全为中资的理论上界

    # 旧文未归一化 5 家敏感性精确复现（分子减、分母保留原全市场）
    ex5_fin_m = sum(r['mcap'] for r in rows if r['sec'] == '40' and r['code'] not in set(hod.OLD_SENSITIVITY_EXCLUDE5))
    ex5_kept_rows = [r for r in rows if r['code'] not in set(hod.OLD_SENSITIVITY_EXCLUDE5)]
    ex5_kept_fin_m = sum(r['mcap'] for r in ex5_kept_rows if r['sec'] == '40')
    ex5_earn_fin = sum(r['mcap'] / r['pe'] for r in ex5_kept_rows if r['sec'] == '40' and r['pe'] not in (None, 0))
    kept_fin_rows = [r for r in ex5_kept_rows if r['sec'] == '40']
    old_unnorm = {
        'w_fin_over_orig_total_pct': ex5_fin_m / full_m * 100,
        'w_fin_over_kept_total_pct': ex5_kept_fin_m / sum(r['mcap'] for r in ex5_kept_rows) * 100,
        'pe_fin': ex5_kept_fin_m / ex5_earn_fin,
        'pb_fin_med': agg_stats(kept_fin_rows)['pb_med'],
        'n_fin': sum(1 for r in ex5_kept_rows if r['sec'] == '40'),
    }
    assert round(old_unnorm['w_fin_over_orig_total_pct'], 1) == 27.8
    assert round(old_unnorm['pe_fin'], 1) == 6.7

    # 写 CSV
    with OUT_SUM_CSV.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    comp_sorted = sorted(rows, key=lambda r: (-r['mcap'], r['code']))
    with OUT_COMP_CSV.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['code', 'name', 'gics_sec', 'gics_name', 'mcap_hkd_yi', 'pe_ttm', 'pb_mrq', 'origin_group', 'tier', 'reason'])
        for r in comp_sorted:
            w.writerow([r['code'], r['name'], r['sec'], SEC_NAME[r['sec']], round(r['mcap'] / 1e8, 4),
                        r['pe'] if r['pe'] is not None else '', r['pb'] if r['pb'] is not None else '', r['grp'], r['tier'], r['reason']])

    # ---- Markdown 表格 ----
    tables = {}
    lines = ['| 互斥分组 | 判定与覆盖规则 | 家数 | 市值(万亿港元) | 占全样本权重 | 整体法PE_TTM | PB中位 | 亏损家数 |', '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    g_desc = {
        '中资(已逐核)': '市值≥50亿港元且实控人为内地国资/内地企业家（人工通读 690 家池判定）',
        '港资(已逐核)': '市值≥50亿港元、香港本地华资家族/港府控股/本地非外资控股企业（61家）',
        '外资(已逐核)': '市值≥50亿港元、海外/台资等非内地非港资实控（29家，含太古系与DRS外资）',
        '微盘未逐核(<50亿)': '市值<50亿港元的微盘，未逐家审实控人，单列不混入已核实三类',
    }
    for g in grp_stats:
        lines.append(f"| {g['grp']} | {g_desc[g['grp']]} | {g['n']} | {g['mcap_wan_yi']:.3f} | {g['w_pct']:.2f}% | {fp(g['pe'])} | {fp(g['pb_med'])} | {g['loss']} |")
    all_st = agg_stats(rows)
    lines.append(f"| 合计（全港股基准） | 四桶互斥、和等于原样本 | {all_st['n']} | {all_st['mcap']/1e12:.3f} | 100.00% | {fp(all_st['pe'])} | {fp(all_st['pb_med'])} | {all_st['loss']} |")
    tables['H1'] = '\n'.join(lines)

    # H2 金融口径桥接
    fin_all = scope_stats['all_hk']['sectors']['40']
    fin_ex5n = scope_stats['ex5_norm']['sectors']['40']
    fin_cnhk = scope_stats['cn_hk']['sectors']['40']
    fin_cn = scope_stats['cn_strict']['sectors']['40']
    tables['H2'] = '\n'.join([
        '| 口径 | 分母是否同步剔除 | 金融家数 | 金融市值(万亿港元) | 金融权重(%) | 金融整体PE | 金融PB中位 |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |',
        f"| ① 全港股原基准 | 原始全样本 | {fin_all['n']} | {float(fin_all['mcap_yi'])/10000:.3f} | {float(fin_all['weight_of_full_hk_pct']):.2f}% | {float(fin_all['pe_agg']):.2f} | {float(fin_all['pb_median']):.3f} |",
        f"| ② 旧文敏感性：只剔 5 家金融外资（分子扣减、分母留原总市值） | 否（复现旧文27.8%） | {old_unnorm['n_fin']} | {ex5_fin_m/1e12:.3f} | {old_unnorm['w_fin_over_orig_total_pct']:.2f}% | {old_unnorm['pe_fin']:.2f} | {fp(old_unnorm['pb_fin_med'], 3)} |",
        f"| ③ 同样只剔 5 家，但内部归一化到剩余组合 | 是 | {fin_ex5n['n']} | {float(fin_ex5n['mcap_yi'])/10000:.3f} | {float(fin_ex5n['weight_in_scope_pct']):.2f}% | {float(fin_ex5n['pe_agg']):.2f} | {float(fin_ex5n['pb_median']):.3f} |",
        f"| ④ 只剔已核实外资（保留中资+港资本土组合，内部归一化） | 是 | {fin_cnhk['n']} | {float(fin_cnhk['mcap_yi'])/10000:.3f} | {float(fin_cnhk['weight_in_scope_pct']):.2f}% | {float(fin_cnhk['pe_agg']):.2f} | {float(fin_cnhk['pb_median']):.3f} |",
        f"| ⑤ 狭义中资：剔除全部已核实港资与外资（内部归一化） | 是 | {fin_cn['n']} | {float(fin_cn['mcap_yi'])/10000:.3f} | {float(fin_cn['weight_in_scope_pct']):.2f}% | {float(fin_cn['pe_agg']):.2f} | {float(fin_cn['pb_median']):.3f} |",
    ])

    # H3 全板块各口径内部归一化权重与PE + A股对照
    lines = [
        '| 板块 | A股权重 | A股PE | 全港股权重 | 全港股PE | 狭义中资权重 | 狭义中资PE | 中资+港资权重 | 中资+港资PE | 狭义中资PB中位 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for gcode, gname in SECS:
        a = a_sec_csv[gcode]
        r0 = scope_stats['all_hk']['sectors'][gcode]
        r1 = scope_stats['cn_strict']['sectors'][gcode]
        r2 = scope_stats['cn_hk']['sectors'][gcode]
        a_pe = float(a['pe_ttm_agg']) if a['pe_ttm_agg'] else None
        a_w = float(a['mcap_weight_pct'])
        lines.append(
            f"| {gcode} {gname} | {a_w:.2f}% | {fp(a_pe,1)} | {float(r0['weight_of_full_hk_pct']):.2f}% | {fp(float(r0['pe_agg']) if r0['pe_agg'] != '' else None,1)} | "
            f"{float(r1['weight_in_scope_pct']):.2f}% | {fp(float(r1['pe_agg']) if r1['pe_agg'] != '' else None,1)} | "
            f"{float(r2['weight_in_scope_pct']):.2f}% | {fp(float(r2['pe_agg']) if r2['pe_agg'] != '' else None,1)} | {fp(float(r1['pb_median']) if r1['pb_median'] != '' else None)} |"
        )
    s_all_a_w = sum(float(r['mcap_weight_pct']) for r in a_sec_csv.values())
    assert abs(s_all_a_w - 100.0) < 0.1
    lines.append('| 合计 | 100.0% | — | 100.0% | — | 100.0% | — | 100.0% | — | — |')
    tables['H3'] = '\n'.join(lines)

    # H4 狭义中资 Top15 权重股及其板块归属（解释结构）
    cn_sorted = sorted([r for r in rows if r['grp'] == '中资(已逐核)'], key=lambda r: -r['mcap'])
    cn_m_tot = sum(r['mcap'] for r in cn_sorted)
    lines = ['| 排名 | 代码 | 名称 | GICS板块 | 市值(亿港元) | 占狭义中资权重 | 富途PE_TTM | 归属备注 |', '| ---: | --- | --- | --- | ---: | ---: | ---: | --- |']
    for i, r in enumerate(cn_sorted[:15], 1):
        pe_s = f"{r['pe']:.1f}" if r['pe'] and r['pe'] > 0 else ('亏损' if r['pe'] and r['pe'] < 0 else '—')
        note = hod.CN_SPECIAL_NOTES.get(r['code'], '内地背景（人工逐核）')
        lines.append(f"| {i} | {r['code']} | {r['name']} | {r['sec']} {SEC_NAME[r['sec']]} | {r['mcap']/1e8:,.0f} | {r['mcap']/cn_m_tot*100:.2f}% | {pe_s} | {note[:36]} |")
    tables['H4'] = '\n'.join(lines)

    # H5 非中资（港资61+外资29=90家）按市值降序全部列出（紧凑两列排或单表90行——单表完整90行最透明）
    non_cn = sorted([r for r in rows if r['grp'] in ('港资(已逐核)', '外资(已逐核)')], key=lambda r: (-r['mcap'], r['code']))
    lines = ['| 代码 | 名称 | GICS板块 | 市值(亿港元) | 分类 | 归属依据（最终实控/家族/控股） |', '| --- | --- | --- | ---: | --- | --- |']
    for r in non_cn:
        lines.append(f"| {r['code']} | {r['name']} | {r['sec']} {SEC_NAME[r['sec']]} | {r['mcap']/1e8:,.0f} | {r['grp'][:2]} | {r['reason']} |")
    tables['H5'] = '\n'.join(lines)

    # H6 与旧文粗比 5 家名单 vs 新三类 90 家名单的非中资差异解释 + A/H 结构差值
    non_cn_all = [r for r in rows if r['grp'] in ('港资(已逐核)', '外资(已逐核)')]
    nc_fin = [r for r in non_cn_all if r['sec'] == '40']
    nc_nonfin = [r for r in non_cn_all if r['sec'] != '40']
    tables['H_bridge_groups'] = '\n'.join([
        '| 被剔除的非中资已核公司（90家） | 家数 | 市值(万亿港元) | 占全样本70.19万亿比例 | 占狭义中资总市值比例(分子端影响参考) |',
        '| --- | ---: | ---: | ---: | ---: |',
        f"| 其中：金融板块（40）外资/港资股 | {len(nc_fin)} | {sum(r['mcap'] for r in nc_fin)/1e12:.3f} | {sum(r['mcap'] for r in nc_fin)/full_m*100:.2f}% | — |",
        f"| 其中：非金融板块（非40）港资/外资股 | {len(nc_nonfin)} | {sum(r['mcap'] for r in nc_nonfin)/1e12:.3f} | {sum(r['mcap'] for r in nc_nonfin)/full_m*100:.2f}% | — |",
        f"| 非中资已核合计（90家） | {len(non_cn_all)} | {sum(r['mcap'] for r in non_cn_all)/1e12:.3f} | {sum(r['mcap'] for r in non_cn_all)/full_m*100:.2f}% | — |",
    ])
    diff_rows = []
    for gcode, gname in SECS:
        a_w = float(a_sec_csv[gcode]['mcap_weight_pct'])
        r0 = float(scope_stats['all_hk']['sectors'][gcode]['weight_of_full_hk_pct'])
        r1 = float(scope_stats['cn_strict']['sectors'][gcode]['weight_in_scope_pct'])
        diff_rows.append((gcode, gname, a_w, r0, r1, r1 - a_w))
    diff_rows.sort(key=lambda x: -abs(x[5]))
    lines = ['| 板块 | A股权重 | 港股原口径权重 | 狭义中资权重(内部归一化) | 狭义中资 − A股(pp) | 狭义中资整体PE | A股整体PE |', '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for gcode, gname, a_w, r0, r1, d in diff_rows:
        r1_row = scope_stats['cn_strict']['sectors'][gcode]
        pe_cn = f"{float(r1_row['pe_agg']):.1f}" if r1_row['pe_agg'] != '' else '—'
        pe_a = a_sec_csv[gcode]['pe_ttm_agg'] or '—'
        lines.append(f"| {gcode} {gname} | {a_w:.2f}% | {r0:.2f}% | {r1:.2f}% | {d:+.2f}pp | {pe_cn} | {pe_a} |")
    tables['H6'] = '\n'.join(lines)

    # A股官方整体法PE直接取自 market-overview.md 并做存在性断言（不用板块四舍五入PE反推净利）
    mo_txt = (DATA_DIR.parent / 'market-overview.md').read_text(encoding='utf-8')
    assert '全市场 PE_TTM（整体法）19.4 倍' in mo_txt
    a_pe_official = 19.4

    out = {
        'n_valid': len(rows), 'mcap_total_yi': round(full_m / 1e8, 2), 'mcap_total_wan_yi': round(full_m / 1e12, 4),
        'nan_mcap_reits_n': len(nan_codes),
        'nan_mcap_reits': [(c, n) for c, n, _ in nan_codes],
        'missing_heng_seng_note': 'HK.00011 恒生银行不在原 code2sec 板块归属池（富途板块抓取遗漏），为严格对齐原 2,765 家基准未补入',
        'manual_counts': {'big_n': 690, 'cn_n': sum(1 for r in rows if r['grp'] == '中资(已逐核)'),
                          'hk_n': sum(1 for r in rows if r['grp'] == '港资(已逐核)'),
                          'fg_n': sum(1 for r in rows if r['grp'] == '外资(已逐核)'), 'tail_n': sum(1 for r in rows if r['grp'] == '微盘未逐核(<50亿)')},
        'cn_share_strict_interval_pct': [round(cn_share_lo, 4), round(cn_share_hi, 4)],
        'cn_share_interval_width_pp': round(cn_share_hi - cn_share_lo, 4),
        'old_unnorm_ex5': old_unnorm,
        'taiwan5_mcap_yi': round(sum(r['mcap'] for r in rows if r['code'] in {'HK.00322','HK.00151','HK.00220','HK.00551','HK.02510'}) / 1e8, 2),
        'tech45_50': {
            'cn_strict_w_sum': round(float(scope_stats['cn_strict']['sectors']['45']['weight_in_scope_pct']) + float(scope_stats['cn_strict']['sectors']['50']['weight_in_scope_pct']), 4),
            'all_hk_w_sum': round(float(scope_stats['all_hk']['sectors']['45']['weight_of_full_hk_pct']) + float(scope_stats['all_hk']['sectors']['50']['weight_of_full_hk_pct']), 4),
            'a_w_sum': round(float(a_sec_csv['45']['mcap_weight_pct']) + float(a_sec_csv['50']['mcap_weight_pct']), 4),
        },
        'a_pe_official': a_pe_official,
        'tail_loss_pct': round(next(g for g in grp_stats if g['grp'] == '微盘未逐核(<50亿)')['loss'] / sum(1 for r in rows if r['grp'] == '微盘未逐核(<50亿)') * 100, 2),
        'grp_stats': grp_stats,
        'scopes': scope_stats,
        'sector_override': hod.SECTOR_OVERRIDE,
        'tables': tables,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('OK build_hk_origin: n=', len(rows), 'mcap_wan_yi=', round(full_m / 1e12, 4))
    print('manual_counts:', out['manual_counts'])
    print('cn_share strict interval %:', out['cn_share_strict_interval_pct'])
    print('old_unnorm_ex5:', old_unnorm)
    for tname in ('H2', 'H3', 'H6'):
        print(f'=== {tname} ===')
        print(tables[tname])


if __name__ == '__main__':
    main()
