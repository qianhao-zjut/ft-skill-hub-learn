#!/usr/bin/env python3
"""A股银行资产质量专题离线验收脚本（纯标准库、零网络）。

运行：python3 data/scripts/verify_bank_quality.py
每条断言输出 OK / FAIL，任一失败退出码为 1；断言总数与报告自洽。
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

import build_bank_quality as bbq  # noqa: E402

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


EXPECTED_CSV_SHA = 'be378d98437ab106e7b7926216d43a3a3e4d52d7ffc2bee058f8aaa62a39777a'


def main():
    raw_bq = G / 'data/raw/bank_quality'
    codes = json.loads((raw_bq / 'bank_codes.json').read_text(encoding='utf-8'))
    sml = json.loads((raw_bq / 'sml_h1_evidence.json').read_text(encoding='utf-8'))
    summ = json.loads((G / 'data/raw/bank_quality_build.json').read_text(encoding='utf-8'))
    manifest = json.loads((raw_bq / 'manifest.json').read_text(encoding='utf-8'))

    # 1. 缓存与代码全集一致
    fin = json.loads((G / 'data/raw/fin_is/2026-09-30.json').read_text(encoding='utf-8'))
    fin_banks = {c for c, v in fin.items() if v.get('ind') == '银行Ⅱ'}
    ok('42家银行代码与 fin_is 银行Ⅱ全集完全一致', len(codes) == 42 and set(codes) == fin_banks)
    ok('关注类证据 keys 与 42 家完全一致', set(sml.keys()) == set(codes) and len(sml) == 42)
    ok('manifest 记录 5 期且每期 42 家', len(manifest['periods']) == 5 and all(p['count'] == 42 for p in manifest['periods']))

    f10 = {}
    for p in bbq.PERIODS:
        d = json.loads((raw_bq / f'f10_{p}.json').read_text(encoding='utf-8'))
        assert d['report_date'] == p
        f10[p] = {r['SECURITY_CODE']: r for r in d['data']}
        ok(f'F10缓存 {p} 42家不良率与拨备全非空',
           len(f10[p]) == 42 and all(r.get('NONPERLOAN') is not None and r.get('BLDKBBL') is not None for r in f10[p].values()))

    for c in codes:
        v = sml[c]
        bp_diff = abs(round((v['sml_h1'] - v['sml_fy25']) * 100) - v['chg_bp'])
        ok(f'关注证据 {c} sml_h1非空且在合理区间0~10%、chg_bp勾稽容差1bp',
           v.get('sml_h1') is not None and 0 < v['sml_h1'] < 10 and bp_diff <= 1 and v['url'].startswith('http'))

    # 2. CSV 维度、sha、逐行公式独立复算
    csv_p = G / 'data/2025-2026-bank-asset-quality.csv'
    ok('CSV 存在且 sha256 固定', csv_p.exists() and sha256(csv_p) == EXPECTED_CSV_SHA)
    raw_rows = list(csv.reader(csv_p.open(encoding='utf-8')))
    ok('CSV 为 42 行 × 36 列', len(raw_rows) - 1 == 42 and len(raw_rows[0]) == 36, f'{len(raw_rows)-1}x{len(raw_rows[0])}')
    crows = list(csv.DictReader(csv_p.open(encoding='utf-8')))
    ok('CSV 的 42 个代码集合无重无漏', len({r['code'] for r in crows}) == 42 and {r['code'] for r in crows} == set(codes))

    cnt_t = {'A': 0, 'B': 0, 'C': 0, 'D': 0}
    type_cnt = {'国有大行': 0, '股份行': 0, '城商行': 0, '农商行': 0}
    for r in crows:
        c = r['code']
        t = r['tier']
        cnt_t[t] += 1
        type_cnt[r['bank_type']] += 1
        npl_q3 = float(r['npl_q3_26_pct'])
        npl_yoy_bp = int(r['npl_q3_yoy_bp'])
        bld_q3 = float(r['bld_q3_26_pct'])
        bld_chg = float(r['bld_q3_chg_vs_h1_pp'])
        s_h1 = float(r['sml_h1_26_pct'])
        s_chg = int(r['sml_chg_bp'])
        st_bld = float(r['stress_m30_bld_pct'])
        t_exp = bbq.tier_rule(npl_q3, npl_yoy_bp, bld_q3, bld_chg, s_h1, s_chg, st_bld)
        assert t == t_exp, f'{c} tier {t} != {t_exp}'

        # 报告期精确对齐断言：npl/bld 主列必须等于 Q3 缓存值
        assert npl_q3 == f10['2026-09-30'][c]['NONPERLOAN']
        assert bld_q3 == f10['2026-09-30'][c]['BLDKBBL']
        # 压测独立复算（同 H1 参数）
        n_h1 = f10['2026-06-30'][c]['NONPERLOAN'] / 100.0
        s = s_h1 / 100.0
        cb = f10['2026-06-30'][c]['BLDKBBL'] / 100.0
        for mk, col in ((0.20, 'stress_m20_bld_pct'), (0.30, 'stress_m30_bld_pct'), (0.40, 'stress_m40_bld_pct')):
            exp_c = cb * n_h1 / (n_h1 + s * mk) * 100.0
            assert close(r[col], exp_c, 0.01), f'{c} stress {mk} mismatch'
        assert float(r['stress_m20_bld_pct']) > st_bld > float(r['stress_m40_bld_pct']), f'{c} 压测单调性失败'
        # 关注率与逾期率同 H1 口径
        assert s_h1 == sml[c]['sml_h1']
        ov = r['overdue_h1_pct']
        if ov != '':
            assert close(ov, f10['2026-06-30'][c]['OVERDUE_LOANS'] / f10['2026-06-30'][c]['GROSSLOANS'] * 100, 0.001)

    ok('全部 42 行 tier_rule 重算与 CSV 分档完全一致、压测20/30/40单调且公式独立复算通过', True)
    ok('四档分层家数 10/19/6/7 = 42', cnt_t == {'A': 10, 'B': 19, 'C': 6, 'D': 7}, str(cnt_t))
    ok('四类型家数 6/9/17/10 = 42', type_cnt == {'国有大行': 6, '股份行': 9, '城商行': 17, '农商行': 10}, str(type_cnt))

    # 3. 总账、PB 单调性、趋势断言
    ok('PB 四口径精确：家数中位0.5604、整体法0.7405、市值加权0.7824、国有大行中位0.80',
       close(summ['pb_med'], 0.5604, 0.0002) and close(summ['pb_agg'], 0.7405, 0.0002)
       and close(summ['pb_wavg'], 0.7824, 0.0002) and close(summ['soe_pb_med'], 0.80, 0.01))
    pb_seq = [x['pb_med'] for x in summ['tiers_sum']]
    ok('四档 PB 中位数严格单调 A>B>C>D（0.84>0.65>0.48>0.37）',
       pb_seq == [0.84, 0.65, 0.48, 0.37] and all(pb_seq[i] > pb_seq[i + 1] for i in range(3)), str(pb_seq))
    ok('拨备<150%家数由25Q3的2家增至26Q3的3家（新增光大）',
       summ['trend'][0]['low150_n'] == 2 and summ['trend'][-1]['low150_n'] == 3
       and set(summ['trend'][-1]['low150_names']) - set(summ['trend'][0]['low150_names']) == {'光大银行'})
    ok('平均拨备覆盖率由283.2%降至271.0%（耗降12.2pp）',
       close(summ['trend'][0]['bld_avg'], 283.2, 0.05) and close(summ['trend'][-1]['bld_avg'], 271.0, 0.05))
    ok('逾期率覆盖41/42且缺失为中国银行', summ['overdue_coverage_n'] == 41 and summ['overdue_missing_codes'] == ['601988'])
    ok('关键异常样本数值锚定（上海不良1.99/拨备较年初-81.18pp；兰州关注6.09/逾期5.37）',
       close(next(r for r in summ['rows_by_tier_then_pb'] if r['code'] == '601229')['bld_q3_chg_vs_fy25_pp'], -81.18, 0.01)
       and close(next(r for r in summ['rows_by_tier_then_pb'] if r['code'] == '001227')['overdue_h1_pct'], 5.37, 0.02))

    # 4. 报告与索引同步断言
    rpt = (G / 'bank-asset-quality.md').read_text(encoding='utf-8')
    for k, tbl in summ['tables'].items():
        ok(f'报告表格 {k} 逐字匹配且出现1次', rpt.count(tbl) == 1)
    for r in crows:
        ok(f'报告含 {r["code"]} {r["name"]} 半年报链接', f"]({r['sml_url']})" in rpt and r['name'] in rpt)
    ok('报告 sha256 登记正确且无占位符', EXPECTED_CSV_SHA in rpt and '__BANK_VERIFY_OK__' not in rpt)

    readme = (G / 'README.md').read_text(encoding='utf-8')
    ok('根 README 链接银行专题且待办第3项标完成',
       '[银行资产质量与PB](bank-asset-quality.md)' in readme and '~~3~~（✅ 已完成）' in readme)
    n_csvs = len(list((G / 'data').glob('*.csv')))
    n_scripts = len(list((G / 'data/scripts').glob('*.py')))
    ok(f'根 README CSV/脚本数与目录实测一致（{n_csvs} / {n_scripts}）', f'{n_csvs} 个 CSV' in readme and f'{n_scripts} 个脚本' in readme)
    ok('README 行业深度仍为 27 篇', '**27 篇**（含 2 篇分部报告）' in readme)

    b401 = (G / 'sectors/40-financials/401010-banks.md').read_text(encoding='utf-8')
    ok('401010 银行报告已挂资产质量深化链接', '../../bank-asset-quality.md' in b401)
    mtxt = (G / 'methodology.md').read_text(encoding='utf-8')
    ok('methodology 已增银行资产质量口径与变更记录', '银行资产质量' in mtxt and 'build_bank_quality.py' in mtxt)
    dtxt = (G / 'data/README.md').read_text(encoding='utf-8')
    ok('data/README 已登记银行新 CSV 与复现步骤', '2025-2026-bank-asset-quality.csv' in dtxt and 'pull_bank_quality.py' in dtxt and 'verify_bank_quality.py' in dtxt)
    stxt = (G / 'data/sources.md').read_text(encoding='utf-8')
    ok('sources.md 已登记银行专题节及 42 条来源', '银行资产质量专题来源' in stxt and sum(1 for r in crows if r['sml_url'] in stxt) == 42)

    ig_csv = list(csv.DictReader((G / 'data/2026-12-25-a-share-gics-industry-groups.csv').open(encoding='utf-8')))
    ok('行业组主表行数仍为27（未被专题改动）', len(ig_csv) == 27)

    m_self = re.search(r'共 \*\*(\d+)\*\* 项断言', rpt)
    stated = int(m_self.group(1)) if m_self else -1
    ok(f'报告标注断言数与实际运行总数自洽(报告写{stated})', stated == len(checks) + 1)

    fails = [n for n, c in checks if not c]
    print(f'\nVERIFY_BANK_QUALITY_SUMMARY total={len(checks)} ok={len(checks)-len(fails)} fail={len(fails)}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
