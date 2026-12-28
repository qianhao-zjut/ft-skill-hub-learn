import json, statistics
V=json.load(open('val_20261225.json'))
F={r['SECURITY_CODE']:r for r in json.load(open('fin_2026Q3.json')) if r.get('DATATYPE','').endswith('三季报')}
F25={r['SECURITY_CODE']:r for r in json.load(open('fin_2025Q3.json')) if r.get('DATATYPE','').endswith('三季报')}
FY={r['SECURITY_CODE']:r for r in json.load(open('fin_2025FY.json')) if r.get('DATATYPE','').endswith('年报')}
idx={r['SECURITY_NAME_ABBR']:r for r in V}
def ttm(c):
    a=F.get(c);b=F25.get(c);y=FY.get(c)
    if not(a and b and y): return None
    return a['PARENT_NETPROFIT']+y['PARENT_NETPROFIT']-b['PARENT_NETPROFIT']
def row(r):
    c=r['SECURITY_CODE'];f=F.get(c);f5=F25.get(c)
    n26=f['PARENT_NETPROFIT'] if f else None; n25=f5['PARENT_NETPROFIT'] if f5 else None
    return dict(name=r['SECURITY_NAME_ABBR'],code=c,mcap=r['TOTAL_MARKET_CAP'],pe=r.get('PE_TTM'),pb=r.get('PB_MRQ'),
        rev=(f['TOTAL_OPERATE_INCOME']/1e8 if f else None),np=(n26/1e8 if n26 is not None else None),
        g=((n26/n25-1)*100 if (n26 is not None and n25 and n25>0) else None),
        roe=(f['WEIGHTAVG_ROE'] if f else None),gm=(f['XSMLL'] if f else None), ttm=ttm(c), ind=r['BOARD_NAME'])
def show(title, rs, topn=12):
    m=sum(x['mcap'] or 0 for x in rs); t=sum(x['ttm'] for x in rs if x['ttm'] is not None)
    p26=sum(x['np'] for x in rs if x['np'] is not None); 
    base=[x for x in rs]
    n25=sum(F25[x['code']]['PARENT_NETPROFIT']/1e8 for x in base if x['code'] in F25 and F25[x['code']]['PARENT_NETPROFIT'] is not None)
    loss=sum(1 for x in rs if x['ttm'] is not None and x['ttm']<0)
    pes=[x['pe'] for x in rs if x['pe'] and x['pe']>0]
    print(f"\n=== {title} === {len(rs)}家 市值{m/1e12:.2f}万亿 PE{(m/t if t>0 else 0):.1f} PE_med{(statistics.median(pes) if pes else 0):.1f} 净利{p26:.0f}亿 同比{(p26/n25-1)*100 if n25>0 else 0:.1f}% 亏损{loss}")
    for x in sorted(rs,key=lambda y:-(y['mcap'] or 0))[:topn]:
        print(f"  {x['name'][:8]:9s}{x['code']:7s}{x['mcap']/1e8:8.0f}亿 PE{(('%.1f'%x['pe']) if x['pe'] and x['pe']>0 else '—'):>7s} 营收{(x['rev'] or 0):8.1f} 净利{(x['np'] or 0):8.1f} 同比{(('%.1f%%'%x['g']) if x['g'] is not None else '—'):>8s} ROE{(x['roe'] or 0):5.1f} 毛利{(x['gm'] or 0):5.1f} {x['ind']}")
A=[];B=[];C=[]
FOOD=['食品加工','休闲食品','调味发酵品Ⅱ','农产品加工','饲料','养殖业','种植业','渔业','林业Ⅱ','农业综合Ⅱ','动物保健Ⅱ']
for r in V:
    x=row(r)
    if x['ind'] in FOOD: A.append(x)
    if x['ind']=='软件开发': B.append(x)
CXO=['药明康德','泰格医药','康龙化成','凯莱英','博腾股份','九洲药业','昭衍新药','美迪西','皓元医药','药石科技','诺泰生物','博瑞医药','奥翔药业','诚达药业','百诚医药','诺思格','普蕊斯','药康生物','南模生物','阿拉丁','泰坦科技','百普赛斯','义翘神州','诺禾致源','奥浦迈','近岸蛋白','优宁维','洁特生物','莱伯泰科','聚光科技','东富龙','楚天科技','森松国际']
for r in V:
    x=row(r)
    if x['name'] in CXO: C.append(x)
show('302020 食品（含养殖/饲料）',A,14)
show('451030 软件（东财“软件开发”）',B,14)
show('352030 生命科学工具与服务（CXO+科研试剂仪器，人工清单）',C,14)
json.dump({'food':A,'sw':B,'cxo':C},open('three.json','w'),ensure_ascii=False)
# 子拆分
def sub(title, rs):
    m=sum(x['mcap'] or 0 for x in rs); t=sum(x['ttm'] for x in rs if x['ttm'] is not None)
    p=sum(x['np'] for x in rs if x['np'] is not None); n=sum(F25[x['code']]['PARENT_NETPROFIT']/1e8 for x in rs if x['code'] in F25 and F25[x['code']]['PARENT_NETPROFIT'] is not None)
    print(f"  {title:14s}{len(rs):4d}家 {m/1e12:5.2f}万亿 PE{(m/t if t>0 else 0):6.1f} 净利{p:8.0f}亿 同比{((p/n-1)*100 if n>0 else 0):7.1f}% 亏损{sum(1 for x in rs if x['ttm'] is not None and x['ttm']<0)}")
print('\n--- 302020 子拆分 ---')
for n_,inds in [('养殖+饲料',['养殖业','饲料']),('包装食品',['食品加工','休闲食品','调味发酵品Ⅱ']),('农产品加工',['农产品加工']),('种植/渔业/林业',['种植业','渔业','林业Ⅱ','农业综合Ⅱ']),('动物保健',['动物保健Ⅱ'])]:
    sub(n_,[x for x in A if x['ind'] in inds])
print('\n--- 352030 子拆分 ---')
CO=['药明康德','泰格医药','康龙化成','凯莱英','博腾股份','九洲药业','昭衍新药','美迪西','皓元医药','药石科技','诺泰生物','博瑞医药','奥翔药业','诚达药业','百诚医药','诺思格','普蕊斯']
sub('CXO(外包服务)',[x for x in C if x['name'] in CO])
sub('科研试剂/仪器/生物试剂',[x for x in C if x['name'] not in CO])
