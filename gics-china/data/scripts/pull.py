import requests, json, time, sys
h={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'}
U='https://datacenter-web.eastmoney.com/api/data/v1/get'

def fetch(report, filt, pz=500):
    out=[]; page=1
    while True:
        for attempt in range(4):
            try:
                r=requests.get(U,params={'reportName':report,'columns':'ALL','pageNumber':page,'pageSize':pz,
                    'source':'WEB','client':'WEB','filter':filt},headers=h,timeout=25)
                d=r.json()
                if d.get('success'): break
            except Exception as e:
                pass
            time.sleep(2+attempt*2)
        else:
            print('FAIL page',page); break
        res=d['result']; data=res['data']; out+=data
        pages=res['pages']
        print(report,'page',page,'/',pages,'rows',len(out),flush=True)
        if page>=pages: break
        page+=1; time.sleep(1.0)
    return out

val=fetch('RPT_VALUEANALYSIS_DET',"(TRADE_DATE='2026-12-25')")
json.dump(val,open('val_20261225.json','w'),ensure_ascii=False)
print('VAL rows',len(val))
fin=fetch('RPT_LICO_FN_CPD',"(REPORTDATE='2026-09-30')")
json.dump(fin,open('fin_2026Q3.json','w'),ensure_ascii=False)
print('FIN rows',len(fin))
fin5=fetch('RPT_LICO_FN_CPD',"(REPORTDATE='2025-09-30')")
json.dump(fin5,open('fin_2025Q3.json','w'),ensure_ascii=False)
print('FIN5 rows',len(fin5))
val5=fetch('RPT_VALUEANALYSIS_DET',"(TRADE_DATE='2025-12-25')")
json.dump(val5,open('val_20251225.json','w'),ensure_ascii=False)
print('VAL5 rows',len(val5))
