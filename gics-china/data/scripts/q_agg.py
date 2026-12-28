"""由累计财报差分出单季（Q1/Q2/Q3/Q4），按 GICS 板块与东财行业聚合。

口径：
- 单季净利 = 累计净利差分。Q1 直接取一季报；Q2 = 半年报 − 一季报；
  Q3 = 三季报 − 半年报；Q4 = 年报 − 三季报。低于 A 股披露要求（缺半年报/一季报）的公司该季为 None。
- 样本限定为 RPT_VALUEANALYSIS_DET（2026-12-25）里的 5,585 家，与 market-overview 完全一致。
- 汇总用整体法（Σ 净利），亏损公司以负值计入；行业/板块合计为负时不给同比。

输入：raw/fin_q/<date>.json、raw/val_20261225.json
输出：
  ../2025-2026-a-share-single-quarter-sectors.csv
  ../2025-2026-a-share-single-quarter-industries.csv
  raw/q_single.json
"""
import csv, json, os, collections, statistics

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

VAL = json.load(open(os.path.join(RAW, 'val_20261225.json')))
universe = {r['SECURITY_CODE']: r for r in VAL}

DATES = {'25q1': '2025-03-31', '25h1': '2025-06-30', '25q3': '2025-09-30', '25fy': '2025-12-31',
         '26q1': '2026-03-31', '26h1': '2026-06-30', '26q3': '2026-09-30'}
F = {k: json.load(open(os.path.join(RAW, 'fin_q', v + '.json'))) for k, v in DATES.items()}


def val(per, code, field):
    r = F[per].get(code)
    return None if r is None else r.get(field)


def diff(a, b, code, field):
    """a - b，任一缺失返回 None。"""
    x, y = val(a, code, field), val(b, code, field)
    if x is None or y is None:
        return None
    return x - y


# ---------- 逐公司单季 ----------
rows = []
for code, v in universe.items():
    sec = IND2SEC.get(v['BOARD_NAME'])
    if not sec:
        continue
    q = {}
    for f in ('np', 'rev'):
        q[f'{f}_25q1'] = val('25q1', code, f)
        q[f'{f}_25q2'] = diff('25h1', '25q1', code, f)
        q[f'{f}_25q3'] = diff('25q3', '25h1', code, f)
        q[f'{f}_25q4'] = diff('25fy', '25q3', code, f)
        q[f'{f}_26q1'] = val('26q1', code, f)
        q[f'{f}_26q2'] = diff('26h1', '26q1', code, f)
        q[f'{f}_26q3'] = diff('26q3', '26h1', code, f)
    rows.append(dict(code=code, name=v['SECURITY_NAME_ABBR'], ind=v['BOARD_NAME'], sec=sec,
                     mcap=v['TOTAL_MARKET_CAP'] or 0, **q))
print('universe mapped:', len(rows), 'of', len(universe))
missing = [r['code'] for r in rows if r['np_26q3'] is None]
print('26Q3 缺失单季净利:', len(missing))

QCOL = ['np_25q1', 'np_25q2', 'np_25q3', 'np_25q4', 'np_26q1', 'np_26q2', 'np_26q3']
RCOL = [c.replace('np_', 'rev_') for c in QCOL]


def agg(rs):
    o = {'n': len(rs), 'mcap': sum(x['mcap'] for x in rs)}
    for c in QCOL + RCOL:
        o[c] = sum(x[c] for x in rs if x[c] is not None)
        o[c + '_cov'] = sum(1 for x in rs if x[c] is not None)
    for c in QCOL:
        o[c + '_loss'] = sum(1 for x in rs if x[c] is not None and x[c] < 0)
    return o


def gr(a, b):
    return None if (a is None or b in (None, 0) or b <= 0) else a / b - 1


# ---------- 板块 ----------
sec_out = []
for k in S:
    rs = [x for x in rows if x['sec'] == k]
    a = agg(rs)
    a['gics_code'] = k
    a['sector_cn'] = S[k]
    for q, (cur, prev) in {'26q3': ('np_26q3', 'np_26q2'), '26q2': ('np_26q2', 'np_26q1'),
                           '26q1': ('np_26q1', 'np_25q4')}.items():
        a['np_qoq_' + q] = gr(a[cur], a[prev])
    for q, (cur, base) in {'26q3': ('np_26q3', 'np_25q3'), '26q2': ('np_26q2', 'np_25q2'),
                           '26q1': ('np_26q1', 'np_25q1')}.items():
        a['np_yoy_' + q] = gr(a[cur], a[base])
    a['rev_qoq_26q3'] = gr(a['rev_26q3'], a['rev_26q2'])
    a['rev_yoy_26q3'] = gr(a['rev_26q3'], a['rev_25q3'])
    a['pe_annualized_26q3'] = (a['mcap'] / (a['np_26q3'] * 4)) if a['np_26q3'] > 0 else None
    sec_out.append(a)

# ---------- 行业 ----------
ind_out = []
for ind in sorted({x['ind'] for x in rows}):
    rs = [x for x in rows if x['ind'] == ind]
    a = agg(rs)
    a['industry_cn'] = ind
    a['gics_code'] = IND2SEC.get(ind)
    a['sector_cn'] = S.get(a['gics_code'])
    a['np_qoq_26q3'] = gr(a['np_26q3'], a['np_26q2'])
    a['np_yoy_26q3'] = gr(a['np_26q3'], a['np_25q3'])
    a['rev_qoq_26q3'] = gr(a['rev_26q3'], a['rev_26q2'])
    a['rev_yoy_26q3'] = gr(a['rev_26q3'], a['rev_25q3'])
    ind_out.append(a)

# ---------- 校验 ----------
print('\n--- 校验 1：2025 四个单季之和 == 年报累计（板块整体法，亿元）---')
fy = {k: sum((val('25fy', x['code'], 'np') or 0) for x in rows if x['sec'] == k) for k in S}
for a in sec_out:
    s4 = sum(a['np_25q1'] / 1e8 for _ in [0]) if False else None
    s4 = (a['np_25q1'] + a['np_25q2'] + a['np_25q3'] + a['np_25q4']) / 1e8
    print(f"{a['sector_cn']:6s} 四季合计 {s4:10.0f}  年报累计 {fy[a['gics_code']]/1e8:10.0f}  差 {(s4-fy[a['gics_code']]/1e8):8.1f}")

print('\n--- 校验 2：26Q1+Q2+Q3 单季之和 == 9M26 累计（板块，亿元）---')
for a in sec_out:
    s3 = (a['np_26q1'] + a['np_26q2'] + a['np_26q3']) / 1e8
    cum = sum((val('26q3', x['code'], 'np') or 0) for x in rows if x['sec'] == a['gics_code']) / 1e8
    print(f"{a['sector_cn']:6s} 三季合计 {s3:10.0f}  9M26 累计 {cum:10.0f}  差 {s3-cum:6.2f}")

# ---------- 落盘 ----------
sec_cols = ['gics_code', 'sector_cn', 'n', 'mcap'] + QCOL + RCOL + \
           ['np_qoq_26q3', 'np_yoy_26q3', 'np_qoq_26q2', 'np_yoy_26q2', 'np_qoq_26q1', 'np_yoy_26q1',
            'rev_qoq_26q3', 'rev_yoy_26q3', 'pe_annualized_26q3'] + \
           [c + '_loss' for c in QCOL] + [c + '_cov' for c in QCOL]
with open(os.path.join(DATA, '2025-2026-a-share-single-quarter-sectors.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=sec_cols, extrasaction='ignore')
    w.writeheader()
    for a in sec_out:
        w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in a.items()})

ind_cols = ['gics_code', 'sector_cn', 'industry_cn', 'n', 'mcap'] + QCOL + RCOL + \
           ['np_qoq_26q3', 'np_yoy_26q3', 'rev_qoq_26q3', 'rev_yoy_26q3'] + [c + '_loss' for c in QCOL]
with open(os.path.join(DATA, '2025-2026-a-share-single-quarter-industries.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=ind_cols, extrasaction='ignore')
    w.writeheader()
    for a in ind_out:
        w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in a.items()})

json.dump({'sectors': sec_out, 'industries': ind_out, 'rows': rows},
          open(os.path.join(RAW, 'q_single.json'), 'w'), ensure_ascii=False)

# 逐公司单季明细（入库的精简版：全部单季净利/营收，单位元，整数）
with open(os.path.join(DATA, '2025-2026-a-share-single-quarter-company.csv'), 'w', newline='') as f:
    cols = ['code', 'name', 'ind', 'sec', 'mcap'] + QCOL + RCOL
    w = csv.writer(f)
    w.writerow(cols)
    for x in sorted(rows, key=lambda y: (y['sec'], -y['mcap'])):
        w.writerow([x['code'], x['name'], x['ind'], x['sec'], int(x['mcap'])] +
                   ['' if x[c] is None else int(round(x[c])) for c in QCOL + RCOL])

print('\n--- 板块单季净利（亿元）与环比/同比 ---')
print(f"{'板块':8s}{'25Q4':>9s}{'26Q1':>9s}{'26Q2':>9s}{'26Q3':>9s}{'环比':>9s}{'同比':>9s}{'亏损':>6s}")
for a in sec_out:
    print(f"{a['sector_cn']:8s}{a['np_25q4']/1e8:9.0f}{a['np_26q1']/1e8:9.0f}{a['np_26q2']/1e8:9.0f}"
          f"{a['np_26q3']/1e8:9.0f}{(a['np_qoq_26q3'] or 0)*100:8.1f}%{(a['np_yoy_26q3'] or 0)*100:8.1f}%"
          f"{a['np_26q3_loss']:6d}")
