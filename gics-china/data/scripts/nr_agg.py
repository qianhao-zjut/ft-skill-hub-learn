"""全市场一次性/非经常性损益扫描（单季口径）。

非经常性损益单季额 = 单季归母净利 − 单季扣非归母净利，两项都由累计数差分得到，同一数据源
（`RPT_DMSK_FN_INCOME`）保证口径一致。

输出：
  ../2025-2026-a-share-single-quarter-nonrecurring.csv          逐公司 7 个季度
  ../2025-2026-a-share-single-quarter-nonrecurring-sectors.csv  11 板块 × 7 季度聚合
  （板块/行业聚合另打印到 stdout，用于文档表格）

注意（写进方法论的局限）：
1. 扣非口径识别不了"计入主营的一次性收入"——典型是 License-out 首付款（迪哲医药 26Q3）、
   大额处置性订单。这类只能逐家读公告。
2. 金融企业的公允价值变动、投资收益属主营，扣非≈净利，因此本扫描对银行/保险/券商/地产无效。
3. 扣非为负、净利为正的"靠一次性撑利润"是最有信息量的筛选，单独列一张表。
"""
import csv, json, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')

S = {'10': '能源', '15': '原材料', '20': '工业', '25': '可选消费', '30': '必需消费', '35': '医疗保健',
     '40': '金融', '45': '信息技术', '50': '通信服务', '55': '公用事业', '60': '房地产'}
M = {
    '10': ['煤炭开采', '油气开采Ⅱ', '油服工程', '炼化及贸易', '焦炭Ⅱ'],
    '15': ['化学原料', '化学制品', '化学纤维', '塑料', '橡胶', '农化制品', '非金属材料Ⅱ', '金属新材料', '工业金属',
           '贵金属', '小金属', '能源金属', '普钢', '特钢Ⅱ', '冶钢原料', '水泥', '玻璃玻纤', '装修建材', '造纸', '包装印刷'],
    '20': ['通用设备', '专用设备', '自动化设备', '工程机械', '轨交设备Ⅱ', '电机Ⅱ', '电网设备', '其他电源设备Ⅱ',
           '照明设备Ⅱ', '风电设备', '电池', '军工电子Ⅱ', '航空装备Ⅱ', '航天装备Ⅱ', '地面兵装Ⅱ', '航海装备Ⅱ', '物流',
           '航运港口', '铁路公路', '航空机场', '专业服务', '工程咨询服务Ⅱ', '专业工程', '基础建设', '房屋建设Ⅱ',
           '装修装饰Ⅱ', '环保设备Ⅱ', '环境治理', '综合Ⅱ', '贸易Ⅱ'],
    '25': ['汽车零部件', '乘用车', '商用车', '摩托车及其他', '汽车服务', '家电零部件Ⅱ', '白色家电', '黑色家电',
           '小家电', '厨卫电器', '其他家电Ⅱ', '家居用品', '纺织制造', '服装家纺', '饰品', '文娱用品', '教育',
           '旅游及景区', '酒店餐饮', '旅游零售Ⅱ', '体育Ⅱ', '一般零售', '专业连锁Ⅱ', '互联网电商'],
    '30': ['白酒Ⅱ', '非白酒', '饮料乳品', '食品加工', '休闲食品', '调味发酵品Ⅱ', '农产品加工', '饲料', '养殖业',
           '种植业', '渔业', '林业Ⅱ', '农业综合Ⅱ', '动物保健Ⅱ', '个护用品', '化妆品'],
    '35': ['化学制药', '中药Ⅱ', '生物制品', '医疗器械', '医疗服务', '医药商业', '医疗美容'],
    '40': ['银行Ⅱ', '证券Ⅱ', '保险Ⅱ', '多元金融'],
    '45': ['半导体', '消费电子', '元件', '光学光电子', '其他电子Ⅱ', '电子化学品Ⅱ', '计算机设备', '软件开发',
           'IT服务Ⅱ', '通信设备', '光伏设备'],
    '50': ['通信服务', '游戏Ⅱ', '数字媒体', '影视院线', '广告营销', '出版', '电视广播Ⅱ'],
    '55': ['电力', '燃气Ⅱ'],
    '60': ['房地产开发', '房地产服务'],
}
IND2SEC = {i: k for k, v in M.items() for i in v}

DATES = {'25q1': '2025-03-31', '25h1': '2025-06-30', '25q3': '2025-09-30', '25fy': '2025-12-31',
         '26q1': '2026-03-31', '26h1': '2026-06-30', '26q3': '2026-09-30'}
IS = {k: json.load(open(os.path.join(RAW, 'fin_is', v + '.json'))) for k, v in DATES.items()}
VAL = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
LIQ = {k: json.load(open(os.path.join(RAW, 'fin_q', v + '.json'))) for k, v in DATES.items()}


def g(per, code, f):
    r = IS[per].get(code)
    return None if r is None else r.get(f)


def d(a, b, code, f):
    x, y = g(a, code, f), g(b, code, f)
    return None if (x is None or y is None) else x - y


rows = []
for code, v in VAL.items():
    sec = IND2SEC.get(v['BOARD_NAME'])
    if not sec:
        continue
    q = {}
    for f, tag in (('np', 'np'), ('dnp', 'dnp'), ('rev', 'rev')):
        q[f'{tag}_25q1'] = g('25q1', code, f)
        q[f'{tag}_25q2'] = d('25h1', '25q1', code, f)
        q[f'{tag}_25q3'] = d('25q3', '25h1', code, f)
        q[f'{tag}_25q4'] = d('25fy', '25q3', code, f)
        q[f'{tag}_26q1'] = g('26q1', code, f)
        q[f'{tag}_26q2'] = d('26h1', '26q1', code, f)
        q[f'{tag}_26q3'] = d('26q3', '26h1', code, f)
    rows.append(dict(code=code, name=v['SECURITY_NAME_ABBR'], ind=v['BOARD_NAME'], sec=sec,
                     mcap=v['TOTAL_MARKET_CAP'] or 0, **q))
print('样本', len(rows))

QI = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']
for x in rows:
    for q in QI:
        np_, dnp_ = x[f'np_{q}'], x[f'dnp_{q}']
        x[f'nr_{q}'] = (np_ - dnp_) if (np_ is not None and dnp_ is not None) else None

# --- 校验 1：IS 口径净利 vs LICO 口径净利（fin_q），单季差分应一致 ---
diff = []
for x in rows:
    a = x['np_26q3']
    b = (LIQ['26q3'].get(x['code']) or {}).get('np')
    c = (LIQ['26h1'].get(x['code']) or {}).get('np')
    if None not in (a, b, c):
        diff.append(abs(a - (b - c)))
print(f'校验1 26Q3 单季净利：IS 与 LICO 两源差异 中位 {sorted(diff)[len(diff)//2]:,.0f} 元、最大 {max(diff):,.0f} 元（共 {len(diff)} 家）')

# --- 校验 2：累计扣非 ≤ 累计净利 的比例（正常情况扣非不应系统性高于净利）---
cnt_nr_pos = sum(1 for x in rows if x['nr_26q3'] is not None and x['nr_26q3'] > 0)
cnt = sum(1 for x in rows if x['nr_26q3'] is not None)
print(f'校验2 26Q3 非经常性损益 > 0 的公司 {cnt_nr_pos}/{cnt} = {cnt_nr_pos/cnt*100:.1f}%')


def agg(rs, key):
    out = {}
    for q in QI:
        out[f'np_{q}'] = sum(x[f'np_{q}'] for x in rs if x[f'np_{q}'] is not None)
        out[f'dnp_{q}'] = sum(x[f'dnp_{q}'] for x in rs if x[f'dnp_{q}'] is not None)
        out[f'nr_{q}'] = sum(x[f'nr_{q}'] for x in rs if x[f'nr_{q}'] is not None)
        out[f'cov_{q}'] = sum(1 for x in rs if x[f'nr_{q}'] is not None)
    out['n'] = len(rs)
    out[key] = None
    return out


# --- 板块 ---
sec_out = []
for k in S:
    a = agg([x for x in rows if x['sec'] == k], 'k')
    a['gics_code'], a['sector_cn'] = k, S[k]
    sec_out.append(a)

print('\n--- 板块：26Q3 单季非经常性损益（亿元）与占比 ---')
print(f"{'板块':8s}{'净利':>10s}{'扣非净利':>10s}{'非经常性':>10s}{'占净利':>9s}{'扣非同比':>10s}{'净利同比':>10s}")
for a in sec_out:
    np3, dnp3, nr3 = a['np_26q3'], a['dnp_26q3'], a['nr_26q3']
    dnpy = a['dnp_26q3'] / a['dnp_25q3'] - 1 if a['dnp_25q3'] > 0 else None
    npy = a['np_26q3'] / a['np_25q3'] - 1 if a['np_25q3'] > 0 else None
    print(f"{a['sector_cn']:8s}{np3/1e8:10.0f}{dnp3/1e8:10.0f}{nr3/1e8:10.0f}"
          f"{(nr3/np3*100 if np3 else float('nan')):8.1f}%"
          f"{(dnpy*100 if dnpy is not None else float('nan')):9.1f}%{(npy*100 if npy is not None else float('nan')):9.1f}%")

# --- 全市场 ---
tot_np = sum(a['np_26q3'] for a in sec_out); tot_dnp = sum(a['dnp_26q3'] for a in sec_out)
print(f"全市场 26Q3 单季：净利 {tot_np/1e12:.3f} 万亿、扣非 {tot_dnp/1e12:.3f} 万亿、"
      f"非经常性 {(tot_np-tot_dnp)/1e8:,.0f} 亿（占净利 {(tot_np-tot_dnp)/tot_np*100:.1f}%）")

# --- 行业 ---
ind_out = []
for ind in sorted({x['ind'] for x in rows}):
    a = agg([x for x in rows if x['ind'] == ind], 'ind')
    a['industry_cn'] = ind
    a['gics_code'] = IND2SUB = IND2SEC.get(ind)
    a['sector_cn'] = S.get(a['gics_code'])
    ind_out.append(a)

print('\n--- 行业：26Q3 单季非经常性损益绝对额 Top 12 ---')
big = [a for a in ind_out if a['n'] >= 10]
for a in sorted(big, key=lambda y: -abs(y['nr_26q3']))[:12]:
    np3 = a['np_26q3']
    print(f"{a['industry_cn']:12s}{a['sector_cn']:5s}{a['n']:4d}家 净利{np3/1e8:8.0f} 扣非{a['dnp_26q3']/1e8:8.0f} "
          f"非经常性{a['nr_26q3']/1e8:8.1f} 占净利{(a['nr_26q3']/np3*100 if np3 else float('nan')):7.1f}%")

# --- 公司排名 ---
def fmt(x, v):
    return f"{x['code']} {x['name']:8s} {x['ind']:8s} 净利{x['np_26q3']/1e8:8.1f} 扣非{x['dnp_26q3']/1e8:8.1f} 非经常性{v/1e8:8.1f}"


cand = [x for x in rows if x['nr_26q3'] is not None and x['mcap'] > 2e9]
print('\n--- 26Q3 单季非经常性损益：正向前 10（市值>20 亿）---')
for x in sorted(cand, key=lambda y: -y['nr_26q3'])[:10]:
    print('  ' + fmt(x, x['nr_26q3']))
print('\n--- 26Q3 单季非经常性损益：负向前 10 ---')
for x in sorted(cand, key=lambda y: y['nr_26q3'])[:10]:
    print('  ' + fmt(x, x['nr_26q3']))

print('\n--- 26Q3「净利为正但扣非为负」（靠一次性撑利润）---')
fake = [x for x in rows if x['np_26q3'] is not None and x['dnp_26q3'] is not None
        and x['np_26q3'] > 0 and x['dnp_26q3'] < 0]
fake.sort(key=lambda y: -y['np_26q3'])
print(f'    共 {len(fake)} 家，合计净利 {sum(x["np_26q3"] for x in fake)/1e8:.0f} 亿元、'
      f'扣非 {sum(x["dnp_26q3"] for x in fake)/1e8:.0f} 亿元')
for x in fake[:12]:
    print('  ' + fmt(x, x['nr_26q3']))

# --- 已识别案例复核 ---
print('\n--- 上一轮手工识别的 4 个"一次性"案例，扣非口径怎么看 ---')
for nm in ['迪哲医药', '东方精工', '九安医疗', '英科医疗']:
    x = next((r for r in rows if r['name'] == nm), None)
    if not x:
        continue
    print(f"  {nm:8s} 26Q2 净利{(x['np_26q2'] or 0)/1e8:8.1f} 扣非{(x['dnp_26q2'] or 0)/1e8:8.1f} | "
          f"26Q3 净利{(x['np_26q3'] or 0)/1e8:8.1f} 扣非{(x['dnp_26q3'] or 0)/1e8:8.1f} | "
          f"Q3 非经常性{(x['nr_26q3'] or 0)/1e8:7.1f}")

# --- 落盘 ---
cols = ['code', 'name', 'ind', 'sec', 'mcap'] + \
       [f'{p}_{q}' for q in QI for p in ('np', 'dnp', 'nr')]
with open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(cols)
    for x in sorted(rows, key=lambda y: (y['sec'], -y['mcap'])):
        w.writerow([x['code'], x['name'], x['ind'], x['sec'], int(x['mcap'])] +
                   ['' if x[c] is None else int(round(x[c])) for c in cols[5:]])

scols = ['gics_code', 'sector_cn', 'n'] + [f'{p}_{q}' for q in QI for p in ('np', 'dnp', 'nr')]
with open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring-sectors.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(scols)
    for a in sec_out:
        w.writerow([a['gics_code'], a['sector_cn'], a['n']] +
                   [int(round(a[c])) for c in scols[3:]])

json.dump({'sectors': sec_out, 'industries': ind_out,
           'fake_profit': [x['code'] for x in fake]},
          open(os.path.join(RAW, 'nr_scan.json'), 'w'), ensure_ascii=False)
print('\n落盘完成')
