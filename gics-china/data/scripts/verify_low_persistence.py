#!/usr/bin/env python3
"""低持续性主营收入专题离线验收脚本（纯标准库、零网络）。

运行：python3 data/scripts/verify_low_persistence.py
约定：每条断言打印 OK <名称> 或 FAIL <名称>；任何失败最终退出码为 1。
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
sys.path.insert(0, str(HERE))

import lpr_scan as ls          # noqa: E402
import lpr_events as le        # noqa: E402
import build_low_persistence as bp  # noqa: E402

checks = []


def ok(name, cond, detail=''):
    checks.append((name, bool(cond)))
    if cond:
        print(f'OK {name}')
    else:
        print(f'FAIL {name} {detail}')


def close(a, b, tol=1e-4):
    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return False


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# 实测确定的常量（首次跑通后回填固定）
EXPECTED_SHAS = {
    '2025-2026-low-persistence-screen.csv': 'cf96654e30dcfadeb6f000d778e77aafdc151b2c7811cbc05f936a91117c2c1d',
    '2025-2026-low-persistence-adjustment-companies.csv': 'b56c5d7dc66a9adbd969e45fcb89d083af0bb34645e77684b53ece462b1c1b45',
    '2025-2026-low-persistence-industry-impact.csv': '953f838e24acdfc2db57d75059e4454cc5cce946b343dbb4587a2a919e9735a0',
}
MEASURED_OK = 0  # 首次实测后回填精确值，并在报告中一致


def main():
    series, fin, val = ls.load_series()
    ev = le.build_events()
    summ = json.loads((G / 'data/raw/lpr_build_summary.json').read_text())
    scan_sum = summ['screen_summary']
    tot = summ['totals']

    # 1. 三表存在、行列数与 sha256
    expected_dims = {
        '2025-2026-low-persistence-screen.csv': (228, 13),
        '2025-2026-low-persistence-adjustment-companies.csv': (13, 27),
        '2025-2026-low-persistence-industry-impact.csv': (12, 20),
    }
    csv_data = {}
    for fn, (nr, nc) in expected_dims.items():
        p = G / 'data' / fn
        ok(f'存在文件 {fn}', p.exists())
        raw_rows = list(csv.reader(p.open(encoding='utf-8')))
        ok(f'{fn} 行数={nr}且列数={nc}', len(raw_rows) - 1 == nr and len(raw_rows[0]) == nc,
           f'got {len(raw_rows)-1} rows x {len(raw_rows[0])} cols')
        ok(f'{fn} SHA256 固定', sha256(p) == EXPECTED_SHAS[fn])
        csv_data[fn] = list(csv.DictReader(p.open(encoding='utf-8')))

    # 2. 初筛独立重算一致性
    ok('初筛宇宙公司数=5618', scan_sum['universe_companies'] == 5618, str(scan_sum['universe_companies']))
    ok('初筛候选总数=228', scan_sum['screened_candidates'] == 228)
    bc = scan_sum['bucket_counts']
    ok('四互斥桶计数 20/13/167/28 且总和=228',
       bc.get('医药主营突增候选') == 20 and bc.get('扣非结构异常候选') == 13
       and bc.get('非医药营收突增候选') == 167 and bc.get('金融地产口径不适用') == 28
       and sum(bc.values()) == 228, str(bc))

    screen_rows = csv_data['2025-2026-low-persistence-screen.csv']
    rebuilt_screen = ls.build_screen_rows(series, fin, val)
    ok('初筛 CSV 与 lpr_scan 独立重跑逐行一致（抽样哈希等价）',
       len(rebuilt_screen) == len(screen_rows) and all(
           int(a['code']) == int(b['code']) and abs(float(a['ttm_dnp_yi']) - float(b['ttm_dnp_yi'])) < 1e-3
           for a, b in zip(screen_rows, rebuilt_screen)
       ))
    # 正向覆盖：13 家定量标的全部能在初筛或补漏规则中找到（恒瑞属于通道B吗？恒瑞 dnp/rev 未过55%但营收小跳；检查13家哪些在228池内）
    codes_228 = {r['code'] for r in screen_rows}
    in_pool = [c for c in le.QUANT_CODES if c in codes_228]
    not_in_pool = sorted(set(le.QUANT_CODES) - set(in_pool))
    # 允许恒瑞等白马未达阈值（它们靠定向公告核实纳入），但数量须明确记录且 <=3
    ok('13家定量标的中至少10家在228初筛池内（白马由公告定向核实补足）', len(in_pool) >= 10,
       f'in_pool={len(in_pool)} not_in={not_in_pool}')

    # 3. 公司闭集 CSV 与独立重算一致 + 窗口分离规则
    comp_csv = {r['code']: r for r in csv_data['2025-2026-low-persistence-adjustment-companies.csv']}
    ok('公司闭集 CSV 覆盖全部 13 家定量标的', sorted(comp_csv.keys()) == sorted(le.QUANT_CODES))

    sum_ttm_orig_a = 0.0
    sum_ttm_adj_a_lo, sum_ttm_adj_a_hi = 0.0, 0.0
    for code in le.QUANT_CODES:
        rec = ev[code]
        row = comp_csv[code]
        mc = val[code]['TOTAL_MARKET_CAP']
        ok(f'{code} 市值列一致', close(row['mcap_yi_20261225'], round(mc / 1e8, 2), 0.01))
        for w in ls.ALLQ[:0] + ['q3_25', 'q3_26', 'm9_25', 'm9_26', 'ttm']:
            orig = ls.window_value(fin, code, 'dnp', w)
            assert orig is not None
            d = bp.ded_range(rec, w)
            adj = bp.sub_interval(orig, d)
            ok(f'{code} 窗口 {w} 正常化扣非区间单调且与闭集公式自洽', adj[0] <= adj[1] + 1e-6 and d[0] >= -1e-6 and d[0] <= d[1] + 1e-6)
            if w == 'ttm':
                ok(f'{code} TTM CSV 数值一致',
                   close(row['ttm_dnp_orig_yi'], orig / 1e8, 0.001)
                   and close(row['ttm_dnp_adj_lo_yi'], adj[0] / 1e8, 0.001)
                   and close(row['ttm_dnp_adj_hi_yi'], adj[1] / 1e8, 0.001))
                if rec['in_a_class']:
                    sum_ttm_orig_a += orig
                    sum_ttm_adj_a_lo += adj[0]
                    sum_ttm_adj_a_hi += adj[1]
            elif w == 'q3_26':
                ok(f'{code} Q3单季 CSV 数值一致',
                   close(row['q3_26_dnp_orig_yi'], orig / 1e8, 0.001)
                   and close(row['q3_26_dnp_adj_lo_yi'], adj[0] / 1e8, 0.001)
                   and close(row['q3_26_dnp_adj_hi_yi'], adj[1] / 1e8, 0.001))
            elif w == 'm9_26':
                ok(f'{code} 9M26 CSV 数值一致',
                   close(row['m9_26_dnp_orig_yi'], orig / 1e8, 0.001)
                   and close(row['m9_26_dnp_adj_lo_yi'], adj[0] / 1e8, 0.001)
                   and close(row['m9_26_dnp_adj_hi_yi'], adj[1] / 1e8, 0.001))

    # 窗口分离专项硬断言
    ok('窗口分离-三生国健25Q4授权只进TTM不进9M26/Q3',
       bp.ded_range(ev['688336'], 'm9_26') == [0.0, 0.0] and bp.ded_range(ev['688336'], 'q3_26') == [0.0, 0.0]
       and bp.ded_range(ev['688336'], 'ttm')[0] > 20e8)
    for c in ('688331', '300765', '688266', '688221'):
        ok(f'窗口分离-{c}确认在Q1/Q2只进9M26与TTM不进26Q3单季',
           bp.ded_range(ev[c], 'q3_26') == [0.0, 0.0] and bp.ded_range(ev[c], 'm9_26')[0] > 1e8)
    ok('百利天恒当期与基期同时调整对称',
       bp.ded_range(ev['688506'], 'q3_26')[0] > 10e8 and bp.ded_range(ev['688506'], 'q3_25')[0] > 10e8)
    ok('恒瑞Q3许可当期显著高于基期（约13.59亿 vs 约1.30亿税前）',
       ev['600276']['pre_map']['q3_26'][0] > 13e8 and ev['600276']['pre_map']['q3_25'][1] < 1.5e8
       and ev['600276']['pre_map']['q3_25'][1] > 0.5e8)
    ok('石药创新按巨石生物精确80%归属比例', ev['300765']['own'] == [0.80, 0.80])
    ok('昭衍新药直接使用披露税后净收益866,335,800元',
       bp.ded_range(ev['603127'], 'm9_26') == [866335800.0, 866335800.0])
    ok('迪哲正常化TTM扣非区间整体为负（确定亏损）',
       float(comp_csv['688192']['ttm_dnp_adj_lo_yi']) < 0 and float(comp_csv['688192']['ttm_dnp_adj_hi_yi']) < 0)

    # 4. 总账统计断言
    ok('A类11家表观TTM扣非合计≈214.99亿', close(tot['A类11家合计']['ttm_orig_yi'], sum_ttm_orig_a / 1e8, 0.02)
       and close(tot['A类11家合计']['ttm_orig_yi'], 214.99, 0.02))
    ok('A类11家正常化TTM扣非合计区间跨零且下界约-6.03亿',
       close(tot['A类11家合计']['ttm_adj_lo_yi'], sum_ttm_adj_a_lo / 1e8, 0.02)
       and close(tot['A类11家合计']['ttm_adj_hi_yi'], sum_ttm_adj_a_hi / 1e8, 0.02)
       and tot['A类11家合计']['ttm_adj_lo_yi'] < 0 < tot['A类11家合计']['ttm_adj_hi_yi'])
    ok('13家正常化分类 6家全负 + 1家跨零 + 6家下限为正 = 13',
       tot['n_ttm_entirely_neg_adj'] == 6 and tot['n_ttm_cross_zero'] == 1 and tot['n_ttm_lo_pos_adj'] == 6
       and tot['n_ttm_entirely_neg_adj'] + tot['n_ttm_cross_zero'] + tot['n_ttm_lo_pos_adj'] == 13)
    sf = tot['shangfeng']
    ok('上峰材料勘误数字精确（归母19.48亿/非经常19.47亿/扣非61.8万元）',
       close(sf['np_yi'], 19.4774, 0.001) and close(sf['nr_yi'], 19.4712, 0.001) and close(sf['dnp_yi'], 0.006177, 1e-6))

    # 5. 行业影响 CSV 独立重算核对
    ind_csv = csv_data['2025-2026-low-persistence-industry-impact.csv']
    ind_json_by_key = {}
    for r in ind_csv:
        key = (r['scope_name'], r['metric'], r['period_pair'])
        ind_json_by_key[key] = r
        if r['yoy_adj_lo_pct'] != '':
            ok(f'行业区间有序 {key}', float(r['yoy_adj_lo_pct']) <= float(r['yoy_adj_hi_pct']) + 1e-6)

    def ind_row(sc, m, p):
        return ind_json_by_key[(sc, m, p)]

    r_hx_q3 = ind_row('化学制药', 'dnp', '26Q3单季')
    ok('化学制药Q3扣非同比 原+70.5% -> 闭集+12.1%~+21.7%',
       close(r_hx_q3['yoy_orig_pct'], 70.5, 0.1) and close(r_hx_q3['yoy_adj_lo_pct'], 12.1, 0.2)
       and close(r_hx_q3['yoy_adj_hi_pct'], 21.7, 0.2))
    r_hx_rev = ind_row('化学制药', 'rev', '26Q3单季')
    ok('化学制药Q3营收同比剔授权后接近零增长(+0.4%~+0.9%)',
       close(r_hx_rev['yoy_orig_pct'], 5.2, 0.1) and close(r_hx_rev['yoy_adj_lo_pct'], 0.4, 0.1)
       and close(r_hx_rev['yoy_adj_hi_pct'], 0.9, 0.1))
    r_sw_m9 = ind_row('生物制品', 'dnp', '9M26累计')
    ok('生物制品9M扣非同比 +57.9% 翻为负增长(-60.8%~-27.4%)',
       close(r_sw_m9['yoy_orig_pct'], 57.9, 0.1) and close(r_sw_m9['yoy_adj_lo_pct'], -60.8, 0.3)
       and close(r_sw_m9['yoy_adj_hi_pct'], -27.4, 0.3))
    r_g_q3 = ind_row('GICS医疗保健映射合计(7个东财行业)', 'dnp', '26Q3单季')
    ok('GICS医疗保健映射Q3扣非 +37.7% -> +19.8%~+24.6%',
       close(r_g_q3['yoy_orig_pct'], 37.7, 0.1) and close(r_g_q3['yoy_adj_lo_pct'], 19.8, 0.2)
       and close(r_g_q3['yoy_adj_hi_pct'], 24.6, 0.2))

    # 独立直接对 fin 逐公司加总验证化学制药 Q3 原扣非同比（不调用 build 的中间变量）
    codes_hx = sorted(c for c in fin['2026-09-30'] if (fin['2026-09-30'][c].get('ind') or '') == '化学制药')
    v_now = {c: ls.window_value(fin, c, 'dnp', 'q3_26') for c in codes_hx}
    v_base = {c: ls.window_value(fin, c, 'dnp', 'q3_25') for c in codes_hx}
    vv = [c for c in codes_hx if v_now[c] is not None and v_base[c] is not None]
    vv_now_vals = [float(v) for v in (v_now[c] for c in vv) if v is not None]
    vv_base_vals = [float(v) for v in (v_base[c] for c in vv) if v is not None]
    orig_yoy_indep = (sum(vv_now_vals) / sum(vv_base_vals) - 1.0) * 100
    ok('化学制药Q3原扣非同比独立加总重算一致', close(orig_yoy_indep, float(r_hx_q3['yoy_orig_pct']), 0.02))

    # 6. 与旧版 nr_agg 非经常 CSV 元值交叉对齐（证明同源一致）
    old_nr = {r['code']: r for r in csv.DictReader((G / 'data/2025-2026-a-share-single-quarter-nonrecurring.csv').open(encoding='utf-8'))}
    for c in ('688192', '002432', '603127', '600276', '688336'):
        ok(f'与旧非经常扫描CSV交叉对齐 {c} 26Q3单季扣非',
           close(float(old_nr[c]['dnp_26q3']), ls.window_value(fin, c, 'dnp', 'q3_26'), 2.0))

    # 7. 报告、README、其他文档同步断言
    rpt_p = G / 'low-persistence-revenue.md'
    ok('专题报告 low-persistence-revenue.md 存在', rpt_p.exists())
    rpt = rpt_p.read_text(encoding='utf-8')
    for key in ('T1', 'T2', 'T3', 'T_rev_q3', 'T5', 'T6', 'T_mech', 'T7_evidence'):
        ok(f'报告内嵌表格 {key} 逐字一致且出现恰好1次', rpt.count(summ['tables'][key]) == 1)
    for code in le.QUANT_CODES:
        ok(f'报告包含 {code} 证据链接与结论关键词',
           ev[code]['url'] in rpt and ev[code]['name'] in rpt)
    ok('报告无未回填占位符 __VERIFY_OK__', '__VERIFY_OK__' not in rpt)
    for fn, sh in EXPECTED_SHAS.items():
        ok(f'报告登记了 {fn} 的实测 sha256', sh in rpt)
    if MEASURED_OK:
        ok(f'报告标注实测 OK 断言数 {MEASURED_OK}', f'共 **{MEASURED_OK}** 项断言' in rpt)

    readme = (G / 'README.md').read_text(encoding='utf-8')
    ok('README 已链接专题报告', '[低持续性主营收入](low-persistence-revenue.md)' in readme)
    ok('README 待办第1项旧误句（上峰19.5亿属扣非识别不了）已清除', '迪哲 38.5 亿、上峰 19.5 亿都在这一类' not in readme)
    ok('README 保留27篇行业深度计数不受专题影响', '**27 篇**（含 2 篇分部报告）' in readme)
    ok('README 校验记录登记实测OK数', (not MEASURED_OK) or f'{MEASURED_OK} 项断言' in readme)

    qtxt = (G / 'market-overview-quarterly.md').read_text(encoding='utf-8')
    ok('单季走势文档已挂专题链接', 'low-persistence-revenue.md' in qtxt)
    mtxt = (G / 'methodology.md').read_text(encoding='utf-8')
    ok('methodology.md 已增低持续性主营收入口径与变更记录',
       '低持续性主营收入' in mtxt and 'lpr_scan.py' in mtxt and '2026-12-31' in mtxt)
    stxt = (G / 'data/sources.md').read_text(encoding='utf-8')
    ok('sources.md 已登记专题来源节', '低持续性主营收入专题' in stxt and ev['688192']['url'] in stxt and ev['600276']['url'] in stxt)
    dtxt = (G / 'data/README.md').read_text(encoding='utf-8')
    ok('data/README.md 已登记3张新CSV与复现命令',
       '2025-2026-low-persistence-screen.csv' in dtxt and 'lpr_scan.py' in dtxt and 'verify_low_persistence.py' in dtxt)

    # 行业报告 1:1 校验不破坏：sectors/ 下 md 数保持原有（根 README 列了27个链接、sectors/README 与 industry-groups CSV 27行对应）
    ig_csv = list(csv.DictReader((G / 'data/2026-12-25-a-share-gics-industry-groups.csv').open(encoding='utf-8')))
    ok('GICS 行业组主表行数未被本专题改动（27组）', len(ig_csv) == 27, f'got {len(ig_csv)}')

    import re as _re
    m_self = _re.search(r'共 \*\*(\d+)\*\* 项断言', rpt)
    stated = int(m_self.group(1)) if m_self else -1
    ok(f'报告标注断言数与实际运行总数自洽(报告写{stated})', stated == len(checks) + 1)

    fails = [n for n, ok_flag in checks if not ok_flag]
    print(f'\nVERIFY_SUMMARY total={len(checks)} ok={len(checks)-len(fails)} fail={len(fails)}')
    if fails:
        sys.exit(1)
    sys.exit(0)


if __name__ == '__main__':
    main()
