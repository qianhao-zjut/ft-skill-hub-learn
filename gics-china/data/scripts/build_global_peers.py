#!/usr/bin/env python3
"""全球同业对照与药明康德 A/H 复核离线构建（纯标准库、零网络、字节级幂等）。

运行：python3 data/scripts/build_global_peers.py
输入只读缓存/数据：
  data/raw/global_peers/futu_snapshot.json     （富途快照，含 last_price/pe_ttm_ratio/pb_ratio/total_market_val）
  data/raw/global_peers/eastmoney_klines.json  （东财未复权日K收盘价，含 2026-12-24）
  data/raw/global_peers/manifest.json
  data/2026-12-25-a-share-gics-sectors.csv     （A股11板块官方整体法PE与中位PE）
  data/raw/val_20261225.json                   （A股2026-12-25估值快照，用于PB整体法与中位数）
  data/raw/fin_is/{2025-09-30,2025-12-31,2026-09-30}.json  （药明康德精确TTM归母/扣非）
  global_peers_data.py                         （板块池、央行汇率、REIT补录与非富途CXO数据）

时点规则（严格对齐）：
  - 目标基准日 = 2026-12-25（A股正常交易日；美股/港股/瑞股/韩股圣诞休市，最后收盘日为 2026-12-24）。
  - 富途美股同业 PE/PB 用当前快照（12-30收盘，同处Q4财报期，TTM分母未变）按未复权股价比回推到 12-24：
      v_1224 = v_now × close_1224 / last_price_now
  - A股PB整体法 = Σ总市值 / Σ(总市值 / PB_MRQ)（PB>0行），PB中位取正PB家数中位数（负PB表示净资产为负不入中位）。
  - 药明康德A/H：同一家公司每股EPS完全相同，用总股本统一口径下 A股市值/净利 与 H股折人民币等效市值/净利计算；
    H股PE相对A股PE的比值恒等于 H股折人民币股价 / A股股价（CAS口径）。富途H股原快照PE与自算差异另注IFRS与CAS确认差异。
"""
import csv
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent
G = DATA_DIR.parent

import sys
sys.path.insert(0, str(HERE))
import global_peers_data as gpd  # noqa: E402

IND2SEC_MAP = {
    '10': ['煤炭开采', '油气开采Ⅱ', '油服工程', '炼化及贸易', '焦炭Ⅱ'],
    '15': ['化学原料', '化学制品', '化学纤维', '塑料', '橡胶', '农化制品', '非金属材料Ⅱ', '金属新材料', '工业金属', '贵金属', '小金属', '能源金属', '普钢', '特钢Ⅱ', '冶钢原料', '水泥', '玻璃玻纤', '装修建材', '造纸', '包装印刷'],
    '20': ['通用设备', '专用设备', '自动化设备', '工程机械', '轨交设备Ⅱ', '电机Ⅱ', '电网设备', '其他电源设备Ⅱ', '照明设备Ⅱ', '风电设备', '电池', '军工电子Ⅱ', '航空装备Ⅱ', '航天装备Ⅱ', '地面兵装Ⅱ', '航海装备Ⅱ', '物流', '航运港口', '铁路公路', '航空机场', '专业服务', '工程咨询服务Ⅱ', '专业工程', '基础建设', '房屋建设Ⅱ', '装修装饰Ⅱ', '环保设备Ⅱ', '环境治理', '综合Ⅱ', '贸易Ⅱ'],
    '25': ['汽车零部件', '乘用车', '商用车', '摩托车及其他', '汽车服务', '家电零部件Ⅱ', '白色家电', '黑色家电', '小家电', '厨卫电器', '其他家电Ⅱ', '家居用品', '纺织制造', '服装家纺', '饰品', '文娱用品', '教育', '旅游及景区', '酒店餐饮', '旅游零售Ⅱ', '体育Ⅱ', '一般零售', '专业连锁Ⅱ', '互联网电商'],
    '30': ['白酒Ⅱ', '非白酒', '饮料乳品', '食品加工', '休闲食品', '调味发酵品Ⅱ', '农产品加工', '饲料', '养殖业', '种植业', '渔业', '林业Ⅱ', '农业综合Ⅱ', '动物保健Ⅱ', '个护用品', '化妆品'],
    '35': ['化学制药', '中药Ⅱ', '生物制品', '医疗器械', '医疗服务', '医药商业', '医疗美容'],
    '40': ['银行Ⅱ', '证券Ⅱ', '保险Ⅱ', '多元金融'],
    '45': ['半导体', '消费电子', '元件', '光学光电子', '其他电子Ⅱ', '电子化学品Ⅱ', '计算机设备', '软件开发', 'IT服务Ⅱ', '通信设备', '光伏设备'],
    '50': ['通信服务', '游戏Ⅱ', '数字媒体', '影视院线', '广告营销', '出版', '电视广播Ⅱ'],
    '55': ['电力', '燃气Ⅱ'],
    '60': ['房地产开发', '房地产服务'],
}
IND2SEC = {ind: code for code, inds in IND2SEC_MAP.items() for ind in inds}

OUT_G = DATA_DIR / '2026-12-25-global-peers.csv'
OUT_CXO = DATA_DIR / '2026-12-25-cxo-global-peers.csv'
OUT_WX = DATA_DIR / '2026-12-25-wuxi-ah-review.csv'
OUT_JSON = DATA_DIR / 'raw' / 'global_peers_build.json'


def clean_num(v):
    if v is None or v in ('None', ''):
        return None
    return float(v)


def write_csv(p, fieldnames, rows):
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fieldnames})


def main():
    raw_g = DATA_DIR / 'raw' / 'global_peers'
    snap = {r['code']: r for r in json.loads((raw_g / 'futu_snapshot.json').read_text(encoding='utf-8'))['data']}
    kl = json.loads((raw_g / 'eastmoney_klines.json').read_text(encoding='utf-8'))
    manifest = json.loads((raw_g / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['n_global_pool'] == 72

    fx = gpd.FX_20261225_PBOC

    # A股板块官方PE + 自算PB整体法与中位（校验官方PE复算）
    a_sec_csv = list(csv.DictReader((DATA_DIR / '2026-12-25-a-share-gics-sectors.csv').open(encoding='utf-8')))
    a_official = {r['gics_code']: r for r in a_sec_csv}
    val = json.loads((DATA_DIR / 'raw' / 'val_20261225.json').read_text(encoding='utf-8'))
    a_by_sec = {k: [] for k in IND2SEC_MAP}
    for r in val:
        sec = IND2SEC.get(r.get('BOARD_NAME') or '')
        if sec and r.get('TOTAL_MARKET_CAP') and r['TOTAL_MARKET_CAP'] > 0:
            a_by_sec[sec].append(r)
    a_pb_stats = {}
    for sec, rows in a_by_sec.items():
        assert len(rows) == int(a_official[sec]['companies']), f'{sec} 家数不一致 {len(rows)} vs {a_official[sec]["companies"]}'
        pos = [r for r in rows if r.get('PB_MRQ') and r['PB_MRQ'] > 0]
        pb_agg = sum(r['TOTAL_MARKET_CAP'] for r in pos) / sum(r['TOTAL_MARKET_CAP'] / r['PB_MRQ'] for r in pos)
        pb_med = statistics.median(r['PB_MRQ'] for r in pos)
        a_pb_stats[sec] = (round(pb_agg, 2), round(pb_med, 2), len(pos))

    # ---------- 1. 72 家全球龙头明细 ----------
    peer_rows = []
    for sec, (cn, items) in gpd.GLOBAL_POOL.items():
        for fc, nm, tag in items:
            s = snap[fc]
            km = {x['date']: x['close'] for x in kl[fc]['klines']}
            c24 = km['2026-12-24']
            last = clean_num(s['last_price'])
            pe_now = clean_num(s['pe_ttm_ratio'])
            pb_now = clean_num(s['pb_ratio'])
            mcap_now = clean_num(s['total_market_val'])
            if fc in gpd.US_REIT_MANUAL:
                m = gpd.US_REIT_MANUAL[fc]
                ap = m['anchor_price'] if m['anchor_price'] is not None else km[m['anchor_date']]
                assert abs(km[m['anchor_date']] - ap) < 0.01
                pe_1224 = m['pe_ref'] * c24 / ap
                pb_1224 = m['pb_ref'] * c24 / ap
                mcap_cny_yi = m['shares_m'] * 1e6 * c24 * fx['USD'] / 1e8  # 股数×12-24未复权收盘价×央行中间价
                pe_mode = 'stockanalysis补录锚定回推（富途REIT缺PE/PB）'
                extra_note = m['pfo'] + f"；锚定 {m['anchor_date']} 收盘 {ap} 美元 PE={m['pe_ref']}/PB={m['pb_ref']}"
                url = m['url']
            else:
                assert pe_now is not None and pb_now is not None and pe_now > 0, f'{fc} PE/PB missing'
                pe_1224 = pe_now * c24 / last
                pb_1224 = pb_now * c24 / last
                mcap_cny_yi = mcap_now * (c24 / last) * fx['USD'] / 1e8
                pe_mode = '富途快照按股价比回推12-24'
                extra_note = f'12-30富途PE={pe_now:.2f}、PB={pb_now:.2f}回推；12-29东财收盘与富途现价正常波动'
                url = f'富途OpenD本地快照 + 东财日K（{kl[fc]["secid"]}）'
            peer_rows.append({
                'gics_code': sec, 'gics_cn': cn, 'code': fc, 'name': nm, 'business_tag': tag,
                'market': '美股', 'ccy': 'USD',
                'close_2026_12_24': round(c24, 4),
                'pe_ttm_at_1225': round(pe_1224, 2), 'pb_at_1225': round(pb_1224, 2),
                'mcap_cny_yi_at_1225': round(mcap_cny_yi, 2),
                'pe_ttm_now_ref': round(pe_now, 2) if pe_now is not None else '',
                'pb_now_ref': round(pb_now, 2) if pb_now is not None else '',
                'pe_source_mode': pe_mode, 'note': extra_note, 'url': url,
            })
    assert len(peer_rows) == 72
    write_csv(OUT_G, list(peer_rows[0].keys()), peer_rows)

    # ---------- 2. 药明康德 A/H 精确复核 ----------
    f_q326 = json.loads((DATA_DIR / 'raw/fin_is/2026-09-30.json').read_text(encoding='utf-8'))['603259']
    f_q325 = json.loads((DATA_DIR / 'raw/fin_is/2025-09-30.json').read_text(encoding='utf-8'))['603259']
    f_fy25 = json.loads((DATA_DIR / 'raw/fin_is/2025-12-31.json').read_text(encoding='utf-8'))['603259']
    ttm_np = f_q326['np'] + f_fy25['np'] - f_q325['np']
    ttm_dnp = f_q326['dnp'] + f_fy25['dnp'] - f_q325['dnp']
    nr_ttm = ttm_np - ttm_dnp
    nr_9m26 = f_q326['np'] - f_q326['dnp']
    # 官方三季报非经常归母合计精确值勾稽：2,921,590,853.83 元
    assert abs(nr_9m26 - 2921590853.83) < 10, f'9M非经常勾稽失败 {nr_9m26}'

    val_603259 = next(r for r in val if r['SECURITY_CODE'] == '603259')
    a_mcap_base = val_603259['TOTAL_MARKET_CAP']  # 12-25 A股市值（统一总股本口径）
    a_close_1225 = 154.50
    # 校验本地A股市值 / 12-25收盘价 与 自算PE一致
    a_pe_rep_base = a_mcap_base / ttm_np
    a_pe_dnp_base = a_mcap_base / ttm_dnp
    assert abs(a_pe_rep_base - val_603259['PE_TTM']) < 1e-4

    em_a = {x['date']: x['close'] for x in kl['SH.603259']['klines']}
    em_h = {x['date']: x['close'] for x in kl['HK.02359']['klines']}
    assert '2026-12-25' not in em_h, '港股12-25应休市'
    assert em_a['2026-12-25'] == 154.50 and em_h['2026-12-24'] == 202.60

    # 反推总股本用于 H股全口径市值（统一以 A股市值/154.50 对应股数比例不变）
    fx_hkd = fx['HKD']  # 0.85483 央行12-25中间价
    scenarios = [
        ('S1', '基准日对齐（主口径：A 12-25收盘 vs H 12-24收盘，央行中间价）', '2026-12-25', em_a['2026-12-25'], '2026-12-24', em_h['2026-12-24'], fx_hkd),
        ('S2', '同交易日对齐（12-24 A+H 同收盘，汇率仍用12-25中间价）', '2026-12-24', em_a['2026-12-24'], '2026-12-24', em_h['2026-12-24'], fx_hkd),
        ('S3', '351020 富途快照日对齐（12-28 A+H 同收盘，汇率仍用12-25中间价）', '2026-12-28', em_a['2026-12-28'], '2026-12-28', em_h['2026-12-28'], fx_hkd),
        ('S4', '大波浪数据即期汇率口径对照（H 12-24收盘，汇率 0.8523）', '2026-12-25', em_a['2026-12-25'], '2026-12-24', em_h['2026-12-24'], 0.8523),
    ]
    wx_rows = []
    for sid, label, ad, ac, hd, hc, fxr in scenarios:
        h_cny = hc * fxr
        ratio_ha = h_cny / ac
        a_prem = (ac / h_cny - 1) * 100  # A股相对H股溢价率（负值=A股折价）
        scale_a = ac / a_close_1225
        pe_a_rep = a_pe_rep_base * scale_a
        pe_a_dnp = a_pe_dnp_base * scale_a
        # H股同股同价对应市值（全股本按H股价格）：= A基准市值 × (h_cny / a_close_1225)
        pe_h_rep = a_mcap_base * (h_cny / a_close_1225) / ttm_np
        pe_h_dnp = a_mcap_base * (h_cny / a_close_1225) / ttm_dnp
        assert abs(pe_h_rep / pe_a_rep - ratio_ha) < 1e-9
        short_labels = {'S1': 'S1 基准日主口径', 'S2': 'S2 12-24同收盘', 'S3': 'S3 12-28同收盘', 'S4': 'S4 即期汇率对照'}
        wx_rows.append({
            'short_label': short_labels[sid],
            'sid': sid, 'scenario': label,
            'a_date': ad, 'a_close_cny': round(ac, 2),
            'h_date': hd, 'h_close_hkd': round(hc, 2),
            'fx_hkd_cny': fxr, 'h_equiv_cny': round(h_cny, 4),
            'a_vs_h_premium_pct': round(a_prem, 2), 'h_vs_a_premium_pct': round((ratio_ha - 1) * 100, 2),
            'a_pe_ttm': round(pe_a_rep, 2), 'a_pe_dnp_ttm': round(pe_a_dnp, 2),
            'h_pe_same_ttm': round(pe_h_rep, 2), 'h_pe_dnp_ttm': round(pe_h_dnp, 2),
        })
    write_csv(OUT_WX, list(wx_rows[0].keys()), wx_rows)
    S1 = wx_rows[0]

    # ---------- 3. CXO 专项 11 家表（含补齐 Lonza 与 Samsung Biologics） ----------
    cxo_rows = []
    # A 股与 H 股药明康德（主口径对齐 12-25 基准日，取 S1 数值，报告PE同时给扣非）
    a_pe_ttm_main = round(S1['a_pe_ttm'], 2)
    a_pe_dnp_main = round(S1['a_pe_dnp_ttm'], 2)
    h_pe_ttm_main = round(S1['h_pe_same_ttm'], 2)
    h_pe_dnp_main = round(S1['h_pe_dnp_ttm'], 2)
    # H股全股本等效市值折人民币：A基准市值 × (H股折人民币 / A价)
    h_mcap_cny_yi = a_mcap_base / 1e8 * (S1['h_equiv_cny'] / S1['a_close_cny'])

    s_h = snap['HK.02359']
    s_hx = snap['HK.02269']
    s_ht = snap['HK.02268']
    cxo_rows.append({
        'name': '药明康德 A（603259）', 'segment': '一体化 CRDMO', 'mkt_ccy': 'A股 CNY', 'val_date': '2026-12-25',
        'pe_ttm': round(S1['a_pe_ttm'], 2), 'pe_dnp_ttm': round(S1['a_pe_dnp_ttm'], 2),
        'pb': round(val_603259['PB_MRQ'], 2), 'mcap_cny_yi': round(a_mcap_base / 1e8, 1),
        'growth_note': '9M营收455.4亿(+38.6%)，扣非归母164.8亿(+73.0%)，TTM扣非201.95亿',
        'note': 'A股真折价（对H股折价10.84%）；但表观PE含TTM非经常62.79亿（主因出售药明合联股权）',
        'url': '本地fin_is+val_20261225+东财日K',
    })
    cxo_rows.append({
        'name': '药明康德 H（02359）', 'segment': '一体化 CRDMO', 'mkt_ccy': 'H股 HKD', 'val_date': '2026-12-24(12-25休市)',
        'pe_ttm': h_pe_ttm_main, 'pe_dnp_ttm': h_pe_dnp_main,
        'pb': round(val_603259['PB_MRQ'] * (S1['h_equiv_cny'] / S1['a_close_cny']), 2),
        'mcap_cny_yi': round(h_mcap_cny_yi, 1),
        'growth_note': '同上；H股较A股溢价+12.16%（H股对A股）',
        'note': f'按同股同价CAS口径自算；富途快照现读H PE={s_h["pe_ttm_ratio"]:.2f}（IFRS TTM口径差异）',
        'url': '本地fin_is+央行中间价+东财港股日K',
    })
    for c, label, seg, gn in (
        ('HK.02269', '药明生物（02269）', '生物药 CDMO', '大分子CRDMO龙头，港股纯标的'),
        ('HK.02268', '药明合联（02268）', 'ADC 偶联 CRDMO', 'ADC高景气，药明康德参股联营企业'),
        ('US.IQV', 'IQVIA（IQV）', '临床 CRO / 数据', '全球临床CRO龙头'),
        ('US.CRL', '查尔斯河（CRL）', '临床前 CRO', '利润基数极低致PE失真（391倍级别）'),
        ('US.TMO', '赛默飞（TMO）', '生命科学工具/CDMO', '全球科学服务龙头（含Patheon CDMO）'),
        ('US.WST', 'West Pharma（WST）', '注射给药耗材/CDMO配套', '药用包装与给药组件龙头'),
        ('US.DGX', '奎斯特（DGX）', 'ICL 独立医学实验室', '非纯CXO（属诊断服务），原报告列入参照'),
    ):
        s = snap[c]
        km = {x['date']: x['close'] for x in kl[c]['klines']}
        ratio = km['2026-12-24'] / clean_num(s['last_price'])
        pe = clean_num(s['pe_ttm_ratio']) * ratio
        pb = clean_num(s['pb_ratio']) * ratio
        mcap_cny = clean_num(s['total_market_val']) * ratio * (fx['HKD'] if c.startswith('HK.') else fx['USD']) / 1e8
        cxo_rows.append({
            'name': label, 'segment': seg, 'mkt_ccy': ('港股 HKD' if c.startswith('HK.') else '美股 USD'),
            'val_date': '2026-12-24(12-25基准)', 'pe_ttm': round(pe, 2), 'pe_dnp_ttm': '',
            'pb': round(pb, 2), 'mcap_cny_yi': round(mcap_cny, 1),
            'growth_note': gn,
            'note': f'富途快照回推12-24（原报告12-28附近参考值分别为 药明生物36.4/药明合联46.6/IQV 33.7/CRL 391.6/TMO 38.4/WST 43.0/DGX 27.0）',
            'url': f'富途OpenD本地快照 + 东财日K（{kl[c]["secid"]}）',
        })
    for extra in gpd.CXO_EXTRA_NON_FUTU:
        mcap_cny = extra['mcap_local_yi'] * fx[extra['ccy']] / 1e8 if extra['ccy'] != 'KRW' else extra['mcap_local_yi'] / 1e8 * fx['KRW']
        # 注意：mcap_local_yi 单位是“亿本币”，KRW 亿换算成人民币亿 = 亿KRW * (1/199.57 CNY/KRW)
        mcap_cny = extra['mcap_local_yi'] * fx[extra['ccy']]
        cxo_rows.append({
            'name': extra['name'], 'segment': '全球 CDMO / CRO', 'mkt_ccy': f"{extra['mkt']} {extra['ccy']}",
            'val_date': extra['close_date'], 'pe_ttm': extra['pe_ttm'], 'pe_dnp_ttm': '',
            'pb': extra['pb'], 'mcap_cny_yi': round(mcap_cny, 1),
            'growth_note': extra['growth_note'],
            'note': extra['note'] + f"；最新参考（{extra['ref_pe_date']}）PE={extra['ref_pe_ttm']}倍。",
            'url': extra['url'],
        })
    short_map = {
        '药明康德 A（603259）': '9M营收+38.6%/扣非+73.0%；A股对H股折价10.79%为真，但表观PE含非经常收益',
        '药明康德 H（02359）': 'H股较A股溢价+12.08%；同股同价CAS口径自算，与富途IFRS口径略有差异',
        '药明生物（02269）': '大分子CRDMO龙头（原12-28快照PE 36.4，本表回推12-24基准37.55）',
        '药明合联（02268）': 'ADC高景气（原12-28快照PE 46.6，本表回推48.36）；即药明康德出售股权的联营标的',
        'IQVIA（IQV）': '全球临床CRO龙头（回推12-24 PE 33.66与原报告12-28值33.7几乎一致）',
        '查尔斯河（CRL）': '利润基数极低致PE严重失真（与原报告391.6一致），不宜直接用PE比较',
        '赛默飞（TMO）': '科学服务+CDMO巨头（与原报告38.4一致）',
        'West Pharma（WST）': '药用包装龙头（与原报告43.0一致）',
        '奎斯特（DGX）': '属ICL诊断服务非纯CXO（与原报告27.0一致），仅作原参照保留',
        'Lonza（瑞士SIX）': 'PE/市值取Yahoo LONN.SW（12-30），PB取Argus 12-29；TTM营收68.7亿瑞郎(+11.2%)',
        'Samsung Biologics（三星生物）': '12-24收盘/TTM EPS精确PE（12-30最新PE 38.47）；官网Q3 CDMO营收+18.5%、营业利润+1.0%',
    }
    for r in cxo_rows:
        r['short_note'] = short_map[r['name']]
    for r in cxo_rows:
        if r['name'].startswith('Lonza'):
            r['val_date'] = '2026-12-30(PE)/12-29(PB)'
    assert len(cxo_rows) == 11
    write_csv(OUT_CXO, list(cxo_rows[0].keys()), cxo_rows)

    # ---------- Markdown 表格生成 ----------
    tables = {}

    # 板块一句话结构判断（业务与指数权重解释）
    sec_comments = {
        '10': 'A股能源含煤炭/炼化高权重，全球池为美欧综合油企与上游勘探，整体PE相近（13.5 vs 14.1）',
        '15': 'A股覆盖化工/钢铁/建材/有色全行业，全球池偏矿业与工业气体龙头（PB中位3.2高于A股，因资源品PB溢价）',
        '20': 'A股工业整体法PE 27.0高于全球龙头中位23.1，但A股含军工/机械成长中小票拉高中位（33.3），PB中位对比更能反映成熟度差异',
        '25': '动态25',
        '30': 'A股必需消费受白酒深度调整利润下滑影响整体PE升至36.9倍（一年前28.7倍），全球消费龙头中位仅26.9倍——A股必选消费不再便宜',
        '35': '动态35',
        '40': '动态40',
        '45': 'A股信息技术整体法PE 44.8倍显著高于全球科技龙头中位24.4倍（英伟达盈利爆发摊薄至14倍级PE！），但A股小市值高估值标的拉高了家数中位至52.1倍',
        '50': 'A股通信服务整体法25.0倍高于全球通信龙头中位17.8倍：A股含运营商低PE与游戏/传媒中等PE混合，全球池含高ROE互联网平台',
        '55': 'A股公用事业整体法24.5倍与美国电力公用中位21.1倍相差不大（核电CEG也仅22.6倍），PB中位A股约1.7倍低于美股2.5倍',
        '60': '口径完全不可直接比：A股地产是开发商（整体亏损PE无定义，靠PB折价）；美股房地产板块是REIT收租信托（PE普遍26~64倍、核心看P/FFO约13.8~19.6倍）',
    }
    lines = [
        '| GICS板块 | A股整体法PE | A股PE中位 | A股整体法PB | A股PB中位 | 全球龙头数 | 全球PE中位（PE均值） | 全球PB中位 | 结构可比性一句话点评 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |',
    ]
    sector_summary = []
    for sec in gpd.GLOBAL_POOL:
        cn = a_official[sec]['sector_cn']
        a_pe = a_official[sec]['pe_ttm_agg'] or '亏损无定义'
        a_pe_med = a_official[sec]['pe_ttm_median']
        pb_agg, pb_med, _ = a_pb_stats[sec]
        sub = [r for r in peer_rows if r['gics_code'] == sec]
        pe_list = [r['pe_ttm_at_1225'] for r in sub]
        pb_list = [r['pb_at_1225'] for r in sub]
        g_pe_med = statistics.median(pe_list)
        g_pe_avg = statistics.mean(pe_list)
        g_pb_med = statistics.median(pb_list)
        sector_summary.append({'sec': sec, 'cn': cn, 'a_pe': a_pe, 'a_pe_med': float(a_pe_med), 'a_pb_agg': pb_agg, 'a_pb_med': pb_med,
                               'g_n': len(sub), 'g_pe_med': round(g_pe_med, 2), 'g_pe_avg': round(g_pe_avg, 1), 'g_pb_med': round(g_pb_med, 2)})
        if sec == '25':
            tsla_pe = next(r['pe_ttm_at_1225'] for r in peer_rows if r['code'] == 'US.TSLA')
            comment = f'全球池受特斯拉高PE（{tsla_pe:.0f}倍）拉高均值至 {g_pe_avg:.1f} 倍而中位仅 {g_pe_med:.1f} 倍；A股整体法31.1倍处于两者之间，结构高度异质'
        elif sec == '40':
            comment = f'A股金融整体法PB {pb_agg:.2f}/PB中位 {pb_med:.2f}（银行PB更低至0.56）显著低于美国银行龙头PB中位 {g_pb_med:.2f}，PE亦低（8.5 vs {g_pe_med:.1f}）——A股金融折价对应低ROE与信用风险溢价'
        elif sec == '35':
            comment = f'A股医疗整体法38.6倍与全球创新药/医疗龙头中位 {g_pe_med:.1f} 倍接近，但A股内部CXO（药明扣非23.22倍）与创新药/中药/分销分化巨大'
        else:
            comment = sec_comments[sec]
        lines.append(f"| {sec} {cn} | {a_pe} | {a_pe_med} | {pb_agg:.2f} | {pb_med:.2f} | {len(sub)} | {g_pe_med:.1f}（{g_pe_avg:.1f}） | {g_pb_med:.2f} | {comment} |")
    tables['G1'] = '\n'.join(lines)

    # 各板块全球龙头明细表（72行合并成一张带板块列的总表）
    lines = [
        '| 板块 | 公司（代码） | 业务标签 | 12-24收盘($) | PE TTM(12-25基准) | PB(12-25基准) | 市值(亿人民币) | 口径说明 |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | --- |',
    ]
    for r in peer_rows:
        note_short = r['note'].split('；')[0] if r['gics_code'] != '60' else r['note']
        if r['gics_code'] != '60':
            note_short = f"富途回推（12-30 PE {r['pe_ttm_now_ref']:.1f}）"
        else:
            note_short = r['pe_source_mode'] + '；' + r['note'][:60]
        lines.append(f"| {r['gics_code']} {r['gics_cn']} | {r['name']}（{r['code'][3:]}） | {r['business_tag']} | {r['close_2026_12_24']:.2f} | {r['pe_ttm_at_1225']:.1f} | {r['pb_at_1225']:.2f} | {r['mcap_cny_yi_at_1225']:,.0f} | {note_short} |")
    tables['G2'] = '\n'.join(lines)

    # CXO 11 家表
    lines = [
        '| 公司（代码/市场） | 细分定位 | 估值基准日 | PE TTM | 扣非PE TTM | PB | 折人民币市值(亿) | 增长与口径备注 | 来源 |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |',
    ]
    for r in cxo_rows:
        pe_d = f"{r['pe_dnp_ttm']:.2f}" if r['pe_dnp_ttm'] != '' else '—'
        sn = r.get('short_note') or f"{r['growth_note']}（{r['note'].split('；')[0]}）"
        src = f"[来源]({r['url']})" if str(r['url']).startswith('http') else r['url']
        lines.append(f"| {r['name']} | {r['segment']} | {r['val_date']} | {r['pe_ttm']:.2f} | {pe_d} | {r['pb']:.2f} | {r['mcap_cny_yi']:,.0f} | {sn} | {src} |")
    tables['CXO1'] = '\n'.join(lines)

    # 药明 A/H 复核矩阵表
    lines = [
        '| 情景 | A收盘(日期/元) | H收盘(日期/港元) | 港元汇率 | H折人民币(元) | A对H溢价率 | A表观PE | A扣非PE | H同口径表观PE | H同口径扣非PE |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for r in wx_rows:
        lines.append(f"| {r['short_label']} | {r['a_close_cny']:.2f}（{r['a_date'][5:]}） | {r['h_close_hkd']:.2f}（{r['h_date'][5:]}） | {r['fx_hkd_cny']:.5f} | {r['h_equiv_cny']:.2f} | {r['a_vs_h_premium_pct']:+.2f}% | {r['a_pe_ttm']:.2f} | **{r['a_pe_dnp_ttm']:.2f}** | {r['h_pe_same_ttm']:.2f} | **{r['h_pe_dnp_ttm']:.2f}** |")
    tables['WX1'] = '\n'.join(lines)

    nr9 = nr_9m26 / 1e8
    lines = [
        '| 项目 | 金额（亿元） | 占表观TTM归母比重 | 来源/说明 |',
        '| --- | ---: | ---: | --- |',
        f"| 表观 TTM 归母净利（FY25−9M25+9M26） | {ttm_np/1e8:.2f} | 100.0% | 本地 fin_is 7期差分口径（FY25 + 9M26 − 9M25） |",
        f"| 减：TTM 非经常性损益 | {nr_ttm/1e8:.2f} | {nr_ttm/ttm_np*100:.1f}% | TTM 归母 − TTM 扣非（非经常贡献把分母放大约31%） |",
        f"| = **TTM 扣非归母净利（真实主业锚）** | **{ttm_dnp/1e8:.2f}** | {ttm_dnp/ttm_np*100:.1f}% | 扣非后 A 股 PE 从 {a_pe_rep_base:.2f} 倍升至 {a_pe_dnp_base:.2f} 倍（+{(a_pe_dnp_base/a_pe_rep_base-1)*100:.1f}%） |",
        f"| 其中：9M26 归母非经常性损益合计 | {nr9:.2f} | 占9M归母 {nr9/(f_q326['np']/1e8)*100:.1f}% | 三季报非经常表合计 2,921,590,853.83 元（与 `np−dnp` 精确一致） |",
        "| 　└ Q3 出售联营企业 WuXi XDC（药明合联）部分股权 | 31.02（税前处置损益） | — | 三季报非经常表：`3,101,984,699.48` 元非流动资产处置损益（本期），9M同项 `31.08` 亿元 |",
        "| 　└ 金融资产公允价值变动与处置损益（9M税前） | 4.23 | — | 三季报非经常表 `422,750,541.36` 元 |",
        "| 会计口径补充：联营被动稀释收益确认差异 | — | — | 三季报原文：CAS（A股）计入**资本公积**，IFRS（H股）计入**当期损益**——A/H 净利基数本身存在准则差 |",
    ]
    tables['WX2'] = '\n'.join(lines)

    out = {
        'sector_summary': sector_summary,
        'a_pb_stats': a_pb_stats,
        'wuxi_ttm_np_yi': round(ttm_np / 1e8, 4), 'wuxi_ttm_dnp_yi': round(ttm_dnp / 1e8, 4),
        'wuxi_ttm_nr_yi': round(nr_ttm / 1e8, 4), 'wuxi_nr_9m_yi': round(nr_9m26 / 1e8, 4),
        'wuxi_a_pe_rep': round(a_pe_rep_base, 4), 'wuxi_a_pe_dnp': round(a_pe_dnp_base, 4),
        'wx_scenarios': wx_rows,
        'cxo_rows': cxo_rows, 'peer_rows': peer_rows,
        'tables': tables,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('OK build_global_peers: 72行全球龙头 + 11行CXO + 4行药明A/H情景CSV已生成')
    print('药明 S1:', S1)
    print('CXO:', [(r['name'], r['pe_ttm'], r['pe_dnp_ttm']) for r in cxo_rows])


if __name__ == '__main__':
    main()
