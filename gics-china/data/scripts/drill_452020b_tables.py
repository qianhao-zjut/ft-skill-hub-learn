"""452020 分部：光学光电子（面板/LED/光学元件）报告的 Markdown 表格生成。

口径：东财"光学光电子"94 家，按主营环节人工分三组（面板与显示器件 / LED 产业链 / 光学元件）。
GICS 未给"面板"单独子行业，本报告作为 452020 技术硬件与存储的分部报告，不编造 8 位码，
CSV 中以 452020-2 标记，**不与首篇 452020 的 182 家相加**。
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == '光学光电子']
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))
FY = json.load(open(os.path.join(RAW, 'fin_q', '2025-12-31.json')))
Q325 = json.load(open(os.path.join(RAW, 'fin_q', '2025-09-30.json')))

PANEL = ['京东方A', '惠科股份', 'TCL科技', '和辉光电', '彩虹股份', '深天马A', '龙腾光电', '维信诺', '华映科技',
         '凯盛科技', '沃格光电', '长信科技', '莱宝高科', '三利谱', '激智科技', '深纺织A', '八亿时空', '翰博高新',
         '隆利科技', '宝明科技', '南极光', '天禄科技', '秋田微', '同兴达', '天山电子', '亚世光电', '骏成科技',
         '纬达光电', '翔腾新材', '日久光电', '长阳科技', '康冠科技', '冠捷科技', '鸿合科技', '宸展光电',
         '实益达', '冠石科技', 'ST合力泰']
LED = ['三安光电', '华灿光电', '乾照光电', '聚灿光电', '聚飞光电', '瑞丰光电', '鸿利智汇', '国星光电', '木林森',
       '利亚德', '洲明科技', '艾比森', '雷曼光电', '奥拓电子', '联建光电', '万润科技', '崧盛股份', '英飞特',
       '光莆股份', '久量股份', '爱克股份', '华体科技', 'ST长方', '*ST宁视', '芯瑞达', '晨丰科技']
OPTICS = ['水晶光电', '蓝特光学', '福晶科技', '永新光学', '腾景科技', '波长光电', '茂莱光学', '东田微', '苏大维格',
          '欧菲光', '联创电子', '五方光电', '中润光学', '福光股份', '凤凰光学', '弘景光电', '伟时电子', '美迪凯',
          '视涯科技', '奥比中光', '频准激光', '光智科技', '森霸传感', '联得装备', '盛洋科技', '经纬辉开',
          '华塑控股', '深华发A', '戈碧迦', '汇创达']
SUB = {}
for n in PANEL:
    SUB[n] = '面板与显示器件'
for n in LED:
    SUB[n] = 'LED 产业链'
for n in OPTICS:
    SUB[n] = '光学元件与模组'

names = {x['name'] for x in rows}
unmapped = sorted(n for n in names if n not in SUB)
extra = sorted(set(SUB) - names)
print(f'# 未分类: {unmapped} | 名单多余: {extra}', file=__import__('sys').stderr)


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


def pe_show(p):
    """PE 超过 150 倍或负值时无解释力，记 —（与板块表"亏损不给 PE"同一原则）。"""
    if p is None or p <= 0 or p > 150:
        return '—'
    return f'{p:.1f}'


def agg(rs):
    return dict(n=len(rs), mcap=sum(x['mcap'] for x in rs),
                np9=sum(s9(x, 'np_') for x in rs), np9b=sum(s9b(x, 'np_') for x in rs),
                q3=sum((x['np_26q3'] or 0) for x in rs), q3b=sum((x['np_25q3'] or 0) for x in rs),
                q2=sum((x['np_26q2'] or 0) for x in rs), rev=sum(s9(x, 'rev_') for x in rs))


out = []
# T1 三组
out.append('<!-- P1 -->')
out.append('| 子环节 | 家数 | 总市值(亿) | 市值占比 | 9M26 营收(亿) | 9M26 净利(亿) | 9M 同比 | 26Q3 单季(亿) | Q3 同比 | Q3 环比 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
tot_m = sum(x['mcap'] for x in rows)
for s in ['面板与显示器件', 'LED 产业链', '光学元件与模组']:
    rs = [x for x in rows if SUB.get(x['name']) == s]
    a = agg(rs)
    out.append(f"| {s} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['mcap']/tot_m*100:.1f}% | {a['rev']/1e8:,.0f} | "
               f"{a['np9']/1e8:,.1f} | {f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {f(pc(a['q3'],a['q3b']))} | "
               f"{f(pc(a['q3'],a['q2']))} | {pe_show(pe_of(rs))} |")
a = agg(rows)
out.append(f"| **合计** | {a['n']} | {a['mcap']/1e8:,.0f} | 100% | {a['rev']/1e8:,.0f} | {a['np9']/1e8:,.1f} | "
           f"{f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {f(pc(a['q3'],a['q3b']))} | {f(pc(a['q3'],a['q2']))} | "
           f"{(pe_of(rows) or float('nan')):.1f} |")
out.append('')

# T2 代表公司
out.append('<!-- P2 -->')
out.append('| 公司 | 子环节 | 总市值(亿) | PE_TTM | 9M营收(亿) | 9M净利(亿) | 净利同比 | 26Q3 单季(亿) | Q3 同比 | Q3 扣非 | ROE(9M) | 毛利率(9M) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
picks = ['京东方A', '惠科股份', 'TCL科技', '深天马A', '维信诺', '和辉光电', '彩虹股份', '龙腾光电',
         '三安光电', '木林森', '利亚德', '艾比森', '国星光电', '水晶光电', '蓝特光学', '福晶科技', '欧菲光',
         '康冠科技', '联创电子', '视涯科技']
by = {x['name']: x for x in rows}
for n in picks:
    x = by.get(n)
    if not x:
        continue
    v = val.get(x['code'], {})
    c = nr.get(n, {})
    r = roe.get(x['code'], {})
    d3 = c.get('dnp_26q3')
    out.append(f"| {n} | {SUB.get(n,'—')} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | {s9(x,'rev_')/1e8:,.0f} | "
               f"{s9(x,'np_')/1e8:,.1f} | {f(pc(s9(x,'np_'),s9b(x,'np_')))} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{f(pc(x['np_26q3'],x['np_25q3']))} | {(float(d3)/1e8 if d3 else 0):,.1f} | {r.get('roe',0):.1f}% | {r.get('gm',0):.1f}% |")
out.append('')

# T3 面板单季序列
out.append('<!-- P3 -->')
out.append('| 面板厂 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['京东方A', 'TCL科技', '惠科股份', '深天马A', '维信诺', '和辉光电', '彩虹股份', '龙腾光电']:
    x = by.get(n)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{(x['np_'+t] or 0)/1e8:,.1f}" for t in Q) + ' |')
rs = [by[n] for n in ['京东方A', 'TCL科技', '惠科股份', '深天马A', '维信诺', '和辉光电', '彩虹股份', '龙腾光电'] if n in by]
out.append('| **8 家面板合计** | ' + ' | '.join(f"{sum((x['np_'+t] or 0) for x in rs)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

# T4 归因
out.append('<!-- P4 -->')
out.append('| 公司 | 子环节 | 25Q3 | 26Q3 | 增量(亿) | 占板块增量比 |')
out.append('| --- | --- | ---: | ---: | ---: | ---: |')
tot_inc = sum((x['np_26q3'] or 0) - (x['np_25q3'] or 0) for x in rows)
inc = [((x['np_26q3'] or 0) - (x['np_25q3'] or 0), x) for x in rows]
for v, x in sorted(inc, key=lambda t: t[0])[:10]:
    out.append(f"| {x['name']} | {SUB.get(x['name'],'—')} | {(x['np_25q3'] or 0)/1e8:,.1f} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{v/1e8:+,.1f} | {v/tot_inc*100:+.1f}% |")
out.append('')

# T5 跨市场
out.append('<!-- P5 -->')
out.append('| 公司 | 市场 | 环节 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
for n, mk, seg_desc in [('京东方A', 'A 股', '面板（LCD/OLED）'), ('惠科股份', 'A 股', '面板（LCD）'),
                        ('TCL科技', 'A 股', '面板（TCL 华星）'), ('水晶光电', 'A 股', '光学元件（AR 光波导）')]:
    x = by.get(n)
    v = val.get(x['code'], {})
    out.append(f"| {n} | {mk} | {seg_desc} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | {x['mcap']/1e8:,.0f} 亿元 |")
out.append('| LG Display | 美股 ADR | 面板（全球 OLED 龙二） | **亏损（−5.9）** | 0.57 | 26 亿美元 |')
out.append('| 康宁 GLW | 美股 | 玻璃基板 | 43.4 | 6.75 | 923 亿美元 |')
out.append('| Universal Display | 美股 | OLED 材料 | 15.4 | 2.05 | 34 亿美元 |')

out.append('')

# T6 集中度
out.append('<!-- P6 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
pan = [x for x in rows if SUB.get(x['name']) == '面板与显示器件']
out.append(f"| 面板 8 家占板块 9M 净利 | {sum(s9(x,'np_') for x in rs)/a['np9']*100:.1f}% |")
out.append(f"| 面板 8 家 26Q3 单季合计 | {sum((x['np_26q3'] or 0) for x in rs)/1e8:+,.1f} 亿元（板块合计 {a['q3']/1e8:+.1f} 亿元） |")
out.append(f"| Top1（京东方）市值占比 | {max(x['mcap'] for x in rows)/tot_m*100:.1f}% |")
out.append(f"| Top3 市值占比 | {sum(sorted((x['mcap'] for x in rows), reverse=True)[:3])/tot_m*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in rows if (x['np_26q3'] or 0)<0)} / {len(rows)} |")
out.append('')

print('\n'.join(out))
