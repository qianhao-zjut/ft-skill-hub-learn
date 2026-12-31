"""低持续性主营收入（扣非内）定量闭集与行业影响构建脚本（纯标准库、零网络、幂等可复现）。

运行：python3 data/scripts/build_low_persistence.py
依赖：同目录 lpr_scan.py（离线 fin_is 差分）与 lpr_events.py（公告核实参数）。

输出：
  data/2025-2026-low-persistence-adjustment-companies.csv   13 家定量标的各窗口还原对照
  data/2025-2026-low-persistence-industry-impact.csv        A 类授权收入对东财行业/板块同比的影响
  data/raw/lpr_build_summary.json                           汇总指标 + 报告全部 Markdown 表格字符串

口径硬规则（与方法论一致）：
- 归母扣非扣减区间 D 由 ded_range() 算：D_lo = pre_lo*own_lo*(1-t_hi)，D_hi = pre_hi*own_hi*(1-t_lo)
  （若 after_tax_direct 非空则直接采用披露税后区间，不假设税率）。规范化后 [min,max]。
- 正常化扣非区间 [N_lo, N_hi] = [orig - D_hi, orig - D_lo]（N_lo <= N_hi 恒成立）。
- PE 只在正常化扣非为正时有意义；N_lo <= 0 时 PE 区间下端记“—(亏损)”。
- 同比区间：N = [N_lo,N_hi]、D = [D_lo,D_hi] 且 D_lo > 0 时，yoy ∈ [N_lo/D_hi - 1, N_hi/D_lo - 1]。
  跨零或分母非正时不硬算百分比（用绝对利润额区间表达）。
- 行业主表只汇总 A 类授权收入事件（in_a_class=True），B 类浮盈/权益法收益绝不混入 A 类收入同比。
"""
import csv
import json
from pathlib import Path

import lpr_scan as ls
import lpr_events as le

DATA_DIR = Path(__file__).resolve().parents[1]
OUT_COMP = DATA_DIR / '2025-2026-low-persistence-adjustment-companies.csv'
OUT_IND = DATA_DIR / '2025-2026-low-persistence-industry-impact.csv'
OUT_SUM = DATA_DIR / 'raw' / 'lpr_build_summary.json'

WINDOWS = ['q3_25', 'q3_26', 'm9_25', 'm9_26', 'ttm']

# 与 nr_agg.py 完全一致的 GICS 35 医疗保健东财行业映射
GICS35_INDS = ['化学制药', '中药Ⅱ', '生物制品', '医疗器械', '医疗服务', '医药商业', '医疗美容']


def ded_range(rec, w):
    """归母扣非扣减金额区间（元，正数表示从扣非中减去）。"""
    if rec.get('after_tax_direct') is not None:
        lo, hi = rec['after_tax_direct'][w]
        return [min(lo, hi), max(lo, hi)]
    plo, phi = rec['pre_map'][w]
    olo, ohi = rec['own']
    tlo, thi = rec['tax']
    a = plo * olo * (1.0 - thi)
    b = phi * ohi * (1.0 - tlo)
    return [min(a, b), max(a, b)]


def rev_ded_range(rec, w):
    """合并营业收入扣减区间（元）。B 类非营收项目为 0。"""
    if not rec['in_a_class']:
        return [0.0, 0.0]
    lo, hi = rec['pre_map'][w]
    return [min(lo, hi), max(lo, hi)]


def sub_interval(orig, d):
    """从原值区间或原值减去扣减区间，返回 [lo, hi]。"""
    return [orig - d[1], orig - d[0]]


def ratio_yoy(n_rng, d_rng):
    """比率同比区间；分母区间需 >0（否则返回 None 表示百分比失真）。"""
    if d_rng[0] <= 0:
        return None
    y1 = n_rng[0] / d_rng[1] - 1.0
    y2 = n_rng[1] / d_rng[0] - 1.0
    return [min(y1, y2), max(y1, y2)]


def fmt_yi(x, nd=2):
    if x is None:
        return '—'
    return f'{x / 1e8:.{nd}f}'


def fmt_range_yi(r, nd=2):
    if r[0] == r[1] or abs(r[1] - r[0]) < 1e6:
        return fmt_yi((r[0] + r[1]) / 2.0, nd)
    return f'{fmt_yi(r[0], nd)}～{fmt_yi(r[1], nd)}'


def fmt_pct(v, nd=1, signed=True):
    if v is None:
        return '—'
    return f'{v * 100:+.{nd}f}%' if signed else f'{v * 100:.{nd}f}%'


def fmt_pct_range(r, nd=1):
    if r is None:
        return '跨零/基期非正'
    if abs(r[0] - r[1]) < 1e-4:
        return fmt_pct((r[0] + r[1]) / 2.0, nd)
    return f'{fmt_pct(r[0], nd)}～{fmt_pct(r[1], nd)}'


def fmt_pe(val_yuan, mcap, profit_lo_hi):
    """正常化 PE 区间展示（市值 mcap、正常化利润 [lo,hi] 元）。"""
    n_lo, n_hi = profit_lo_hi
    if n_hi <= 0:
        return '亏损(PE失效)'
    hi_pe = mcap / n_hi if n_hi > 0 else None  # 注意：利润上限 n_hi 对应最低 PE
    if n_lo <= 0:
        return f'{hi_pe:.1f}～—(下限亏损)'
    lo_pe = mcap / n_hi
    hi_pe2 = mcap / n_lo
    if abs(lo_pe - hi_pe2) < 0.05:
        return f'{lo_pe:.1f}'
    return f'{lo_pe:.1f}～{hi_pe2:.1f}'


def pe_csv_vals(mcap, profit_rng):
    """CSV 数值列：正常化 PE 下界/上界（利润区间对应为正的部分；不存在的端点留空字符串）。"""
    n_lo, n_hi = profit_rng
    pe_low = round(mcap / n_hi, 2) if n_hi > 0 else ''
    pe_high = round(mcap / n_lo, 2) if n_lo > 0 else ''
    return pe_low, pe_high


def company_ind_map(fin, codes):
    return {c: fin['2026-09-30'][c].get('ind') or '' for c in codes}


def main():
    series, fin, val = ls.load_series()
    ev = le.build_events()
    scan_sum = json.loads((DATA_DIR / 'raw' / 'lpr_scan_summary.json').read_text())

    # ---------- 1. 13 家定量公司明细 CSV 与计算字典 ----------
    comp_rows = []
    comp_calc = {}
    for code in le.QUANT_CODES:
        rec = ev[code]
        assert code in fin['2026-09-30'], f'{code} 不在 fin_is 缓存'
        em_ind = company_ind_map(fin, [code])[code]
        mc = val[code]['TOTAL_MARKET_CAP']
        w_orig, w_adj, w_ded, r_ded, r_adj = {}, {}, {}, {}, {}
        for w in WINDOWS:
            dnp = ls.window_value(fin, code, 'dnp', w)
            assert dnp is not None, f'{code} {w} dnp 缺失'
            w_orig[w] = dnp
            d = ded_range(rec, w)
            assert 0 <= d[0] <= d[1], f'{code} {w} 扣减区间非法 {d}'
            w_ded[w] = d
            w_adj[w] = sub_interval(dnp, d)
            rd = rev_ded_range(rec, w)
            r_orig = ls.window_value(fin, code, 'rev', w) or 0.0
            r_adj[w] = sub_interval(r_orig, rd)
            r_ded[w] = rd

        pe_orig_ttm = round(mc / w_orig['ttm'], 2) if w_orig['ttm'] > 0 else ''
        pe_lo, pe_hi = pe_csv_vals(mc, w_adj['ttm'])
        row = {
            'code': code, 'name': rec['name'], 'em_ind': em_ind, 'category': rec['category'],
            'partial': '1' if rec['partial'] else '0',
            'mcap_yi_20261225': round(mc / 1e8, 2),
            'ttm_rev_orig_yi': round((ls.window_value(fin, code, 'rev', 'ttm') or 0) / 1e8, 4),
            'ttm_rev_adj_lo_yi': round(r_adj['ttm'][0] / 1e8, 4),
            'ttm_rev_adj_hi_yi': round(r_adj['ttm'][1] / 1e8, 4),
            'ttm_dnp_orig_yi': round(w_orig['ttm'] / 1e8, 4),
            'ttm_ded_lo_yi': round(w_ded['ttm'][0] / 1e8, 4),
            'ttm_ded_hi_yi': round(w_ded['ttm'][1] / 1e8, 4),
            'ttm_dnp_adj_lo_yi': round(w_adj['ttm'][0] / 1e8, 4),
            'ttm_dnp_adj_hi_yi': round(w_adj['ttm'][1] / 1e8, 4),
            'pe_dnp_ttm_orig': pe_orig_ttm,
            'pe_dnp_ttm_adj_lo': pe_lo, 'pe_dnp_ttm_adj_hi': pe_hi,
            'q3_26_dnp_orig_yi': round(w_orig['q3_26'] / 1e8, 4),
            'q3_26_dnp_adj_lo_yi': round(w_adj['q3_26'][0] / 1e8, 4),
            'q3_26_dnp_adj_hi_yi': round(w_adj['q3_26'][1] / 1e8, 4),
            'q3_25_dnp_orig_yi': round(w_orig['q3_25'] / 1e8, 4),
            'm9_26_dnp_orig_yi': round(w_orig['m9_26'] / 1e8, 4),
            'm9_26_dnp_adj_lo_yi': round(w_adj['m9_26'][0] / 1e8, 4),
            'm9_26_dnp_adj_hi_yi': round(w_adj['m9_26'][1] / 1e8, 4),
            'm9_25_dnp_orig_yi': round(w_orig['m9_25'] / 1e8, 4),
            'source_url': rec['url'], 'source_date': rec['date'],
        }
        comp_rows.append(row)
        comp_calc[code] = {
            'rec': rec, 'em_ind': em_ind, 'mc': mc, 'w_orig': w_orig, 'w_adj': w_adj, 'w_ded': w_ded,
            'r_adj': r_adj, 'r_ded': r_ded, 'pe_orig_ttm': pe_orig_ttm,
        }

    comp_rows.sort(key=lambda r: le.QUANT_CODES.index(r['code']))
    with OUT_COMP.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    # ---------- 2. A 类授权收入对东财行业 / GICS 医疗保健板块的影响 ----------
    a_codes = [c for c in le.QUANT_CODES if ev[c]['in_a_class']]
    all_codes_ind = {}
    for c in fin['2026-09-30']:
        ind = fin['2026-09-30'][c].get('ind') or ''
        all_codes_ind.setdefault(ind, []).append(c)
    all_codes_ind = {k: sorted(v) for k, v in all_codes_ind.items()}

    scopes = [
        ('em_ind', '化学制药', all_codes_ind['化学制药'], [c for c in a_codes if comp_calc[c]['em_ind'] == '化学制药']),
        ('em_ind', '生物制品', all_codes_ind['生物制品'], [c for c in a_codes if comp_calc[c]['em_ind'] == '生物制品']),
        ('gics_sector_proxy', 'GICS医疗保健映射合计(7个东财行业)',
         sorted(set().union(*(set(all_codes_ind.get(i, [])) for i in GICS35_INDS))),
         a_codes),
    ]

    ind_rows = []
    ind_calc = []
    for stype, sname, universe_codes, adj_codes in scopes:
        for metric in ('rev', 'dnp'):
            for pair_label, w_now, w_base in (('26Q3单季', 'q3_26', 'q3_25'), ('9M26累计', 'm9_26', 'm9_25')):
                vals_now = {c: ls.window_value(fin, c, metric, w_now) for c in universe_codes}
                vals_base = {c: ls.window_value(fin, c, metric, w_base) for c in universe_codes}
                valid = [c for c in universe_codes if vals_now[c] is not None and vals_base[c] is not None]
                vals_now_f, vals_base_f = {}, {}
                for c in valid:
                    vn, vb = vals_now[c], vals_base[c]
                    assert vn is not None and vb is not None
                    vals_now_f[c] = float(vn)
                    vals_base_f[c] = float(vb)
                s_now = sum(vals_now_f.values())
                s_base = sum(vals_base_f.values())
                if metric == 'dnp':
                    # 扣减区间按公司在窗口内是 A 类且有扣减的算
                    ded_now = [0.0, 0.0]
                    ded_base = [0.0, 0.0]
                    for c in adj_codes:
                        if c in valid:
                            dn = ded_range(ev[c], w_now)
                            db = ded_range(ev[c], w_base)
                            ded_now[0] += dn[0]; ded_now[1] += dn[1]
                            ded_base[0] += db[0]; ded_base[1] += db[1]
                else:
                    ded_now, ded_base = [0.0, 0.0], [0.0, 0.0]
                    for c in adj_codes:
                        if c in valid:
                            rn = rev_ded_range(ev[c], w_now)
                            rb = rev_ded_range(ev[c], w_base)
                            ded_now[0] += rn[0]; ded_now[1] += rn[1]
                            ded_base[0] += rb[0]; ded_base[1] += rb[1]
                n_rng = [s_now - ded_now[1], s_now - ded_now[0]]
                b_rng = [s_base - ded_base[1], s_base - ded_base[0]]
                yoy_orig = s_now / s_base - 1.0 if s_base > 0 else None
                yoy_adj = ratio_yoy(n_rng, b_rng)
                yoy_adj_mid = ((n_rng[0] + n_rng[1]) / 2) / ((b_rng[0] + b_rng[1]) / 2) - 1.0 if b_rng[0] > 0 else None
                ind_rows.append({
                    'scope_type': stype, 'scope_name': sname, 'metric': metric, 'period_pair': pair_label,
                    'comparable_n': len(valid), 'a_adj_n': len([c for c in adj_codes if c in valid]),
                    'now_orig_yi': round(s_now / 1e8, 2), 'base_orig_yi': round(s_base / 1e8, 2),
                    'now_ded_lo_yi': round(ded_now[0] / 1e8, 2), 'now_ded_hi_yi': round(ded_now[1] / 1e8, 2),
                    'base_ded_lo_yi': round(ded_base[0] / 1e8, 2), 'base_ded_hi_yi': round(ded_base[1] / 1e8, 2),
                    'now_adj_lo_yi': round(n_rng[0] / 1e8, 2), 'now_adj_hi_yi': round(n_rng[1] / 1e8, 2),
                    'base_adj_lo_yi': round(b_rng[0] / 1e8, 2), 'base_adj_hi_yi': round(b_rng[1] / 1e8, 2),
                    'yoy_orig_pct': round(yoy_orig * 100, 2) if yoy_orig is not None else '',
                    'yoy_adj_lo_pct': round(yoy_adj[0] * 100, 2) if yoy_adj else '',
                    'yoy_adj_hi_pct': round(yoy_adj[1] * 100, 2) if yoy_adj else '',
                    'yoy_adj_mid_pct': round(yoy_adj_mid * 100, 2) if yoy_adj_mid is not None else '',
                })
                ind_calc.append(ind_rows[-1])

    with OUT_IND.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(ind_rows[0].keys()))
        w.writeheader()
        w.writerows(ind_rows)

    # ---------- 3. 生成 Markdown 表格 ----------
    tables = {}

    # T1 初筛漏斗与分桶
    bc = scan_sum['bucket_counts']
    total_cand = scan_sum['screened_candidates']
    bdesc = {
        '医药主营突增候选': '医药五类行业且命中营收突增/扣非宽条件，BD 授权最密集送审池',
        '扣非结构异常候选': '单季扣非≥2 亿且扣非/营收>55%、非经常占比小（未达医药主营通道）',
        '非医药营收突增候选': '单季营收较过去中位突增≥2 倍且超额营收≥1.5 亿、扣非为正（含周期、大单与季节）',
        '金融地产口径不适用': '银行/券商/保险/多元金融/地产（自营波动与结转节奏不套本阈值）',
    }
    lines = ['| 互斥初筛桶 | 规则含义 | 公司数 | 占候选池比例 | 本专题处理 |', '| --- | --- | ---: | ---: | --- |']
    deal_map = {
        '医药主营突增候选': '逐家核公告（本表 20 家全部送审，另有宽筛补出的药明康德、海正药业、英科医疗一并核查）',
        '扣非结构异常候选': '逐家拆投资收益/公允价值来源，区分一次性浮盈与持续权益法收益',
        '非医药营收突增候选': '抽检突刺最剧烈的工业/军工/地产/存储代表，划定排除边界',
        '金融地产口径不适用': '整体排除，不套非金融营收/扣非比例阈值',
    }
    for b in ['医药主营突增候选', '扣非结构异常候选', '非医药营收突增候选', '金融地产口径不适用']:
        n = bc[b]
        lines.append(f'| {b} | {bdesc[b]} | {n} | {n/total_cand*100:.1f}% | {deal_map[b]} |')
    lines.append(f'| 合计 | 初筛池外还有 5,390 家未触发阈值（如基数平滑的百济神州靠通道C才入池） | {total_cand} | 100.0% | 全市场 {scan_sum["universe_companies"]} 家离线扫描 |')
    tables['T1'] = '\n'.join(lines)

    # T2 13 家 TTM 正常化估值总表
    lines = [
        '| 代码 | 公司 | 东财行业 | 类型 | 总市值(亿,12/25) | 表观TTM扣非(亿) | TTM扣减区间(亿,税后) | 正常化TTM扣非区间(亿) | 表观扣非PE | 正常化扣非PE | 备注 |',
        '| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |',
    ]
    short_cat = {le.CAT_A1: 'A1 授权', le.CAT_A2: 'A2 履约许可', 'B1_指定为经常性的金融资产浮盈': 'B1 股权浮盈',
                 'B3_生物资产公允价值重估(税后直扣)': 'B3 猴浮盈'}
    for code in le.QUANT_CODES:
        cc = comp_calc[code]
        rec = cc['rec']
        mc = cc['mc']
        pe_s = f"{cc['pe_orig_ttm']:.1f}" if cc['pe_orig_ttm'] != '' else '亏损'
        note_s = ('只扣已核实季度(保守)' if rec['partial'] else '全额归属当期已核实项')
        if code == '600276':
            note_s = '纯药品主业极限口径'
        lines.append(
            f"| {code} | {rec['name']} | {cc['em_ind']} | {short_cat[rec['category']]} | {mc/1e8:.0f} | "
            f"{cc['w_orig']['ttm']/1e8:.2f} | {fmt_range_yi(cc['w_ded']['ttm'])} | {fmt_range_yi(cc['w_adj']['ttm'])} | "
            f"{pe_s} | {fmt_pe(None, mc, cc['w_adj']['ttm'])} | {note_s} |"
        )
    tables['T2'] = '\n'.join(lines)

    # T3 公司窗口还原（Q3 单季与 9M 累计）
    lines = [
        '| 公司 | 26Q3原扣非 | 26Q3扣减区间 | 26Q3调整后区间 | 25Q3原扣非(参考) | 9M26原扣非 | 9M26调整后区间 | 9M25原扣非 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for code in le.QUANT_CODES:
        cc = comp_calc[code]
        o = cc['w_orig']
        a = cc['w_adj']
        d = cc['w_ded']
        lines.append(
            f"| {cc['rec']['name']} | {o['q3_26']/1e8:.2f} | {fmt_range_yi(d['q3_26'])} | {fmt_range_yi(a['q3_26'])} | "
            f"{o['q3_25']/1e8:.2f} | {o['m9_26']/1e8:.2f} | {fmt_range_yi(a['m9_26'])} | {o['m9_25']/1e8:.2f} |"
        )
    tables['T3'] = '\n'.join(lines)

    # T4 A 类 11 家 Q3 单季主营收入还原（合并营收口径）
    lines = [
        '| 公司 | 25Q3原营收 | 25Q3授权扣减区间 | 25Q3剔后营收区间 | 26Q3原营收 | 26Q3授权扣减区间 | 26Q3剔后营收区间 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for code in a_codes:
        cc = comp_calc[code]
        ro25 = ls.window_value(fin, code, 'rev', 'q3_25') or 0.0
        ro26 = ls.window_value(fin, code, 'rev', 'q3_26') or 0.0
        lines.append(
            f"| {cc['rec']['name']} | {ro25/1e8:.2f} | {fmt_range_yi(cc['r_ded']['q3_25'])} | {fmt_range_yi(cc['r_adj']['q3_25'])} | "
            f"{ro26/1e8:.2f} | {fmt_range_yi(cc['r_ded']['q3_26'])} | {fmt_range_yi(cc['r_adj']['q3_26'])} |"
        )
    tables['T_rev_q3'] = '\n'.join(lines)

    # T5 行业同比影响表（按指标与窗口分两小节行展开）
    lines = [
        '| 范围 | 指标 | 窗口 | 可比公司数 | 本期原值(亿) | 基期原值(亿) | 原口径同比 | 剔除后本期区间(亿) | 剔除后基期区间(亿) | A类闭集同比区间(中值) |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for r in ind_rows:
        sname_short = r['scope_name'].replace('GICS医疗保健映射合计(7个东财行业)', 'GICS医疗保健映射合计')
        mname = '营业收入' if r['metric'] == 'rev' else '扣非归母'
        lines.append(
            f"| {sname_short} | {mname} | {r['period_pair']} | {r['comparable_n']} | {r['now_orig_yi']:.2f} | {r['base_orig_yi']:.2f} | "
            f"{fmt_pct(r['yoy_orig_pct']/100, 1)} | {r['now_adj_lo_yi']:.2f}～{r['now_adj_hi_yi']:.2f} | "
            f"{r['base_adj_lo_yi']:.2f}～{r['base_adj_hi_yi']:.2f} | "
            f"{fmt_pct_range([r['yoy_adj_lo_pct']/100, r['yoy_adj_hi_pct']/100] if r['yoy_adj_lo_pct'] != '' else None, 1)}"
            f"（{fmt_pct(r['yoy_adj_mid_pct']/100, 1) if r['yoy_adj_mid_pct'] != '' else '—'}） |"
        )
    tables['T5'] = '\n'.join(lines)

    # T6 逐家核查非闭集名单
    lines = ['| 公司/代码 | 归类标签 | 公告核查到的核心事实 | 处理结论（为何不直接进定量闭集） |', '| --- | --- | --- | --- |']
    for r in le.REVIEW_OTHER:
        lines.append(f"| {r['name']}({r['code']}) | {r['tag']} | {r['fact']} | {r['why_not_quant']} |")
    tables['T6'] = '\n'.join(lines)

    # 总账统计（脚本计算，不手数）
    totals = {}
    for label, codes_sub in (('A类11家合计', a_codes), ('B类2家(浮盈还原)合计', [c for c in le.QUANT_CODES if not ev[c]['in_a_class']]), ('全部13家合计', list(le.QUANT_CODES))):
        t_orig = sum(comp_calc[c]['w_orig']['ttm'] for c in codes_sub)
        t_adj_lo = sum(comp_calc[c]['w_adj']['ttm'][0] for c in codes_sub)
        t_adj_hi = sum(comp_calc[c]['w_adj']['ttm'][1] for c in codes_sub)
        d_tot = [sum(comp_calc[c]['w_ded']['ttm'][0] for c in codes_sub), sum(comp_calc[c]['w_ded']['ttm'][1] for c in codes_sub)]
        mc_tot = sum(comp_calc[c]['mc'] for c in codes_sub)
        totals[label] = {
            'n': len(codes_sub), 'ttm_orig_yi': round(t_orig / 1e8, 2),
            'ded_lo_yi': round(d_tot[0] / 1e8, 2), 'ded_hi_yi': round(d_tot[1] / 1e8, 2),
            'ttm_adj_lo_yi': round(t_adj_lo / 1e8, 2), 'ttm_adj_hi_yi': round(t_adj_hi / 1e8, 2),
            'mcap_yi': round(mc_tot / 1e8, 2),
            'pe_orig': round(mc_tot / t_orig, 2) if t_orig > 0 else None,
            'pe_adj_lo': round(mc_tot / t_adj_hi, 2) if t_adj_hi > 0 else None,
            'pe_adj_hi': round(mc_tot / t_adj_lo, 2) if t_adj_lo > 0 else None,
        }
    totals['n_ttm_pos_orig'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_orig']['ttm'] > 0)
    totals['n_ttm_hi_pos_adj'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_adj']['ttm'][1] > 0)
    totals['n_ttm_entirely_neg_adj'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_adj']['ttm'][1] <= 0)
    totals['n_ttm_cross_zero'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_adj']['ttm'][0] <= 0 < comp_calc[c]['w_adj']['ttm'][1])
    totals['n_ttm_lo_pos_adj'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_adj']['ttm'][0] > 0)
    assert totals['n_ttm_entirely_neg_adj'] + totals['n_ttm_cross_zero'] + totals['n_ttm_lo_pos_adj'] == len(le.QUANT_CODES)
    totals['n_m9_hi_pos_adj'] = sum(1 for c in le.QUANT_CODES if comp_calc[c]['w_adj']['m9_26'][1] > 0)

    # T7 13 家披露锚点与来源明细（供报告证据章节与 verify 逐字核对）
    lines = ['| 公司 | 披露日期 | 参数（归属/税率或直扣） | 官方/财报披露原文或精确表值 | 来源链接 |', '| --- | --- | --- | --- | --- |']
    for code in le.QUANT_CODES:
        rec = ev[code]
        if rec.get('after_tax_direct') is not None:
            p_s = '直接扣披露税后净收益（不假设税率）'
        else:
            o_s = f'{rec["own"][0]*100:.0f}%' if rec['own'][0] == rec['own'][1] else f'{rec["own"][0]*100:.0f}%–{rec["own"][1]*100:.0f}%'
            p_s = f'归属 {o_s}；边际税率区间 {rec["tax"][0]*100:.0f}%–{rec["tax"][1]*100:.0f}%'
        links = f'[原文]({rec["url"]})' + (f' [补充]({rec["url2"]})' if rec['url2'] else '')
        q = rec['quote'].replace('|', '/')
        lines.append(f'| {rec["name"]}({code}) | {rec["date"]} | {p_s} | {q} | {links} |')
    tables['T7_evidence'] = '\n'.join(lines)

    # T_mech 五种机制正反对照（上峰材料用 nr_agg CSV 精确原值换算亿元）
    nr_csv = list(csv.DictReader((DATA_DIR / '2025-2026-a-share-single-quarter-nonrecurring.csv').open(encoding='utf-8')))
    shangfeng = next(r for r in nr_csv if r['code'] == '000672')
    sf_np = float(shangfeng['np_26q3']) / 1e8
    sf_dnp = float(shangfeng['dnp_26q3']) / 1e8
    sf_nr = float(shangfeng['nr_26q3']) / 1e8
    totals['shangfeng'] = {'np_yi': round(sf_np, 4), 'dnp_yi': round(sf_dnp, 6), 'nr_yi': round(sf_nr, 4)}
    lines = [
        '| 机制类型 | 代表公司（26Q3 或窗口期） | 归母/扣非表现 | 非经常性损益 | 是否留在扣非内 | 本专题处理 |',
        '| --- | --- | --- | --- | --- | --- |',
        f"| 对照0：已被扣非剔除的处置/非经常项 | 上峰材料(000672) 26Q3 | 归母 {sf_np:.2f} 亿、**扣非仅 {sf_dnp*1e4:.1f} 万元** | +{sf_nr:.2f} 亿元 | **否**（已剔 99.97%） | 排除主榜，勘误 README 待办示例 |",
        f"| A1：License-out 首付款/里程碑一次性确认 | 迪哲医药(688192) 26Q3 | 归母 38.49 亿、**扣非 38.43 亿** | 仅 +0.06 亿 | **是** | 进定量闭集（当期与 TTM 窗口） |",
        "| A2：BD 首付款按履约进度分期确认 | 恒瑞医药(600276) 26Q3 | Q3 扣非 25.14 亿、TTM 扣非 80.67 亿 | 非经常为负(−0.56 亿) | **是**（Q3 许可确认约 13.59 亿） | 进 A2 闭集，给纯药品极限口径解读 |",
        "| B1：公司主动将公允价值/投资收益指定为经常性 | 九安医疗(002432) 9M26 | 9M 扣非 51.09 亿（营收仅 8.06 亿） | 公允价值仅 0.85 亿进非经常，约 62.06 亿留扣非 | **是** | 进 B 类利润还原（单列，不混 A 类收入同比） |",
        "| B2：联营企业权益法投资收益 | 吉林敖东(000623) TTM | TTM 扣非 31.93 亿 > TTM 营收 22.38 亿 | 非经常为负(−2.00 亿) | **是**（H1 广发投资收益 21.73 亿） | 单列提示非并表与股市 beta，不当一次性洗掉 |",
        "| 周期对照：真实产品涨价景气 | 存储/丁腈手套链（兆易、长鑫、英科等） | 单季营收与扣非多季同步放量 | 非经常占比小 | 是 | 证伪排除，不按一次性剔除 |",
    ]
    tables['T_mech'] = '\n'.join(lines)

    summary = {
        'screen_summary': scan_sum,
        'quant_n': len(le.QUANT_CODES),
        'a_class_n': len(a_codes),
        'b_class_n': len(le.QUANT_CODES) - len(a_codes),
        'review_other_n': len(le.REVIEW_OTHER),
        'companies_csv': OUT_COMP.name,
        'industry_csv': OUT_IND.name,
        'totals': totals,
        'tables': tables,
    }
    OUT_SUM.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'OK build: 13家公司CSV -> {OUT_COMP.name} ({len(comp_rows)}行)')
    print(f'OK build: 行业影响CSV -> {OUT_IND.name} ({len(ind_rows)}行)')
    print(f'OK build: 定量 {len(comp_rows)} 家（A类 {len(a_codes)} / B类 {len(le.QUANT_CODES)-len(a_codes)}），非闭集核查名单 {len(le.REVIEW_OTHER)} 条')


if __name__ == '__main__':
    main()
