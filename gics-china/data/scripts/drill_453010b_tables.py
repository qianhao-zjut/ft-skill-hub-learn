"""453010 分部：光伏设备（71 家）报告的 Markdown 表格生成。

口径：东财"光伏设备"71 家，按产业链环节人工分 6 组。
GICS 映射按仓库既有口径：光伏设备 → 45 信息技术 / 45301010（与 GICS 把光伏制造设备归 20104020
存在分歧，见 methodology.md 已知偏差第 3 条）。本报告为 453010 的分部报告，CSV 用 453010-2 标记，
不与半导体主篇相加。
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == '光伏设备']
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))
FY = json.load(open(os.path.join(RAW, 'fin_q', '2025-12-31.json')))
Q325 = json.load(open(os.path.join(RAW, 'fin_q', '2025-09-30.json')))

G = {
    '逆变器与储能': ['阳光电源', '德业股份', '锦浪科技', '上能电气', '固德威', '首航新能', '禾迈股份', '正泰电源',
                '艾罗能源', '昱能科技'],
    '硅料与硅片': ['隆基绿能', '通威股份', '大全能源', 'TCL中环', '弘元绿能', '双良节能', '华民股份', 'ST沐邦'],
    '电池与组件': ['晶科能源', '阿特斯', '爱旭股份', '天合光能', '晶澳科技', '钧达股份', '协鑫集成', '东方日升',
               '中来股份', '金刚光伏', '琏升科技', '海泰新能', 'ST国晟', '*ST亿晶', '蓝丰生化', '*ST泉为'],
    '辅材与支架': ['福斯特', '联泓新科', '福莱特', '聚和材料', '苏州固锝', '帝科股份', '安彩高科', '通灵股份',
               '赛伍技术', '亚玛顿', '凯盛新能', '永臻股份', '海优新材', '欧晶科技', '宇邦新材', '明冠新材',
               '快可电子', '泽润新能', '同享科技', '中信博', '清源股份', '贝特利'],
    '设备': ['晶盛机电', '迈为股份', '帝尔激光', '捷佳伟创', '拉普拉斯', '奥特维', '高测股份', '连城数控',
           '金辰股份', '时创能源', 'ST京机'],
    '其他（磁材/检测等）': ['横店东磁', '易成新能', '酉立智能', '欧普泰'],
}
SUB = {n: k for k, v in G.items() for n in v}
names = {x['name'] for x in rows}
unmapped = sorted(names - set(SUB))
extra = sorted(set(SUB) - names)
print(f'# 未分类 {len(unmapped)}: {unmapped}\n# 名单多余 {len(extra)}: {extra}', file=sys.stderr)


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


def pe_show(rs):
    m = sum(x['mcap'] for x in rs)
    t = sum(v for v in (ttm_of(x) for x in rs) if v is not None)
    if t <= 0:
        return '亏损'
    p = m / t
    return '—' if p > 150 else f'{p:.1f}'


def agg(rs):
    return dict(n=len(rs), mcap=sum(x['mcap'] for x in rs),
                np9=sum(s9(x, 'np_') for x in rs), np9b=sum(s9b(x, 'np_') for x in rs),
                q3=sum((x['np_26q3'] or 0) for x in rs), q3b=sum((x['np_25q3'] or 0) for x in rs),
                q2=sum((x['np_26q2'] or 0) for x in rs), rev=sum(s9(x, 'rev_') for x in rs))


out = []
tot_m = sum(x['mcap'] for x in rows)
a_all = agg(rows)
# T1 六组
out.append('<!-- S1 -->')
out.append('| 环节 | 家数 | 总市值(亿) | 市值占比 | 9M26 营收(亿) | 9M26 净利(亿) | 26Q3 单季(亿) | 25Q3 单季(亿) | Q3 环比 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for g in G:
    rs = [x for x in rows if SUB.get(x['name']) == g]
    if not rs:
        continue
    a = agg(rs)
    out.append(f"| {g} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['mcap']/tot_m*100:.1f}% | {a['rev']/1e8:,.0f} | "
               f"{a['np9']/1e8:,.1f} | {a['q3']/1e8:,.1f} | {a['q3b']/1e8:,.1f} | {f(pc(a['q3'],a['q2']))} | {pe_show(rs)} |")
out.append(f"| **合计** | {a_all['n']} | {a_all['mcap']/1e8:,.0f} | 100% | {a_all['rev']/1e8:,.0f} | {a_all['np9']/1e8:,.1f} | "
           f"{a_all['q3']/1e8:,.1f} | {a_all['q3b']/1e8:,.1f} | {f(pc(a_all['q3'],a_all['q2']))} | 亏损 |")
out.append('')

# T2 代表公司
out.append('<!-- S2 -->')
out.append('| 公司 | 环节 | 总市值(亿) | PE_TTM | 9M营收(亿) | 9M净利(亿) | 26Q3 单季(亿) | 25Q3 | 26Q2 | Q3 扣非 | 毛利率(9M) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
picks = ['阳光电源', '德业股份', '隆基绿能', '通威股份', '晶科能源', '大全能源', 'TCL中环', '天合光能', '晶澳科技',
         '阿特斯', '爱旭股份', '福斯特', '福莱特', '晶盛机电', '迈为股份', '捷佳伟创', '锦浪科技', '横店东磁']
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
               f"{s9(x,'np_')/1e8:,.1f} | {(x['np_26q3'] or 0)/1e8:,.1f} | {(x['np_25q3'] or 0)/1e8:,.1f} | "
               f"{(x['np_26q2'] or 0)/1e8:,.1f} | {(float(d3)/1e8 if d3 else 0):,.1f} | {r.get('gm',0):.1f}% |")
out.append('')

# T3 单季序列
out.append('<!-- S3 -->')
out.append('| 公司 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['阳光电源', '德业股份', '通威股份', '隆基绿能', 'TCL中环', '晶科能源', '天合光能', '晶澳科技']:
    x = by.get(n)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{(x['np_'+t] or 0)/1e8:,.1f}" for t in Q) + ' |')
out.append(f"| **71 家合计** | " + ' | '.join(f"{sum((x['np_'+t] or 0) for x in rows)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

# T4 集中度
out.append('<!-- S4 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
out.append(f"| Top1（阳光电源）市值占比 | {max(x['mcap'] for x in rows)/tot_m*100:.1f}% |")
out.append(f"| Top3 市值占比 | {sum(sorted((x['mcap'] for x in rows), reverse=True)[:3])/tot_m*100:.1f}% |")
out.append(f"| Top5 市值占比 | {sum(sorted((x['mcap'] for x in rows), reverse=True)[:5])/tot_m*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in rows if (x['np_26q3'] or 0)<0)} / {len(rows)} |")
out.append(f"| 25Q3 单季亏损家数 | {sum(1 for x in rows if (x['np_25q3'] or 0)<0)} / {len(rows)} |")
out.append(f"| 26Q3 单季盈利超过 10 亿元的公司 | {sum(1 for x in rows if (x['np_26q3'] or 0) > 1e9)} 家 |")
out.append(f"| 26Q3 单季亏损超过 10 亿元的公司 | {sum(1 for x in rows if (x['np_26q3'] or 0) < -1e9)} 家 |")
out.append('')

# T5 跨市场
out.append('<!-- S5 -->')
out.append('| 公司 | 市场 | 环节 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
for n in ['阳光电源', '德业股份', '隆基绿能', '通威股份', '晶科能源']:
    x = by[n]
    v = val.get(x['code'], {})
    out.append(f"| {n} | A 股 | {SUB.get(n,'—')} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | {x['mcap']/1e8:,.0f} 亿元 |")
out.append('| First Solar FSLR | 美股 | 薄膜组件（美国本土） | 8.7 | 1.48 | 161 亿美元 |')
out.append('| Enphase ENPH | 美股 | 微逆/储能 | 32.5 | 2.32 | 29 亿美元 |')
out.append('| SolarEdge SEDG | 美股 | 逆变器（全球） | **亏损（−5.4）** | 3.01 | 13 亿美元 |')
out.append('| Sunrun RUN | 美股 | 户用光伏运营 | 4.1 | 0.54 | 20 亿美元 |')
out.append('')

print('\n'.join(out))
