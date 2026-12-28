import json, requests, re
h={'User-Agent':'Mozilla/5.0'}
V={r['SECURITY_CODE']:r for r in json.load(open('val_20261225.json'))}
def pre(c): return 'sh' if c[0] in '69' else ('bj' if c[0]=='8' else 'sz')
codes=['601899','603993','600362','600547','601600','002594','600104','601633','600660','000625',
       '600900','003816','600025','601985','300308','300502','601869','300750','600406','002028',
       '688981','688825','002371','600519','601318','600030','000858']
url='https://qt.gtimg.cn/q='+','.join(pre(c)+c for c in codes)
r=requests.get(url,headers=h,timeout=20); r.encoding='gbk'
rows=[]
for line in r.text.strip().split(';'):
    if '=' not in line: continue
    f=line.split('~')
    if len(f)<47: continue
    code=f[2]; name=f[1]; pe=float(f[39]) if f[39] else None
    mcap=float(f[45]) if f[45] else None   # 亿元
    rows.append((code,name,mcap,pe))
print(f"{'代码':8s}{'名称':10s}{'腾讯市值亿':>10s}{'东财市值亿':>10s}{'偏差':>8s}{'腾讯PE':>8s}{'东财PE':>8s}{'PE偏差':>8s}")
devs=[]
for code,name,mc,pe in rows:
    v=V.get(code); 
    if not v: print(code,name,'东财缺失'); continue
    em=(v['TOTAL_MARKET_CAP'] or 0)/1e8; ep=v.get('PE_TTM')
    d=(mc/em-1)*100 if em else float('nan')
    dp=(pe/ep-1)*100 if ep and pe else float('nan')
    devs.append(abs(d)); 
    print(f"{code:8s}{name:10s}{mc:10.0f}{em:10.0f}{d:7.2f}%{(pe or 0):8.2f}{(ep or 0):8.2f}{dp:7.2f}%")
print('\n市值偏差 中位/最大: %.3f%% / %.3f%%'%(sorted(devs)[len(devs)//2],max(devs)))
