"""A股"扣非识别不了的低持续性收入"全市场离线初筛（纯标准库，零网络）。

数据源（均本地缓存）：
  raw/fin_is/{2025-03-31..2026-09-30}.json   东财 RPT_DMSK_FN_INCOME 累计利润表（单位：元）
  raw/val_20261225.json                      2026-12-25 收盘估值快照（总市值 TOTAL_MARKET_CAP，单位：元）

单季与窗口口径（累计原值直接差加，避免逐季舍入累积）：
  单季：Q1 = Q1累计；Q2 = H1 - Q1；Q3 = 9M - H1；Q4 = FY - 9M。
  窗口：q3_25 = 25Q3单季；q3_26 = 26Q3单季；m9_25 = 2025前三季度累计；m9_26 = 2026前三季度累计；
        ttm = FY2025 - 9M2025 + 9M2026（= 25Q4 + 26Q1 + 26Q2 + 26Q3，与当前 TTM 估值分母严格对齐）。

筛查三通道（均要求扣非与归母偏离比 nr_share 小，即"扣非没怎么剔掉它"）：
  通道A 营收突增：TTM 内某季 rev / max(过去单季营收中位数, 2000万) >= 2.0，
                 且超额营收 >= 1.5亿、当季扣非 >= 0.5亿、nr_share < 0.15。
  通道B 扣非/营收结构异常：TTM 内某季 扣非 >= 2亿、扣非/营收 > 0.55、nr_share < 0.12。
  通道C 医药扣非宽条件（防大营收基数药企漏筛）：医药五类行业，TTM 内某季 扣非 >= 2.5亿、
                 较近三季以上历史扣非中位数多增 >= 2亿、且超过历史最高扣非 1.35倍、nr_share < 0.12。

互斥初判桶（只用于分层送审优先级，最终定性以公告逐家核实为准）：
  金融地产口径不适用 > 医药主营突增候选 > 扣非结构异常候选 > 非医药营收突增候选。

输出：
  ../2025-2026-low-persistence-screen.csv   触发候选逐公司一行
  ../raw/lpr_scan_summary.json              初筛汇总（公司总数、分桶/分行业计数、参数）
"""
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1]
RAW_FIN = DATA_DIR / 'raw' / 'fin_is'
VAL_JSON = DATA_DIR / 'raw' / 'val_20261225.json'
OUT_CSV = DATA_DIR / '2025-2026-low-persistence-screen.csv'
OUT_SUMMARY = DATA_DIR / 'raw' / 'lpr_scan_summary.json'

PERIODS = ['2025-03-31', '2025-06-30', '2025-09-30', '2025-12-31',
           '2026-03-31', '2026-06-30', '2026-09-30']
ALLQ = ['2025Q1', '2025Q2', '2025Q3', '2025Q4', '2026Q1', '2026Q2', '2026Q3']
TTM_QS = ['2025Q4', '2026Q1', '2026Q2', '2026Q3']
MED_INDS = {'化学制药', '生物制品', '医疗器械', '医疗服务', '中药Ⅱ'}
FIN_INDS = {'银行Ⅱ', '证券Ⅱ', '保险Ⅱ', '多元金融', '房地产开发', '房地产服务'}

_PARAMS = {
    'A_rev_mult': 2.0, 'A_excess_rev_yuan': 1.5e8, 'A_min_dnp_yuan': 5e7, 'A_nr_share': 0.15,
    'B_min_dnp_yuan': 2e8, 'B_dnp_rev_ratio': 0.55, 'B_nr_share': 0.12,
    'C_min_dnp_yuan': 2.5e8, 'C_jump_yuan': 2.0e8, 'C_vs_max_mult': 1.35, 'C_nr_share': 0.12,
}


def load_raw():
    fin = {p: json.loads((RAW_FIN / f'{p}.json').read_text()) for p in PERIODS}
    val_list = json.loads(VAL_JSON.read_text())
    val = {r['SECURITY_CODE']: r for r in val_list}
    return fin, val


def _diff(cur, prev):
    if cur is None or prev is None:
        return None
    return cur - prev


def load_series():
    """返回 code -> {name, ind, rev:{q:yuan}, np:{q:yuan}, dnp:{q:yuan}}（元）及累计原值字典。"""
    fin, val = load_raw()
    codes = sorted(set().union(*(set(fin[p].keys()) for p in PERIODS)))
    out = {}
    for c in codes:
        meta_rec = next(fin[p][c] for p in reversed(PERIODS) if c in fin[p])
        name = meta_rec.get('name') or (val.get(c, {}).get('SECURITY_NAME_ABBR') or '')
        ind = meta_rec.get('ind') or ''
        d_rev, d_np, d_dnp = {}, {}, {}
        prev_of = {
            '2025-03-31': None, '2025-06-30': '2025-03-31', '2025-09-30': '2025-06-30', '2025-12-31': '2025-09-30',
            '2026-03-31': None, '2026-06-30': '2026-03-31', '2026-09-30': '2026-06-30',
        }
        qlabel = {
            '2025-03-31': '2025Q1', '2025-06-30': '2025Q2', '2025-09-30': '2025Q3', '2025-12-31': '2025Q4',
            '2026-03-31': '2026Q1', '2026-06-30': '2026Q2', '2026-09-30': '2026Q3',
        }
        for p in PERIODS:
            rec = fin[p].get(c)
            if not rec:
                continue
            q = qlabel[p]
            pp = prev_of[p]
            for field, dst in (('rev', d_rev), ('np', d_np), ('dnp', d_dnp)):
                v = rec.get(field)
                if v is None:
                    continue
                pv = fin[pp].get(c, {}).get(field) if pp else 0.0
                dv = _diff(v, pv if pv is not None else 0.0) if pp else v
                dst[q] = dv
        out[c] = {'name': name, 'ind': ind, 'rev': d_rev, 'np': d_np, 'dnp': d_dnp}
    return out, fin, val


def window_value(fin, code, field, window):
    """从累计原值精确计算窗口字段值（元），缺失返回 None。"""
    def g(p):
        r = fin.get(p, {}).get(code)
        return None if r is None else r.get(field)
    if window == 'q3_25':
        return _diff(g('2025-09-30'), g('2025-06-30'))
    if window == 'q3_26':
        return _diff(g('2026-09-30'), g('2026-06-30'))
    if window == 'm9_25':
        return g('2025-09-30')
    if window == 'm9_26':
        return g('2026-09-30')
    if window == 'ttm':
        fy, m9o, m9n = g('2025-12-31'), g('2025-09-30'), g('2026-09-30')
        if fy is None or m9o is None or m9n is None:
            return None
        return fy - m9o + m9n
    raise ValueError(f'unknown window {window}')


def screen_company(s):
    """返回 (是否触发, 触发季度列表, 命中通道集合, 最大营收倍数, 最大单季扣非亿元)。"""
    hit_qs, chans = [], set()
    max_rv_x, max_dnp_yi = 0.0, 0.0
    for q in TTM_QS:
        past = [x for x in ALLQ if x < q]
        rv, dp, np_ = s['rev'].get(q), s['dnp'].get(q), s['np'].get(q)
        if rv is None or dp is None or np_ is None:
            continue
        pdp = [s['dnp'][x] for x in past if x in s['dnp']]
        prv = [s['rev'][x] for x in past if x in s['rev']]
        if len(pdp) < 3 or len(prv) < 3:
            continue
        mrv = statistics.median(prv)
        mdp = statistics.median(pdp)
        mdp_max = max(pdp)
        nr_share = abs(np_ - dp) / max(abs(np_), 1e7)
        rev_x = rv / max(mrv, 2e7)
        max_rv_x = max(max_rv_x, rev_x)
        max_dnp_yi = max(max_dnp_yi, dp / 1e8)
        qa = rev_x >= _PARAMS['A_rev_mult'] and (rv - mrv) >= _PARAMS['A_excess_rev_yuan'] \
            and dp >= _PARAMS['A_min_dnp_yuan'] and nr_share < _PARAMS['A_nr_share']
        qb = dp >= _PARAMS['B_min_dnp_yuan'] and dp / max(rv, 1e7) > _PARAMS['B_dnp_rev_ratio'] \
            and nr_share < _PARAMS['B_nr_share']
        qc = s['ind'] in MED_INDS and dp >= _PARAMS['C_min_dnp_yuan'] \
            and dp - max(mdp, 0) >= _PARAMS['C_jump_yuan'] and dp > mdp_max * _PARAMS['C_vs_max_mult'] \
            and nr_share < _PARAMS['C_nr_share']
        if qa or qb or qc:
            hit_qs.append(q)
            if qa:
                chans.add('A')
            if qb:
                chans.add('B')
            if qc:
                chans.add('C')
    return (bool(hit_qs), hit_qs, sorted(chans), max_rv_x, max_dnp_yi)


def bucket_of(ind, chans):
    if ind in FIN_INDS:
        return '金融地产口径不适用'
    if ind in MED_INDS and ('A' in chans or 'C' in chans):
        return '医药主营突增候选'
    if 'B' in chans:
        return '扣非结构异常候选'
    return '非医药营收突增候选'


def build_screen_rows(series, fin, val):
    rows = []
    for c, s in series.items():
        hit, hit_qs, chans, max_rv_x, max_dnp_yi = screen_company(s)
        if not hit:
            continue
        b = bucket_of(s['ind'], chans)
        ttm_dnp = window_value(fin, c, 'dnp', 'ttm')
        ttm_np = window_value(fin, c, 'np', 'ttm')
        ttm_rev = window_value(fin, c, 'rev', 'ttm')
        mc = val.get(c, {}).get('TOTAL_MARKET_CAP')
        pe_dnp = (mc / ttm_dnp) if (mc and ttm_dnp and ttm_dnp > 0) else None
        rows.append({
            'code': c, 'name': s['name'], 'em_ind': s['ind'], 'bucket': b,
            'channels': '+'.join(chans), 'hit_quarters': '|'.join(hit_qs),
            'mcap_yi': round(mc / 1e8, 2) if mc else '',
            'max_rev_mult': round(max_rv_x, 3),
            'max_q_dnp_yi': round(max_dnp_yi, 2),
            'ttm_rev_yi': round(ttm_rev / 1e8, 4) if ttm_rev is not None else '',
            'ttm_np_yi': round(ttm_np / 1e8, 4) if ttm_np is not None else '',
            'ttm_dnp_yi': round(ttm_dnp / 1e8, 4) if ttm_dnp is not None else '',
            'pe_dnp_ttm_20261225': round(pe_dnp, 2) if pe_dnp is not None else '',
        })
    # 固定排序：先按桶内名称序，再按市值降序，保证字节级可复现
    bucket_order = {'医药主营突增候选': 0, '扣非结构异常候选': 1, '非医药营收突增候选': 2, '金融地产口径不适用': 3}
    rows.sort(key=lambda r: (bucket_order[r['bucket']], -(r['mcap_yi'] if r['mcap_yi'] != '' else 0), r['code']))
    return rows


def main():
    series, fin, val = load_series()
    rows = build_screen_rows(series, fin, val)
    fields = list(rows[0].keys())
    with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    bucket_cnt = Counter(r['bucket'] for r in rows)
    med_bucket = Counter(r['em_ind'] for r in rows if r['bucket'] == '医药主营突增候选')
    summary = {
        'universe_companies': len(series),
        'screened_candidates': len(rows),
        'bucket_counts': dict(sorted(bucket_cnt.items())),
        'med_bucket_by_ind': dict(med_bucket.most_common()),
        'params': _PARAMS,
    }
    OUT_SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
