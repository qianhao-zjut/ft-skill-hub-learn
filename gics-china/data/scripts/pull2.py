import requests, json, time
h={'User-Agent':'Mozilla/5.0'}
U='https://datacenter-web.eastmoney.com/api/data/v1/get'
def fetch(report, filt, pz=500):
    out=[]; page=1
    while True:
        for a in range(4):
            try:
                r=requests.get(U,params={'reportName':report,'columns':'ALL','pageNumber':page,'pageSize':pz,'source':'WEB','client':'WEB','filter':filt},headers=h,timeout=25)
                d=r.json()
                if d.get('success'): break
            except Exception: pass
            time.sleep(2+a*2)
        else:
            print('FAIL',page); break
        res=d['result']; out+=res['data']
        if page>=res['pages']: break
        page+=1; time.sleep(0.8)
    print(report,filt,len(out),flush=True)
    return out
fy25=fetch('RPT_LICO_FN_CPD',"(REPORTDATE='2025-12-31')")
json.dump(fy25,open('fin_2025FY.json','w'),ensure_ascii=False)
