"""203030 海运（东财"航运港口"36 家）报告的 Markdown 表格生成。"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == '航运港口']
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))
FY = json.load(open(os.path.join(RAW, 'fin_q', '2025-12-31.json')))
Q325 = json.load(open(os.path.join(RAW, 'fin_q', '2025-09-30.json')))

G = {
    '集运': ['中远海控', '中谷物流', '安通控股', '锦江航运', '宁波远洋'],
    '油运与化工品航运': ['招商轮船', '中远海能', '招商南油', '兴通股份', '盛航股份'],
    '干散/客滚/其他航运': ['中远海特', '海通发展', '国航远洋', '宁波海运', '海峡股份', '渤海轮渡', '凤凰航运'],
    '港口': ['上港集团', '宁波港', '青岛港', '招商港口', '辽港股份', '唐山港', '盐田港', '广州港', '北部湾港',
           '秦港股份', '厦门港务', '天津港', '日照港', '连云港', '重庆港', '珠海港', '南京港'],
    '航运金融与其他': ['中远海发', '海航科技'],
}
SUB = {n: k for k, v in G.items() for n in v}
names = {x['name'] for x in rows}
print(f'# 未分类 {sorted(names-set(SUB))} | 多余 {sorted(set(SUB)-names)}', file=sys.stderr)


def s9(x, k):
    return sum((x[k + t] or 0) for t in Q[4:])


def s9b(x, k):
    return sum((x[k + t] or 0) for t in Q[:3])


def pc(a, b):
    if a is None or b in (None, 0) or b <= 0:
        return None
    return (a / b - 1) * 100


def f(v, suf='%'):
    return '—' if v is None else f'{v:+.{1}f}{suf}'


def ttm_of(x):
    a = sum((x['np_' + t] or 0) for t in Q[4:])
    fy = (FY.get(x['code']) or {}).get('np')
    q3 = (Q325.get(x['code']) or {}).get('np')
    return None if None in (fy, q3) else a + fy - q3


def pe_of(rs):
    m = sum(x['mcap'] for x in rs)
    t = sum(v for v in (ttm_of(x) for x in rs) if v is not None)
    return m / t if t > 0 else None


def agg(rs):
    return dict(n=len(rs), mcap=sum(x['mcap'] for x in rs),
                np9=sum(s9(x, 'np_') for x in rs), np9b=sum(s9b(x, 'np_') for x in rs),
                q3=sum((x['np_26q3'] or 0) for x in rs), q3b=sum((x['np_25q3'] or 0) for x in rs),
                q2=sum((x['np_26q2'] or 0) for x in rs), rev=sum(s9(x, 'rev_') for x in rs))


out = []
tot_m = sum(x['mcap'] for x in rows)
a_all = agg(rows)
out.append('<!-- M1 -->')
out.append('| 环节 | 家数 | 总市值(亿) | 市值占比 | 9M26 营收(亿) | 9M26 净利(亿) | 9M 同比 | 26Q3 单季(亿) | 25Q3 | Q3 同比 | Q3 环比 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for g in G:
    rs = [x for x in rows if SUB.get(x['name']) == g]
    if not rs:
        continue
    a = agg(rs)
    out.append(f"| {g} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['mcap']/tot_m*100:.1f}% | {a['rev']/1e8:,.0f} | "
               f"{a['np9']/1e8:,.1f} | {f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {a['q3b']/1e8:,.1f} | "
               f"{f(pc(a['q3'],a['q3b']))} | {f(pc(a['q3'],a['q2']))} | {(pe_of(rs) or float('nan')):.1f} |")
out.append(f"| **合计** | {a_all['n']} | {a_all['mcap']/1e8:,.0f} | 100% | {a_all['rev']/1e8:,.0f} | {a_all['np9']/1e8:,.1f} | "
           f"{f(pc(a_all['np9'],a_all['np9b']))} | {a_all['q3']/1e8:,.1f} | {a_all['q3b']/1e8:,.1f} | "
           f"{f(pc(a_all['q3'],a_all['q3b']))} | {f(pc(a_all['q3'],a_all['q2']))} | {(pe_of(rows) or float('nan')):.1f} |")
out.append('')

out.append('<!-- M2 -->')
out.append('| 公司 | 环节 | 总市值(亿) | PE_TTM | 9M营收(亿) | 9M净利(亿) | 净利同比 | 26Q3 单季(亿) | 25Q3 | Q3 同比 | Q3 扣非 | ROE(9M) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['中远海控', '招商轮船', '中远海能', '上港集团', '宁波港', '青岛港', '招商港口', '中远海特', '中谷物流',
          '招商南油', '唐山港', '日照港']:
    x = next((y for y in rows if y['name'] == n), None)
    if not x:
        continue
    v = val.get(x['code'], {})
    c = nr.get(n, {})
    r = roe.get(x['code'], {})
    d3 = c.get('dnp_26q3')
    out.append(f"| {n} | {SUB.get(n,'—')} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | {s9(x,'rev_')/1e8:,.0f} | "
               f"{s9(x,'np_')/1e8:,.1f} | {f(pc(s9(x,'np_'),s9b(x,'np_')))} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{(x['np_25q3'] or 0)/1e8:,.1f} | {f(pc(x['np_26q3'],x['np_25q3']))} | "
               f"{(float(d3)/1e8 if d3 else 0):,.1f} | {r.get('roe',0):.1f}% |")
out.append('')

out.append('<!-- M3 -->')
out.append('| 公司 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['中远海控', '招商轮船', '中远海能', '上港集团', '宁波港', '中远海特']:
    x = next((y for y in rows if y['name'] == n), None)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{(x['np_'+t] or 0)/1e8:,.1f}" for t in Q) + ' |')
out.append(f"| **36 家合计** | " + ' | '.join(f"{sum((x['np_'+t] or 0) for x in rows)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

out.append('<!-- M4 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
out.append(f"| 中远海控占 26Q3 板块净利 | {max((x['np_26q3'] or 0) for x in rows)/a_all['q3']*100:.1f}% |")
out.append(f"| Top3 市值占比 | {sum(sorted((x['mcap'] for x in rows), reverse=True)[:3])/tot_m*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in rows if (x['np_26q3'] or 0)<0)} / {len(rows)} |")
out.append(f"| 26Q3 单季同比下滑家数 | {sum(1 for x in rows if (x['np_25q3'] or 0)>0 and (x['np_26q3'] or 0)<x['np_25q3'])} / {len(rows)} |")
out.append('')

out.append('<!-- M5 -->')
out.append('| 公司 | 市场 | 环节 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
for n in ['中远海控', '招商轮船', '上港集团']:
    x = next(y for y in rows if y['name'] == n)
    v = val.get(x['code'], {})
    out.append(f"| {n} | A 股 | {SUB.get(n,'—')} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | {x['mcap']/1e8:,.0f} 亿元 |")
out.append('| 中远海控 01919 | H 股 | 集运 | 7.1 | 1.00 | 2,831 亿 HKD |')
out.append('| 东方海外国际 00316 | H 股 | 集运 | 10.0 | 0.92 | 1,005 亿 HKD |')
out.append('| 海丰国际 01308 | H 股 | 亚洲区内集运 | 12.1 | 5.43 | 1,207 亿 HKD |')
out.append('| Frontline FRO | 美股 | VLCC 油运 | 5.5 | 3.76 | 114 亿美元 |')
out.append('| DHT Holdings | 美股 | VLCC 油运 | 5.5 | 3.03 | 43 亿美元 |')
out.append('| 以星航运 ZIM | 美股 | 集运 | 4.8 | 0.85 | 40 亿美元 |')
out.append('| Matson MATX | 美股 | 美线集运 | 11.3 | 2.00 | 59 亿美元 |')
out.append('')

print('\n'.join(out))
