import json, collections, statistics
V=json.load(open('val_20261225.json'))
V0=json.load(open('val_20251225.json'))
F26={r['SECURITY_CODE']:r for r in json.load(open('fin_2026Q3.json')) if r.get('DATATYPE','').endswith('三季报')}
F25={r['SECURITY_CODE']:r for r in json.load(open('fin_2025Q3.json')) if r.get('DATATYPE','').endswith('三季报')}
FY={}
for r in json.load(open('fin_2025FY.json')):
    if r.get('DATATYPE','').endswith('年报'): FY[r['SECURITY_CODE']]=r

S={'10':'能源','15':'原材料','20':'工业','25':'可选消费','30':'必需消费','35':'医疗保健',
   '40':'金融','45':'信息技术','50':'通信服务','55':'公用事业','60':'房地产'}
M={
'10':['煤炭开采','油气开采Ⅱ','油服工程','炼化及贸易','焦炭Ⅱ'],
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
IND2SEC={i:k for k,v in M.items() for i in v}
allind={r['BOARD_NAME'] for r in V}
missing=allind-set(IND2SEC)
print('unmapped industries:',missing,'| mapped count',len(IND2SEC),'| universe industries',len(allind))
dups=[i for i,c in collections.Counter([x for v in M.values() for x in v]).items() if c>1]
print('dup industries:',dups)

def np_(d,code,key='PARENT_NETPROFIT'):
    r=d.get(code); return r.get(key) if r else None

rows=[]
for r in V:
    code=r['SECURITY_CODE']; sec=IND2SEC.get(r['BOARD_NAME'])
    if not sec: continue
    mcap=r['TOTAL_MARKET_CAP'] or 0; fcap=r['NOTLIMITED_MARKETCAP_A'] or 0
    pe=r.get('PE_TTM')
    p26=np_(F26,code); p25=np_(F25,code); pf=np_(FY,code)
    ttm=None
    if None not in (p26,p25,pf): ttm=p26+pf-p25
    rows.append(dict(code=code,name=r['SECURITY_NAME_ABBR'],sec=sec,ind=r['BOARD_NAME'],
        mcap=mcap,fcap=fcap,pe=pe,pb=r.get('PB_MRQ'),np9_26=p26,np9_25=p25,np_fy25=pf,ttm=ttm))
print('mapped rows',len(rows),'of',len(V))

# 一年前快照
V0m={r['SECURITY_CODE']:r for r in V0}
def agg(rs):
    mcap=sum(x['mcap'] for x in rs)
    ttm=[x['ttm'] for x in rs if x['ttm'] is not None]
    p26=[x['np9_26'] for x in rs if x['np9_26'] is not None]
    p25=[x['np9_25'] for x in rs if x['np9_25'] is not None]
    tot_ttm=sum(ttm); tot26=sum(p26); tot25=sum(p25)
    loss=sum(1 for x in rs if (x['ttm'] is not None and x['ttm']<0))
    pepos=[x['pe'] for x in rs if x['pe'] and x['pe']>0]
    return dict(n=len(rs),mcap=mcap,
        pe=(mcap/tot_ttm if tot_ttm>0 else None),
        pe_med=(statistics.median(pepos) if pepos else None),
        g=(tot26/tot25-1 if tot25 not in (0,None) and tot25>0 else None),
        ttm=tot_ttm,np26=tot26,np25=tot25,
        loss_n=loss,loss_w=(sum(x['mcap'] for x in rs if x['ttm'] is not None and x['ttm']<0)/mcap if mcap else None))

out={}
tot_mcap=sum(x['mcap'] for x in rows); tot_fcap=sum(x['fcap'] for x in rows)
print(f'ALL A-share mapped: 总市值 {tot_mcap/1e12:.2f} 万亿, 流通 {tot_fcap/1e12:.2f} 万亿')
print(f'{"板块":8s}{"公司":>6s}{"总市值万亿":>10s}{"占比":>8s}{"PE_TTM":>9s}{"PE中位":>8s}{"净利同比":>10s}{"TTM净利亿":>11s}{"亏损家数":>7s}')
for k in S:
    rs=[x for x in rows if x['sec']==k]; a=agg(rs); a['name']=S[k]; a['w']=a['mcap']/tot_mcap
    # 一年前PE
    rs0=[V0m[x['code']] for x in rs if x['code'] in V0m]
    out[k]=a
    print(f'{S[k]:8s}{a["n"]:6d}{a["mcap"]/1e12:10.2f}{a["w"]*100:7.1f}%'
          f'{(a["pe"] or 0):9.1f}{(a["pe_med"] or 0):8.1f}{((a["g"] or 0)*100):9.1f}%{a["ttm"]/1e8:11.0f}{a["loss_n"]:7d}')
json.dump({'rows':rows,'sectors':out,'tot_mcap':tot_mcap,'tot_fcap':tot_fcap},open('agg.json','w'),ensure_ascii=False,default=str)
