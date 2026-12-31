"""全球同业对照池与手工核实非富途同业参数（纯标准库数据模块，无网络、无第三方依赖）。

- GLOBAL_POOL：11 个 GICS 板块各选 6–7 家全球代表性美股主板公司或主板上市 ADR（均非 OTC），
  每家给出简短业务标签，便于与 A 股板块结构做可比性说明。
- FX_20261225_PBOC：中国外汇交易中心 2026-12-25 人民币汇率中间价（PBOC 官网公告），
  用于把市值统一折算成人民币亿元（仅作规模量级展示，PE/PB 为无量纲比值不需汇率）。
- CXO_EXTRA_NON_FUTU：富途取不到的瑞士 Lonza 与韩国 Samsung Biologics，取权威公开行情源精确值并注明估值日与来源。
"""

FX_20261225_PBOC = {
    'USD': 6.7004,   # 1美元 = 6.7004人民币
    'HKD': 0.85483,  # 1港元 = 0.85483人民币
    'CHF': 7.7482,   # 1瑞士法郎 = 7.7482人民币
    'KRW': 1.0 / 199.57,  # 1人民币 = 199.57韩元
    'CNY': 1.0,
}

PBOC_URL = 'https://www.pbc.gov.cn/zhengcehuobisi/125207/125217/125925/2026122509003725532/index.html'

GLOBAL_POOL = {
    '10': ('能源', [
        ('US.XOM', '埃克森美孚', '综合油气巨头'),
        ('US.CVX', '雪佛龙', '综合油气'),
        ('US.SHEL', '壳牌(ADR)', '综合油气'),
        ('US.TTE', '道达尔(ADR)', '综合油气'),
        ('US.BP', 'BP(ADR)', '综合油气'),
        ('US.COP', '康菲石油', '纯上游勘探开发'),
    ]),
    '15': ('原材料', [
        ('US.LIN', '林德气体', '工业气体'),
        ('US.BHP', '必和必拓(ADR)', '铜铁矿业'),
        ('US.RIO', '力拓(ADR)', '铁矿铜矿'),
        ('US.VALE', '淡水河谷(ADR)', '铁矿'),
        ('US.NEM', '纽蒙特', '黄金'),
        ('US.FCX', '自由港麦克莫兰', '铜金'),
        ('US.LYB', '利安德巴塞尔', '石化（原报告对照标的）'),
    ]),
    '20': ('工业', [
        ('US.CAT', '卡特彼勒', '工程机械'),
        ('US.DE', '迪尔', '农业机械'),
        ('US.RTX', '雷神技术', '航空航天与防务'),
        ('US.UNP', '联合太平洋', '铁路货运'),
        ('US.UPS', '联合包裹', '快递物流'),
        ('US.ETN', '伊顿', '电气设备'),
        ('US.HON', '霍尼韦尔', '综合工业自动化'),
    ]),
    '25': ('可选消费', [
        ('US.TSLA', '特斯拉', '电动车（高成长估值溢价）'),
        ('US.TM', '丰田(ADR)', '传统汽车龙头'),
        ('US.HD', '家得宝', '家装零售'),
        ('US.MCD', "麦当劳", '连锁餐饮'),
        ('US.NKE', '耐克', '运动服饰'),
        ('US.BKNG', 'Booking控股', '在线旅游平台'),
        ('US.SBUX', '星巴克', '连锁咖啡'),
    ]),
    '30': ('必需消费', [
        ('US.WMT', '沃尔玛', '商超零售'),
        ('US.COST', '好市多', '会员制仓储零售'),
        ('US.PG', '宝洁', '日化消费品'),
        ('US.KO', '可口可乐', '软饮料'),
        ('US.PEP', '百事', '食品饮料'),
        ('US.PM', '菲利普莫里斯', '烟草'),
        ('US.MDLZ', '亿滋国际', '零食'),
    ]),
    '35': ('医疗保健', [
        ('US.LLY', '礼来', '创新药（GLP-1高成长）'),
        ('US.UNH', '联合健康', '医疗保险与服务'),
        ('US.JNJ', '强生', '大型制药与医疗器械'),
        ('US.NVO', '诺和诺德(ADR)', '创新药（糖尿病/减重）'),
        ('US.PFE', '辉瑞', '大型制药'),
        ('US.MRK', '默沙东', '大型制药'),
        ('US.ABBV', '艾伯维', '大型制药'),
    ]),
    '40': ('金融', [
        ('US.JPM', '摩根大通', '综合银行龙头'),
        ('US.BAC', '美国银行', '商业银行'),
        ('US.WFC', '富国银行', '零售银行'),
        ('US.C', '花旗集团', '全球银行'),
        ('US.GS', '高盛', '投资银行'),
        ('US.HSBC', '汇丰控股(ADR)', '国际银行'),
    ]),
    '45': ('信息技术', [
        ('US.NVDA', '英伟达', 'AI/GPU芯片'),
        ('US.MSFT', '微软', '软件与云计算'),
        ('US.AAPL', '苹果', '消费电子终端'),
        ('US.AVGO', '博通', '芯片与基础设施软件'),
        ('US.TSM', '台积电(ADR)', '晶圆代工'),
        ('US.ASML', '阿斯麦(ADR)', '光刻设备'),
        ('US.CRM', '赛富时', '企业级SaaS软件'),
    ]),
    '50': ('通信服务', [
        ('US.GOOGL', '谷歌A', '搜索与AI平台'),
        ('US.META', 'Meta', '社交平台'),
        ('US.NFLX', '奈飞', '流媒体'),
        ('US.TMUS', 'T-Mobile US', '电信运营商'),
        ('US.VZ', '威瑞森', '电信运营商'),
        ('US.DIS', '迪士尼', '媒体娱乐与流媒体'),
    ]),
    '55': ('公用事业', [
        ('US.NEE', 'NextEra Energy', '新能源电力公用'),
        ('US.DUK', '杜克能源', '电力公用事业'),
        ('US.SO', '南方电力', '电力公用事业'),
        ('US.CEG', '星座能源', '核电（AI电力溢价）'),
        ('US.AEP', '美国电力', '电力公用事业'),
        ('US.D', '道明尼能源', '电力公用事业'),
    ]),
    '60': ('房地产', [
        ('US.PLD', 'Prologis普洛斯', '仓储物流REIT'),
        ('US.AMT', 'American Tower', '通信铁塔REIT'),
        ('US.EQIX', 'Equinix', '数据中心REIT'),
        ('US.SPG', '西蒙地产', '购物中心REIT'),
        ('US.O', 'Realty Income', '零售物业REIT'),
        ('US.WELL', 'Welltower', '医疗地产REIT'),
    ]),
}

# 富途取不到的非美股正股同业（CXO 专项补齐）
# Lonza：Yahoo Finance LONN.SW（2026-12-30 收盘）：市值 503.44亿瑞郎、PE TTM 47.74、EPS TTM 15.10瑞郎；
#         TTM 营收 68.7亿瑞郎（+11.2%）；PB 取 Argus 2026-12-29 收盘口径 6.4倍。
# Samsung Biologics：stockanalysis.com/quote/krx/207940/（2026-12-30 KST 收盘）：市值 73.57万亿韩元、PE 38.47（EPS TTM 41,359.04 KRW 与股价自洽）；
#         估值基准对齐 12-25 时点：韩国 12-25 休市，最后交易日 12-24 收盘价 1,426,000 KRW（Perplexity 引交易所数据与 TTM EPS 38,871.96 对应 PE 36.68）；
#         为保证板块对齐口径严谨，本表同时给出「对齐基准日（12-24收盘）PE」与「最新收盘参考」。
CXO_EXTRA_NON_FUTU = [
    {
        'code': 'SIX.LONN', 'name': 'Lonza（瑞士SIX）', 'mkt': '瑞士SIX', 'ccy': 'CHF',
        'close_price': 721.80, 'close_date': '2026-12-29',
        'pe_ttm': 47.74, 'pb': 6.4, 'mcap_local_yi': 503.44,
        'growth_note': 'TTM营收68.7亿瑞郎（+11.2%），Forward PE约30.9倍',
        'url': 'https://finance.yahoo.com/quote/LONN.SW/',
        'note': '富途不支持瑞股正股；PE/市值取Yahoo LONN.SW（12-30），PB取Argus（12-29收盘721.8瑞郎）',
        'ref_pe_date': '2026-12-30', 'ref_pe_ttm': 47.74,
    },
    {
        'code': 'KRX.207940', 'name': 'Samsung Biologics（三星生物）', 'mkt': '韩国KRX', 'ccy': 'KRW',
        'close_price': 1426000.0, 'close_date': '2026-12-24',
        'pe_ttm': 36.68, 'pb': 7.37, 'mcap_local_yi': 65944.9,
        'growth_note': '官网Q3 CDMO营收1,490.3十亿KRW（+18.5%）、营业利润640.1十亿KRW（+1.0%）；TTM合并营收约5.35万亿KRW',
        'url': 'https://stockanalysis.com/quote/krx/207940/',
        'note': '富途不支持韩股正股；12-24收盘1,426,000韩元/TTM稀释EPS 38,871.96=PE 36.68（对齐12-25基准日）；12-30最新收盘参考PE为38.47。PB由BVPS 187,918.86推算',
        'ref_pe_date': '2026-12-30', 'ref_pe_ttm': 38.47,
    },
]
# 富途对美股 REIT 大面积返回 None（PLD/AMT/EQIX/SPG/O 的 pe_ttm_ratio 与 pb_ratio 均为字符串 'None'），
# 用 stockanalysis（S&P Global Market Intelligence 数据）精确锚定价补充，全部按比例回推到 2026-12-24 收盘。
US_REIT_MANUAL = {
    'US.PLD': {'shares_m': 969.98, 'anchor_price': 133.21, 'anchor_date': '2026-12-28', 'pe_ref': 29.41, 'pb_ref': 2.27, 'pfo': 'P/FFO 19.56倍',
               'url': 'https://stockanalysis.com/stocks/pld/statistics/'},
    'US.AMT': {'shares_m': 463.76, 'anchor_price': 204.29, 'anchor_date': '2026-12-24', 'pe_ref': 28.75, 'pb_ref': 26.97, 'pfo': 'P/AFFO 18.49倍（PB因回购致净资产极低而虚高）',
               'url': 'https://stockanalysis.com/stocks/amt/statistics/'},
    'US.EQIX': {'shares_m': 98.99, 'anchor_price': 1064.84, 'anchor_date': '2026-12-30', 'pe_ref': 63.91, 'pb_ref': 7.30, 'pfo': 'PB 7.30倍（比率页口径）',
                'url': 'https://stockanalysis.com/stocks/eqix/'},
    'US.SPG': {'shares_m': 378.23, 'anchor_price': 221.99, 'anchor_date': '2026-12-30', 'pe_ref': 15.98, 'pb_ref': 17.70, 'pfo': 'PE与PB均含大额折旧与净资产基数效应',
               'url': 'https://stockanalysis.com/stocks/spg/financials/ratios/'},
    'US.O': {'shares_m': 951.00, 'anchor_price': 58.91, 'anchor_date': '2026-12-30', 'pe_ref': 40.50, 'pb_ref': 1.44, 'pfo': 'P/FFO 13.78倍',
             'url': 'https://stockanalysis.com/stocks/o/statistics/'},
}


# Samsung Biologics 市值按 12-24 收盘价精确计算：1,426,000韩元 × 46,240,000股 = 65,944,240,000,000韩元 = 659,442.4亿韩元
CXO_EXTRA_NON_FUTU[1]['mcap_local_yi'] = 659442.4
CXO_EXTRA_NON_FUTU[1]['pb'] = round(1426000.0 / 187918.86, 2)
