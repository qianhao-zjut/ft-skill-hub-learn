import json, csv, statistics
S={'10':'能源','15':'原材料','20':'工业','25':'可选消费','30':'必需消费','35':'医疗保健','40':'金融','45':'信息技术','50':'通信服务','55':'公用事业','60':'房地产'}
st=json.load(open('hk_state.json')); sn=json.load(open('hk_snap.json'))
c2s=st['code2sec']; c2n=st['code2name']
rows=[]
for code,sec in c2s.items():
    d=sn.get(code)
    if not d or d['mcap']<=0: continue
    rows.append(dict(code=code,name=c2n.get(code,''),sec=sec,mcap=d['mcap'],pe=d['pe'],pb=d['pb']))
print('总样本', len(rows), '有市值有快照')
tot=sum(r['mcap'] for r in rows)
print('总市值 %.2f 万亿港元'%(tot/1e12))
out=[]
for k in S:
    rs=[r for r in rows if r['sec']==k]
    m=sum(r['mcap'] for r in rs)
    earn=[r['mcap']/r['pe'] for r in rs if r['pe'] not in (None,0)]
    te=sum(earn)
    pbs=[r['pb'] for r in rs if r['pb'] is not None and r['pb']>0]
    loss=sum(1 for r in rs if r['pe'] is not None and r['pe']<0)
    out.append(dict(code=k,name=S[k],n=len(rs),mcap=m/1e9,w=m/tot*100,
        pe=(m/te if te>0 else None),pe_med=(statistics.median([r['pe'] for r in rs if r['pe'] and r['pe']>0]) if [r['pe'] for r in rs if r['pe'] and r['pe']>0] else None),
        pb_med=(statistics.median(pbs) if pbs else None),loss=loss))
print(f"{'板块':6s}{'家数':>6s}{'市值(万亿HKD)':>12s}{'权重':>8s}{'PE':>8s}{'PE中位':>8s}{'PB中位':>8s}{'亏损':>6s}")
for o in out:
    f=lambda x:'—' if x is None else '%.1f'%x
    print(f"{o['code']} {o['name']:5s}{o['n']:6d}{o['mcap']/1000:12.2f}{o['w']:7.1f}%{f(o['pe']):>8s}{f(o['pe_med']):>8s}{f(o['pb_med']):>8s}{o['loss']:6d}")
json.dump({'total':tot,'sectors':{o['code']:o for o in out},'n':len(rows)},open('hk_agg.json','w'),ensure_ascii=False)
# 前20大公司
print('\n市值前 20:')
for r in sorted(rows,key=lambda x:-x['mcap'])[:20]:
    print(f"  {r['name']:14s}{r['code']:10s}{S[r['sec']]:6s}{r['mcap']/1e9:9.0f}亿  PE {('%.1f'%r['pe']) if r['pe'] and r['pe']>0 else '—':>7s}")
