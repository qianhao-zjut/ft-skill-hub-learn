import json, statistics
d=json.load(open('agg.json')); rows=d['rows']
F26={r['SECURITY_CODE']:r for r in json.load(open('fin_2026Q3.json')) if r.get('DATATYPE','').endswith('三季报')}
for r in rows:
    for k in ('mcap','fcap','np9_26','np9_25','np_fy25','ttm','pe'):
        if r.get(k) is not None: r[k]=float(r[k])
G={
 '151040 金属与采矿':['工业金属','贵金属','小金属','金属新材料'],
 '251020 汽车':['乘用车','商用车','汽车零部件','摩托车及其他','汽车服务'],
 '302010 饮料':['白酒Ⅱ','非白酒','饮料乳品'],
 '551010 电力':['电力'],
 '452010 通信设备':['通信设备'],
 '201040 电气设备与零部件':['电池','电网设备','电机Ⅱ','其他电源设备Ⅱ','照明设备Ⅱ','风电设备'],
 '402030 资本市场':['证券Ⅱ','多元金融'],
 '602020 房地产管理与开发':['房地产开发','房地产服务'],
 '101020 石油天然气与消耗性燃料':['煤炭开采','油气开采Ⅱ','油服工程','炼化及贸易','焦炭Ⅱ'],
 '351010 医疗保健设备与用品':['医疗器械'],
 '452020 技术硬件与存储':['消费电子','计算机设备'],
}
out={}
for name,inds in G.items():
    rs=[x for x in rows if x['ind'] in inds]
    m=sum(x['mcap'] for x in rs); t=sum(x['ttm'] for x in rs if x['ttm'] is not None)
    p26=sum(x['np9_26'] for x in rs if x['np9_26'] is not None); p25=sum(x['np9_25'] for x in rs if x['np9_25'] is not None)
    loss=sum(1 for x in rs if x['ttm'] is not None and x['ttm']<0)
    fy=sum(x['np_fy25'] for x in rs if x['np_fy25'] is not None)
    print(f"{name:28s} n={len(rs):4d} mcap={m/1e8:8.0f}亿 PE={(m/t if t>0 else float('nan')):6.1f} 9M26={p26/1e8:7.0f}亿 同比={(p26/p25-1)*100 if p25>0 else float('nan'):7.1f}% TTM={t/1e8:7.0f}亿 亏损={loss:3d} 前3={[ (x['name'],round(x['mcap']/m*100,1)) for x in sorted(rs,key=lambda y:-y['mcap'])[:3]]}")
    out[name]=[x['code'] for x in rs]
json.dump(out,open('groups.json','w'))
