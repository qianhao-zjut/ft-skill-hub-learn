#!/usr/bin/env python3
"""在线拉取 A 股 42 家上市银行 F10 主要指标（含银行专项不良率、拨备覆盖率、逾期贷款、净息差、核心一级资本等）。

仅本脚本访问网络；build / verify 全部离线读取 data/raw/bank_quality/ 缓存。
接口：东财 HSF10 `RPT_F10_FINANCE_MAINFINADATA`
  GET https://datacenter.eastmoney.com/securities/api/data/v1/get
  filter=(SECURITY_CODE in ("...","..."))(REPORT_DATE='YYYY-MM-DD')   （日期必须单引号）
缓存目录：data/raw/bank_quality/f10_{date}.json（含抓回原始字段，便于离线逐字段重算）
"""
import json
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent
RAW_OUT = DATA_DIR / 'raw' / 'bank_quality'
FIN_IS = DATA_DIR / 'raw' / 'fin_is' / '2026-09-30.json'

PERIODS = ['2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']
API = 'https://datacenter.eastmoney.com/securities/api/data/v1/get'


def main():
    RAW_OUT.mkdir(parents=True, exist_ok=True)
    fin = json.loads(FIN_IS.read_text(encoding='utf-8'))
    banks = sorted(c for c, v in fin.items() if v.get('ind') == '银行Ⅱ')
    assert len(banks) == 42, f'银行家数不是42: {len(banks)}'
    (RAW_OUT / 'bank_codes.json').write_text(json.dumps(banks, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    h = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://emweb.securities.eastmoney.com/'}
    codes_str = ','.join(f'"{c}"' for c in banks)
    manifest = []
    for p in PERIODS:
        out_p = RAW_OUT / f'f10_{p}.json'
        # 幂等：若缓存已含42家目标报告期完整记录则直接复用
        if out_p.exists():
            old = json.loads(out_p.read_text(encoding='utf-8'))
            old_codes = {r.get('SECURITY_CODE') for r in old.get('data') or []}
            if old_codes == set(banks) and old.get('report_date') == p:
                manifest.append({'report_date': p, 'count': len(old['data']), 'source': 'local_cache'})
                print(f'{p}: 使用本地缓存 {len(old["data"])} 家')
                continue
        flt = f'(SECURITY_CODE in ({codes_str}))(REPORT_DATE=\'{p}\')'
        data = None
        for attempt in range(4):
            try:
                r = requests.get(API, params={
                    'reportName': 'RPT_F10_FINANCE_MAINFINADATA', 'columns': 'ALL',
                    'pageNumber': 1, 'pageSize': 100, 'filter': flt,
                    'sortColumns': 'SECURITY_CODE', 'sortTypes': '1',
                    'source': 'HSF10', 'client': 'PC',
                }, headers=h, timeout=20)
                j = r.json()
                rows = (j.get('result') or {}).get('data') or []
                got = {x.get('SECURITY_CODE') for x in rows}
                if j.get('success') and got == set(banks):
                    data = rows
                    break
            except Exception as e:
                print(f'{p} attempt {attempt+1} err: {e}')
            time.sleep(2 + attempt * 2)
        if data is None:
            raise RuntimeError(f'{p} 未能拉齐42家银行数据')
        # 只保留我们需要的字段做缓存瘦身，同时保留全部银行专项字段
        slim_keys = ['SECUCODE', 'SECURITY_CODE', 'SECURITY_NAME_ABBR', 'REPORT_DATE', 'REPORT_DATE_NAME', 'NOTICE_DATE',
                     'BPS', 'ROEJQ', 'ROEKCJQ', 'TOTALOPERATEREVE', 'PARENTNETPROFIT', 'TOTALOPERATEREVETZ', 'PARENTNETPROFITTZ',
                     'TOTALDEPOSITS', 'GROSSLOANS', 'LOAN_ADVANCES', 'LTDRR', 'NEWCAPITALADER', 'FIRST_ADEQUACY_RATIO', 'HXYJBCZL',
                     'NONPERLOAN', 'NON_PERFORMING_LOAN', 'BLDKBBL', 'LOAN_PROVISION_RATIO', 'OVERDUE_LOANS',
                     'NET_INTEREST_MARGIN', 'NET_INTEREST_SPREAD', 'REVENUE_RATIO']
        slim = [{k: row.get(k) for k in slim_keys} for row in data]
        slim.sort(key=lambda x: x['SECURITY_CODE'])
        payload = {'report_date': p, 'api': API, 'reportName': 'RPT_F10_FINANCE_MAINFINADATA',
                   'count': len(slim), 'data': slim}
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        manifest.append({'report_date': p, 'count': len(slim), 'source': 'network'})
        cov = sum(1 for r in slim if r.get('NONPERLOAN') is not None)
        b_cov = sum(1 for r in slim if r.get('BLDKBBL') is not None)
        print(f'{p}: 已缓存 42 家（不良率非空 {cov}，拨备覆盖率非空 {b_cov}）')
        time.sleep(1.2)

    (RAW_OUT / 'manifest.json').write_text(json.dumps({'periods': manifest, 'bank_count': 42}, ensure_ascii=False, indent=2) + '\n',
                                           encoding='utf-8')
    print('OK pull_bank_quality manifest saved.')


if __name__ == '__main__':
    main()
