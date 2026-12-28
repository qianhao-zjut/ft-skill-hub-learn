import requests, json, time, os
H={'User-Agent':'Mozilla/5.0'}
U='https://datacenter-web.eastmoney.com/api/data/v1/get'
DATES=['2019-03-29','2019-06-28','2019-09-30','2019-12-31','2020-03-31','2020-06-30','2020-09-30','2020-12-31',
'2021-03-31','2021-06-30','2021-09-30','2021-12-31','2022-03-31','2022-06-30','2022-09-30','2022-12-30',
'2023-03-31','2023-06-30','2023-09-28','2023-12-29','2024-03-29','2024-06-28','2024-09-30','2024-12-31',
'2025-03-31','2025-06-30','2025-09-30','2025-12-31','2026-03-31','2026-06-30','2026-09-30','2026-12-25']
def fetch(dt):
    out=[]; page=1
    while True:
        d=None
        for a in range(4):
            try:
                r=requests.get(U,params={'reportName':'RPT_VALUEANALYSIS_DET','columns':'ALL','pageNumber':page,'pageSize':500,
                    'source':'WEB','client':'WEB','filter':f"(TRADE_DATE='{dt}')"},headers=H,timeout=25)
                d=r.json()
                if d.get('success') and d.get('result'): break
            except Exception: pass
            time.sleep(2+a*2)
        if not d or not d.get('success') or not d.get('result'): return None
        res=d['result']; out+=res['data']
        if page>=res['pages']: break
        page+=1; time.sleep(0.6)
    return out
path='hist_val.json'
store=json.load(open(path)) if os.path.exists(path) else {}
for dt in DATES:
    if dt in store: continue
    for trydt in [dt]:
        rows=fetch(trydt)
        if not rows:
            print('empty',trydt,flush=True); continue
        # 只保留聚合需要的字段，控制体积
        slim=[{'c':r['SECURITY_CODE'],'b':r['BOARD_NAME'],'m':r['TOTAL_MARKET_CAP'],'pe':r.get('PE_TTM')} for r in rows]
        store[trydt]=slim
        json.dump(store,open(path,'w'))
        print('ok',trydt,len(slim),flush=True)
        time.sleep(1.0)
print('dates done',len(store),flush=True)
