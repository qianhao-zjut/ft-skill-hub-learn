"""452030 电子设备与仪器（东财"元件"66 家）的下钻数据准备。

输出（打印）：
1. 逐公司：市值、PE、9M26 营收/净利/同比、加权 ROE、毛利率、TTM 净利、单季净利（25Q3→26Q3）、扣非
2. 子环节分组（PCB / 覆铜板·材料 / 被动元件 / 连接器·其他）汇总
3. 集中度（top1/3/5 占板块净利与市值）
4. 单季同比/环比、扣非口径、亏损家数

数据来自库内：raw/q_single.json（逐公司单季）、raw/nr_scan 对应的 CSV（扣非）、
raw/val_20261225.json（市值/PE），以及 raw/fin_roe.json（ROE/毛利率，由 pull_roe.py 生成）。
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
IND = '元件'

Q = ['np_25q1', 'np_25q2', 'np_25q3', 'np_25q4', 'np_26q1', 'np_26q2', 'np_26q3']
q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] == IND]
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json'))) if os.path.exists(os.path.join(RAW, 'fin_roe.json')) else {}

# 子环节分类（按主营环节人工归类，未识别的打印出来核对）
SUB = {
    'PCB': ['沪电股份', '深南电路', '生益电子', '景旺电子', '胜宏科技', '崇达技术', '世运电路', '广东骏亚',
            '中京电子', '博敏电子', '金百泽', '四会富仕', '依顿电子', '超声电子', '方正科技', '天津普林',
            '弘信电子', '商络电子', '协和电子', '方正科技', '本川智能', '金信诺', '好利科技', '万源通', '则成电子',
            '强达电路', '兴森科技', '鹏鼎控股', '东山精密', '奕东电子', '嘉元科技'],
    '覆铜板与材料': ['生益科技', '南亚新材', '华正新材', '金安国纪', '建滔积层板', '宏和科技', '光华科技',
                 '中英科技', '迅捷兴', '德福科技', '超华科技', '逸豪新材', '金安国纪'],
    '被动元件': ['三环集团', '法拉电子', '江海股份', '顺络电子', '风华高科', '火炬电子', '宏达电子', '艾华集团',
             '铜峰电子', '洁美科技', '元六鸿远', '微导纳米', '麦捷科技', '达利凯普', '钧崴电子'],
    '连接器与其他': ['立讯精密', '意华股份', '电连技术', '瑞可达', '徕木股份', '长盈精密', '得润电子', '航天电器',
                '中航光电', '鼎通科技', '创益通'],
}

rows.sort(key=lambda x: -x['mcap'])
print(f'=== {IND} 共 {len(rows)} 家 ===')
print(f"{'公司':9s}{'子环节':10s}{'市值亿':>9s}{'PE':>7s}{'9M营收':>9s}{'9M净利':>8s}{'同比':>9s}{'ROE':>7s}{'毛利率':>7s}"
      f"{'单季25Q3':>9s}{'26Q2':>8s}{'26Q3':>8s}{'Q3同比':>9s}{'Q3环比':>9s}{'扣非Q3':>9s}")
sub_of = {}
for k, v in SUB.items():
    for n in v:
        sub_of.setdefault(n, k)
unmapped = []
tot_mcap = sum(x['mcap'] for x in rows)
tot_np = sum((x['np_26q3'] or 0) for x in rows)
for x in rows:
    s = sub_of.get(x['name'])
    if not s:
        unmapped.append(x['name'])
        s = '未分类'
    v = val.get(x['code'], {})
    pe = v.get('PE_TTM')
    r9 = roe.get(x['code'], {})
    n = nr.get(x['name'], {})
    def f(k):
        try:
            return float(n[k]) / 1e8
        except Exception:
            return None
    yoy = (x['np_26q3'] / x['np_25q3'] - 1) * 100 if x['np_25q3'] and x['np_25q3'] > 0 else None
    qoq = (x['np_26q3'] / x['np_26q2'] - 1) * 100 if x['np_26q2'] and x['np_26q2'] > 0 else None
    print(f"{x['name']:9s}{s:10s}{x['mcap']/1e8:9,.0f}{(pe or 0):7.1f}"
          f"{sum((x['rev_'+t] or 0) for t in ['26q1','26q2','26q3'])/1e8:9,.1f}"
          f"{sum((x['np_'+t] or 0) for t in ['26q1','26q2','26q3'])/1e8:8,.1f}"
          f"{(yoy if yoy is not None else float('nan')):8.1f}%{r9.get('roe',0):6.1f}%{r9.get('gm',0):6.1f}%"
          f"{(x['np_25q3'] or 0)/1e8:9,.1f}{(x['np_26q2'] or 0)/1e8:8,.1f}{(x['np_26q3'] or 0)/1e8:8,.1f}"
          f"{(yoy if yoy is not None else float('nan')):8.1f}%{(qoq if qoq is not None else float('nan')):8.1f}%"
          f"{(f('dnp_26q3') if f('dnp_26q3') is not None else float('nan')):9,.1f}")
print('\n未分类公司:', unmapped)

print('\n=== 子环节汇总（9M26 & 26Q3 单季）===')
print(f"{'子环节':12s}{'家数':>5s}{'市值亿':>10s}{'占比':>7s}{'9M净利':>9s}{'占比':>7s}{'9M同比':>9s}{'26Q3':>8s}{'Q3同比':>9s}{'Q3环比':>9s}")
for s in list(SUB) + ['未分类']:
    rs = [x for x in rows if sub_of.get(x['name'], '未分类') == s]
    if not rs:
        continue
    m = sum(x['mcap'] for x in rs)
    n26 = sum((x['np_'+t] or 0) for x in rs for t in ['26q1', '26q2', '26q3'])
    n25 = sum((x['np_'+t] or 0) for x in rs for t in ['25q1', '25q2', '25q3'])
    p3 = sum((x['np_26q3'] or 0) for x in rs)
    p3b = sum((x['np_25q3'] or 0) for x in rs)
    p2 = sum((x['np_26q2'] or 0) for x in rs)
    g = (n26 / n25 - 1) * 100 if n25 > 0 else None
    gq = (p3 / p3b - 1) * 100 if p3b > 0 else None
    qq = (p3 / p2 - 1) * 100 if p2 > 0 else None
    print(f"{s:12s}{len(rs):5d}{m/1e8:10,.0f}{m/tot_mcap*100:6.1f}%{n26/1e8:9,.1f}{n26/1e8/(sum((x['np_'+t] or 0) for x in rows for t in ['26q1','26q2','26q3'])/1e8)*100:6.1f}%"
          f"{(g if g is not None else float('nan')):8.1f}%{p3/1e8:8,.1f}{(gq if gq is not None else float('nan')):8.1f}%{(qq if qq is not None else float('nan')):8.1f}%")

print('\n=== 集中度 ===')
for k in (1, 3, 5, 10):
    m = sum(x['mcap'] for x in rows[:k]); npp = sum((x['np_26q3'] or 0) for x in rows[:k])
    print(f'  Top{k}: 市值 {m/tot_mcap*100:5.1f}%  26Q3 净利 {npp/tot_np*100:5.1f}%')

print('\n=== 板块合计与口径 ===')
n26 = sum((x['np_'+t] or 0) for x in rows for t in ['26q1', '26q2', '26q3'])
n25 = sum((x['np_'+t] or 0) for x in rows for t in ['25q1', '25q2', '25q3'])
p3 = sum((x['np_26q3'] or 0) for x in rows); p3b = sum((x['np_25q3'] or 0) for x in rows)
print(f'  66 家 9M26 净利 {n26/1e8:,.1f} 亿、同比 {(n26/n25-1)*100:+.1f}%；26Q3 单季 {p3/1e8:,.1f} 亿、同比 '
      f'{(p3/p3b-1)*100:+.1f}%')
loss = sum(1 for x in rows if x['np_26q3'] is not None and x['np_26q3'] < 0)
print(f'  26Q3 亏损 {loss} 家；总市值 {tot_mcap/1e8:,.0f} 亿元')
q3dnp = sum((float(nr[x['name']]['dnp_26q3']) if nr.get(x['name'], {}).get('dnp_26q3') else 0) for x in rows) / 1e8
print(f'  26Q3 扣非合计 {q3dnp:,.1f} 亿元（净利 {p3/1e8:,.1f} 亿，非经常性 {p3/1e8-q3dnp:+,.1f} 亿）')
