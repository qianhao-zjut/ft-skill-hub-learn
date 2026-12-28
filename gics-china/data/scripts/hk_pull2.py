import futu as ft, json, time, os
exec(open('hk_sector_map.py').read()) if os.path.exists('hk_sector_map.py') else None
SECTOR=json.load(open('hk_sector_map.json'))
q=ft.OpenQuoteContext(host='127.0.0.1',port=11111)
ret,pl=q.get_plate_list(ft.Market.HK, ft.Plate.INDUSTRY)
plates=[(r.code,r.plate_name) for r in pl.itertuples() if r.plate_name in SECTOR]
plates.sort(key=lambda x: x[1]=='综合企业')
state_path='hk_state.json'
state=json.load(open(state_path)) if os.path.exists(state_path) else {'code2sec':{},'code2name':{},'done_plates':[]}
for code,name in plates:
    if name in state['done_plates']: continue
    for attempt in range(4):
        ret,df=q.get_plate_stock(code)
        if ret==0: break
        time.sleep(5+attempt*5)
    if ret!=0:
        print('fail',name,ret,flush=True); time.sleep(3); continue
    for r in df.itertuples():
        if r.code not in state['code2sec']:
            state['code2sec'][r.code]=SECTOR[name]; state['code2name'][r.code]=r.stock_name
    state['done_plates'].append(name)
    json.dump(state,open(state_path,'w'),ensure_ascii=False)
    print('plate',name,len(df),'total',len(state['code2sec']),flush=True)
    time.sleep(3.2)
print('plates done',len(state['done_plates']),'stocks',len(state['code2sec']),flush=True)
q.close()
