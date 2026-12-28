"""拉取 7 个报告期的利润表摘要（含扣非归母净利），用于全市场一次性/非经常性损益扫描。

数据源：东方财富 datacenter `RPT_DMSK_FN_INCOME`（按 REPORT_DATE 批量可取全市场，5,593 行/期）。
关键字段：PARENT_NETPROFIT（归母净利，累计）、DEDUCT_PARENT_NETPROFIT（扣非归母净利，累计）、
TOTAL_OPERATE_INCOME、OPERATE_PROFIT、TOTAL_PROFIT、INVEST_INCOME。

为什么不用 `RPT_LICO_FN_CPD` 的 DEDUCT_BASIC_EPS：该字段只在一季报/半年报/年报填充，**三季报为空**，
无法差分出单季扣非；本表的 DEDUCT_PARENT_NETPROFIT 每期都有。

输出：data/raw/fin_is/<REPORT_DATE>.json —— {code: {name, ind, np, dnp, rev, op, tp, inv, dt}}
"""
import json, os, time
import requests

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw', 'fin_is')
os.makedirs(OUT, exist_ok=True)
U = 'https://datacenter-web.eastmoney.com/api/data/v1/get'
H = {'User-Agent': 'Mozilla/5.0'}
DATES = ['2025-03-31', '2025-06-30', '2025-09-30', '2025-12-31',
         '2026-03-31', '2026-06-30', '2026-09-30']


def fetch(filt, pz=500):
    out, page = [], 1
    while True:
        for a in range(4):
            try:
                r = requests.get(U, params={'reportName': 'RPT_DMSK_FN_INCOME', 'columns': 'ALL',
                                            'pageNumber': page, 'pageSize': pz,
                                            'source': 'WEB', 'client': 'WEB', 'filter': filt},
                                 headers=H, timeout=25)
                d = r.json()
                if d.get('success'):
                    break
            except Exception as e:
                print('  retry', page, a, e, flush=True)
            time.sleep(2 + a * 2)
        else:
            print('FAIL page', page, flush=True)
            break
        res = d['result']
        out += res['data']
        if page >= res['pages']:
            break
        page += 1
        time.sleep(1.0)
    return out


for dt in DATES:
    path = os.path.join(OUT, f'{dt}.json')
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        print('skip', dt, flush=True)
        continue
    raw = fetch(f"(REPORT_DATE='{dt}')")
    keep = {}
    for r in raw:
        code = r.get('SECURITY_CODE')
        if not code or not code.isdigit():
            continue
        prev = keep.get(code)
        # 同一报告期可能有更正版：保留 NOTICE_DATE 更新的那条
        if prev and (prev['nd'] or '') > (r.get('NOTICE_DATE') or ''):
            continue
        keep[code] = dict(name=r.get('SECURITY_NAME_ABBR'), ind=r.get('INDUSTRY_NAME'),
                          np=r.get('PARENT_NETPROFIT'), dnp=r.get('DEDUCT_PARENT_NETPROFIT'),
                          rev=r.get('TOTAL_OPERATE_INCOME'), op=r.get('OPERATE_PROFIT'),
                          tp=r.get('TOTAL_PROFIT'), inv=r.get('INVEST_INCOME'),
                          dt=(r.get('REPORT_DATE') or '')[:10], nd=r.get('NOTICE_DATE') or '')
    for v in keep.values():
        v.pop('nd', None)
    json.dump(keep, open(path, 'w'), ensure_ascii=False)
    print(dt, 'raw', len(raw), 'kept', len(keep),
          '有扣非', sum(1 for v in keep.values() if v['dnp'] is not None), flush=True)
    time.sleep(1.2)
print('done')
