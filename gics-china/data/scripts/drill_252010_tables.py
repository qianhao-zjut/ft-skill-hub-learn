"""252010（东财"白色家电"10 家）报告的 Markdown 表格生成。"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
IND = '白色家电'
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == IND]
rows.sort(key=lambda x: -x['mcap'])
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))


def pc(a, b):
    if a is None or b is None or b <= 0:
        return None
    return (a / b - 1) * 100


def f(v, suf='%'):
    return '—' if v is None else f'{v:+.{1}f}{suf}'


def y9(x, k):
    return sum((x[k + t] or 0) for t in Q[4:])


def y9b(x, k):
    return sum((x[k + t] or 0) for t in Q[:3])


def nv(n, k):
    s = n.get(k, '') if n else ''
    return None if s in ('', None) else float(s)


out = []
# T1 逐公司
out.append('<!-- W1 -->')
out.append('| 公司 | 总市值(亿) | PE_TTM | PB | 9M26 营收(亿) | 9M26 净利(亿) | 净利同比 | 9M 扣非同比 | 26Q3 单季(亿) | Q3 同比 | Q3 扣非 | ROE(9M) | 毛利率(9M) |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for x in rows:
    v = val.get(x['code'], {})
    n = nr.get(x['name'], {})
    r = roe.get(x['code'], {})
    d26 = sum(nv(n, 'dnp_' + t) or 0 for t in Q[4:])
    d25 = sum(nv(n, 'dnp_' + t) or 0 for t in Q[:3])
    out.append(f"| {x['name']} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | "
               f"{y9(x,'rev_')/1e8:,.0f} | {y9(x,'np_')/1e8:,.1f} | {f(pc(y9(x,'np_'),y9b(x,'np_')))} | "
               f"{f(pc(d26,d25))} | {(x['np_26q3'] or 0)/1e8:,.1f} | {f(pc(x['np_26q3'],x['np_25q3']))} | "
               f"{(nv(n,'dnp_26q3') or 0)/1e8:,.1f} | {r.get('roe',0):.1f}% | {r.get('gm',0):.1f}% |")
out.append('')

# T2 单季序列
out.append('<!-- W2 -->')
out.append('| 公司 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['美的集团', '格力电器', '海尔智家', '海信家电']:
    x = next((y for y in rows if y['name'] == n), None)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{(x['np_'+t] or 0)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

# T3 扣非对照（26Q3 与 9M）
out.append('<!-- W3 -->')
out.append('| 公司 | 26Q3 净利 | 26Q3 扣非 | 非经常性 | Q3 净利同比 | Q3 扣非同比 | 剪刀差 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['美的集团', '格力电器', '海尔智家', '海信家电', 'TCL智家', '惠而浦']:
    x = next((y for y in rows if y['name'] == n), None)
    c = nr.get(n)
    if not x or not c:
        continue
    np3, d3 = nv(c, 'np_26q3'), nv(c, 'dnp_26q3')
    g1, g2 = pc(np3, nv(c, 'np_25q3')), pc(d3, nv(c, 'dnp_25q3'))
    gap = f'{g1-g2:+.1f}pp' if None not in (g1, g2) else '—'
    out.append(f"| {n} | {(np3 or 0)/1e8:,.1f} | {(d3 or 0)/1e8:,.1f} | {((np3 or 0)-(d3 or 0))/1e8:+,.1f} | "
               f"{f(g1)} | {f(g2)} | {gap} |")
out.append('')

# T4 集中度
tot_m = sum(x['mcap'] for x in rows)
tot_np = sum(y9(x, 'np_') for x in rows)
out.append('<!-- W4 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
for k in (1, 3, 5):
    out.append(f"| Top{k} 市值占比 | {sum(x['mcap'] for x in rows[:k])/tot_m*100:.1f}% |")
out.append(f"| Top1 9M 净利占比 | {y9(rows[0],'np_')/tot_np*100:.1f}% |")
out.append(f"| Top3 9M 净利占比 | {sum(y9(x,'np_') for x in rows[:3])/tot_np*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in rows if (x['np_26q3'] or 0)<0)} / {len(rows)} |")
out.append('')

# T5 跨市场
out.append('<!-- W5 -->')
out.append('| 公司 | 市场 | PE_TTM | PB | 总市值 | 股息率(TTM) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: |')
out.append('| 美的集团 | A 股 | 15.1 | 3.22 | 7,160 亿元 | — |')
out.append('| 美的集团 00300 | H 股 | 14.2 | 3.03 | 7,863 亿 HKD | 4.79% |')
out.append('| 海尔智家 | A 股 | 12.6 | 1.76 | 2,162 亿元 | — |')
out.append('| 海尔智家 06690 | H 股 | 10.4 | 1.46 | 2,090 亿 HKD | 4.60% |')
out.append('| 海信家电 | A 股 | 16.5 | 2.09 | 366 亿元 | — |')
out.append('| 海信家电 00921 | H 股 | 10.9 | 1.38 | 281 亿 HKD | 7.20% |')
out.append('| 格力电器 | A 股（无 H） | 8.9 | 1.47 | 2,217 亿元 | — |')
out.append('| 惠而浦 WHR | 美股 | 亏损（−9.7） | 0.37 | 14 亿美元 | 8.51% |')
out.append('')

print('\n'.join(out))
