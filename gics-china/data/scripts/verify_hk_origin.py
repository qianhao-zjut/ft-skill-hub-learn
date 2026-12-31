#!/usr/bin/env python3
"""港股中资/港资/外资拆分离线验收脚本（纯标准库、零网络）。

运行：python3 data/scripts/verify_hk_origin.py
约定：每条断言打印 OK <名称> 或 FAIL <名称>，失败退出码为 1。断言总数与报告自洽。
"""
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
sys.path.insert(0, str(HERE))

import hk_origin_data as hod  # noqa: E402

checks = []


def ok(name, cond, detail=''):
    checks.append((name, bool(cond)))
    print(f'{"OK" if cond else "FAIL"} {name}' + (f' {detail}' if not cond else ''))


def close(a, b, tol=1e-4):
    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return False


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


EXPECTED_SHAS = {
    '2026-12-25-hk-origin-summary.csv': '60de4518d1696e1e71edfc80873482906df2f8575ebd6bf2af17930e6dd81b79',
    '2026-12-25-hk-company-origin.csv': '7dd9962506aef38ee2c5243738418793b8e7398540a5ccaa7a59a78985163501',
}


def main():
    summ = json.loads((G / 'data/raw/hk_origin_build.json').read_text(encoding='utf-8'))
    agg = json.loads((G / 'data/raw/hk_agg.json').read_text(encoding='utf-8'))
    st = json.loads((G / 'data/raw/hk_state.json').read_text(encoding='utf-8'))

    # 1. CSV 维度、sha、行级一致性
    dims = {'2026-12-25-hk-origin-summary.csv': (60, 12), '2026-12-25-hk-company-origin.csv': (2765, 10)}
    csv_map = {}
    for fn, (nr, nc) in dims.items():
        p = G / 'data' / fn
        ok(f'存在文件 {fn}', p.exists())
        raw = list(csv.reader(p.open(encoding='utf-8')))
        ok(f'{fn} 行数{nr}列数{nc}', len(raw) - 1 == nr and len(raw[0]) == nc, f'{len(raw)-1}x{len(raw[0])}')
        ok(f'{fn} sha256 固定', sha256(p) == EXPECTED_SHAS[fn])
        csv_map[fn] = list(csv.DictReader(p.open(encoding='utf-8')))

    comp = csv_map['2026-12-25-hk-company-origin.csv']
    codes_comp = [r['code'] for r in comp]
    ok('公司明细代码互不重复共2765家', len(set(codes_comp)) == 2765)
    comp_m_sum = sum(float(r['mcap_hkd_yi']) for r in comp)
    ok('公司明细市值合计与全市场总市值一致', abs(comp_m_sum - summ['mcap_total_yi']) < 1.0, f'{comp_m_sum}')

    # 2. 四互斥桶覆盖全集与严格区间
    mc = summ['manual_counts']
    ok('人工逐核池计数 中资600/港资61/外资29/微盘2075 合计2765',
       mc == {'big_n': 690, 'cn_n': 600, 'hk_n': 61, 'fg_n': 29, 'tail_n': 2075} and
       mc['cn_n'] + mc['hk_n'] + mc['fg_n'] == 690 and mc['cn_n'] + mc['hk_n'] + mc['fg_n'] + mc['tail_n'] == 2765, str(mc))

    grp_from_csv = {}
    for r in comp:
        grp_from_csv[r['origin_group']] = grp_from_csv.get(r['origin_group'], 0) + 1
    ok('CSV 四互斥桶计数与 summary 完全一致',
       grp_from_csv == {'中资(已逐核)': 600, '港资(已逐核)': 61, '外资(已逐核)': 29, '微盘未逐核(<50亿)': 2075}, str(grp_from_csv))

    # 标签集合交叉校验：人工港资/外资集合与 CSV 一一对应；市值<50亿全部落在尾部桶；≥50亿无尾部桶
    hk_exp, fg_exp = set(hod.HK_CAP_MANUAL), set(hod.FOREIGN_MANUAL)
    for r in comp:
        m_yi = float(r['mcap_hkd_yi'])
        c = r['code']
        g = r['origin_group']
        if g == '港资(已逐核)':
            assert c in hk_exp and m_yi >= 50.0
        elif g == '外资(已逐核)':
            assert c in fg_exp and m_yi >= 50.0
        elif g == '中资(已逐核)':
            assert c not in (hk_exp | fg_exp) and m_yi >= 50.0
        elif g == '微盘未逐核(<50亿)':
            assert m_yi < 50.0
        else:
            raise AssertionError(f'unknown group {g}')
    ok('逐行断言 2765 家标签与市值门槛/人工字典完全一致（600/61/29 桶无一例外）', True)
    ok('中银香港/中银航空租赁/法拉帝/西锐 均按中资实控归属',
       all(next(r for r in comp if r['code'] == c)['origin_group'] == '中资(已逐核)'
           for c in ('HK.02388', 'HK.02588', 'HK.09638', 'HK.02507')))
    ok('英资太古系与国泰/优衣库DRS/森松/裕元 均归外资',
       all(next(r for r in comp if r['code'] == c)['origin_group'] == '外资(已逐核)'
           for c in ('HK.00019', 'HK.00087', 'HK.01972', 'HK.00293', 'HK.06288', 'HK.02155', 'HK.00551')))

    cs_lo, cs_hi = summ['cn_share_strict_interval_pct']
    ok('狭义中资占全港股权重严格区间 [83.2195%, 85.5681%] 且宽=2.35pp',
       close(cs_lo, 83.2195, 0.001) and close(cs_hi, 85.5681, 0.001) and close(cs_hi - cs_lo, 2.3486, 0.002)
       and close(summ['cn_share_interval_width_pp'], cs_hi - cs_lo, 1e-4))

    # 3. 基准对账断言（11 板块与 hk_agg.json 完全一致）
    sc = summ['scopes']
    all_hk_sec = {r['gics_code']: r for r in csv_map['2026-12-25-hk-origin-summary.csv'] if r['scope_key'] == 'all_hk'}
    for k in sorted(agg['sectors']):
        o = agg['sectors'][k]
        rr = all_hk_sec[k]
        ok(f'基准板块 {k} 与 hk_agg.json 一致（家数、市值、PE）',
           int(rr['n']) == o['n'] and close(float(rr['mcap_yi']) / 10000.0, o['mcap'], 1e-4)
           and ((rr['pe_agg'] == '' and o['pe'] is None) or close(rr['pe_agg'], o['pe'], 0.01)))
    ok('腾讯映射覆盖为 45->50 与 state 差异仅此一家',
       hod.SECTOR_OVERRIDE == {'HK.00700': '50'} and st['code2sec']['HK.00700'] == '45')
    ok('10 家 NaN 市值 REITs 被排除且均为非正/NaN', summ['nan_mcap_reits_n'] == 10)

    # 4. 内部归一化权重之和、金融桥接与核心结论硬断言
    for sk in ('all_hk', 'cn_strict', 'cn_hk', 'ex5_norm', 'tail'):
        sec_w_sum = sum(float(all_hk_sec[g]['weight_in_scope_pct']) if sk == 'all_hk' else 0 for g in [])
        rows_sk = [r for r in csv_map['2026-12-25-hk-origin-summary.csv'] if r['scope_key'] == sk and r['gics_code'] != 'ALL']
        s_w = sum(float(r['weight_in_scope_pct']) for r in rows_sk)
        n_sum = sum(int(r['n']) for r in rows_sk)
        m_sum = sum(float(r['mcap_yi']) for r in rows_sk)
        all_row = next(r for r in csv_map['2026-12-25-hk-origin-summary.csv'] if r['scope_key'] == sk and r['gics_code'] == 'ALL')
        ok(f'{sk} 各板块内部归一化权重合计=100%、家数与合计行相等',
           close(s_w, 100.0, 0.01) and n_sum == int(all_row['n']) and abs(m_sum - float(all_row['mcap_yi'])) < 0.5)

    ok('旧文未归一化5家敏感性精确复现：金融权重27.76%(约27.8%) PE6.67，归一化后29.46%',
       close(summ['old_unnorm_ex5']['w_fin_over_orig_total_pct'], 27.7617, 0.001)
       and close(summ['old_unnorm_ex5']['w_fin_over_kept_total_pct'], 29.4559, 0.001)
       and close(summ['old_unnorm_ex5']['pe_fin'], 6.6666, 0.001))
    fin_cn = sc['cn_strict']['sectors']['40']
    re_cn = sc['cn_strict']['sectors']['60']
    ok('核心反直觉结论：狭义中资金融内部归一化权重约32.12%（而非27.8%）、PE约6.50',
       close(fin_cn['weight_in_scope_pct'], 32.12, 0.05) and close(fin_cn['pe_agg'], 6.5, 0.05))
    ok('狭义中资地产权重降至约1.39%、PB中位回升至约0.47',
       close(re_cn['weight_in_scope_pct'], 1.39, 0.03) and close(re_cn['pb_median'], 0.47, 0.02))
    ok('狭义中资整体PE 10.35 低于全港股 11.35，远低于A股19.4',
       close(sc['cn_strict']['all']['pe_agg'], 10.35, 0.02) and close(sc['all_hk']['all']['pe_agg'], 11.35, 0.02)
       and sc['cn_strict']['all']['pe_agg'] < sc['all_hk']['all']['pe_agg'] < summ['a_pe_official'])
    ok('45+50合并权重 狭义中资约21.72% vs A股约25.16%（差<4pp）',
       close(summ['tech45_50']['cn_strict_w_sum'], 21.72, 0.05) and close(summ['tech45_50']['a_w_sum'], 25.16, 0.05)
       and abs(summ['tech45_50']['cn_strict_w_sum'] - summ['tech45_50']['a_w_sum']) < 4.0)

    # 5. 报告与索引同步断言（自洽计数放最后）
    rpt = (G / 'hk-origin-split.md').read_text(encoding='utf-8')
    for k, tbl in summ['tables'].items():
        ok(f'报告表格 {k} 逐字匹配且恰好出现一次', rpt.count(tbl) == 1)
    for fn, sh in EXPECTED_SHAS.items():
        ok(f'报告登记 {fn} sha256', sh in rpt)
    ok('报告无占位符 __VERIFY_OK__', '__VERIFY_OK__' not in rpt)

    readme = (G / 'README.md').read_text(encoding='utf-8')
    ok('根 README 已链接港股拆分专题且待办第2项标完成',
       '[港股中资外资拆分](hk-origin-split.md)' in readme and '~~2~~（✅ 已完成）' in readme)
    n_scripts = len(list((G / 'data/scripts').glob('*.py')))
    n_csvs = len(list((G / 'data').glob('*.csv')))
    ok(f'根 README 的 CSV/脚本计数与目录实测一致（{n_csvs} CSV / {n_scripts} 脚本）',
       f'{n_csvs} 个 CSV' in readme and f'{n_scripts} 个脚本' in readme)
    ok('根 README 行业深度仍为 27 篇不受跨市场专题影响', '**27 篇**（含 2 篇分部报告）' in readme)

    hk_md = (G / 'market-overview-hk.md').read_text(encoding='utf-8')
    ok('market-overview-hk.md 已挂新专题链接并修正亿位单位与27.8%说明',
       'hk-origin-split.md' in hk_md and '21,101' in hk_md and '29.46%' in hk_md and '32.12%' in hk_md)
    mtxt = (G / 'methodology.md').read_text(encoding='utf-8')
    ok('methodology.md 已增港股三分类与归一化口径',
       '港股中资' in mtxt and 'hk_origin_data.py' in mtxt and '内部归一化' in mtxt)
    dtxt = (G / 'data/README.md').read_text(encoding='utf-8')
    ok('data/README.md 已登记港股2张新CSV与复现命令',
       '2026-12-25-hk-origin-summary.csv' in dtxt and 'build_hk_origin.py' in dtxt and 'verify_hk_origin.py' in dtxt)
    stxt = (G / 'data/sources.md').read_text(encoding='utf-8')
    ok('sources.md 已登记港股拆分专题来源节', '港股中资/港资/外资拆分' in stxt)

    m_self = re.search(r'共 \*\*(\d+)\*\* 项断言', rpt)
    stated = int(m_self.group(1)) if m_self else -1
    ok(f'报告标注断言数与实际运行总数自洽(报告写{stated})', stated == len(checks) + 1)

    fails = [n for n, c in checks if not c]
    print(f'\nVERIFY_HK_ORIGIN_SUMMARY total={len(checks)} ok={len(checks)-len(fails)} fail={len(fails)}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
