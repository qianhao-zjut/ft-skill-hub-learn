"""生成一次性损益扫描（扣非口径）的 Markdown 表格，供 market-overview-quarterly.md 第 11 节引用。

数据：raw/nr_scan.json（nr_agg.py 产出）+ 逐公司 CSV。
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
D = json.load(open(os.path.join(RAW, 'nr_scan.json')))
secs, inds = D['sectors'], D['industries']
comp = list(csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv'))))


def v(c, k):
    s = c.get(k, '')
    return None if s in ('', None) else float(s)


def pc(a, b):
    return (a / b - 1) * 100 if (a is not None and b not in (None, 0) and b > 0) else None


def fmt(x, d=1, sign=True):
    return '—' if x is None else (f'{x:+.{d}f}%' if sign else f'{x:.{d}f}%')


out = []
# T1 板块 26Q3
out.append('<!-- N1 -->')
out.append('| 板块 | 26Q3 净利 | 26Q3 扣非净利 | 非经常性 | 占净利 | 净利同比 | 扣非同比 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for a in secs:
    np3, d3, nr3 = a['np_26q3'] / 1e8, a['dnp_26q3'] / 1e8, a['nr_26q3'] / 1e8
    out.append(f"| {a['sector_cn']} | {np3:,.0f} | {d3:,.0f} | {nr3:+,.0f} | "
               f"{(nr3/np3*100 if np3 else float('nan')):.1f}% | {fmt(pc(a['np_26q3'], a['np_25q3']))} | "
               f"{fmt(pc(a['dnp_26q3'], a['dnp_25q3']))} |")
out.append('')

# T2 板块 9M 累计
out.append('<!-- N2 -->')
out.append('| 板块 | 9M26 净利 | 9M26 扣非 | 9M 非经常性 | 9M 净利同比 | 9M 扣非同比 | 偏离 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
tot = dict(np26=0, np25=0, d26=0, d25=0, nr=0)
for a in secs:
    n26 = a['np_26q1'] + a['np_26q2'] + a['np_26q3']
    n25 = a['np_25q1'] + a['np_25q2'] + a['np_25q3']
    d26 = a['dnp_26q1'] + a['dnp_26q2'] + a['dnp_26q3']
    d25 = a['dnp_25q1'] + a['dnp_25q2'] + a['dnp_25q3']
    for k, val in (('np26', n26), ('np25', n25), ('d26', d26), ('d25', d25), ('nr', n26 - d26)):
        tot[k] += val
    g1, g2 = pc(n26, n25), pc(d26, d25)
    out.append(f"| {a['sector_cn']} | {n26/1e8:,.0f} | {d26/1e8:,.0f} | {(n26-d26)/1e8:+,.0f} | {fmt(g1)} | {fmt(g2)} | "
               f"{(f'{g1-g2:+.1f}pp' if None not in (g1, g2) else '—')} |")
g1, g2 = pc(tot['np26'], tot['np25']), pc(tot['d26'], tot['d25'])
out.append(f"| **全市场** | {tot['np26']/1e8:,.0f} | {tot['d26']/1e8:,.0f} | {tot['nr']/1e8:+,.0f} | "
           f"{fmt(g1)} | {fmt(g2)} | {g1-g2:+.1f}pp |")
out.append('')

# T3 公司 Top/Bottom
out.append('<!-- N3 -->')
out.append('| 方向 | 公司 | 东财子行业 | 26Q3 净利 | 26Q3 扣非 | 非经常性 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
cand = [c for c in comp if v(c, 'nr_26q3') is not None and v(c, 'mcap') > 2e9]
for title, key in (('非经常性收益最大（前 8）', lambda c: -v(c, 'nr_26q3')),
                   ('非经常性损失最大（前 8）', lambda c: v(c, 'nr_26q3'))):
    out.append(f'| **{title}** | | | | | |')
    for c in sorted(cand, key=key)[:8]:
        out.append(f"| | {c['name']} | {c['ind']} | {v(c,'np_26q3')/1e8:,.1f} | {v(c,'dnp_26q3')/1e8:,.1f} | "
                   f"{v(c,'nr_26q3')/1e8:+,.1f} |")
out.append('')

# T4 行业偏离榜（累计）
rows = []
for a in inds:
    if a['n'] < 10:
        continue
    n26 = a['np_26q1'] + a['np_26q2'] + a['np_26q3']
    n25 = a['np_25q1'] + a['np_25q2'] + a['np_25q3']
    d26 = a['dnp_26q1'] + a['dnp_26q2'] + a['dnp_26q3']
    d25 = a['dnp_25q1'] + a['dnp_25q2'] + a['dnp_25q3']
    g1, g2 = pc(n26, n25), pc(d26, d25)
    if None in (g1, g2):
        continue
    rows.append((a['industry_cn'], a['sector_cn'], a['n'], n26 / 1e8, d26 / 1e8, g1, g2, g1 - g2))
out.append('<!-- N4 -->')
out.append('| 方向 | 东财子行业 | 板块 | 家数 | 9M 净利 | 9M 扣非 | 净利同比 | 扣非同比 | 偏离 |')
out.append('| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for title, lst in (('净利增速被美化（偏离 > 0，前 8）', sorted(rows, key=lambda r: -r[7])[:8]),
                   ('净利增速被拖累（偏离 < 0，前 8）', sorted(rows, key=lambda r: r[7])[:8])):
    out.append(f'| **{title}** | | | | | | | | |')
    for r in lst:
        out.append(f"| | {r[0]} | {r[1]} | {r[2]} | {r[3]:,.0f} | {r[4]:,.0f} | {r[5]:+.1f}% | {r[6]:+.1f}% | {r[7]:+.1f}pp |")
out.append('')

# T5 关键子行业/行业组 26Q3
CXO = ('药明康德,康龙化成,凯莱英,博腾股份,九洲药业,昭衍新药,美迪西,皓元医药,药石科技,诺泰生物,博瑞医药,奥翔药业,'
       '诚达药业,百诚医药,诺思格,普蕊斯,药康生物,南模生物,阿拉丁,泰坦科技,百普赛斯,义翘神州,诺禾致源,奥浦迈,'
       '近岸蛋白,优宁维,洁特生物,莱伯泰科,聚光科技,东富龙,楚天科技').split(',')
by_name = {c['name']: c for c in comp}


def grp(names):
    rs = [by_name[n] for n in names if n in by_name]
    o = {k: sum(v(c, k) or 0 for c in rs) for k in ('np_25q3', 'dnp_25q3', 'np_26q3', 'dnp_26q3')}
    return o, len(rs)


out.append('<!-- N5 -->')
out.append('| 行业组 | 家数 | 25Q3 净利 | 25Q3 扣非 | 26Q3 净利 | 26Q3 扣非 | 净利同比 | 扣非同比 | 偏离 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
groups = [('CXO 人工清单', CXO)] + [(k, [c['name'] for c in comp if c['ind'] == k]) for k in
                                   ('白色家电', '乘用车', '医疗器械', '医疗服务', '水泥', '软件开发', '半导体')]
for name, names in groups:
    o, n = grp(names)
    g1, g2 = pc(o['np_26q3'], o['np_25q3']), pc(o['dnp_26q3'], o['dnp_25q3'])
    out.append(f"| {name} | {n} | {o['np_25q3']/1e8:,.0f} | {o['dnp_25q3']/1e8:,.0f} | {o['np_26q3']/1e8:,.0f} | "
               f"{o['dnp_26q3']/1e8:,.0f} | {fmt(g1)} | {fmt(g2)} | "
               f"{(f'{g1-g2:+.1f}pp' if None not in (g1, g2) else '—')} |")
out.append('')

print('\n'.join(out))
