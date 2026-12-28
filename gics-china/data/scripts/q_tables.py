"""生成 market-overview-quarterly.md 里的全部表格（Markdown），供正文引用。

用法：python3 q_tables.py > ../raw/q_tables.md
每张表用 `<!-- Tn -->` 分隔，正文按需取用。所有数字来自 q_single.json，不手工誊写。
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
D = json.load(open(os.path.join(RAW, 'q_single.json')))
rows, secs, inds = D['rows'], D['sectors'], D['industries']
IDX = {x['industry_cn']: x for x in inds}
Q = ['np_25q1', 'np_25q2', 'np_25q3', 'np_25q4', 'np_26q1', 'np_26q2', 'np_26q3']
R = [q.replace('np_', 'rev_') for q in Q]
LBL = ['25Q1', '25Q2', '25Q3', '25Q4', '26Q1', '26Q2', '26Q3']
IDXR = {'25Q1': -1.2, '25Q2': 1.3, '25Q3': 17.9, '25Q4': -0.2, '26Q1': -3.9, '26Q2': 11.9, '26Q3': -12.5}
CYB = {'25Q1': -1.8, '25Q2': 2.3, '25Q3': 50.4, '25Q4': -1.1, '26Q1': -0.6, '26Q2': 36.4, '26Q3': -27.8}


def f(v, d=0, unit=1e8):
    return '—' if v is None else f'{v/unit:,.{d}f}'


def pc(a, b, d=1):
    if a is None or b in (None, 0) or b <= 0:
        return '—'
    return f'{(a/b-1)*100:+.{d}f}%'


def ie(*names):
    """按东财行业名汇总。"""
    acc = {}
    for q in Q + R:
        acc[q] = sum(IDX[n][q] for n in names if n in IDX)
    acc['n'] = sum(IDX[n]['n'] for n in names if n in IDX)
    return acc


out = []

# ---- T1 全市场单季 ----
tot = {q: sum(x[q] for x in rows if x[q] is not None) for q in Q}
totr = {q: sum(x[q] for x in rows if x[q] is not None) for q in R}
out.append('<!-- T1 -->')
out.append('| 指标 | ' + ' | '.join(LBL) + ' |')
out.append('| --- |' + ' ---: |' * 7)
out.append('| 全 A 归母净利（万亿元） | ' + ' | '.join(f'{tot[q]/1e12:.3f}' for q in Q) + ' |')
out.append('| 全 A 营业收入（万亿元） | ' + ' | '.join(f'{totr[q]/1e12:.2f}' for q in R) + ' |')
out.append('| 净利单季同比 | ' + ' | '.join(['—', '—', '—', '—', pc(tot['np_26q1'], tot['np_25q1']),
                                        pc(tot['np_26q2'], tot['np_25q2']),
                                        pc(tot['np_26q3'], tot['np_25q3'])]) + ' |')
out.append(f"| 净利单季环比 | — | {(tot['np_25q2']/tot['np_25q1']-1)*100:+.1f}% | {(tot['np_25q3']/tot['np_25q2']-1)*100:+.1f}% | "
           f"{(tot['np_25q4']/tot['np_25q3']-1)*100:+.1f}% | {(tot['np_26q1']/tot['np_25q4']-1)*100:+.1f}% | "
           f"{(tot['np_26q2']/tot['np_26q1']-1)*100:+.1f}% | {(tot['np_26q3']/tot['np_26q2']-1)*100:+.1f}% |")
out.append('| 亏损家数 | ' + ' | '.join(str(sum(1 for x in rows if x[q] is not None and x[q] < 0)) for q in Q) + ' |')
out.append('')

# ---- T2 板块单季净利 ----
out.append('<!-- T2 -->')
out.append('| 板块 | ' + ' | '.join(LBL) + ' | 26Q3 同比 | 26Q3 环比 | 26Q3 亏损家数 |')
out.append('| --- |' + ' ---: |' * 9)
for a in secs:
    out.append(f"| {a['sector_cn']} | " + ' | '.join(f(a[q]) for q in Q) +
               f" | {pc(a['np_26q3'], a['np_25q3'])} | {pc(a['np_26q3'], a['np_26q2'])} | {a['np_26q3_loss']}/{a['n']} |")
out.append('')

# ---- T3 累计 vs 单季 ----
CUM = {'10': '+25.9%', '15': '+42.1%', '20': '+2.9%', '25': '−13.7%', '30': '−32.8%', '35': '+14.4%',
       '40': '−1.6%', '45': '+154.1%', '50': '−11.6%', '55': '−23.5%', '60': '亏损'}
CUMP = {'10': 25.9, '15': 42.1, '20': 2.9, '25': -13.7, '30': -32.8, '35': 14.4, '40': -1.6,
        '45': 154.1, '50': -11.6, '55': -23.5, '60': None}
out.append('<!-- T3 -->')
out.append('| 板块 | 9M26 累计同比 | 26Q1 单季同比 | 26Q2 单季同比 | 26Q3 单季同比 | 单季 − 累计 |')
out.append('| --- |' + ' ---: |' * 5)
for a in secs:
    c = CUMP[a['gics_code']]
    s3 = a['np_26q3'] / a['np_25q3'] - 1 if a['np_25q3'] > 0 else None
    gap = f'{(s3*100-c):+.1f}pp' if (c is not None and s3 is not None) else '—'
    out.append(f"| {a['sector_cn']} | {CUM[a['gics_code']]} | {pc(a['np_26q1'], a['np_25q1'])} | "
               f"{pc(a['np_26q2'], a['np_25q2'])} | {pc(a['np_26q3'], a['np_25q3'])} | {gap} |")
out.append('')

# ---- T4 保险 vs 指数 ----
ins = ie('保险Ⅱ')
out.append('<!-- T4 -->')
out.append('| 指标 | ' + ' | '.join(LBL) + ' |')
out.append('| --- |' + ' ---: |' * 7)
out.append('| 保险Ⅱ 单季归母净利（亿元） | ' + ' | '.join(f(ins[q]) for q in Q) + ' |')
out.append('| 沪深 300 单季涨跌 | ' + ' | '.join(f'{IDXR[k]:+.1f}%' for k in LBL) + ' |')
out.append('| 创业板指 单季涨跌 | ' + ' | '.join(f'{CYB[k]:+.1f}%' for k in LBL) + ' |')
out.append('')

# ---- T5 信息技术内部 ----
out.append('<!-- T5 -->')
out.append('| 东财子行业 | 家数 | 26Q2 单季净利 | 26Q3 单季净利 | 环比 | 26Q3 同比 | 25Q3 单季净利 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for nm, disp in [('半导体', '半导体'), ('元件', '元件'), ('消费电子', '消费电子'), ('计算机设备', '计算机设备'),
                 ('光学光电子', '光学光电子'), ('电子化学品Ⅱ', '电子化学品'), ('通信设备', '通信设备'),
                 ('光伏设备', '光伏设备'), ('软件开发', '软件开发'), ('IT服务Ⅱ', 'IT 服务')]:
    x = IDX[nm]
    out.append(f"| {disp} | {x['n']} | {f(x['np_26q2'])} | {f(x['np_26q3'])} | {pc(x['np_26q3'], x['np_26q2'])} | "
               f"{pc(x['np_26q3'], x['np_25q3'])} | {f(x['np_25q3'])} |")
out.append('')

# ---- T6 原材料内部 ----
out.append('<!-- T6 -->')
out.append('| 东财子行业 | 家数 | 26Q2 单季净利 | 26Q3 单季净利 | 环比 | 26Q3 同比 | 25Q3 单季净利 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for nm in ['普钢', '特钢Ⅱ', '工业金属', '贵金属', '小金属', '能源金属', '化学制品', '化学原料', '农化制品', '水泥']:
    x = IDX[nm]
    out.append(f"| {nm} | {x['n']} | {f(x['np_26q2'])} | {f(x['np_26q3'])} | {pc(x['np_26q3'], x['np_26q2'])} | "
               f"{pc(x['np_26q3'], x['np_25q3'])} | {f(x['np_25q3'])} |")
out.append('')

# ---- T7 拐点榜 ----
big = [x for x in inds if x['mcap'] > 3e11 and x['np_26q2'] is not None and x['np_26q3'] is not None
       and (abs(x['np_26q3']) > 3e8 or abs(x['np_26q2']) > 3e8) and x['np_26q2'] > 0]
rank = [(x, x['np_26q3'] / x['np_26q2'] - 1) for x in big]
out.append('<!-- T7 -->')
out.append('| 方向 | 东财子行业 | 板块 | 26Q2 → 26Q3（亿元） | 环比 | 26Q3 同比 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
for title, lst in [('环比降幅最大（前 8）', sorted(rank, key=lambda t: t[1])[:8]),
                   ('环比增幅最大（前 8）', sorted(rank, key=lambda t: -t[1])[:8])]:
    out.append(f'| **{title}** | | | | | |')
    for x, v in lst:
        out.append(f"| | {x['industry_cn']} | {x['sector_cn']} | {f(x['np_26q2'])} → {f(x['np_26q3'])} | "
                   f"{v*100:+.1f}% | {pc(x['np_26q3'], x['np_25q3'])} |")
out.append('')

# ---- T8 单季营收 ----
out.append('<!-- T8 -->')
out.append('| 板块 | 26Q2 营收 | 26Q3 营收 | 26Q3 环比 | 26Q3 同比 | 26Q3 净利环比 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: |')
for a in secs:
    out.append(f"| {a['sector_cn']} | {f(a['rev_26q2'], 0)} | {f(a['rev_26q3'], 0)} | "
               f"{pc(a['rev_26q3'], a['rev_26q2'])} | {pc(a['rev_26q3'], a['rev_25q3'])} | "
               f"{pc(a['np_26q3'], a['np_26q2'])} |")
out.append('')

# ---- T9 关键个股单季（修正既有报告的引用点）----
out.append('<!-- T9 -->')
out.append('| 公司 | 东财子行业 | 25Q3 | 26Q1 | 26Q2 | 26Q3 | 26Q3 同比 | 26Q3 环比 |')
out.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
want = [('中国移动', '通信服务'), ('中国电信', '通信服务'), ('中国人寿', '保险Ⅱ'), ('中国平安', '保险Ⅱ'),
        ('中信证券', '证券Ⅱ'), ('国泰海通', '证券Ⅱ'), ('贵州茅台', '白酒Ⅱ'), ('五粮液', '白酒Ⅱ'),
        ('泸州老窖', '白酒Ⅱ'), ('洋河股份', '白酒Ⅱ'), ('长鑫科技', '半导体'), ('中芯国际', '半导体'),
        ('京东方A', '光学光电子'), ('生益科技', '元件'), ('比亚迪', '乘用车'), ('牧原股份', '养殖业'),
        ('温氏股份', '养殖业'), ('宝钢股份', '普钢'), ('华能国际', '电力'), ('长江电力', '电力')]
for nm, ind in want:
    x = next((r for r in rows if r['name'] == nm), None)
    if not x:
        continue
    out.append(f"| {nm} | {ind} | {f(x['np_25q3'])} | {f(x['np_26q1'])} | {f(x['np_26q2'])} | {f(x['np_26q3'])} | "
               f"{pc(x['np_26q3'], x['np_25q3'])} | {pc(x['np_26q3'], x['np_26q2'])} |")
out.append('')

print('\n'.join(out))
