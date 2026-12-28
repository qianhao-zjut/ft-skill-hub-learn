"""351020 医疗保健提供者与服务（医疗服务 + 医药商业）报告的 Markdown 表格生成。"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
med = [x for x in q['rows'] if x['ind'] == '医疗服务']
ph = [x for x in q['rows'] if x['ind'] == '医药商业']
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))

CRO = set('''药明康德,康龙化成,凯莱英,博腾股份,九洲药业,昭衍新药,美迪西,皓元医药,药石科技,诺泰生物,博瑞医药,
奥翔药业,诚达药业,百诚医药,诺思格,普蕊斯,药康生物,南模生物,阿拉丁,泰坦科技,百普赛斯,义翘神州,诺禾致源,
奥浦迈,近岸蛋白,优宁维,洁特生物,莱伯泰科,聚光科技,东富龙,楚天科技,泰格医药,百奥赛图,成都先导'''.replace('\n', '').split(','))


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


def agg(rs):
    return dict(n=len(rs), mcap=sum(x['mcap'] for x in rs),
                np9=sum(s9(x, 'np_') for x in rs), np9b=sum(s9b(x, 'np_') for x in rs),
                q3=sum((x['np_26q3'] or 0) for x in rs), q3b=sum((x['np_25q3'] or 0) for x in rs),
                q2=sum((x['np_26q2'] or 0) for x in rs),
                rev=sum(s9(x, 'rev_') for x in rs))


FY = json.load(open(os.path.join(RAW, 'fin_q', '2025-12-31.json')))
Q325 = json.load(open(os.path.join(RAW, 'fin_q', '2025-09-30.json')))


def ttm_of(x):
    """TTM 归母净利 = 26Q1..Q3 + 2025 年报 − 2025 三季报，亏损以负值计入。"""
    a = sum((x['np_' + t] or 0) for t in Q[4:])
    f = (FY.get(x['code']) or {}).get('np')
    p = (Q325.get(x['code']) or {}).get('np')
    return None if None in (f, p) else a + f - p


def pe_of(rs):
    """整体法 PE = Σ市值 ÷ ΣTTM 净利（亏损计入分母），与 agg.py 口径一致。"""
    m = sum(x['mcap'] for x in rs)
    t = sum(v for v in (ttm_of(x) for x in rs) if v is not None)
    return m / t if t > 0 else None


cro = [x for x in med if x['name'] in CRO]
pure = [x for x in med if x['name'] not in CRO]
groups = [('351020 合计（医疗服务 56 + 医药商业 33）', med + ph),
          ('　医疗服务 56 家（含 CRO/CXO）', med),
          ('　　其中 CRO/CXO 类 20 家', cro),
          ('　　纯医疗服务 36 家（剔 CRO/CXO）', pure),
          ('　医药商业 33 家（分销 + 药店）', ph)]

out = []
# T1 三口径
out.append('<!-- V1 -->')
out.append('| 口径 | 家数 | 总市值(亿) | 9M26 营收(亿) | 9M26 净利(亿) | 9M 同比 | 26Q3 单季(亿) | Q3 同比 | Q3 环比 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for name, rs in groups:
    a = agg(rs)
    out.append(f"| {name} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['rev']/1e8:,.0f} | {a['np9']/1e8:,.1f} | "
               f"{f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {f(pc(a['q3'],a['q3b']))} | "
               f"{f(pc(a['q3'],a['q2']))} | {(pe_of(rs) or float('nan')):.1f} |")
out.append('')

# T2 代表公司
picks = ['药明康德', '爱尔眼科', '康龙化成', '泰格医药', '凯莱英', '百奥赛图', '昭衍新药', '美年健康', '通策医疗',
         '金域医学', '华大基因', '大参林', '益丰药房', '上海医药']
out.append('<!-- V2 -->')
out.append('| 公司 | 环节 | 总市值(亿) | PE_TTM | 9M营收(亿) | 9M净利(亿) | 净利同比 | 26Q3 单季(亿) | Q3 同比 | Q3 扣非 | ROE(9M) | 毛利率(9M) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
seg = {}
for n in CRO:
    seg[n] = 'CRO/CDMO'
for n in ['爱尔眼科', '普瑞眼科', '华厦眼科', '通策医疗', '美年健康', '金域医学', '华大基因', '国际医学']:
    seg[n] = '医院/体检/ICL'
for n in ['大参林', '益丰药房', '老百姓', '一心堂']:
    seg[n] = '药店'
for n in ['上海医药', '九州通', '国药股份', '国药一致', '中国医药', '重药控股', '南京医药', '柳药集团', '英特集团', '建发致新']:
    seg[n] = '分销'
allr = {x['name']: x for x in med + ph}
for n in picks:
    x = allr.get(n)
    if not x:
        continue
    v = val.get(x['code'], {})
    c = nr.get(n, {})
    r = roe.get(x['code'], {})
    d3 = c.get('dnp_26q3')
    out.append(f"| {n} | {seg.get(n,'—')} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | {s9(x,'rev_')/1e8:,.0f} | "
               f"{s9(x,'np_')/1e8:,.1f} | {f(pc(s9(x,'np_'),s9b(x,'np_')))} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{f(pc(x['np_26q3'],x['np_25q3']))} | {(float(d3)/1e8 if d3 else 0):,.1f} | {r.get('roe',0):.1f}% | {r.get('gm',0):.1f}% |")
out.append('')

# T3 Q3 增量归因
out.append('<!-- V3 -->')
out.append('| 公司 | 环节 | 25Q3 | 26Q3 | 增量(亿) | 占医疗服务增量比 |')
out.append('| --- | --- | ---: | ---: | ---: | ---: |')
tot_inc = sum((x['np_26q3'] or 0) - (x['np_25q3'] or 0) for x in med)
inc = [((x['np_26q3'] or 0) - (x['np_25q3'] or 0), x) for x in med]
for v, x in sorted(inc, key=lambda t: -abs(t[0]))[:10]:
    out.append(f"| {x['name']} | {seg.get(x['name'],'—')} | {(x['np_25q3'] or 0)/1e8:,.1f} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{v/1e8:+,.1f} | {v/tot_inc*100:+.1f}% |")
out.append('')

# T4 单季序列
out.append('<!-- V4 -->')
out.append('| 公司 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['药明康德', '爱尔眼科', '通策医疗', '美年健康', '金域医学', '大参林', '益丰药房']:
    x = allr.get(n)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{(x['np_'+t] or 0)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

# T5 跨市场
out.append('<!-- V5 -->')
out.append('| 公司 | 市场 | 定位 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
out.append('| 药明康德 | A 股 | CRO/CDMO | 17.7 | 4.84 | 4,689 亿元 |')
out.append('| 药明康德 02359 | H 股 | CRO/CDMO | 19.2 | 5.27 | 5,951 亿 HKD |')
out.append('| 药明生物 02269 | H 股 | 生物药 CDMO | 36.4 | 3.79 | 2,100 亿 HKD |')
out.append('| 药明合联 02268 | H 股 | ADC CDMO | 46.6 | 6.40 | 833 亿 HKD |')
out.append('| 艾昆纬 IQV | 美股 | CRO（临床） | 33.7 | 6.85 | 456 亿美元 |')
out.append('| 查尔斯河 CRL | 美股 | 临床前 CRO | 391.6 | 5.35 | 173 亿美元 |')
out.append('| 赛默飞 TMO | 美股 | 生命科学工具 | 38.4 | 4.93 | 2,698 亿美元 |')
out.append('| 奎斯特 DGX | 美股 | 独立检验（ICL） | 27.0 | 3.91 | 298 亿美元 |')
out.append('| 平安好医生 01833 | H 股 | 互联网医疗 | 19.9 | 0.89 | 103 亿 HKD |')
out.append('')

# T6 集中度
a_med = agg(med)
a_all = agg(med + ph)
ordered = sorted(med, key=lambda x: -(x['np_26q3'] or 0))
out.append('<!-- V6 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
out.append(f"| 药明康德占医疗服务 26Q3 净利 | {(ordered[0]['np_26q3'] or 0)/a_med['q3']*100:.1f}% |")
out.append(f"| 药明康德占医疗服务 9M 净利 | {s9(ordered[0],'np_')/a_med['np9']*100:.1f}% |")
out.append(f"| CRO/CXO 20 家占 351020 市值 | {sum(x['mcap'] for x in cro)/a_all['mcap']*100:.1f}% |")
out.append(f"| CRO/CXO 20 家占 351020 26Q3 净利 | {a_med['q3'] and sum((x['np_26q3'] or 0) for x in cro)/a_all['q3']*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in med+ph if (x['np_26q3'] or 0)<0)} / {len(med+ph)} |")
out.append('')

print('\n'.join(out))
