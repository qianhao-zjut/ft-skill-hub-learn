import futu as ft, json, time, os
state=json.load(open('hk_state.json'))
codes=sorted(state['code2sec'])
snap_path='hk_snap.json'
snap=json.load(open(snap_path)) if os.path.exists(snap_path) else {}
todo=[c for c in codes if c not in snap]
print('todo',len(todo),'of',len(codes),flush=True)
q=ft.OpenQuoteContext(host='127.0.0.1',port=11111)
for i in range(0,len(todo),200):
    batch=todo[i:i+200]
    ret=-1
    for attempt in range(4):
        ret,df=q.get_market_snapshot(batch)
        if ret==0: break
        time.sleep(4+attempt*4)
    if ret!=0:
        print('batch fail',i,flush=True); continue
    for r in df.itertuples():
        pe=r.pe_ttm_ratio; pb=r.pb_ratio
        snap[r.code]=dict(mcap=float(r.total_market_val or 0),
                          pe=float(pe) if pe==pe else None,
                          pb=float(pb) if pb==pb else None)
    json.dump(snap,open(snap_path,'w'))
    print('snap',len(snap),flush=True)
    time.sleep(1.2)
print('done',len(snap),flush=True)
q.close()
