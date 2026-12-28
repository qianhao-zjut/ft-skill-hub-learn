"""452030 报告的 Markdown 表格生成（子环节汇总、代表公司、单季、扣非、全球同业）。"""
import csv, json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
IND = '元件'
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == IND]
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))

# 子环节：按主营环节人工归类（口径写进报告）
PCB = ['沪电股份', '深南电路', '生益电子', '景旺电子', '胜宏科技', '崇达技术', '世运电路', '弘信电子', '超声电子',
       '依顿电子', '中京电子', '四会富仕', '博敏电子', '明阳电路', '本川智能', '强达电路', '万源通', '天津普林',
       '协和电子', '金百泽', '则成电子', '嘉立创', '超颖电子', '红板科技', '广合科技', '科翔股份', '奥士康',
       '中富电路', '满坤科技', '金禄电子', '澳弘电子', '骏亚科技', '威尔高', '一博科技', '兴森科技', '鹏鼎控股',
       '东山精密', '迅捷兴', '方正科技']
CCL = ['生益科技', '南亚新材', '华正新材', '金安国纪', '逸豪新材', '中英科技', '宝鼎科技', '贤丰控股']
PASSIVE = ['三环集团', '法拉电子', '江海股份', '顺络电子', '风华高科', '艾华集团', '铜峰电子', '钧崴电子',
           '达利凯普', '麦捷科技', '泰晶科技', '东晶电子', '晶赛科技', '胜业电气', '格利尔', 'ST惠伦']
OTHER = ['商络电子', '高华科技', '奥迪威']
SUB = {}
for n in PCB:
    SUB[n] = 'PCB 制造'
for n in CCL:
    SUB[n] = '覆铜板与材料'
for n in PASSIVE:
    SUB[n] = '被动元件'
for n in OTHER:
    SUB[n] = '分销与传感器'


def g(x, k):
    return x.get(k) or 0


def pc(a, b):
    if a is None or b is None or b <= 0:
        return None
    return (a / b - 1) * 100


def f(v, d=1, suffix='%'):
    return '—' if v is None else f'{v:+.{d}f}{suffix}'


years = list(range(2025, 2027))
tot_mcap = sum(x['mcap'] for x in rows)
tot_n26 = sum(g(x, 'np_' + t) for x in rows for t in Q[4:])
out = []


def pe_seg(rs):
    m = sum(x['mcap'] for x in rs)
    ttm = 0
    for x in rs:
        v = val.get(x['code'], {})
        p = v.get('PE_TTM')
        if p and p > 0:
            ttm += x['mcap'] / p
    return m / ttm if ttm > 0 else None


# T1 子环节
out.append('<!-- R1 -->')
out.append('| 子环节 | 家数 | 总市值(亿) | 市值占比 | 9M26 净利(亿) | 净利占比 | 9M26 同比 | 26Q3 单季(亿) | Q3 同比 | Q3 环比 | PE_TTM(整体法) |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for s in ['PCB 制造', '覆铜板与材料', '被动元件', '分销与传感器']:
    rs = [x for x in rows if SUB.get(x['name']) == s]
    m = sum(x['mcap'] for x in rs)
    n26 = sum(g(x, 'np_' + t) for x in rs for t in Q[4:])
    n25 = sum(g(x, 'np_' + t) for x in rs for t in Q[:3])
    p3 = sum(g(x, 'np_26q3') for x in rs)
    out.append(f"| {s} | {len(rs)} | {m/1e8:,.0f} | {m/tot_mcap*100:.1f}% | {n26/1e8:,.1f} | {n26/tot_n26*100:.1f}% | "
               f"{f(pc(n26,n25))} | {p3/1e8:,.1f} | {f(pc(p3,sum(g(x,'np_25q3') for x in rs)))} | "
               f"{f(pc(p3,sum(g(x,'np_26q2') for x in rs)))} | {(pe_seg(rs) or float('nan')):.1f} |")
out.append('')

# T2 代表公司
out.append('<!-- R2 -->')
out.append('| 公司 | 子环节 | 总市值(亿) | PE_TTM | 9M26 营收(亿) | 9M26 净利(亿) | 净利同比 | 26Q3 单季(亿) | Q3 同比 | ROE(9M) | 毛利率(9M) |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
pick = ['生益科技', '沪电股份', '深南电路', '东山精密', '三环集团', '胜宏科技', '嘉立创', '鹏鼎控股', '生益电子',
        '景旺电子', '南亚新材', '金安国纪', '兴森科技', '风华高科']
for n in pick:
    x = next((y for y in rows if y['name'] == n), None)
    if not x:
        continue
    v = val.get(x['code'], {})
    n26 = sum(g(x, 'np_' + t) for t in Q[4:])
    n25 = sum(g(x, 'np_' + t) for t in Q[:3])
    r = roe.get(x['code'], {})
    out.append(f"| {n} | {SUB.get(n,'—')} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | "
               f"{sum(g(x,'rev_'+t) for t in Q[4:])/1e8:,.1f} | {n26/1e8:,.1f} | {f(pc(n26,n25))} | "
               f"{g(x,'np_26q3')/1e8:,.1f} | {f(pc(g(x,'np_26q3'),g(x,'np_25q3')))} | "
               f"{r.get('roe',0):.1f}% | {r.get('gm',0):.1f}% |")
out.append('')

# T3 单季序列
out.append('<!-- R3 -->')
out.append('| 公司 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['生益科技', '沪电股份', '深南电路', '东山精密', '胜宏科技', '三环集团', '鹏鼎控股']:
    x = next((y for y in rows if y['name'] == n), None)
    if x:
        out.append(f"| {n} | " + ' | '.join(f"{g(x,'np_'+t)/1e8:,.1f}" for t in Q) + ' |')
out.append('')

# T4 扣非对照
out.append('<!-- R4 -->')
out.append('| 公司 | 26Q3 净利 | 26Q3 扣非 | 非经常性 | 25Q3 扣非 | 扣非同比 | 净利同比 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for n in ['胜宏科技', '生益科技', '沪电股份', '深南电路', '东山精密', '鹏鼎控股', '三环集团', '嘉立创']:
    c = nr.get(n)
    if not c:
        continue
    def vv(k):
        s = c.get(k, '')
        return None if s == '' else float(s)
    out.append(f"| {n} | {vv('np_26q3')/1e8:,.1f} | {vv('dnp_26q3')/1e8:,.1f} | {vv('nr_26q3')/1e8:+,.1f} | "
               f"{(vv('dnp_25q3') or 0)/1e8:,.1f} | {f(pc(vv('dnp_26q3'),vv('dnp_25q3')))} | "
               f"{f(pc(vv('np_26q3'),vv('np_25q3')))} |")
out.append('')

# T5 集中度与亏损
out.append('<!-- R5 -->')
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
rs = sorted(rows, key=lambda x: -g(x, 'np_26q3'))
tot3 = sum(g(x, 'np_26q3') for x in rows)
ms = sorted(rows, key=lambda x: -x['mcap'])
for k in (1, 3, 5, 10):
    out.append(f"| Top{k} 市值占比 | {sum(x['mcap'] for x in ms[:k])/tot_mcap*100:.1f}% |")
out.append(f"| Top5 26Q3 净利占比 | {sum(g(x,'np_26q3') for x in rs[:5])/tot3*100:.1f}% |")
out.append(f"| 26Q3 单季亏损家数 | {sum(1 for x in rows if g(x,'np_26q3')<0)} / {len(rows)} |")
out.append(f"| 9M26 亏损家数 | {sum(1 for x in rows if sum(g(x,'np_'+t) for t in Q[4:])<0)} / {len(rows)} |")
out.append('')

# T6 全球同业
out.append('<!-- R6 -->')
out.append('| 公司 | 市场 | 环节 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
out.append('| 建滔积层板 01888 | 港股 | 覆铜板（全球龙一） | 15.1 | 3.61 | 662 亿 HKD |')
out.append('| TTM Technologies | 美股 | PCB（北美） | 27.5 | 3.55 | 72 亿美元 |')
for n in ['生益科技', '沪电股份', '深南电路', '胜宏科技', '三环集团']:
    x = next((y for y in rows if y['name'] == n), None)
    v = val.get(x['code'], {})
    out.append(f"| {n} | A 股 | {SUB.get(n,'—')} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | {x['mcap']/1e8:,.0f} 亿元 |")
out.append('')

print('\n'.join(out))
