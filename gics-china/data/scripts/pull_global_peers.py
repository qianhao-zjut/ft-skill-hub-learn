#!/usr/bin/env python3
"""拉取全球同业与药明康德 A/H 复核所需的在线原始缓存（联网脚本）。

运行（需本地富途 OpenD 127.0.0.1:11111 开启 + anaconda python 环境含 futu-api）：
  /opt/anaconda3/bin/python3 data/scripts/pull_global_peers.py [--force]

落盘目录 data/raw/global_peers/：
  futu_snapshot.json      富途 get_market_snapshot 原始字段缓存（含 update_time）
  futu_klines.json        富途 request_history_kline（AuType.NONE 未复权）12/20~12/29 日K收盘价
  eastmoney_klines.json   东财 push2his 日K（A股 603259 / 港股 02359，确认 12-25 港股休市）
  manifest.json           拉取元信息与代码覆盖校验
幂等规则：缓存齐全且无 --force 时直接退出，不重拉。
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import requests
from futu import OpenQuoteContext  # type: ignore  # 仅联网脚本使用，运行环境为 anaconda python

RAW_DIR = Path(__file__).resolve().parents[1] / 'raw' / 'global_peers'

# 11 个 GICS 板块全球代表性龙头（全部为主板美股或 NYSE/Nasdaq 挂牌 ADR，不用 OTC）
GLOBAL_POOL = {
    '10': ('能源', ['US.XOM', 'US.CVX', 'US.SHEL', 'US.TTE', 'US.BP', 'US.COP']),
    '15': ('原材料', ['US.LIN', 'US.BHP', 'US.RIO', 'US.VALE', 'US.NEM', 'US.FCX', 'US.LYB']),
    '20': ('工业', ['US.CAT', 'US.DE', 'US.RTX', 'US.UNP', 'US.UPS', 'US.ETN', 'US.HON']),
    '25': ('可选消费', ['US.TSLA', 'US.TM', 'US.HD', 'US.MCD', 'US.NKE', 'US.BKNG', 'US.SBUX']),
    '30': ('必需消费', ['US.WMT', 'US.COST', 'US.PG', 'US.KO', 'US.PEP', 'US.PM', 'US.MDLZ']),
    '35': ('医疗保健', ['US.LLY', 'US.UNH', 'US.JNJ', 'US.NVO', 'US.PFE', 'US.MRK', 'US.ABBV']),
    '40': ('金融', ['US.JPM', 'US.BAC', 'US.WFC', 'US.C', 'US.GS', 'US.HSBC']),
    '45': ('信息技术', ['US.NVDA', 'US.MSFT', 'US.AAPL', 'US.AVGO', 'US.TSM', 'US.ASML', 'US.CRM']),
    '50': ('通信服务', ['US.GOOGL', 'US.META', 'US.NFLX', 'US.TMUS', 'US.VZ', 'US.DIS']),
    '55': ('公用事业', ['US.NEE', 'US.DUK', 'US.SO', 'US.CEG', 'US.AEP', 'US.D']),
    '60': ('房地产', ['US.PLD', 'US.AMT', 'US.EQIX', 'US.SPG', 'US.O', 'US.WELL']),
}
CXO_US = ['US.IQV', 'US.CRL', 'US.TMO', 'US.WST', 'US.DGX']
CXO_HK = ['HK.02359', 'HK.02269', 'HK.02268']


def fetch_em_kline(secid):
    url = 'https://push2his.eastmoney.com/api/qt/stock/kline/get'
    params = {'secid': secid, 'fields1': 'f1,f2,f3', 'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58',
              'klt': 101, 'fqt': 0, 'beg': '20261220', 'end': '20261230'}
    r = requests.get(url, params=params, headers={'User-Agent': 'Mozilla/5.0'}, timeout=20)
    r.raise_for_status()
    d = r.json().get('data') or {}
    out = []
    for line in (d.get('klines') or []):
        parts = line.split(',')
        out.append({'date': parts[0], 'open': float(parts[1]), 'close': float(parts[2]),
                    'high': float(parts[3]), 'low': float(parts[4])})
    return {'name': d.get('name') or '', 'klines': out}


def main():
    force = '--force' in sys.argv
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    needed = [RAW_DIR / f for f in ('futu_snapshot.json', 'eastmoney_klines.json', 'manifest.json')]
    if not force and all(p.exists() for p in needed):
        print('OK pull_global_peers: 缓存已齐全，离线复用（--force 可强制重拉）')
        return

    pool_codes = [c for _, codes in GLOBAL_POOL.values() for c in codes]
    all_futu = pool_codes + CXO_US + CXO_HK + ['SH.603259']
    assert len(pool_codes) == 72

    ctx = OpenQuoteContext(host='127.0.0.1', port=11111)
    ret, snap = ctx.get_market_snapshot(all_futu)
    assert ret == 0, f'snapshot failed: {snap}'
    snap_rows = []
    for _, r in snap.iterrows():
        d = {}
        for k in snap.columns:
            v = r[k]
            try:
                import math
                if isinstance(v, float) and math.isnan(v):
                    v = None
            except Exception:
                pass
            if k in ('code', 'name', 'update_time'):
                d[k] = str(v)
            elif isinstance(v, (int, float)):
                d[k] = float(v)
            else:
                d[k] = str(v)
        snap_rows.append(d)
    (RAW_DIR / 'futu_snapshot.json').write_text(json.dumps({'fetched_at': datetime.now().isoformat(timespec='seconds'), 'data': snap_rows}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    ctx.close()

    # 用东财日K并发拉取收盘价（避开富途历史K线限流，且A/H/美股同源）
    from concurrent.futures import ThreadPoolExecutor

    def _fetch_code(fc):
        prefixes = (105, 106, 107) if fc.startswith('US.') else ((116,) if fc.startswith('HK.') else (1,))
        for mkt in prefixes:
            secid = f'{mkt}.{fc.split(".")[1]}'
            d = fetch_em_kline(secid)
            if d['klines']:
                return fc, {'secid': secid, 'name': d['name'], 'klines': d['klines']}
        raise RuntimeError(f'eastmoney kline not found for {fc}')

    with ThreadPoolExecutor(max_workers=6) as ex:
        found = dict(ex.map(_fetch_code, all_futu))
    (RAW_DIR / 'eastmoney_klines.json').write_text(json.dumps(found, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    manifest = {
        'fetched_at': datetime.now().isoformat(timespec='seconds'),
        'n_global_pool': len(pool_codes), 'n_futu_snap': len(snap_rows),
        'n_klines': len(found),
        'codes_in_pool': pool_codes, 'cxo_us': CXO_US, 'cxo_hk': CXO_HK,
        'last_trade_dates_sample': {c: [x['date'] for x in found[c]['klines']] for c in ('US.XOM', 'HK.02359', 'SH.603259')},
    }
    (RAW_DIR / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'OK pull_global_peers: 拉取 {len(snap_rows)} 个富途快照 + {len(found)} 条东财K线序列 -> {RAW_DIR}')


if __name__ == '__main__':
    main()
