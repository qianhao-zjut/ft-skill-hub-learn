"""拉取 2026 三季报的加权 ROE 与销售毛利率（代表公司表用）。

输出：data/raw/fin_roe.json —— {code: {roe, gm, name}}
字段：RPT_LICO_FN_CPD 的 WEIGHTAVG_ROE（加权平均 ROE，累计）、XSMLL（销售毛利率，累计）。
"""
import json, os, time
import requests

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw', 'fin_roe.json')
U = 'https://datacenter-web.eastmoney.com/api/data/v1/get'
H = {'User-Agent': 'Mozilla/5.0'}
COLS = 'SECURITY_CODE,SECURITY_NAME_ABBR,REPORTDATE,PARENT_NETPROFIT,TOTAL_OPERATE_INCOME,WEIGHTAVG_ROE,XSMLL,DATATYPE'

out = {}
page = 1
while True:
    for a in range(4):
        try:
            r = requests.get(U, params={'reportName': 'RPT_LICO_FN_CPD', 'columns': COLS, 'pageNumber': page,
                                        'pageSize': 500, 'source': 'WEB', 'client': 'WEB',
                                        'filter': "(REPORTDATE='2026-09-30')"}, headers=H, timeout=25)
            d = r.json()
            if d.get('success'):
                break
        except Exception:
            pass
        time.sleep(2 + a * 2)
    res = d['result']
    for x in res['data']:
        if not (x.get('DATATYPE') or '').endswith('三季报'):
            continue
        out[x['SECURITY_CODE']] = {'roe': x.get('WEIGHTAVG_ROE') or 0,
                                   'gm': x.get('XSMLL') or 0,
                                   'name': x.get('SECURITY_NAME_ABBR')}
    if page >= res['pages']:
        break
    page += 1
    time.sleep(1.0)

json.dump(out, open(OUT, 'w'), ensure_ascii=False)
print('kept', len(out))
