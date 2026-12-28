import json, statistics, collections
d=json.load(open('agg.json')); rows=d['rows']
for r in rows:
    for k in ('mcap','fcap','np9_26','np9_25','np_fy25','ttm','pe','pb'):
        if r.get(k) is not None: r[k]=float(r[k])
S={'10':'能源','15':'原材料','20':'工业','25':'可选消费','30':'必需消费','35':'医疗保健','40':'金融','45':'信息技术','50':'通信服务','55':'公用事业','60':'房地产'}
def agg(rs):
    mcap=sum(x['mcap'] for x in rs); ttm=sum(x['ttm'] for x in rs if x['ttm'] is not None)
    p26=sum(x['np9_26'] for x in rs if x['np9_26'] is not None); p25=sum(x['np9_25'] for x in rs if x['np9_25'] is not None)
    return mcap, (mcap/ttm if ttm>0 else None), (p26/p25-1 if p25>0 else None), ttm
for sec in ['45','30','25','55','50','15','20','35','40','10','60']:
    rs=[x for x in rows if x['sec']==sec]
    print(f'\n=== {sec} {S[sec]} ({len(rs)}家)')
    by=collections.defaultdict(list)
    for x in rs: by[x['ind']].append(x)
    stats=[]
    for ind,g in by.items():
        m,pe,gr,ttm=agg(g); stats.append((m,ind,len(g),pe,gr,ttm))
    for m,ind,n,pe,gr,ttm in sorted(stats,reverse=True)[:8]:
        print(f'  {ind:12s} n={n:4d} mcap={m/1e8:8.0f}亿 PE={(pe or 0):6.1f} 净利同比={(gr or 0)*100:8.1f}% TTM={ttm/1e8:8.0f}亿')
# 信息技术内部贡献
rs=[x for x in rows if x['sec']=='45']
rs2=sorted([x for x in rs if x['np9_26'] is not None],key=lambda x:x['np9_26']-(x['np9_25'] or 0),reverse=True)[:12]
print('\n信息技术 净利增量 TOP12:')
for x in rs2: print(f"  {x['name']:8s} {x['ind']:10s} ΔNP={(x['np9_26']-(x['np9_25'] or 0))/1e8:8.0f}亿 mcap={x['mcap']/1e8:7.0f}亿")
