#!/usr/bin/env python3
"""全球同业对照与药明康德 A/H 复核离线验收脚本（纯标准库、零网络）。"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
sys.path.insert(0, str(HERE))
import global_peers_data as gpd  # noqa: E402
import build_global_peers as b  # noqa: E402

checks = []


def ok(name, cond):
    checks.append((name, bool(cond)))
    print(f'{"OK" if cond else "FAIL"} {name}')


def close(a, b, tol=0.02):
    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return False


EXPECTED_SHAS = {
    '2026-12-25-global-peers.csv': '5c4da0b94c320ee7b0a6b8626f0f59705ca67f5729c95c87c5f27cf7048b4609',
    '2026-12-25-cxo-global-peers.csv': '5d87fa1a4afd95e3f86b0f571e205650626934b7cb889e194d7dda44b73d3ca3',
    '2026-12-25-wuxi-ah-review.csv': 'e43fb9b9ed7aa35a6c34566d0e04e86dd30d9458962c6958d4cacb556ce5dd04',
}
EXPECTED_DIM = {
    '2026-12-25-global-peers.csv': (72, 16),
    '2026-12-25-cxo-global-peers.csv': (11, 12),
    '2026-12-25-wuxi-ah-review.csv': (4, 15),
}


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    raw_g = G / 'data/raw/global_peers'
    snap = {r['code']: r for r in json.loads((raw_g / 'futu_snapshot.json').read_text(encoding='utf-8'))['data']}
    kl = json.loads((raw_g / 'eastmoney_klines.json').read_text(encoding='utf-8'))
    summ = json.loads((G / 'data/raw/global_peers_build.json').read_text(encoding='utf-8'))

    # 1. 缓存完整性
    pool_codes = [fc for _, items in gpd.GLOBAL_POOL.values() for fc, _, _ in items]
    ok('全球主池 72 家且代码无重复', len(pool_codes) == 72 and len(set(pool_codes)) == 72)
    ok('主池代码富途快照 100% 覆盖', all(c in snap for c in pool_codes))
    ok('富途主池非 REIT 代码 PE/PB 非空，5 家缺失 REIT 恰为预期名单',
       sum(1 for c in pool_codes if b.clean_num(snap[c]['pe_ttm_ratio']) is None) == 5
       and {c for c in pool_codes if b.clean_num(snap[c]['pe_ttm_ratio']) is None} == set(gpd.US_REIT_MANUAL.keys()))
    ok('港股 12-25 圣诞节休市确认（K线无2026-12-25）', '2026-12-25' not in {x['date'] for x in kl['HK.02359']['klines']})
    ok('美股 12-24 收盘价 100% 非空（圣诞节最后交易日）',
       all(any(x['date'] == '2026-12-24' for x in kl[c]['klines']) for c in pool_codes))

    # 2. 三 CSV 维度与 sha256
    for fn, (n, m) in EXPECTED_DIM.items():
        p = G / 'data' / fn
        lines = p.read_text(encoding='utf-8').splitlines()
        ok(f'{fn} 维度 {n}x{m} 且 sha256 固定',
           len(lines) - 1 == n and len(lines[0].split(',')) == m and sha256(p) == EXPECTED_SHAS[fn], )

    # 3. 逐行独立复算回推公式与 PB 公式
    g_rows = list(csv.DictReader((G / 'data/2026-12-25-global-peers.csv').open(encoding='utf-8')))
    ok('全球主表 CSV 代码集合与 GLOBAL_POOL 完全一致', {r['code'] for r in g_rows} == set(pool_codes))
    fx_usd = gpd.FX_20261225_PBOC['USD']
    re_calc_ok = True
    for r in g_rows:
        fc = r['code']
        km = {x['date']: x['close'] for x in kl[fc]['klines']}
        c24 = km['2026-12-24']
        pe_csv = float(r['pe_ttm_at_1225'])
        pb_csv = float(r['pb_at_1225'])
        if fc in gpd.US_REIT_MANUAL:
            m = gpd.US_REIT_MANUAL[fc]
            pe_exp = m['pe_ref'] * c24 / m['anchor_price']
            pb_exp = m['pb_ref'] * c24 / m['anchor_price']
            mc_exp = m['shares_m'] * 1e6 * c24 * fx_usd / 1e8
        else:
            last = float(snap[fc]['last_price'])
            pe_exp = b.clean_num(snap[fc]['pe_ttm_ratio']) * c24 / last
            pb_exp = b.clean_num(snap[fc]['pb_ratio']) * c24 / last
            mc_exp = b.clean_num(snap[fc]['total_market_val']) * (c24 / last) * fx_usd / 1e8
        if not (close(pe_csv, pe_exp, 0.011) and close(pb_csv, pb_exp, 0.011) and close(float(r['mcap_cny_yi_at_1225']), mc_exp, 0.05)):
            re_calc_ok = False
    ok('全部 72 家 PE/PB/市值独立回推公式与 CSV 复算一致', re_calc_ok)

    # REIT 锚定价硬核对（锚定价与K线对应日完全一致）
    ok('REIT 手工锚定价与东财K线对应收盘日全部相等',
       all(abs(km_d := {x['date']: x['close'] for x in kl[fc]['klines']}[m['anchor_date']] - m['anchor_price']) < 1e-6
           for fc, m in gpd.US_REIT_MANUAL.items()))

    # 4. 药明康德 A/H 数据精确断言
    f_q326 = json.loads((G / 'data/raw/fin_is/2026-09-30.json').read_text(encoding='utf-8'))['603259']
    f_q325 = json.loads((G / 'data/raw/fin_is/2025-09-30.json').read_text(encoding='utf-8'))['603259']
    f_fy25 = json.loads((G / 'data/raw/fin_is/2025-12-31.json').read_text(encoding='utf-8'))['603259']
    np_ttm = f_q326['np'] + f_fy25['np'] - f_q325['np']
    dnp_ttm = f_q326['dnp'] + f_fy25['dnp'] - f_q325['dnp']
    ok('药明 TTM 归母 264.73亿 / 扣非 201.95亿 / 非经常 62.79亿',
       close(np_ttm / 1e8, 264.7337, 0.001) and close(dnp_ttm / 1e8, 201.9486, 0.001) and close((np_ttm - dnp_ttm) / 1e8, 62.7852, 0.001))
    ok('药明 9M26 非经常精确等于三季报披露 2,921,590,853.83 元',
       abs((f_q326['np'] - f_q326['dnp']) - 2921590853.83) < 10)

    wx = list(csv.DictReader((G / 'data/2026-12-25-wuxi-ah-review.csv').open(encoding='utf-8')))
    wx_ok = True
    for r in wx:
        h_cny = float(r['h_close_hkd']) * float(r['fx_hkd_cny'])
        ratio_ha = h_cny / float(r['a_close_cny'])
        a_rep = float(r['a_pe_ttm'])
        # H同口径PE / A同口径PE 恒等于 汇率折算股价比
        if abs(float(r['h_pe_same_ttm']) / a_rep - ratio_ha) > 0.002 or abs((float(r['a_vs_h_premium_pct']) / 100 + 1) - (1 / ratio_ha)) > 0.002:
            wx_ok = False
    ok('药明四个情景 A/H 溢价率与表观/扣非 PE 比值自洽', wx_ok)
    ok('主口径 S1 数值锚定：A折价-10.79%，A表观17.71/扣非23.22，H同口径19.85/扣非26.03',
       wx[0]['a_vs_h_premium_pct'] == '-10.79' and wx[0]['a_pe_ttm'] == '17.71' and wx[0]['a_pe_dnp_ttm'] == '23.22'
       and wx[0]['h_pe_same_ttm'] == '19.85' and wx[0]['h_pe_dnp_ttm'] == '26.03')

    # 5. CXO 补齐与非经常/原报告交叉验证
    cxo = list(csv.DictReader((G / 'data/2026-12-25-cxo-global-peers.csv').open(encoding='utf-8')))
    names_cxo = [r['name'] for r in cxo]
    ok('CXO 11家含 Lonza 与 Samsung Biologics（补齐原缺口）',
       any('Lonza' in n for n in names_cxo) and any('Samsung Biologics' in n for n in names_cxo))
    ok('CXO 美股5家与原报告12-28快照交叉吻合（误差<0.2）',
       all(abs(float(next(r['pe_ttm'] for r in cxo if key in r['name'])) - ref) < 0.2 for key, ref in [('IQVIA', 33.7), ('查尔斯河', 391.6), ('赛默飞', 38.4), ('West', 43.0), ('奎斯特', 27.0)]))
    lonza = next(r for r in cxo if 'Lonza' in r['name'])
    samsung = next(r for r in cxo if 'Samsung' in r['name'])
    ok('Lonza PE 47.74 / 三星12-24 PE 36.68 与外部来源一致', lonza['pe_ttm'] == '47.74' and samsung['pe_ttm'] == '36.68')

    # 6. 报告、旧文档交叉注记与索引一致性
    rpt = (G / 'global-peers-and-wuxi-review.md').read_text(encoding='utf-8')
    for k, tbl in summ['tables'].items():
        ok(f'报告表格 {k} 逐字匹配且出现1次', rpt.count(tbl) == 1)
    ok('报告三张 CSV 哈希登记正确且无占位符', all(s in rpt for s in EXPECTED_SHAS.values()) and '__GP_VERIFY_OK__' not in rpt)

    readme = (G / 'README.md').read_text(encoding='utf-8')
    ok('README 链接专题且待办 4、5 均标完成',
       '[全球同业与药明复核](global-peers-and-wuxi-review.md)' in readme and '~~4~~（✅ 已完成）' in readme and '~~5~~（✅ 已完成）' in readme)
    n_csvs = len(list((G / 'data').glob('*.csv')))
    n_scripts = len(list((G / 'data/scripts').glob('*.py')))
    ok(f'根 README CSV/脚本数与目录实测一致（{n_csvs} / {n_scripts}）', f'{n_csvs} 个 CSV' in readme and f'{n_scripts} 个脚本' in readme)
    ok('README 行业深度仍为 27 篇', '**27 篇**（含 2 篇分部报告）' in readme)

    mtxt = (G / 'methodology.md').read_text(encoding='utf-8')
    ok('methodology 已把药明待复核句更新为已复核结论并加全球对照口径',
       '需用两地收盘价与 EPS 复核后再下结论' not in mtxt and '全球同业对照口径' in mtxt)
    ok('market-overview.md 已加药明康德复核注记', '药明康德 A/H 复核注记' in (G / 'market-overview.md').read_text(encoding='utf-8'))
    ok('351020 与 352030 已挂全球同业与药明复核链接',
       all('../../global-peers-and-wuxi-review.md' in (G / f).read_text(encoding='utf-8') for f in ('sectors/35-health-care/351020-health-care-providers.md', 'sectors/35-health-care/352030-life-sciences-tools.md')))
    dtxt = (G / 'data/README.md').read_text(encoding='utf-8')
    ok('data/README 已登记 3 张新 CSV 与 pull/build/verify 脚本',
       all(x in dtxt for x in ('2026-12-25-global-peers.csv', '2026-12-25-cxo-global-peers.csv', '2026-12-25-wuxi-ah-review.csv', 'pull_global_peers.py', 'verify_global_peers.py')))
    stxt = (G / 'data/sources.md').read_text(encoding='utf-8')
    ok('sources.md 已登记全球同业与药明专题来源节（含PBOC与Lonza/三星URL）',
       '全球同业与药明康德' in stxt and gpd.PBOC_URL in stxt and 'finance.yahoo.com/quote/LONN.SW' in stxt)

    ig_csv = list(csv.DictReader((G / 'data/2026-12-25-a-share-gics-industry-groups.csv').open(encoding='utf-8')))
    ok('行业组主表行数仍为27（未受影响）', len(ig_csv) == 27)

    m_self = re.search(r'共 \*\*(\d+)\*\* 项断言', rpt)
    stated = int(m_self.group(1)) if m_self else -1
    ok(f'报告标注断言数与实际运行总数自洽(报告写{stated})', stated == len(checks) + 1)

    fails = [n for n, c in checks if not c]
    print(f'\nVERIFY_GLOBAL_PEERS_SUMMARY total={len(checks)} ok={len(checks)-len(fails)} fail={len(fails)}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
