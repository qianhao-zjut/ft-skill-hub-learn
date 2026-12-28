import json, csv, statistics
M={'10':['煤炭开采','油气开采Ⅱ','油服工程','炼化及贸易','焦炭Ⅱ'],
'15':['化学原料','化学制品','化学纤维','塑料','橡胶','农化制品','非金属材料Ⅱ','金属新材料','工业金属','贵金属','小金属','能源金属','普钢','特钢Ⅱ','冶钢原料','水泥','玻璃玻纤','装修建材','造纸','包装印刷'],
'20':['通用设备','专用设备','自动化设备','工程机械','轨交设备Ⅱ','电机Ⅱ','电网设备','其他电源设备Ⅱ','照明设备Ⅱ','风电设备','电池','军工电子Ⅱ','航空装备Ⅱ','航天装备Ⅱ','地面兵装Ⅱ','航海装备Ⅱ','物流','航运港口','铁路公路','航空机场','专业服务','工程咨询服务Ⅱ','专业工程','基础建设','房屋建设Ⅱ','装修装饰Ⅱ','环保设备Ⅱ','环境治理','综合Ⅱ','贸易Ⅱ'],
'25':['汽车零部件','乘用车','商用车','摩托车及其他','汽车服务','家电零部件Ⅱ','白色家电','黑色家电','小家电','厨卫电器','其他家电Ⅱ','家居用品','纺织制造','服装家纺','饰品','文娱用品','教育','旅游及景区','酒店餐饮','旅游零售Ⅱ','体育Ⅱ','一般零售','专业连锁Ⅱ','互联网电商'],
'30':['白酒Ⅱ','非白酒','饮料乳品','食品加工','休闲食品','调味发酵品Ⅱ','农产品加工','饲料','养殖业','种植业','渔业','林业Ⅱ','农业综合Ⅱ','动物保健Ⅱ','个护用品','化妆品'],
'35':['化学制药','中药Ⅱ','生物制品','医疗器械','医疗服务','医药商业','医疗美容'],
'40':['银行Ⅱ','证券Ⅱ','保险Ⅱ','多元金融'],
'45':['半导体','消费电子','元件','光学光电子','其他电子Ⅱ','电子化学品Ⅱ','计算机设备','软件开发','IT服务Ⅱ','通信设备','光伏设备'],
'50':['通信服务','游戏Ⅱ','数字媒体','影视院线','广告营销','出版','电视广播Ⅱ'],
'55':['电力','燃气Ⅱ'],
'60':['房地产开发','房地产服务']}
I2S={i:k for k,v in M.items() for i in v}
NAME={'10':'能源','15':'原材料','20':'工业','25':'可选消费','30':'必需消费','35':'医疗保健','40':'金融','45':'信息技术','50':'通信服务','55':'公用事业','60':'房地产'}
H=json.load(open('hist_val.json')); dates=sorted(H)
series={k:{} for k in M}; mc={k:{} for k in M}
for dt in dates:
    em={k:0.0 for k in M}; mm={k:0.0 for k in M}
    for r in H[dt]:
        s=I2S.get(r['b'])
        if not s: continue
        m=r['m'] or 0
        if m<=0: continue
        mm[s]+=m
        pe=r['pe']
        if pe not in (None,0):
            try: em[s]+=m/pe
            except ZeroDivisionError: pass
    for k in M:
        mc[k][dt]=mm[k]
        series[k][dt]= (mm[k]/em[k]) if em[k]>0 else None
out='/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/data/2019-2026-sector-pe-quarterly.csv'
with open(out,'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['date']+[f"{k} {NAME[k]}" for k in M]+['全市场'])
    for dt in dates:
        tot_m=sum(mc[k][dt] for k in M)
        em=sum((mc[k][dt]/series[k][dt]) for k in M if series[k].get(dt))
        w.writerow([dt]+[('%.1f'%series[k][dt]) if series[k][dt] else '' for k in M]+[('%.1f'%(tot_m/em)) if em>0 else ''])
print('written',out)
print('\n板块 PE 历史分位（2019Q1-2026Q4，32 个季末）')
print(f"{'板块':8s}{'当前':>7s}{'分位':>7s}{'中位':>7s}{'最低':>7s}{'最高':>7s}{'2021峰值':>9s}")
res={}
for k in M:
    v=[series[k][d] for d in dates if series[k].get(d)]
    cur=series[k][dates[-1]]
    if not v or not cur: print(k,NAME[k],'无有效序列'); continue
    pct=sum(1 for x in v if x<cur)/len(v)*100
    v21=[series[k][d] for d in dates if d.startswith('2021') and series[k].get(d)]
    res[k]=dict(cur=cur,pct=pct,med=statistics.median(v),mn=min(v),mx=max(v),peak21=max(v21) if v21 else None,n=len(v))
    f=lambda x:'%.1f'%x if x else '—'
    print(f"{k} {NAME[k]:6s}{cur:7.1f}{pct:6.0f}%{statistics.median(v):7.1f}{min(v):7.1f}{max(v):7.1f}{(max(v21) if v21 else 0):9.1f}")
json.dump(res,open('pe_percentile.json','w'),ensure_ascii=False)
print('\n近 8 个季度（2025Q1 起）:')
print('板块      '+' '.join(d[2:7] for d in dates[-8:]))
for k in M:
    print(f"{NAME[k]:8s}"+' '.join(('%6.1f'%series[k][d]) if series[k].get(d) else '     —' for d in dates[-8:]))
