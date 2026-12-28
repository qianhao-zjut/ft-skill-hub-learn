"""201060 机械制造（东财 通用设备+专用设备+自动化设备+工程机械，593 家）报告的 Markdown 表格生成。

口径：三行业合并为 GICS 201060 机械制造。八组为人工按业务实质划分，分组名单覆盖
市值 >=50 亿元的 219 家；其余 344 家进入"其他（中小市值与未细分）"，四项合计（家数/市值/
9M 净利/单季净利）必须与三行业全量一致。
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw')
DATA = os.path.join(HERE, '..')
Q = ['25q1', '25q2', '25q3', '25q4', '26q1', '26q2', '26q3']
INDS = ('通用设备', '专用设备', '自动化设备', '工程机械')

q = json.load(open(os.path.join(RAW, 'q_single.json')))
rows = [x for x in q['rows'] if x['ind'] in INDS]
val = {r['SECURITY_CODE']: r for r in json.load(open(os.path.join(RAW, 'val_20261225.json')))}
nr = {c['name']: c for c in csv.DictReader(open(os.path.join(DATA, '2025-2026-a-share-single-quarter-nonrecurring.csv')))}
roe = json.load(open(os.path.join(RAW, 'fin_roe.json')))
FY = json.load(open(os.path.join(RAW, 'fin_q', '2025-12-31.json')))
Q325 = json.load(open(os.path.join(RAW, 'fin_q', '2025-09-30.json')))

G = {
    '工业自动化与机器人': [
        '汇川技术', '宇树科技', '埃斯顿', '机器人', '绿的谐波', '五洲新春', '昊志机电', '雷赛智能', '中大力德',
        '长盛轴承', '步科股份', '固高科技', '禾川科技', '信捷电气', '伟创电气', '众辰科技', '儒竞科技', '埃夫特',
        '新时达', '拓斯达', '瑞迪智驱', '丰立智能', '龙溪股份', '恒工精密', '三丰智能', '智立方',
        '中控技术', '怡合达', '博众精工', '均普智能', '安达智能', '傲拓科技', '瑞松科技'],
    '激光加工与机器视觉': [
        '大族激光', '大族数控', '华工科技', '锐科激光', '杰普特', '英诺激光', '联赢激光', '逸飞激光', '柏楚电子',
        '奥普特', '凌云光', '天准科技', '矩子科技', '思看科技', '埃科光电', '快克智能', '强瑞技术', '赛腾股份',
        '博杰股份', '科瑞技术', '罗博特科', '田中精机', '大豪科技', '海目星', '瑞凌股份'],
    '半导体与面板专用设备': [
        '精测电子', '华兴源创', '精智达', '芯碁微装', '正帆科技', '中科仪', '日联科技', '汇成真空', '新益昌',
        '凯格精机', '东威科技', '洪田股份', '宇晶股份', '岱勒新材', '美畅股份', '高凯技术', '猎奇智能'],
    '能源与流程装备': [
        '杰瑞股份', '天地科技', '中创智领', '陕鼓动力', '沈鼓集团', '开山股份', '汉钟精机', '冰轮环境', '申菱环境',
        '同飞股份', '高澜股份', '雪人集团', '冰山冷热', '南方泵业', '凌霄泵业', '大元泵业', '中密控股', '纽威股份',
        '江苏神通', '中核科技', '兰石重装', '航天工程', '天玛智控', '景津装备', '中化装备', '力聚热能', '福斯达',
        '川润股份', '隆华科技', '青鸟智控', '英维克', '银都股份', '科达制造', '精工科技', '泰金新能'],
    '重型装备与动力机械': [
        '振华重工', '国机重装', '中信重工', '中国一重', '一拖股份', '上海机电', '宗申动力', '巨轮智能', '大连重工',
        '航天动力', '合锻智能', 'ST太重', '润邦股份', '新研股份', '杭齿前进', '江钨装备', '中重科技', '山东威达',
        '中集集团', '中集环科', '广日股份', '潍柴重机', '五洋自控'],
    '机床工具与通用基础件': [
        '创世纪', '沈阳机床', '秦川机床', '海天精工', '乔锋智能', '国机精工', '纽威数控', '科德数控', '日发精机',
        '亚威股份', '华辰装备', '恒锋工具', '华锐精密', '欧科亿', '沃尔德', '四方达', '黄河旋风', '洛轴股份',
        '应流股份', '东睦股份', '国茂股份', '宁波东力', '豪迈科技', '巨星科技', '恒而达', '金沃股份', '翔楼新材',
        '联德股份', '杰克科技', '宏华数科', '弘亚数控', '东方精工', '美亚光电', '永创智能', '斯莱克', '鼎泰高科',
        '浙海德曼', '宁波精达', '新锐股份', '腾信精密', '金帝股份', '伊之密', '慈星股份'],
    '工程机械主机': [
        '三一重工', '徐工机械', '中联重科', '柳工', '山推股份', '厦工股份', '山河智能', '铁建重工', '华东重机',
        '五新智能', '南方路机', '铁拓机械', '建设机械', '志高机械', '永达股份', '同力股份', '海伦哲', '中际联合'],
    '叉车/高空作业/液压件': [
        '恒立液压', '艾迪精密', '长龄液压', '福事特', '唯万密封', '万通液压', '邵阳液压', '万达轴承', '金道科技',
        '恒立钻具', '拓山重工', '天元智能', '威博液压', '杭叉集团', '安徽合力', '中力股份', '浙江鼎力', '诺力股份'],
    '检测仪器/3D 打印/物流自动化': [
        '联讯仪器', '电科思仪', '国仪公司', '普源精电', '鼎阳科技', '优利德', '真兰仪表', '川仪股份', '汉威科技',
        '柯力传感', '安培龙', '华曙高科', '铂力特', '亿嘉和', '博实股份', '东杰智能', '北自科技', '天奇股份',
        '华昌达', '汇洲智能', '上工申贝', '凯迪股份', '捷昌驱动', '昌红科技', '华荣股份', '景业智能', '双元科技',
        '海鸥股份', '惠康科技', '亚威股份'[:0] or '钶锐锶', '*ST禾信', '*ST京化', '*ST金灵', '锋龙股份', '同星科技',
        '中坚科技', '中南文化', '金财互联', '软控股份', '航天晨光', '东方中科', '中国电研', '海川智能'],
}
SUB = {n: k for k, v in G.items() for n in v}
RESID = '其他（中小市值与未细分）'
names = {x['name'] for x in rows}
resid_names = names - set(SUB)
extra = sorted(set(SUB) - names)
print(f'# 显式分组 {len(names & set(SUB))} 家 | 残留 {len(resid_names)} 家 '
      f'(市值 {sum(x["mcap"] for x in rows if x["name"] in resid_names)/1e8:,.0f} 亿) | 名单多余 {extra}', file=sys.stderr)
for n in resid_names:
    SUB[n] = RESID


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


def dnp(n, k):
    c = nr.get(n) or {}
    v = c.get('dnp_' + k)
    return float(v) if v not in (None, '') else None


def agg(rs):
    return dict(n=len(rs), mcap=sum(x['mcap'] for x in rs),
                np9=sum(s9(x, 'np_') for x in rs), np9b=sum(s9b(x, 'np_') for x in rs),
                q3=sum((x['np_26q3'] or 0) for x in rs), q3b=sum((x['np_25q3'] or 0) for x in rs),
                q2=sum((x['np_26q2'] or 0) for x in rs), rev=sum(s9(x, 'rev_') for x in rs),
                loss=sum(1 for x in rs if (x['np_26q3'] or 0) < 0),
                d3=sum(dnp(x['name'], '26q3') or 0 for x in rs),
                d3b=sum(dnp(x['name'], '25q3') or 0 for x in rs))


out = []
tot = agg(rows)
# T1 三个东财行业
out.append('<!-- K1 -->')
out.append('| 东财二级行业 | 家数 | 总市值(亿) | 市值占比 | 9M26 营收(亿) | 9M26 净利(亿) | 9M 同比 | 26Q3 单季(亿) | 25Q3 | Q3 同比 | **Q3 扣非(亿)** | **Q3 扣非同比** | Q3 环比 | 亏损家数 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for ind in INDS:
    rs = [x for x in rows if x['ind'] == ind]
    a = agg(rs)
    out.append(f"| {ind} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['mcap']/tot['mcap']*100:.1f}% | {a['rev']/1e8:,.0f} | "
               f"{a['np9']/1e8:,.1f} | {f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {a['q3b']/1e8:,.1f} | "
               f"{f(pc(a['q3'],a['q3b']))} | {a['d3']/1e8:,.1f} | {f(pc(a['d3'],a['d3b']))} | {f(pc(a['q3'],a['q2']))} | {a['loss']} | {(pe_of(rs) or float('nan')):.1f} |")
out.append(f"| **合计** | {tot['n']} | {tot['mcap']/1e8:,.0f} | 100% | {tot['rev']/1e8:,.0f} | {tot['np9']/1e8:,.1f} | "
           f"{f(pc(tot['np9'],tot['np9b']))} | {tot['q3']/1e8:,.1f} | {tot['q3b']/1e8:,.1f} | "
           f"{f(pc(tot['q3'],tot['q3b']))} | {tot['d3']/1e8:,.1f} | {f(pc(tot['d3'],tot['d3b']))} | {f(pc(tot['q3'],tot['q2']))} | {tot['loss']} | {(pe_of(rows) or float('nan')):.1f} |")
out.append('')

# T2 八组
out.append('<!-- K2 -->')
out.append('| 业务环节 | 家数 | 总市值(亿) | 市值占比 | 9M26 净利(亿) | 9M 同比 | 26Q3 单季(亿) | Q3 同比 | **Q3 扣非(亿)** | **Q3 扣非同比** | Q3 环比 | Q3 亏损家数 | PE_TTM |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for g in list(G) + [RESID]:
    rs = [x for x in rows if SUB.get(x['name']) == g]
    if not rs:
        continue
    a = agg(rs)
    out.append(f"| {g} | {a['n']} | {a['mcap']/1e8:,.0f} | {a['mcap']/tot['mcap']*100:.1f}% | {a['np9']/1e8:,.1f} | "
               f"{f(pc(a['np9'],a['np9b']))} | {a['q3']/1e8:,.1f} | {f(pc(a['q3'],a['q3b']))} | {a['d3']/1e8:,.1f} | "
               f"{f(pc(a['d3'],a['d3b']))} | {f(pc(a['q3'],a['q2']))} | {a['loss']} | {(pe_of(rs) or float('nan')):.1f} |")
out.append(f"| **合计** | {tot['n']} | {tot['mcap']/1e8:,.0f} | 100% | {tot['np9']/1e8:,.1f} | {f(pc(tot['np9'],tot['np9b']))} | "
           f"{tot['q3']/1e8:,.1f} | {f(pc(tot['q3'],tot['q3b']))} | {tot['d3']/1e8:,.1f} | {f(pc(tot['d3'],tot['d3b']))} | "
           f"{f(pc(tot['q3'],tot['q2']))} | {tot['loss']} | {(pe_of(rows) or float('nan')):.1f} |")
out.append('')

# T3 代表公司
out.append('<!-- K3 -->')
out.append('| 公司 | 东财行业 | 业务环节 | 总市值(亿) | PE_TTM | 9M营收(亿) | 9M净利(亿) | 净利同比 | 26Q3 单季(亿) | 25Q3 | Q3 同比 | Q3 扣非 | 毛利率(9M) |')
out.append('| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
picks = ['宇树科技', '汇川技术', '埃斯顿', '绿的谐波', '大族激光', '柏楚电子', '芯碁微装', '正帆科技', '杰瑞股份',
         '天地科技', '陕鼓动力', '英维克', '振华重工', '一拖股份', '中集集团', '创世纪', '海天精工', '鼎泰高科',
         '豪迈科技', '联讯仪器', '中控技术', '精测电子']
by = {x['name']: x for x in rows}
for n in picks:
    x = by.get(n)
    if not x:
        continue
    v = val.get(x['code'], {})
    c = nr.get(n, {})
    r = roe.get(x['code'], {})
    d3 = c.get('dnp_26q3')
    out.append(f"| {n} | {x['ind']} | {SUB.get(n,'—')} | {x['mcap']/1e8:,.0f} | {(v.get('PE_TTM') or 0):.1f} | {s9(x,'rev_')/1e8:,.0f} | "
               f"{s9(x,'np_')/1e8:,.1f} | {f(pc(s9(x,'np_'),s9b(x,'np_')))} | {(x['np_26q3'] or 0)/1e8:,.1f} | "
               f"{(x['np_25q3'] or 0)/1e8:,.1f} | {f(pc(x['np_26q3'],x['np_25q3']))} | "
               f"{(float(d3)/1e8 if d3 else 0):,.1f} | {r.get('gm',0):.1f}% |")
out.append('')

# T4 单季序列
out.append('<!-- K4 -->')
out.append('| 口径 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 |')
out.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for ind in INDS:
    rs = [x for x in rows if x['ind'] == ind]
    out.append(f"| {ind}（{len(rs)} 家） | " + ' | '.join(f"{sum((x['np_'+t] or 0) for x in rs)/1e8:,.0f}" for t in Q) + ' |')
out.append(f"| **599 家合计** | " + ' | '.join(f"{sum((x['np_'+t] or 0) for x in rows)/1e8:,.0f}" for t in Q) + ' |')
out.append('')

# T5 集中度
out.append('<!-- K5 -->')
ms = sorted((x['mcap'] for x in rows), reverse=True)
out.append('| 口径 | 数值 |')
out.append('| --- | ---: |')
out.append(f"| Top1（宇树科技）市值占比 | {ms[0]/tot['mcap']*100:.1f}% |")
out.append(f"| Top10 市值占比 | {sum(ms[:10])/tot['mcap']*100:.1f}% |")
out.append(f"| Top50 市值占比 | {sum(ms[:50])/tot['mcap']*100:.1f}% |")
out.append(f"| 市值 < 100 亿元的公司 | {sum(1 for x in rows if x['mcap']<100e8)} / {len(rows)}（市值占 {sum(x['mcap'] for x in rows if x['mcap']<100e8)/tot['mcap']*100:.1f}%） |")
out.append(f"| 26Q3 亏损家数 | {tot['loss']} / {len(rows)}（{tot['loss']/len(rows)*100:.1f}%） |")
out.append(f"| 26Q3 单季净利 > 10 亿元 | {sum(1 for x in rows if (x['np_26q3'] or 0) > 1e9)} 家 |")
out.append(f"| 26Q3 单季亏损不足 1 亿元 | {sum(1 for x in rows if -1e9 < (x['np_26q3'] or 0) < 0)} 家 |")
out.append(f"| 26Q3 单季亏损 > 1 亿元 | {sum(1 for x in rows if (x['np_26q3'] or 0) <= -1e9)} 家（东方中科 −6.29 亿元，其中 6.17 亿元为非经常性） |")
out.append('')

# T6 跨市场
out.append('<!-- K6 -->')
out.append('| 公司 | 市场 | 定位 | PE_TTM | PB | 总市值 |')
out.append('| --- | --- | --- | ---: | ---: | ---: |')
for n in ['汇川技术', '宇树科技', '大族激光']:
    x = by[n]
    v = val.get(x['code'], {})
    lb = {'汇川技术': '工业自动化（伺服/变频）', '宇树科技': '人形机器人本体', '大族激光': '激光加工设备'}[n]
    out.append(f"| {n} | A 股 | {lb} | {(v.get('PE_TTM') or 0):.1f} | {(v.get('PB_MRQ') or 0):.2f} | {x['mcap']/1e8:,.0f} 亿元 |")
for nm, lb, pe, pb, mv in [('卡特彼勒 CAT', '工程机械/矿山设备', '23.1', '12.54', '2,694 亿美元'),
                           ('迪尔 DE', '农业机械', '35.7', '6.12', '1,729 亿美元'),
                           ('派克汉尼汾 PH', '运动控制/液压', '32.8', '7.55', '1,205 亿美元'),
                           ('艾默生 EMR', '过程自动化', '34.3', '4.35', '903 亿美元'),
                           ('霍尼韦尔 HON', '自动化/航空', '10.6', '3.32', '744 亿美元'),
                           ('罗克韦尔 ROK', '工业自动化', '32.2', '12.49', '444 亿美元')]:
    out.append(f"| {nm} | 美股 | {lb} | {pe} | {pb} | {mv} |")
out.append('')
# K7 非经常性影响最大的公司（26Q3）
out.append('<!-- K7 -->')
out.append('| 公司 | 26Q3 归母(亿) | 26Q3 扣非(亿) | 26Q3 非经常性(亿) | 25Q3 非经常性(亿) | 说明 |')
out.append('| --- | ---: | ---: | ---: | ---: | --- |')
NOTE = {
    '五洲新春': '扣非仅 0.15 亿；非经常性 9.07 亿（与主营无关）→ 把通用设备整体拉成 +10.6%',
    '中科仪': '非经常性 −6.30 亿；26Q2 曾录 +14.95 亿（归母），三季度反向冲回',
    '联讯仪器': '**扣非 13.72 亿**，无水分；毛利率 75%、ROE 67.5%，单季 1.19→4.48→14.39',
    '汇川技术': '扣非 11.51 亿（+24%），非经常性 4.37 亿',
    '正帆科技': '扣非 0.62 亿，非经常性 2.59 亿',
    '大族数控': '扣非 5.82 亿，干净；PCB 设备放量',
    '昊志机电': '扣非 1.38 亿，干净',
    '中集集团': '扣非 6.26 亿，干净；集装箱周期回升',
}
for n in ['五洲新春', '中科仪', '联讯仪器', '汇川技术', '正帆科技', '大族数控', '昊志机电', '中集集团']:
    x = by.get(n)
    if not x:
        continue
    a = (x['np_26q3'] or 0); da = dnp(n, '26q3') or 0; db = dnp(n, '25q3') or 0
    nrq = x['np_26q3'] - da
    out.append(f"| {n} | {a/1e8:,.2f} | {da/1e8:,.2f} | {nrq/1e8:,.2f} | {(x['np_25q3']-(db))/1e8:,.2f} | {NOTE.get(n,'—')} |")
out.append('')
print('\n'.join(out))
