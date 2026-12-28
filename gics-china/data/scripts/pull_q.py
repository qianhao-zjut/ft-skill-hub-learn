"""拉取单季财报所需的 7 个报告期累计数据（东方财富 datacenter）。

输出：data/raw/fin_q/<REPORTDATE>.json —— {code: {name, board, np, rev, dt}}，只保留唯一主报表记录。
用途：q_agg.py 用累计数差分出单季（Q1、Q2=H1-Q1、Q3=9M-H1、Q4=FY-9M）。

必须带 filter=(REPORTDATE='YYYY-MM-DD')，否则接口返回“服务器繁忙/为空”。
"""
import json, os, time, sys
import requests

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw', 'fin_q')
os.makedirs(OUT, exist_ok=True)
U = 'https://datacenter-web.eastmoney.com/api/data/v1/get'
H = {'User-Agent': 'Mozilla/5.0'}
DATES = ['2025-03-31', '2025-06-30', '2025-09-30', '2025-12-31',
         '2026-03-31', '2026-06-30', '2026-09-30']
SUFFIX = {'03-31': '一季报', '06-30': '半年报', '09-30': '三季报', '12-31': '年报'}


def fetch(filt, pz=500):
    out, page = [], 1
    while True:
        for a in range(4):
            try:
                r = requests.get(U, params={'reportName': 'RPT_LICO_FN_CPD', 'columns': 'ALL',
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
    suffix = SUFFIX[dt[5:]]
    raw = fetch(f"(REPORTDATE='{dt}')")
    keep = {}
    for r in raw:
        if r.get('SECURITY_TYPE') != 'A股':
            continue
        if not (r.get('DATATYPE') or '').endswith(suffix):
            continue
        code = r['SECURITY_CODE']
        if code in keep:          # 同一报告期出现多条主报表记录时保留净利绝对值更大的那条
            if abs(r.get('PARENT_NETPROFIT') or 0) <= abs(keep[code]['np'] or 0):
                continue
        keep[code] = dict(name=r.get('SECURITY_NAME_ABBR'), board=r.get('BOARD_NAME'),
                          np=r.get('PARENT_NETPROFIT'), rev=r.get('TOTAL_OPERATE_INCOME'),
                          dt=r.get('DATATYPE'))
    json.dump(keep, open(path, 'w'), ensure_ascii=False)
    print(dt, 'raw', len(raw), 'kept', len(keep), flush=True)
    time.sleep(1.2)
print('done')
