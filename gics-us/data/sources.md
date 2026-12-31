# 数据来源

本轮数据截至 **2026-12-28**。行情口径 2026-12-24 收盘，财务口径 2026 年三季报，产业数据为 2026-10 至 2026-12 的最新发布值。

## 一、指数样本与权重

| 来源 | 覆盖范围 | 指标或文件 | 数据日期 | 链接或文件路径 |
| --- | --- | --- | --- | --- |
| 维基百科「List of S&P 500 companies」 | 503 只证券、500 家公司；GICS 板块与子行业、CIK、纳入日期 | 成分名单 | 2026-12-28 抓取 | https://en.wikipedia.org/wiki/List_of_S%26P_500_companies → `data/raw/constituents.csv` |
| State Street SPDR S&P 500 ETF Trust（SPY）官方持仓 | 505 行（503 成分 + 现金 + 零权重碎股），权重合计 100.27% | 自由流通权重（指数权重代理） | 2026-12-23 | https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx → `data/raw/spy_holdings.csv` |
| MSCI《GICS Methodology》 | 四级结构 11／25／74／163，2026 年 4 月版 | 分类版本核对 | 2026-04 | https://www.msci.com/index/methodology/latest/GICS |
| MSCI《GICS Consultation 2026》 | 2028 年结构调整征求意见 | 说明本轮不受影响 | 2026-07-17 | https://www.msci.com/downloads/documents/indexes/gics/annual-review-and-consultations/GICS%20Consultation%202026.pdf |

> S&P Dow Jones Indices 的 factsheet 与成分权重接口在本环境返回 403，未取得官方指数权重，改用 SPY 持仓作代理（差异见 `methodology.md` 第 2 节）。

## 二、行情与估值

| 来源 | 覆盖范围 | 指标或文件 | 数据日期 | 链接或文件路径 |
| --- | --- | --- | --- | --- |
| 富途 OpenD 行情快照 | 500 家公司中的 476 只（24 只 REIT 无市值字段） | 收盘价、总市值、PE_TTM、PB、TTM 净利、股本 | 2026-12-24 收盘 | 本地接口 `get_market_snapshot` → `data/raw/futu_snapshot.csv` |
| 富途 OpenD 日线（前复权） | 503 只证券 | 33 个季末收盘价（2018Q4–2026Q4） | 2026-12-24 | `request_history_kline` → `data/raw/prices_quarter_end.csv` |
| 富途 OpenD 指数与 ETF 日线 | S&P 500 指数、SPY、11 个 SPDR 板块 ETF、SMH | 1 月／3 月／12 月／年初至今涨跌 | 2026-12-24 | `data/raw/index_etf_returns.csv` |
| stockanalysis.com | 24 只美国 REIT | 总市值（补齐富途缺失） | 2026-12-24 | `https://stockanalysis.com/stocks/{ticker}/statistics/` → `data/raw/reit_mcap.csv` |

## 三、财务数据（SEC EDGAR）

| 来源 | 覆盖范围 | 指标或文件 | 数据日期 | 链接或文件路径 |
| --- | --- | --- | --- | --- |
| SEC XBRL Frames API（主口径） | 2018Q4–2026Q3 共 32 个日历季度，全美申报公司 | 净利、营收、营业利润（按 `CY` 标签对齐） | 2026-12-28 抓取 | `https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/CY{YYYY}Q{n}.json` → `data/raw/sec_frames_quarterly.csv`（50.6 万行） |
| SEC XBRL companyconcept API（补缺） | 500 家公司 × 6 个标签 | 逐公司季度序列，含 YTD 差分 | 2026-12-28 抓取 | `https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{tag}.json` → `data/raw/sec/`（1,743 个缓存文件） |
| SEC XBRL Frames — `dei:EntityCommonStockSharesOutstanding` | 2018Q4–2026Q3 共 32 个季末瞬时值，全美约 2,600–5,000 家/季 | 当时申报股本（用于核查历史市值口径） | 2026-12-28 抓取 | `https://data.sec.gov/api/xbrl/frames/dei/EntityCommonStockSharesOutstanding/shares/CY{YYYY}Q{n}I.json` → `data/raw/shares_quarter_end.csv` |

## 四、公司公告（一次性项目核实）

| 来源 | 覆盖范围 | 指标或文件 | 数据日期 | 链接 |
| --- | --- | --- | --- | --- |
| Alphabet 2026Q2 8-K（Exhibit 99.1） | 单季净利 1,121.93 亿美元，含权益证券净收益 990.31 亿、税后影响 771 亿 | 一次性项目 | 2026-07-22 | https://www.sec.gov/Archives/edgar/data/1652044/000165204426000066/googexhibit991q22026.htm |
| Alphabet 2026Q3 8-K（Exhibit 99.1） | 营收 1,275.77 亿（+25%）；营业利润 405.76 亿（+30%）、利润率 31.8%；Google Cloud 307.09 亿（+103%）、云营业利润 111.21 亿、利润率 36.2%；其他业务亏损 20.47 亿 | 通信服务核心数据 | 2026-10-28 | https://www.sec.gov/Archives/edgar/data/1652044/000165204426000080/googexhibit991q32026.htm |
| Amazon 2026Q2 业绩公告 | 单季净利 626.47 亿美元，含非经营性其他收入 534.15 亿（主要为 Anthropic 投资） | 一次性项目 | 2026-07-30 | https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Second-Quarter-Results/ |
| AT&T 2026Q3 8-K | 净利 12.69 亿美元；含墨西哥无线业务减值 26 亿、遣散费约 8 亿；上年同期含 DIRECTV 出售收益 | 一次性项目 | 2026-10-21 | https://www.sec.gov/Archives/edgar/data/732717/000073271726000370/t-3q2026exhibit991.htm |
| Charter 2026Q3 8-K | 净亏损 23.97 亿美元；含特许经营权减值 63.26 亿、债务清偿收益 14 亿 | 一次性项目 | 2026-11-06 | https://www.sec.gov/Archives/edgar/data/1091667/000109166726000072/chtrex991earningsrelease93.htm |
| 埃克森美孚 2026Q3 业绩公告 | 净利 154.13 亿美元，调整后 175 亿；营收 1,131.64 亿 | 能源板块利润来源 | 2026-10-30 | https://investor.exxonmobil.com/company-information/press-releases/detail/1213/exxonmobil-announces-third-quarter-2026-results |
| 雪佛龙 2026Q2 业绩公告 | 净利 120.72 亿美元，调整后 119.8 亿；含资产出售收益 2.3 亿、赫斯并表 | 能源板块利润来源 | 2026-07-31 | https://www.chevron.com/-/media/chevron/stories/documents/2Q-2026-earnings-pressrelease.pdf |
| 波音 2026Q3 8-K（Exhibit 99.1） | 营收 242 亿；净亏 1.16 亿 vs 上年 53.39 亿；商用机交付 161 架（上年 160）、9M 475（上年 440）；商用机营业亏损 6.97 亿 vs 53.53 亿 | 航空航天核心数据 | 2026-10-27 | https://www.sec.gov/Archives/edgar/data/12927/000162828026067411/a202609sep308kprex991.htm |
| 波音 2026Q3 10-Q | 上年同期含 777X 项目 reach-forward loss；2026Q3 决定推迟 737/787 提产、供应链成本上升 | 一次性项目 | 2026-10-27 | https://www.sec.gov/Archives/edgar/data/12927/000162828026067508/ba-20260930.htm |
| Uber 2025Q3 10-Q | 净利 66.26 亿，含荷兰递延所得税资产估值备抵释放 **49 亿**、股权证券未实现收益约 15 亿（Didi +7.6 亿、Grab +5.3 亿） | 工业板块基数效应 | 2025-11-04 | https://www.sec.gov/Archives/edgar/data/1543151/000154315125000033/uber-20250930.htm |
| 通用汽车 2026Q3 8-K（业绩公告） | 收入 500 亿；净利 33.35 亿 vs 上年 13.27 亿（+151%）；EBIT-adjusted 41 亿；新回购授权 200 亿 | 汽车行业核心数据 | 2026-10-20 | https://www.sec.gov/Archives/edgar/data/1467858/000146785826000056/gmq32026pressreleaseandfin.htm |
| 通用汽车 2026Q3 10-Q | 9M26 确认 IEEPA 关税可退还净有利调整 7 亿；2026 年关税对 EBIT-adjusted 影响指引 25–35 亿；9M26 含 EV 重整费用 15 亿 | 关税与 EV 一次性项目 | 2026-10 | https://www.sec.gov/Archives/edgar/data/1467858/000146785826000059/gm-20260930.htm |
| 特斯拉 2026Q3 更新材料 | 营收 280.46 亿（持平）、GAAP 净利 7.87 亿（−43%）、non-GAAP 16.97 亿（−4%）、营业利润 7.18 亿（−56%）、营业利润率 2.6%；监管积分 1.13 亿（−73%） | 汽车行业核心数据 | 2026-10 | https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf |
| 达拉斯联储能源调查（2026Q3 + 12 月） | 2026Q3 活动指数 46.1→**38.8**；资本开支指数 40.9→32.8（E&P 42.7→**35.3**、油服 37.7→27.9）；**E&P 明年资本开支预期指数 0.0→17.1**；12 月调查：**设备利用率指数 41.9→25.7**、经营利润率指数 37.2→32.4；**2027 年资本开支用 WTI 73 美元编预算（中位 75、众数 70），2026 年预算仅 59**；年末 WTI 预期 88.38（调查期间 98.70）；2027 年 40% 略增、12% 显著增、31% 持平、17% 减少 | 油服景气与资本开支 | 2026-09-30 / 2026-12-16 | https://www.dallasfed.org/news/releases/2026/nr261216des |
| 阿波罗 2026Q3 业绩公告 | **GAAP 归属普通股股东净亏 10.57 亿（每股 −1.78）**，原因是**退休服务（Athene）板块某些投资的未实现市值损失，由利率上升导致**；费用相关收益 8.02 亿、利差相关收益 8.44 亿、**调整后净利 12.93 亿（每股 2.07）**；净投资利差 1.24%（上年 1.14%）；Athene 另类投资组合回报 10%（长期假设 11%，差 1pt 约 0.54 亿） | 另类资管的会计口径 | 2026-11-03 | https://ir.apollo.com/_assets/_7f8917b1a1c55d8c56a5fa93b0a0a009/apollo/news/2026-11-03_Apollo_Reports_Third_Quarter_2026_658.pdf |
| 戴尔 FY27Q3 业绩公告 | 收入 549.37 亿（**+103%**）；**AI 优化服务器 220.31 亿（+291%）**；ISG 420 亿（+198%）、传统服务器与网络 150 亿（+235%）、客户端 128.9 亿（+3%）；**AI 服务器积压订单 1,323 亿（当季新签 602 亿）**；FY27 收入指引 2,020 亿（+78%）、AI 服务器指引 780 亿、调整后每股 29.68；7,500+ 客户部署 Dell AI Factory | AI 硬件核心数据 | 2026-11-24 | https://www.dell.com/en-us/newsroom/announcements/dell-technologies-delivers-third-quarter-fiscal-2027-financial-results |
| 皇家加勒比 2026Q3 业绩公告 | 营收 55.9 亿（+9%）；净利 17 亿（EPS 6.45，调整后 6.57）；**容量 +8%、载客率 112.4%（上年 112.1%）**；净收益率 +0.9%（不变汇率 +0.6%）、毛利率收益率 −0.8%；载客 268 万（+9%）；调整后 EBITDA 25 亿；净邮轮成本（除燃料）−1.8%；**2027 年航次预订同比高十几、预订位置创纪录**，2027 容量增速指引约 4.5%；流动性 74 亿 | 邮轮景气度 | 2026-10-27 | https://www.rclinvestor.com/content/uploads/2026/10/Royal-Caribbean-Group-Reports-Third-Quarter-Results-Above-Expectations-and-Raises-Full-Year-Guidance.pdf |
| 莱纳 Lennar 2026Q3 业绩公告 | 新订单 20,879 套（−9%）；**房屋销售毛利率 15.8%（上年 17.5%）**；平均售价 37.2 万美元、含约 12% 优惠；销售管理费用率 9.2%、净利率 6.6%；季末 30 年期利率约 6.8% 且之后更高；Q4 指引订单 1.95–2.05 万套、交付 2.2–2.3 万套、毛利率 15.5%–16.0% | 房屋建筑周期 | 2026-09-16 | https://investors.lennar.com/tools/viewpdf.aspx?page=%7B60FF548B-B429-4D62-AC35-9C1ACC095413%7D |
| 美国建商信心与房贷环境（HousingWire / Realtor.com） | NAHB 建商信心 2026-11 跌至 **14 年最低**；68% 建商提供优惠、46% 直接降价；30 年期固定利率 **7.44%**；新房买家平均起始利率 5.01%（存量房 6.15%）；Q3 新建房挂牌中位价 45.11 万美元 | 住房可负担性 | 2026-11 | https://www.housingwire.com/articles/homebuilder-confidence-november-2026/ |
| 礼来 2026Q3 业绩公告 | 营收 243.97 亿（+39%，量 +53%、价 −15%）；Mounjaro 107.23 亿（+65%）、Zepbound 美国 53.52 亿（+49%）；两大产品合计 160.8 亿；全年收入指引由 850–870 亿上调至 **910–920 亿**；non-GAAP 每股 35–36 美元、经营利润率 52.5%；Q3 计提收购 IPR&D 费用 45.7 亿 | 制药核心数据 | 2026-10-29 | https://lilly.gcs-web.com/news-releases/news-release-details/lilly-reports-third-quarter-2026-financial-results-raises-full |
| 礼来 2026Q3 10-Q | Mounjaro 美国 49.98 亿（+41%）、海外 57.25 亿；口服 GLP-1 Foundayo（orforglipron）2026Q2 美国上市（肥胖），已提交 2 型糖尿病申请；所有主要市场已提交或上市 | GLP-1 产能与适应症 | 2026-10-29 | https://www.sec.gov/Archives/edgar/data/59478/000005947826000108/lly-20260930.htm |
| 好事达 Allstate 2026Q3 业绩公告 | 净利 21 亿 vs 上年 37 亿；**Property-Liability 综合成本率 86.6% vs 80.1%**；巨灾 16.50 亿 vs 5.58 亿（+195.7%）；家财险综合成本率 89.5% vs 71.5%；下滑原因为巨灾上升、2025 年团体健康险出售收益、投资与衍生品净损失 | 保险承保与巨灾 | 2026-11-04 | https://www.allstateinvestors.com/news-releases/news-release-details/allstate-reports-excellent-q3-2026-results |
| 美国家庭人寿 Aflac 2026Q3 10-Q | 净利 3.03 亿 vs 16.39 亿（−81.5%）；**投资净损失 10.72 亿 vs 上年净收益 2.75 亿**（组合战略重配）；9M26 投资净损失 12 亿，含销售赎回损失 11 亿、信用减值准备增加 2.4 亿 | 保险投资收益波动 | 2026-11-04 | https://www.sec.gov/Archives/edgar/data/0000004977/000162828026070776/afl-20260930.htm |
| 辛辛那提金融 Cincinnati Financial 2026Q3 业绩公告 | 净利 4.59 亿 vs 11.22 亿；减少 6.63 亿中**税后投资收益净减 6.57 亿**、承保利润减 0.41 亿、投资收益增 0.24 亿；财险综合成本率 90.9% vs 88.2%（巨灾 +7.0pt）；9M 综合成本率 95.8% | 保险会计口径 | 2026-10-26 | https://www.sec.gov/Archives/edgar/data/0000020286/000002028626000059/exhibit9913q26.htm |
| 旅行者保险 Travelers 2026Q3 业绩公告 | 净利 19.17 亿（+0.29 亿）；**综合成本率 86.8%（改善 0.5pt）**，基础成本率 84.1%；核心利润 19.47 亿；巨灾主要来自多州强风暴与冰雹 | 财险承保质量 | 2026-10-21 | https://www.sec.gov//Archives/edgar/data/86312/000008631226000180/a991pressrelease93026.htm |
| 微软 FY27Q1 财报（IR 新闻稿） | 营收 923 亿（+19%）；微软云 639 亿（+30%，不变汇率 +31%）；**Azure 331.65 亿（+48%，超指引 44–45%）**；毛利 625.59 亿；净利 366.3 亿 | 软件行业核心数据 | 2026-10-28 | https://www.microsoft.com/en-us/investor/earnings/fy-2027-q1/press-release-webcast |
| 微软 FY27Q1 电话会 | 资本开支 452 亿（+29.5%，约 3/4 投 CPU/GPU）；Q2 指引 >500 亿、CY2026 约 1,700 亿；Azure 下季指引 49–50%（不变汇率）；Foundry 收入翻三倍以上；原文"customer demand continues to exceed available supply" | AI 资本开支与需求 | 2026-10-28 | https://www.microsoft.com/en-us/investor/events/fy-2027/earnings-fy-2027-q1 |
| Simon Property 2026Q3 业绩公告 | 净利 4.99 亿美元（每股 1.54）；Real Estate FFO 12.77 亿（每股 3.37，+4.7%）；FFO 11.72 亿（每股 3.09，含每股 −0.27 非现金税后损失）；入住率 96.5%、基础租金 62.75 美元/平方英尺（+6.1%）、租户销售 852 美元（+14.8%）；全年 Real Estate FFO 指引 13.30–13.40；股息升至 2.30 | REIT 核心数据 | 2026-11-05 | https://investors.simon.com/news-releases/news-release-details/simonr-reports-third-quarter-2026-results-increases-guidance |
| 自由港麦克莫兰 2026Q3 10-Q | LME 铜 Q3 均价 6.40 美元/磅（区间 5.94–6.74）、9/30 收 6.57；伦敦金 Q3 均价 4,262 美元/盎司（区间 3,994–4,664）；实现价铜 +40%、金 +21%、钼 +35%；232 关税：铜半成品 50%（2025-08 起）、精炼铜豁免、2027 拟 15%/2028 拟 30% | 金属行业核心数据 | 2026-11-06 | https://www.sec.gov/Archives/edgar/data/831259/000083125926000051/document |
| 美国 232 钢铁与铝关税（50%） | 钢铁与铝 50% 关税自 2025-06 起；HRC $1,106/短吨（2026-07-27，同比 +27%）；加拿大 2026-08-22 起加征、9-08 反制 | 金属价格与政策背景 | 2026-09 | https://g2capitaladvisors.com/wp-content/uploads/2026/09/G2-Metals-Monitor-Sept-2026.pdf |
| 世界银行大宗商品价格（Pink Sheet, 2026-10） | 黄金 2026Q3 均价 4,268 美元/盎司（2025 均价 3,442，+24%）；铜 14,114 美元/吨（2025 均价 9,947，+42%） | 商品价格 | 2026-10 | https://farmonaut.com/mining/mining-market-trends-gold-copper-prices-insights |
| Keurig Dr Pepper 2026Q1 8-K（Exhibit 99.1） | JDE Peet's 收购于 2026-04-01 完成；2026 全年收入指引 259–264 亿美元（含 JDE Peet's 83–84 亿）；Q1 收购整合费用 0.06 亿（上年同期 0.88 亿） | 饮料行业核心数据 | 2026-04-23 | https://www.sec.gov/Archives/edgar/data/1418135/000141813526000020/ex991-keurigdrpepperreport.htm |
| 瓦莱罗 2026Q3 8-K（Exhibit 99.01） | 营收 461 亿（+43%）、净利 68.3 亿、EPS 23.89；炼化营业利润 88 亿 vs 上年 16 亿；炼化毛利 39.24 美元/桶 vs 13.14；布伦特 91.61（上年 68.14）、ULS 柴油−布伦特 72.27（上年 21.05） | 能源核心数据 | 2026-10-22 | https://www.sec.gov/Archives/edgar/data/1035002/000162828026066795/a9302026exh9901earningsrel.htm |
| 强生 2026Q3 8-K（Exhibit 99.1） | 营收 253.99 亿（+5.9%）；净利 2.10 亿 vs 上年 51.52 亿（−95.9%），含 talc 诉讼拟议和解一次性费用；调整后净利 63.39 亿（−6.8%） | 医疗保健一次性项目 | 2026-10-13 | https://www.sec.gov/Archives/edgar/data/200406/000020040626000189/a2026q3exhibit991.htm |
| CVS Health 2025Q3 8-K（Exhibit 99.1） | 营收 1,029 亿；GAAP 每股亏损 3.13 美元，含 Health Care Delivery 报告单元商誉减值 **57.25 亿**，部分被 Omnicare 去合并收益 4.83 亿抵消 | 医疗保健一次性项目 | 2025-10-29 | https://www.sec.gov/Archives/edgar/data/64803/000006480325000036/cvs_ex99x1q3-25.htm |
| Centene 2025Q3 10-Q | 归母净亏 66.31 亿（上年同期 +7.13 亿），公司口径"由商誉减值驱动"；健康赔付率 92.7%；营收 496.90 亿 | 医疗保健一次性项目 | 2025-10-29 | https://www.sec.gov/Archives/edgar/data/1071739/000107173925000183/cnc-20250930.htm |
| 英伟达 2026Q3（FY27）业绩公告 | 营收 1,158 亿（+103%）、数据中心 1,076 亿（+110%）、净利 653 亿、毛利率 74.8%、Q4 指引 1,300 亿、毛利率指引 71–72% | 行业报告核心数据 | 2026-11-17 | https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/ |
| 亚马逊 2026Q3 业绩公告（IR 新闻稿 + aboutamazon 摘要） | 净销售 2,019 亿（+12%，剔汇率 +13%）；北美 1,129 亿（+6%）、国际 431 亿（+5%）、**AWS 460 亿（+39.3%，年化 1,840 亿）**；营业利润 281 亿（利润率 13.9%，历史最高）；分部营业利润 87/16/178 亿；净利 207 亿（同比 −2.4%，上年含 **95 亿 Anthropic 税前收益**）；TTM 经营现金流 1,683 亿（+29%）、**TTM 自由现金流 −424 亿**；2026 现金资本开支约 2,200 亿；Q4 指引收入 2,400–2,470 亿、营业利润 285–335 亿、广告"高十几个点"；Jassy 称 AWS 2027/2028 增速均 >40% | **255030 综合零售核心数据** | 2026-10-29 | https://www.aboutamazon.com/news/company-news/amazon-earnings-q3-2026-report |
| 亚马逊 2026Q2 业绩公告 | 净利 626 亿（上年 182 亿），含**非经营性税前其他收入 534 亿**（主要来自 Anthropic 投资）；营业利润 275 亿（+43%）；AWS +37%；H1 非经营性收入合计 693.8 亿（→ Q1 约 160 亿） | 255030 一次性项目 | 2026-07-30 | https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Second-Quarter-Results/ |
| Fiserv 2026Q3 8-K（Exhibit 99.1）+ 10-Q | GAAP 营收 52.0 亿（−1%）；**商誉减值 64.52 亿（非现金，触发因素是股价与市值持续下跌；税后 64.02 亿，含 0.5 亿税收影响）**；另有租赁设施减值 0.85 亿；营业利润 −54.94 亿、净利 −59.39 亿（归母 −59.41 亿）、GAAP EPS −11.17；TTM GAAP 净利 −39.32 亿；9M 经营现金流 30.94 亿（上年 41.18 亿） | **402020 核心一次性项目** | 2026-11-03 | https://www.sec.gov/Archives/edgar/data/0000798354/000079835426000039/fisvq326earningsrelease.htm |
| Global Payments 2026Q3 10-Q + 业绩公告 | **2026-01-09 收购 Worldpay 100% 股权（自 FIS 与 GTCR）并把 Issuer Solutions 卖给 FIS**；GAAP 营收 33.06 亿（上年 20.20 亿，主要来自 Worldpay）；调整后净营收 31.8 亿（+31%）；GAAP EPS 1.06、调整后 3.58（+10%）；调整后营业利润率 42.5%（normalized +220bp）；Worldpay 协同目标上调至 6.5 亿美元；Issuer Solutions 计为终止经营 | 402020 结构性一次性 | 2026-11-04 | https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm |
| FIS 2026Q3 业绩公告 + 10-Q | GAAP 营收 34.5 亿（+27%）、**pro forma 仅 +3.7%**；GAAP 净利 3.56 亿、EPS 0.69；调整后 EPS 1.61（+6.6%）、调整后 EBITDA 15 亿（42.9%）；Banking Solutions 收入 +41% 到 25 亿（Issuer Solutions 贡献 6.62 亿收入/0.38 亿税前利润）；**2026-01-09 出售所持 Worldpay 45% 非控股股权（Q1 净利 23.7 亿的来源）**；FCF 8.62 亿（+8%）；债务 208 亿、暂停回购降至杠杆 2.8 倍；FY26 pro forma 收入 +3.1–3.6% | 402020 结构性一次性 | 2026-11-04 | https://www.investor.fisglobal.com/news-releases/news-release-details/fis-reports-third-quarter-2026-results/ |
| Visa FY2026 Q4 8-K（Exhibit 99.1） | 净营收 121.4 亿（+13%，名义与不变美元一致）；支付金额 +9%、跨境（剔欧洲内部）+14%、处理笔数 742 亿（+10%）、数据处理收入 62 亿（+16%）；GAAP 净利 60 亿（+18%）、GAAP EPS 3.19（+22%）、非 GAAP EPS 3.48（+17%）；**客户激励 51 亿（+21%，快于收入）**；TTM FCF 220.6 亿；剩余回购授权 244 亿；FY2027 约 25% 支付金额待续约（FY2026 约 20%） | 402020 卡组织核心数据 | 2026-10-27 | https://www.sec.gov/Archives/edgar/data/1403161/000140316126000126/q42026earningsrelease.htm |
| PayPal 2026Q3 8-K + 10-Q | 营收 85.84 亿（+2%，不变美元 +1%）；GAAP 营业利润 14.02 亿（−8%）、非 GAAP 16 亿（+3%）；GAAP 净利 10.73 亿（−14%）、非 GAAP 12.45 亿（−3%）；Braintree 贡献 +2.7 亿收入、Venmo +1.0 亿、自有产品 −2.4 亿（联合营销补贴与汇率费）；FY26 GAAP EPS 约 5.07、非 GAAP 约 5.60、交易毛利 157 亿、FCF ≥65 亿、回购 60 亿 | 402020 平台侧数据 | 2026-10-27 | https://www.sec.gov/Archives/edgar/data/0001633917/000163391726000086/pypl3q-26earningsrelease.htm |
| AbbVie 2026Q3 业绩公告 + 10-Q | 净营收 174.04 亿（+10.3%）；免疫 91.65 亿（+16.3%）、**Skyrizi 57.76 亿（+22.7%）、Rinvoq 27.06 亿（+23.9%）、Humira 6.83 亿（−31.2%）**；**收购 IPR&D 与里程碑 2.16 亿（上年同期 26.80 亿；9M 12.51 亿 vs 37.51 亿）**；GAAP 净利 42.18 亿、EPS 2.37（上年 0.10），**调整后 EPS 3.82 vs 1.86**；毛利率 75.4%（调整后 85.1%） | **352010 核心基数效应** | 2026-10-30 | https://news.abbvie.com/2026-10-30-AbbVie-Reports-Third-Quarter-2026-Financial-Results |
| Gilead 2026Q2 8-K（Exhibit 99.1）+ 10-Q | 营收 78 亿（+10%）；**单季净亏 104.96 亿、EPS −8.45**；**收购 IPR&D 111.83 亿**（Arcellx 70 亿 + Tubulis 31 亿 + Ouro Medicines 10 亿，净 Lakefront 合作）；另有 **17.5 亿 NSCLC（Evoke-03）停研减值**；非 GAAP 净亏 83.91 亿、非 GAAP EPS −6.75；FY26 IPR&D 约 111–115 亿 | 352010 最大单季亏损来源 | 2026-08-04 | https://www.sec.gov/Archives/edgar/data/882095/000088209526000028/exhibit991earningspressrel.htm |
| Incyte 2026Q3 8-K + 10-Q | 营收 15.57 亿（+14%）；**净亏 7.848 亿（上年同期 +4.24 亿）**；**Vega Therapeutics 收购（2026-07-06，12.5 亿现金）的 latarcibart IPR&D 全额费用化 12.32 亿**；研发费用 +254% 至 17.9 亿；非 GAAP 净亏 7.31 亿；Opzelura 销售 +36% 至 2.55 亿 | 352010 拖累第一 | 2026-10-29 | https://www.sec.gov/Archives/edgar/data/879169/000087916926000063/incy-q32026xexx991.htm |
| Vertex 2026Q3 8-K + 10-Q | 营收 34.41 亿（+12%）；**GAAP 净利 6.54 亿（上年 10.83 亿，−39.6%）**，公司口径归因于 **Crinetics 收购**：约 **5 亿美元补偿与交易相关费用** + 无形资产摊销（营业成本率 13.5%→15.3%）；**非 GAAP 净利两年均 12 亿（持平）**；收购 IPR&D 仅 0.406 亿（上年 0.545 亿）；全年收入指引上调 | 352010 拖累第二 | 2026-11-02 | https://www.sec.gov/Archives/edgar/data/875320/000087532026000287/ex-991_q32026.htm |
| 伯克希尔 2026Q3 新闻稿（2026-11-07） | **营业利润 127.05 亿（上年 134.85，−5.8%）**；GAAP 净利归属 221.12 亿（上年 307.96，−28.2%）；**投资损益税后 94.07 亿（上年 173.11）**，其中未实现浮盈 77 亿、已实现税后 17 亿；分部：承保 13.52（−42.9%）、保险投资收入 27.34（−14.1%）、BNSF 17.29（+19.3%）、BHE 16.12（+8.3%）、制造服务零售 40.42（+11.8%）、其他 12.36（含汇兑损失 3.43）；**回购 Q3 96 亿、9M 144 亿**；**浮存金 1,785 亿**（2025 年末 1,760 亿） | **40201030 核心数据** | 2026-11-07 | https://berkshirehathaway.com/news/nov0726.pdf |
| 伯克希尔 2026Q3 10-Q | 资产负债表（2026-09-30，百万美元）：现金及等价物 36,034+4,666；**短期美国国债 336,735**（另应付短债购买款 20,489）；**股票投资 335,515**（2025 年末 297,778）；债务 45,767+85,016；**股东权益 763,628（2025 年末 719,703）**；总资产 1,303,907（年末 1,222,176）；营收 105,647（+11.2%）；税前投资损益 11,946（上年 21,939） | 40201030 分部加总估值 | 2026-11-06 | https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf |
| 伯克希尔 2025Q4 与全年新闻稿 | **Q4 2025 营业利润 102.00 亿（Q4 2024 145.27，−29.8%）**；2025 全年营业利润 444.86 亿（2024 474.37）；Q4 分部：承保 15.61、投资收入 30.72、BNSF 13.47、BHE 6.91、制造服务零售 33.70、其他 1.59；全年净利归属 669.68 亿 | 40201030 TTM 营业利润口径 | 2026-02-28 | https://www.sec.gov/Archives/edgar/data/0001067983/000119312526085801/d117283dex991.htm |
| 伯克希尔 2025 年报（10-K） | 2025 全年营业利润 444.86 亿（2024 474.37、五年均值 375 亿）；净利归属 669.68 亿（含税后投资损益约 307 亿、权益法减值 83 亿）；**浮存金 1,760 亿**（2024 1,710 亿）；经营现金流 459.69 亿 | 40201030 年度基准 | 2026-02-28 | https://www.berkshirehathaway.com/2025ar/2025ar.pdf |
| eBay 2026Q3 业绩公告 + 10-Q | 营收 32.06 亿（+14%，剔汇率 +13%）；GMV 232 亿（+15%）；**变现率 13.84%（−19bp）**；GAAP 营业利润率 19.2%、非 GAAP 26.3%；GAAP 净利 5.01 亿（−16%，上年 **有效税率 −4.3%** vs 本年 17.1%）、非 GAAP 6.85 亿（+8%）；第一方广告 5.75 亿（+16%）；FCF 7.49 亿；Q3 回购 6.89 亿 + 分红 1.38 亿；FY26 指引 GMV 915–919 亿、营收 126.2–126.7 亿 | 255030 子行业第二家公司 | 2026-10-28 | https://investors.ebayinc.com/investor-news/press-release-details/2026/eBay-Inc--Reports-Third-Quarter-2026-Results/default.aspx |

## 五、产业与官方统计

| 来源 | 覆盖范围 | 指标或文件 | 数据日期 | 链接 |
| --- | --- | --- | --- | --- |
| 达拉斯联储（2026-10-08） | 炼厂停产推高成品油价差超过原油；crack spreads 已超过 2022 年俄乌冲击水平 | 能源价差背景 | 2026-10-08 | https://www.dallasfed.org/research/economics/2026/1008 |
| Reuters 成品油贸易流向分析 | 美国馏分油出口创 1.9 百万桶/日记录；馏分油库存 1.079 亿桶、低于五年均值 13%；俄炼厂开工降至 330 万桶/日（−34%）；纽约港柴油 crack 突破 100 美元/桶；美国零售柴油 6.53 美元/加仑 | 能源供需与价差 | 2026-09~11 | https://www.reuters.com/plus/how-geopolitics-changed-refined-product-trade-flows |
| SIA（美国半导体行业协会） | 全球半导体月度销售（WSTS 编制，三个月移动平均） | 2026-10：1,827 亿美元，同比 +149.9%、环比 +5.9%，连续 20 个月正增长；分区域同比 | 2026-12-04 | https://www.semiconductors.org/global-semiconductor-sales-increase-5-9-month-to-month-in-october/ |
| WSTS 2026 秋季预测 | 全球半导体年度市场 | 2026 年 1.8 万亿美元（+127%），存储 +345% 破 1 万亿，逻辑 +55% 至 4,640 亿；2027 年 2.6 万亿（+44.1%） | 2026-12-01 | https://www.wsts.org/76/Global-Semiconductor-Market-More-Than-Doubles-to-18T-in-2026-Projected-to-Reach-26T-in-2027 |
| TrendForce | 存储合约价 | 4Q26 常规 DRAM +10~15% QoQ、NAND +15~20%；服务器 DRAM 供不应求 | 2026-09-30 | https://www.trendforce.com/presscenter/news/20260930-13258.html |
| TrendForce | 存储合约价（月度更新） | DRAM 合约价与现货价页面 | 2026-11-30 / 12-24 | https://www.trendforce.com/price/dram/dram_contract |
| SEMI | 300mm 晶圆厂设备支出 | 2029 年达 2,270 亿美元；2026 年创纪录 | 2026-10-13 | https://www.semi.org/en/semi-press-release/global-300mm-fab-equipment-spending-to-reach-227-billion-in-2029-as-buildout-accelerates-semi-projects |
| SEMI | 全球半导体设备出货额 | 2026Q1 同比 +14%，创季度新高 | 2026-06-04 | https://www.semi.org/en/taxonomy/term/45726 |

## 六、二手参考（未进结论，仅作背景）

| 来源 | 内容 | 数据日期 | 链接 |
| --- | --- | --- | --- |
| BofA 芯片股观点（经 Blockspace 转述） | 认为 AI 资本开支增速放缓，芯片股还有 10–15% 下行空间 | 2026-12-16 | https://blockspace.media/insight/bofa-chip-stock-outlook/ |
| VanEck 博客 | 2026 年半导体抛售的长期视角 | 2026-12-07 | https://www.vaneck.com/us/en/blogs/thematic-investing/2026-semiconductor-stock-selloff-the-long-term-outlook/ |
| CNBC / The Wrap 等媒体报道 | Alphabet Q2 一次性收益 990 亿美元的解读 | 2026-07-22 | https://www.cnbc.com/2026/07/22/google-earnings-q2-goog-live-updates.html |

> 使用规则：结论性数字只用第一至第五节的一手来源；第六节只用于说明市场叙事，不进入任何表格的数值。

## 七、第 35 轮数据质量清理补充来源（2026-12-29）

| 来源 | 覆盖范围与关键数字 | 数据日期 | 链接 |
| --- | --- | --- | --- |
| SEC 官方 `company_tickers.json` | 代码→CIK 权威核对：XOM 现上市主体 CIK = **2115436**（ExxonMobil Holdings Corp），非旧 CIK 34088；全表 503 行仅 SYY 1 处与维基 CIK 不同（Sysco 亦涉控股架构调整） | 2026-12-29 抓取 | https://www.sec.gov/files/company_tickers.json |
| SEC EDGAR submissions API（含分页 shard） | XOM 新壳 CIK 2115436 仅有 2026-06-30、2026-09-30 两份 10-Q；历史 10-Q/10-K（含 2025-03-31、FY2025、2026-03-31）由前身 **Exxon Mobil Corp（CIK 34088）** 申报 | 2026-12-29 抓取 | https://data.sec.gov/submissions/CIK0002115436.json 与 https://data.sec.gov/submissions/CIK0000034088.json |
| SEC 10-K / 10-Q 主文档 inline XBRL（缓存在 `data/raw/filings_html/`） | 100 个净利缺口回填（`derived=filing_3m_fill / filing_q4_fill`），如 SCHW 2025Q4 24.59 亿、MDT 2026Q1 12.44 亿、XOM 2025Q4 65.01 亿 / 2026Q1 41.83 亿、BKNG 各季度净利 | 2024–2026 各期申报 | https://www.sec.gov/edgar/searchedgar/legacy/companysearch.html |
| Ford Q4 / FY2025 业绩公告（及第三方报道交叉核对） | 福特 2025Q4 **净亏 111 亿美元**（本仓库按 10-K 差分为 −110.64 亿，EV 减值驱动），2025 全年营收 1,873 亿、净亏 82 亿美元 | 2026-02-10 | https://s205.q4cdn.com/882619693/files/doc_financials/2025/q4/Ford-Q4-2025-Earnings-Press-Release.pdf （报道交叉核对：https://www.dbusiness.com/daily-news/ford-reports-net-loss-of-8-2b-on-record-revenue-of-187-3b-in-2025/ ） |

## 八、第 36 轮 TTM 口径加固与 SYY 主体核查来源（2026-12-30）

| 来源 | 覆盖范围与关键数字 | 数据日期 | 链接 |
| --- | --- | --- | --- |
| SEC 官方 `company_tickers.json` | SYY 当前映射到 CIK **2134688**（Sysco Holdings Corp）；FDXF=2082247、HONA=2089271、VYLR=2128626、SKYD=2041610（均为分拆/合并新主体，解释其独立历史季报不全） | 2026-12-30 查询 | https://www.sec.gov/files/company_tickers.json |
| SEC EDGAR submissions（Sysco 新壳 vs 原申报主体） | CIK 2134688 无任何 10-K/10-Q；CIK **96021（SYSCO CORP）** 正常申报，最新 10-Q reportDate 2026-09-26、filed 2026-11-04（accession 0000096021-26-000050），故 SYY 财务 CIK 保留 96021 | 2026-12-30 查询 | https://data.sec.gov/submissions/CIK0002134688.json 与 https://data.sec.gov/submissions/CIK0000096021.json |
| SEC companyconcept 本地缓存 `raw/sec/{cik}_{tag}.json.gz`（原端点） | `clean_sec_ttm_chain` 从白名单表单区间做连续 4 财季 DP 拼接，含 `FY(340–380d) − 9M(240–290d)` 补 16 周财季（如 COST 16 周季 29.98 亿美元、TTM 97.39 亿 vs 富途隐含 97.28 亿） | 2025–2026 各期 10-Q/10-K | https://data.sec.gov/api/xbrl/companyconcept/CIK0000909832/us-gaap/NetIncomeLoss.json |

## 九、第 37 轮真 FFO 与 351010 医疗设备来源（2026-12-30）

| 来源 | 覆盖范围与关键数字 | 数据日期 | 链接 |
| --- | --- | --- | --- |
| SEC EDGAR 业绩 8-K Exhibit 99（Item 2.02；无 2.02 回退 7.01） | 29 家房地产板块公司四季业绩公告与补充材料（缓存 `data/raw/reit_8k/`，`manifest.csv`）；公司披露 Nareit/Real Estate/Core/Normalized FFO 调节表与非 `<table>` 文本流（PLD 高亮 Core FFO、IRM `<p>` 排版 `FFO (Nareit)`） | 2026-01 ~ 2026-11 各季公告 | https://www.sec.gov/edgar/searchedgar/legacy/companysearch.html |
| SEC EDGAR submissions API | 按 Item `2.02` / `7.01` 与 `filingDate` 窗口定位各公司正式季报 8-K（剔除预披露与非财报公告）；VMRK（Vivmark Residential，原 EQR 改名，CIK 906107）Q3 未发 2.02 业绩 8-K，改从其 10-Q FFO 表补齐 | 2026 全年查询 | https://data.sec.gov/submissions/CIK0001051470.json |
| Medtronic plc Q3 FY2027 10-Q（期末 2026-10-30，filed 2026-12-02） | 利润表 `Gain on MiniMed separation` **1,983 百万美元**（税前 19.83 亿美元）；Net sales 9,364（上年 8,961）、Operating profit 3,333（上年 1,686）、Income tax 504、归属股东净利 **2,802**（上年 1,374）；剔除税前分拆收益后 OI 13.50 亿、同比 −19.93% | 2026-12-02 | https://www.sec.gov/Archives/edgar/data/1613103/000162828026076741/mdt-20261030.htm |
| Intuitive Surgical Q3 2026 10-Q（期末 2026-09-30，filed 2026-10-21） | Total revenue **3,048.7**（上年 2,505.1，+21.7%）、Gross profit 2,084.3（毛利率 **68.37%**，上年 66.36%）；营业费用含 `Antitrust class action litigation settlement` **450.0 百万美元**；Operating income 592.6（上年 759.7），剔税前和解费后同比 **+37.24%**；归股东净利 **522.8**（上年 704.4）百万 | 2026-10-21 | https://www.sec.gov/Archives/edgar/data/1035267/000103526726000071/isrg-20260930.htm |
| Abbott Q3 2026 10-Q（期末 2026-09-30，filed 2026-11-04） | Net sales 13,013（上年 11,369）、Operating earnings 1,358（上年 2,057）、净收益 920（上年 1,644）百万；无形摊销 841（上年 420）、SG&A 4,266（上年 3,051）、利息费用 350（上年 121）百万；Note 6：**2026-03-23 完成收购 Exact Sciences 约 206 亿美元**（含 200 亿美元长期债融资），Q3 测量期调整增无形资产 32 亿美元、带来当季额外摊销约 1 亿美元 | 2026-11-04 | https://www.sec.gov/Archives/edgar/data/1800/000162828026070154/abt-20260930.htm |
| MSCI GICS 结构核实（代码） | **351010** Health Care Equipment & Supplies（行业），下设 **35101010** Health Care Equipment 与 **35101020** Health Care Supplies | 2026-12-30 查询 | https://www.msci.com/our-solutions/indexes/gics |
| 姊妹仓库 `gics-china` 医疗器械口径（中美对照） | A 股东财"医疗器械"140 家、总市值 1.23 万亿元、PE_TTM **40.5**、9M26 归母 303 亿（+10.3%）、37 家亏损；`data/2025-2026-a-share-single-quarter-industries.csv` 中 `np_yoy_26q3 = 0.1615`、`rev_yoy_26q3 = 0.0985`（本地相对路径 `../gics-china/...`） | 2026-12-25 收盘 / 2026Q3 | （本地姊妹仓库文件，非 URL） |

## 十、第 38 轮中游净债务与 EV/Adjusted EBITDA 来源（2026-12-30）

GICS 子行业代码以 MSCI 2026 GICS Methodology 官方结构核实：`10102030` = Oil & Gas Refining & Marketing（炼化），**`10102040`** = Oil & Gas Storage & Transportation（油气储运中游）。资产负债表时点统一取 5 份 2026-09-30 期 10-Q，Adjusted EBITDA 取各公司 Q3'26 / FY25 / Q2'26 三次 8-K 的 EX-99（缓存 `data/raw/midstream_8k/`；OKE Q2 财报新闻稿 `okeq22026earningsrelease.htm` 附在 accession `0001039684-26-000027` 的 Item 2.01/7.01 8-K 内，非 2.02）。

| 公司与来源 | 关键披露数字（百万美元，除比率外） | 数据日期 | 链接 |
| --- | --- | --- | --- |
| **WMB 10-Q**（CIK 107263） | 现金 1,756、商业票据 0、一年内到期长期债 2,202、长期债 31,732（合计债务 **33,934**）、优先股账面 35（35 千股×$1,000 清算）、NCI **5,761**、总资产 70,680；现金流表 9M26 DD&A **1,796**（9M25 **1,754**，companyconcept FY25 2,347） | 2026-09-30（filed 2026-11-02） | https://www.sec.gov/Archives/edgar/data/107263/000010726326000036/wmb-20260930.htm |
| **WMB 8-K EX-99（Q3'26 / FY25 / Q2'26）** | Adjusted EBITDA：Q3'26 **2,039**、9M'26 **6,214**（Q3'25 1,920、9M'25 **5,717**）；FY25 **7,750**、Q4'25 **2,033**；6M'26 **4,175**。脚注 (2) 自报季末 Debt/Adjusted EBITDA **3.80x**（债务为扣除现金并扣除 **857** 百万设备采购现金后的口径） | 2026-11 / 2026-02 / 2026-07 | https://www.sec.gov/Archives/edgar/data/107263/000010726326000035/wmb_20260930xer.htm ； https://www.sec.gov/Archives/edgar/data/107263/000010726326000003/wmb_20251231xer.htm ； https://www.sec.gov/Archives/edgar/data/107263/000010726326000024/wmb_20260630xer.htm |
| **KMI 10-Q**（CIK 1506307） | 现金 918、流动债 `DebtCurrent` **1,726**、非流动长期债 `LongTermDebtNoncurrent` **31,347**（合计债务 33,073）、NCI **1,232**、总资产 75,397 | 2026-09-30（filed 2026-10-23） | https://www.sec.gov/Archives/edgar/data/1506307/000150630726000132/kmi-20260930.htm |
| **KMI 8-K EX-99（Q3'26 / FY25 / Q2'26）** | Adjusted EBITDA（归属 KMI 股东口径，调节表剔合并 JV 伙伴 DD&A 16 百万、加联营 JV DD&A 92 百万）：Q3'26 **2,180**、9M'26 **6,918**、9M'25 **6,120**；Q4'25 **2,271**、FY25 **8,391**；6M'26 **4,738**；另直接披露截至 2026-09-30 的 **LTM Adjusted EBITDA 9,189** | 2026-10 / 2026-01 / 2026-07 | https://www.sec.gov/Archives/edgar/data/1506307/000150630726000130/kmi2026q38-kex991.htm ； https://www.sec.gov/Archives/edgar/data/1506307/000150630726000002/kmi2025q48-kex991.htm ； https://www.sec.gov/Archives/edgar/data/1506307/000150630726000063/kmi2026q28-kex991.htm |
| **TRGP 10-Q**（CIK 1389170） | 现金 **142.6**、当期债 `trgp:DebtCurrentNetOfIssuanceCost` **562.5**、长期债 `LongTermDebtAndCapitalLeaseObligations`（非流动行）**19,282.0**（合计 19,844.5）、NCI **144.9**、总资产 29,595.8 | 2026-09-30（filed 2026-11-05） | https://www.sec.gov/Archives/edgar/data/1389170/000119312526449541/trgp-20260930.htm |
| **TRGP 8-K EX-99（Q3'26 / FY25 / Q2'26）** | Adjusted EBITDA（归属 Targa 股东口径）：Q3'26 **1,504.3**、9M'26 **4,510.1**、9M'25 **3,616.3**；Q4'25 **1,341.1**、FY25 **4,957.4**；6M'26 **3,005.8** | 2026-10 / 2026-01 / 2026-07 | https://www.sec.gov/Archives/edgar/data/1389170/000119312526448401/trgp-ex99_1.htm ； https://www.sec.gov/Archives/edgar/data/1389170/000119312526058040/trgp-ex99_1.htm ； https://www.sec.gov/Archives/edgar/data/1389170/000119312526336525/trgp-ex99_1.htm |
| **LNG 10-Q**（Cheniere，CIK 3570） | 现金 1,663（另有限制性现金 393 未扣）、当期债净额 `DebtCurrent` **1,349**、长期债净额 `LongTermDebtNoncurrent` **22,582**（合计 23,931）、NCI **5,415**、可赎回 NCI 0、优先股 0；合并净利（含 NCI）Q3 1,486 / 9M **1,716**，归 Cheniere 股东 Q3 1,170 / 9M **736**（NCI 分走 9M 净利 980）；本仓库 GAAP EBITDA 用现金流量表标签 `DepreciationDepletionAndAmortization`（TTM **14.96 亿** + OI TTM **65.21 亿** = **80.17 亿**），与利润表含 accretion 的 DD&A 口径不同 | 2026-09-30（filed 2026-10-29） | https://www.sec.gov/Archives/edgar/data/3570/000000357026000038/lng-20260930.htm |
| **LNG 8-K EX-99（Q3'26 / FY25 / Q2'26）** | Consolidated Adjusted EBITDA（合并含 NCI，取精确百万表非摘要四舍五入 B 值）：Q3'26 **1,900**、9M'26 **6,037**、9M'25 **4,896**；Q4'25 **2,047**、FY25 **6,943**；6M'26 **4,137** | 2026-10 / 2026-01 / 2026-07 | https://www.sec.gov/Archives/edgar/data/3570/000000357026000040/cei20263rdqtrerex991.htm ； https://www.sec.gov/Archives/edgar/data/3570/000000357026000006/cei20254thqtrerex991.htm ； https://www.sec.gov/Archives/edgar/data/3570/000000357026000030/cei20262ndqtrerex991.htm |
| **OKE 10-Q**（CIK 1039684） | 现金 186、当期长期债 **1,500**、短期借款 **85**、非流动长期债 **26,935**（合计 **28,520**）、NCI **9,144**、可赎回 NCI **50**（合计 NCI 债权 **9,194**）、非流动 **`Cash held for acquisition` 4,000**（主口径未扣）；总资产 74,292 | 2026-09-30（filed 2026-10-28） | https://www.sec.gov/Archives/edgar/data/1039684/000103968426000039/oke-20260930.htm |
| **OKE 8-K EX-99（Q3'26 / FY25 / Q2'26）** | Adjusted EBITDA（文本流 `Reconciliation of net income to adjusted EBITDA` 从合并 Net income 调节，含 NCI）：Q3'26 **2,238**、9M'26 **6,356**、9M'25 **5,875**；Q4'25 **2,145**、FY25 **8,020**；Q2'26 **2,121**、6M'26 **4,118**；公司 2026 全年 Adj EBITDA 指引上调至 **85–86 亿美元** | 2026-10 / 2026-02 / 2026-08 | https://www.sec.gov/Archives/edgar/data/1039684/000103968426000036/okeq32026earningsrelease.htm ； https://www.sec.gov/Archives/edgar/data/1039684/000103968426000004/okeq42025earningsrelease.htm ； https://www.sec.gov/Archives/edgar/data/1039684/000103968426000027/okeq22026earningsrelease.htm |
| MSCI 官方 GICS Methodology（2026-04 版） | 确认 `10102040` = Oil & Gas Storage & Transportation、`10102030` = Oil & Gas Refining & Marketing | 2026-12-30 查询 | https://www.msci.com/index/methodology/latest/GICS |

## 十一、第 39 轮 451020 IT 服务来源（2026-12-30）

代码经 MSCI 官方 GICS Methodology（2026 年 4 月版）核实：`451020` IT Services 下含 `45102010` IT Consulting & Other Services 与 `45102030` Internet Services & Infrastructure；`45102030` 是互联网服务与基础设施官方代码（不是 45101020）；原 `45102020` 数据处理外包 2023 年迁至工业（`20202030`）；软件对照代码 `45103010`（Application Software）与 `45103020`（Systems Software）同文件核实。MSCI 官方文档：https://www.msci.com/index/methodology/latest/GICS 。以下为本地已缓存 10-Q/10-K 的 SEC Archives 原文链接（缓存路径 `data/raw/filings_html/{cik}_{acc18}.html.gz`，离线可复跑）：

| 来源 | 报告期/期末 | 关键原文披露 | 链接 |
| --- | --- | --- | --- |
| WBM/IBM 2025Q3 10-Q | 2025-09-30 | Q3 GAAP NI 17.44 亿、所得税 6.86 亿、ETR 28.2%；Non-GAAP 调节表列示 U.S. Tax Reform Impacts 3.09 亿美元（H.R.1 / OBBBA 税改） | https://www.sec.gov/Archives/edgar/data/51143/000005114325000064/ibm-20250930.htm |
| IBM 2026Q3 10-Q | 2026-09-30 | Q3 营收 171.03 亿（Software 78.04 亿 +8.24%、Consulting 53.35 亿 vs 53.24 亿仅 +0.21%、Infrastructure 37.07 亿 +4.16%）；GAAP 持续经营税前利润 24.97 亿、经营非 GAAP 净利 28.12 亿（上年 25.17 亿，+11.7%） | https://www.sec.gov/Archives/edgar/data/51143/000005114326000095/ibm-20260930.htm |
| ACN FY2025 10-K | 2025-08-31 | FY25 全年业务优化成本 615.324M（Q4 集中发生）、归母净利 7,678.433M | https://www.sec.gov/Archives/edgar/data/1467373/000146737325000217/acn-20250831.htm |
| ACN FY25 Q3 10-Q（期末 2025-05-31） | 2025-05-31 | 9M25 业务优化成本为 —（0）；9M25 归母净利 6,264.470M、税前 8,195.158M，用于精确差分 FY25 Q4 | https://www.sec.gov/Archives/edgar/data/1467373/000146737325000169/acn-20250531.htm |
| ACN FY2026 10-K | 2026-08-31 | FY26 全年营收 $74.2B（美元 +6%/本币 +5%）、New bookings $84.5B vs $80.6B（美元 +5%/本币 +3%）；全年优化成本税前 307.541M、税后净额 250M（EPS −$0.41，调整后 EPS $13.97 vs GAAP $13.56）；归母净利 8,367.056M | https://www.sec.gov/Archives/edgar/data/1467373/000146737326000049/acn-20260831.htm |
| ACN FY26 Q3 10-Q（期末 2026-05-31） | 2026-05-31 | 9M26 业务优化成本 307.541M 等于全年数，证明 FY26 Q4（仓库 2026Q3）发生额为 0；9M26 归母净利 6,375.789M、税前 8,574.152M | https://www.sec.gov/Archives/edgar/data/1467373/000146737326000032/acn-20260531.htm |
| CTSH 2025Q3 10-Q | 2025-09-30 | Note 6：OBBBA 一次性非现金所得税费用 3.90 亿美元（境外 R&E 递延税资产估值备抵），Q3 有效税率 69.1%、GAAP EPS 0.56、调整后 EPS 1.39；现金税当季节省约 1.5 亿美元 | https://www.sec.gov/Archives/edgar/data/1058290/000105829025000341/ctsh-20250930.htm |
| CTSH 2026Q3 10-Q | 2026-09-30 | Q3 营收 56.64 亿（+4.6%）、Project Leap 税前重组 51M、Adjusted OI 9.23 亿（上年 8.66 亿）、Adjusted EPS $1.49 vs $1.39（+7.2%）、稀释股数 487M→450M；员工 359,900 vs 349,800、自愿流失率 12.6% | https://www.sec.gov/Archives/edgar/data/1058290/000105829026000041/ctsh-20260930.htm |
| IT（Gartner）2025Q3 10-Q | 2025-09-30 | Digital Markets 报告单元商誉减值 150.0M（不可税前抵扣），Q3 GAAP OI 86.344M、净利 35.357M | https://www.sec.gov/Archives/edgar/data/749251/000074925125000082/it-20250930.htm |
| IT（Gartner）2026Q3 10-Q | 2026-09-30 | Note 2：2026 年 2 月以约 $99.8M（扣现金）出售 Digital Markets（属 Other 分部），税前收益累计 6.785M（Q3 当季 1.386M）；26Q3 Other 营收 0 vs 上年 55.221M，核心三分部可比营收 +2.45%；Insights CV 5,340M vs 5,211M，GTS wallet retention 98%、GBS 99%（上年 102%）；稀释股数同比缩 14.7% | https://www.sec.gov/Archives/edgar/data/749251/000074925126000307/it-20260930.htm |
| VRSN 2026Q3 10-Q（含上年同季对比列） | 2026-09-30 | Q3 营收 443.0M（上年 419.1M，+5.70%），营业利润 296.5M（上年 284.3M），净利 212.6M（上年 212.8M），税前 279.6M（上年 271.7M） | https://www.sec.gov/Archives/edgar/data/1014473/000101447326000039/vrsn-20260930.htm |
| AKAM 2026Q3 10-Q（含上年同季对比列） | 2026-09-30 | Q3 营收 1,121.961M（+6.38%），GAAP 营业利润 108.721M vs 166.024M（−34.51%）；Co-location 成本 +25.0%、Network build-out 成本 +45.2%，利息与证券净收益 18.9M→41.7M 托底净利（117.104M vs 140.170M） | https://www.sec.gov/Archives/edgar/data/1086222/000108622226000100/akam-20260930.htm |
| GDDY 2026Q3 10-Q（含上年同季对比列） | 2026-09-30 | Q3 营收 1,341.8M vs 1,265.3M（A&C 524.3M +8.96%、Core 817.5M +4.23%），营业利润 362.5M vs 296.7M（利润率 23.45%→27.02%），净利 261.8M vs 210.5M（+24.37%） | https://www.sec.gov/Archives/edgar/data/1609711/000160971126000120/gddy-20260930.htm |
| 中美对照（替代口径）：`gics-china/data/2025-2026-a-share-single-quarter-industries.csv` 与 `2025-2026-a-share-single-quarter-company.csv`（申万二级 IT服务Ⅱ） | 2026Q3 / TTM | A 股 IT服务Ⅱ 131 家、总市值 11,252.4 亿元、Q3 营收同比 +23.97%、Q3 归母 15.93→6.57 亿元（同比 −58.79%）、71/131 家单季亏损；TTM 归母合计 −72.17 亿元（整体亏损，PE 不可用） | 本地相对路径 `../gics-china/data/...`（非 URL） |

## 十二、第 40 轮数据中心 REIT（60108050）来源（2026-12-30）

代码经 MSCI 官方 GICS Methodology（2026 年 4 月版）核实：`60` Real Estate → `6010` Equity Real Estate Investment Trusts (REITs) → `601080` Specialized REITs → **`60108050` Data Center REITs**（`601020` 现行代码为 Real Estate Management & Development，零售 REIT 现行四级码为 `60107010`）。官方链接：https://www.msci.com/index/methodology/latest/GICS 。本地 8-K/10-Q 均缓存于 `data/raw/reit_8k/` 与 `data/raw/filings_html/`，`build_dc_reits.py` 纯离线解析复现。

| 来源 | 报告期/时点 | 关键原文披露数字 | 链接 |
| --- | --- | --- | --- |
| EQIX Q3'26 业绩 8-K EX-99.1 | 2026Q3（2026-10-28 filed） | Q3 AFFO 11.56 亿美元（表观 +20%，剔除 `atNorth joint venture fee` 正常化恒汇率 **+14%**、每股 +12%）；Q2/Q3 AFFO 11.68/11.56 亿；Q3 FFO 8.58 亿；Adjusted EBITDA Q3 13.21 亿（9M 39.62 亿）；FY26 修订后 AFFO 指引 **$4,340–4,380M**、每股 **$43.71–44.11**（正常化口径 +11–12%）；Recurring capex 指引 $290–310M（约营收 3%），Non-recurring capex 指引 **$4,710–5,690M**（不含 xScale 与地产/土地收购）；Q3 年化总新签 **$5.33 亿（+35% 创纪录）**；预计年现金股利约 **$20.37 亿**；计划与 CPP Investments 收购 atNorth | https://www.sec.gov/Archives/edgar/data/1101239/000110123926000178/a991eqix-q326xpr.htm |
| EQIX Q1'26 业绩 8-K EX-99.1 | 2026Q1（2026-04-29 filed） | Q1 AFFO **10.65 亿**、Q4'25 AFFO **8.77 亿**（与 Q4 补充表交叉一致）；Q4'25 FFO 6.25 亿；Q4'25 Adjusted EBITDA 11.86 亿；Q4 recurring capex **1.39 亿**（全年 FY25 recurring capex $284M）；Q4'25 减值 **$63M**（FY25 $68M） | https://www.sec.gov/Archives/edgar/data/1101239/000110123926000089/eqix-q126xpr.htm |
| EQIX FY2025/Q4'25 业绩 8-K EX-99.1 | FY2025（2026-02-11 filed） | FY25 AFFO **37.61 亿**（上年 33.56 亿，+12%），稀释每股 AFFO $38.33；FY25 FFO 26.68 亿；Q4'25 地区 Adjusted EBITDA 美洲 4.92 / EMEA 4.13 / 亚太 2.81 亿美元 | https://www.sec.gov/Archives/edgar/data/1101239/000110123926000030/february112026pressrelease-.htm |
| DLR Q3'26 业绩 8-K EX-99.1（Financial Supplement） | 2026Q3（2026-10-29 filed） | 单位千美元：5 季 FFO / Core FFO / **Core FFO(ex-promote)** / **Net promote（26Q2 为 −187,871 千 = 1.879 亿美元）** / AFFO 全表；26Q3 Core FFO ex-promote 每股 **$2.10**（26Q2 剔 promote 后 $2.13 vs 含 promote $2.65）；上调 2026 Core FFO per share (excluding net promote) 指引至 **$8.30–$8.35**（恒汇率 $8.25–$8.30）；backlog **100% 口径 25 亿美元 / DLR 份额 18 亿美元**创纪录，新签至起租加权平均滞后 **17 个月**，Q3 DLR 份额 bookings $6.27 亿，续租现金租金涨幅 **11.8%**；311 座数据中心、占用率 91.1%、同店占用率 93.4%；公司自报 Net Debt/Adj EBITDA **5.2x**（Adjusted EBITDA 已剔 net promote） | https://www.sec.gov/Archives/edgar/data/1297996/000110465926120212/dlr-ex99d1.htm |
| EQIX 2026Q3 10-Q | 2026-09-30 | 现金等价物 **2,362M**（短期投资 1,235M 未扣入主口径）；含融资租赁互斥债务合计 **25,025M**（流动融资租赁 182、流动抵押借款 6、流动高级票据 1,665、非流动融资租赁 2,196、非流动抵押借款 13、非流动高级票据 20,963 百万）；Redeemable NCI 25M；期末普通股 98,988 千股 | https://www.sec.gov/Archives/edgar/data/1101239/000110123926000180/eqix-20260930.htm |
| DLR 2026Q3 10-Q | 2026-09-30 | 现金等价物 **802,903 千**；互斥债务（循环贷 1,640,466 + 定期贷 424,364 + 无担保优先票据 15,809,482 + 抵押及其他 1,620,303）合计 **19,494,615 千**（与补充表 Total debt 完全一致，不含经营租赁 11.92 亿）；优先股清算优先权 **755,000 千**（账面 731,690 千）；Noncontrolling interests 531,747 千 + Redeemable NCI 1,596,431 千；期末普通股 374,888 千股 | https://www.sec.gov/Archives/edgar/data/1297996/000110465926120710/dlr-20260930x10q.htm |
| DLR 2025Q2 10-Q | 2025-06-30 | Q2'25 营业利润仅 **$211.7M**，但 `Gain on disposition of properties, net` 达 **$931,830 千（9.32 亿美元）**，使归 DLR 净利达 **$1,032.156M**——解释 8 季净利曲线的孤立尖峰 | https://www.sec.gov/Archives/edgar/data/1297996/000155837025009991/dlr-20250630x10q.htm |
| A 股首批 IDC 公募 REIT 官方转载：上海市金融办（中国证券报） | 2025-08-11 发布 | 南方万国数据中心 REIT（上交所）与南方润泽科技数据中心 REIT（深交所）2025-08-08 上市；万国底层昆山国金项目近三年签约率 100%、计费率超 92%，首发预测 2025 年化现金流分派率 **5.07%** | https://jrj.sh.gov.cn/ZXYW178/20250811/d701f28a61ff4f86a2862d33b9038d1c.html |
| 东方财富网：两只 IDC REIT 配售结果 | 2025-07-18 | 代码 **180901（南方润泽）/ 508060（南方万国）**；公众配售比例低至 0.31% / 0.22%，合计认购资金超 4,700 亿元；报道列示发行预测分派率润泽 2025/2026 为 7.71%/6.42%（不同分母口径与官方 5.07% 预测口径差异已在报告中声明） | https://wap.eastmoney.com/a/202507183460736568.html |
| 每日经济新闻/财经网：首批两只 IDC REIT 上市首日涨停 | 2025-08-12 | 上市首日双双触及 30% 涨停；南方万国首发募集规模报道为 **24 亿元** | http://finance.caijing.com.cn/20250812/5106585.shtml |
| 同花顺财经：润泽 REIT 分红与扩募动态 | 2026-11-28 | 润泽 REIT 启动 2026 年第 2 次分红（每 10 份派 0.533 元、分红比例 99.888%）；2026 年 1–9 月累计可供分配金额 1.91 亿元、2025 年度可供分配金额约 2.15 亿元与首发预测基本一致；万国 REIT 拟申请扩募购入新项目 | http://stock.10jqka.com.cn/20261128/c682324557.shtml |

## 十三、第 41 轮 452030 电子元件、仪器与制造服务组来源（2026-12-30）

代码经 MSCI 官方 GICS Methodology / GICS Map 核实：`45` 信息技术 → `4520` Technology Hardware & Equipment → **`452030` Electronic Equipment, Instruments & Components** → **`45203010`** Electronic Equipment & Instruments（4 家）、**`45203015`** Electronic Components（3 家，跳号 15）、**`45203020`** Electronic Manufacturing Services（3 家）、**`45203030`** Technology Distributors（1 家）。官方链接：https://www.msci.com/index/methodology/latest/GICS 。成分归属来自维基 S&P 500 代理表。14 份 SEC 主文档全部缓存于 `data/raw/filings_html/`（文件名即 `{cik}_{accession18}.html.gz`），`build_elec_452030.py` 纯离线解析复现，对账脚本 `verify_elec_452030.py`（151 项硬断言）。

| 来源 | 报告期 | 关键原文披露数字 | 链接 |
| --- | --- | --- | --- |
| APH 2026Q3 10-Q | 2026-09-30 | 单位百万美元：Q3 营收 10,229.7 vs 6,194.4（官方有机增速 **+37%**，表观美元与恒汇率均 +65%），营业利润 3,020.8 vs 1,702.3，归母净利 2,034.3 vs 1,245.7；CommScope CCS 收购日 **2026-01-09**，自交割日至 9/30 贡献营收 **3,683.3**、净利 471.4（含 backlog/step-up 摊销 179.0 百万税前）；2026 并购净现金支出 11,055.8 百万；Q3 收购相关费用 15.5M（9M 287.9M 含 step-up） | https://www.sec.gov/Archives/edgar/data/820313/000110465926120646/aph-20260930x10q.htm |
| GLW 2026Q3 10-Q | 2026-09-30 | 单位百万美元：Q3 营收 4,855 vs 4,100，GAAP 营业利润 911 vs 589（OI 率 18.76% vs 14.37%），税前 968 vs 550（含 `Translated earnings contract gain` **138 vs 33** 百万），所得税费用行 **222 vs 80**（总口径有效税率 **22.93% vs 14.55%**，经 `EBT−税额=总净利746/470` 恒等式验证），归母净利 680 vs 430（少数股东损益 66/40 百万） | https://www.sec.gov/Archives/edgar/data/24741/000002474126000279/glw-20260930.htm |
| COHR 2026Q3 10-Q（公司 FY27 Q1） | 2026-09-30 | 单位千美元：营收 2,370,324 vs 1,581,378，COGS/R&D/SG&A 相减核心经营利润 386,446 vs 172,239 千（**+124.37%**）；上年 `Gain on sale of business` **(115,211)**（1.15211 亿美元税前处置收益）；税前 358,754 vs 216,886，所得税行为净税收利益 `(22,847)` / `(8,310)`；归母 384,673 vs 226,349；优先股股息 `—` vs **33,479** 千，普通股可享净利 384,673 vs 192,870，稀释 EPS $1.90 vs $1.19。Note 12：B-1/B-2 优先股于 2025-12-31 季度转为约 3,010 万股普通股（**$2.5 billion** 由夹层权益转入普通股权益）；**2026-03-02 与 NVIDIA 协议以 $256.80/股私募发行 7,788,161 股普通股募资 $2 billion** | https://www.sec.gov/Archives/edgar/data/820318/000082031826000023/iivi-20260930.htm |
| ROP 2026Q3 10-Q | 2026-09-30 | 单位百万美元：Q3 营收 2,171.8 vs 2,017.5，营业利润 623.2 vs 573.0（+8.76%），`Equity investment (gain) loss, net` 本季收益 56.2（上年 12.9）、**9M26 收益 1,058.7 百万（10.587 亿美元）**；所得税 87.4（税率 15.28% vs 上年 20.01%，含 Indicor 外部计税基础变动净税收利益）；归母净利 484.7 vs 398.5。Indicor 仪器业务 2026-08-26 以 50 亿美元企业价值售予 AMETEK，Roper 获税前现金 1,239.2M + 托管约 33M，预计现金所得税约 **150M**；Level 3 公允价值变动 9M 1,052.9M；Indicor Flow Controls 拟以约 **1,460M** 企业价值售予 Xylem（预计 2026Q4 交割，Roper 预计收税前现金约 **600M**、税后约 480M）；9M 回购 2,726.7M | https://www.sec.gov/Archives/edgar/data/882835/000088283526000047/rop-20260930.htm |
| CDW 2026Q3 10-Q | 2026-09-30 | 单位百万美元：Q3 营收 6,754.5 vs 5,737.4（+17.7%），毛利率 20.5% vs 21.9%，营业利润 489.5 vs 443.3（+10.4%），利息净费用 65.9 vs 55.0，净利 309.8 vs 291.0（+6.5%） | https://www.sec.gov/Archives/edgar/data/1402057/000140205726000114/cdw-20260930.htm |
| TDY 2026Q3 10-Q（截至 9/27） | 2026-09-27 | 单位百万美元：Q3 营收 1,684.9 vs 1,539.5，营业利润 347.2 vs 282.8（+22.8%），归 Teledyne 净利 272.8 vs 220.7（+23.6%），所得税 74.0 vs 52.9 | https://www.sec.gov/Archives/edgar/data/1094285/000109428526000059/tdy-20260927.htm |
| ZBRA 2026Q3 10-Q（截至 10/3） | 2026-10-03 | 单位百万美元：Total Net sales 1,614 vs 1,320（+22.27%），营业利润 237 vs 183（+29.51%），所得税 34 vs 58（有效税率 **17.17% vs 36.48%**），净利 164 vs 101（+62.38%） | https://www.sec.gov/Archives/edgar/data/877212/000162828026069444/zbra-20261003.htm |
| FLEX 最新 10-Q（公司 FY27 Q2） | 2026-09-25 | 单位百万美元：季度营收 8,491 vs 6,804（+24.79%），营业利润 414 vs 296（+39.86%），税前 370 vs 262，所得税 107 vs 63（税率 28.92% vs 24.05%），净利 263 vs 199（+32.16%） | https://www.sec.gov/Archives/edgar/data/866374/000086637426000042/flex-20260925.htm |
| KEYS FY2026 10-K（财年止 10/31） | 2026-10-31 | 单位百万美元：FY26 全年营收 7,157 vs 5,375（差分 Q4 = 7,157−5,163 = **1,994**，上年 Q4 = 5,375−3,956 = **1,419**）；OI 1,702 vs 876（差分 Q4 **586** vs **217**）；持续经营税前 1,677 vs 1,082，所得税 163 vs 213，全年有效税率 **9.72%（正文 9.7%）vs 19.7%**（主因新加坡税务审计和解与地区结构，新加坡激励税率 −175M、Pillar Two +50M）；Spirent 于 **2025-10-15** 完成收购（每股 199 便士、总对价 1,564M、净现金 1,415M），FY25 贡献增量营收 9M 与净亏 40M，FY26 贡献增量营收 **272M**；OSG 收购 578M；Spirent 部分业务 399M 售予 Viavi；FY26 Orders **8,126M（+49%）**；FY26 确认 **IEEPA 关税退款及利息收益 $102M**（减 COGS 94M、SG&A 4M、增利息收入 4M）并计提 **$40M** 客户附加费退还负债冲减收入 | https://www.sec.gov/Archives/edgar/data/1601046/000160104626000049/keys-20261031.htm |
| KEYS FY26 Q3 10-Q（截至 7/31，取 9M 列做差分） | 2026-07-31 | 单位百万美元：9M26 / 9M25 营收 **5,163 / 3,956**，OI **1,116 / 659**，税前 `Income before taxes` **1,093 / 760**，所得税 **66 / 143**，净利 **1,027 / 617**；据此差分 KEYS 仓库 `2026Q3`/`2025Q3` 净利为 486/233M（与面板一致），并补齐面板缺失的季度营收 1,994/1,419M | https://www.sec.gov/Archives/edgar/data/1601046/000160104626000036/keys-20260731.htm |
| JBL FY2026 10-K（财年止 8/31） | 2026-08-31 | 单位百万美元：FY26 / FY25 营收 **35,954 / 29,802**，归母净利 **1,042 / 657**（总净利 1,040 / 657），OI **1,704 / 1,182**，重组 **97 / 181**，业务剥离损失（收益） **1 / 53**（正数=损失），所得税 368/235 | https://www.sec.gov/Archives/edgar/data/898293/000162828026067038/jbl-20260831.htm |
| JBL FY26 Q3 10-Q（截至 5/31，取 9M 列做差分） | 2026-05-31 | 单位百万美元：9M26 / 9M25 营收 **25,338 / 21,550**，OI **1,102 / 845**，重组 **88 / 144**，剥离损失（收益） **1 / (45)**，归母净利 **644 / 439**。据此差分 FY26 Q4 营收 **10,616**、FY25 Q4 营收 **8,252**（同比 +28.65%），FY26 Q4 归母净利 **398** vs FY25 Q4 **218**（+82.57%），核心 OI **611 vs 472**（+29.45%） | https://www.sec.gov/Archives/edgar/data/898293/000162828026046138/jbl-20260531.htm |
| TEL FY2026 10-K（财年止 9/25） | 2026-09-25 | 单位百万美元：FY26 / FY25 营收 **19,885 / 17,262**，OI **3,991 / 3,211**，持续经营税前 **3,950 / 3,204**，所得税 **695 / 1,361**，净利 **3,253 / 1,842**（TEL TTM = FY26 净利 32.53 亿美元，与面板一致） | https://www.sec.gov/Archives/edgar/data/1385157/000110465926124497/tel-20260925x10k.htm |
| TEL FY26 Q3 10-Q（截至 6/26，取 9M 列做差分） | 2026-06-26 | 单位百万美元：9M26 / 9M25 营收 **14,573 / 12,513**，OI **2,898 / 2,295**，税前 **2,874 / 2,307**，所得税 **520 / 1,128**，净利 **2,353 / 1,179**。据此差分 FY26 Q4 营收 **5,312**（上年 **4,749**，+11.86%）、OI **1,093**（上年 **916**，+19.32%）、净利 **900**（上年 **663**，+35.75%），与仓库 `2026Q3` 及 `2025Q3` 面板值分毫不差 | https://www.sec.gov/Archives/edgar/data/1385157/000110465926086509/tel-20260626x10q.htm |
| 中美对照：JBL `NetIncomeLoss` XBRL 原始事实本地缓存 `data/raw/sec/898293_NetIncomeLoss.json.gz` | 2025-09-01 ~ 2025-11-30 | 1.46 亿美元（146,000,000）净利事实原始区间为 91 天的 **FY26 Q1**，被仓库季度表贴标为 `2025Q3`（并重复出现在 `2025Q4`）；真实 FY25 Q4 归母净利由 10-K 与 10-Q 差分为 2.18 亿美元 | 本地相对路径（SEC companyconcept 原始事实缓存，非外部 URL） |
| 中美对照：`gics-china/data/2025-2026-a-share-single-quarter-industries.csv` 与 `...-company.csv`（申万二级 `元件`、`消费电子`、`其他电子Ⅱ`、`光学光电子` 及 `半导体`） | 2026Q3 / TTM | 元件 66 家（全配对）营收 +61.53%、净利 +151.20%、TTM PE 26.9 倍、亏损 5/66（沪电 +90.02%、生益 +78.76%）；消费电子 96 家营收 +33.78%/净利 +17.80%、TTM PE 22.9 倍；其他电子Ⅱ 33 家营收 +163.61%/净利 +152.30%、TTM PE 21.5 倍（香农芯创/中电港存储分销驱动）；光学光电子 94 家营收 −4.34%/净利 −98.45%；半导体 191 家营收 +85.72%（长鑫科技等存储拉动） | 本地相对路径 `../gics-china/data/...`（非 URL） |


## 十四、第 42 轮季度标签序列治理来源与算法验证（2026-12-30）

| 来源 / 数据集 | 本地文件与用途 | 核验结论 |
| --- | --- | --- |
| SEC XBRL companyconcept 原生 JSON（500 家本地缓存） | `data/raw/sec/{cik}_{tag}.json.gz` 中 `units.USD` 的 `start`、`end`、`days`、`val`、`form`、`filed`、`frame`、`fy`、`fp` 字段 | 用 64,689 条带原生 `frame=CYyyyyQn` 的记录反推并交叉验证 SEC 归季窗口偏移（Q1 -42~42 / Q2 -38~45 / Q3 -37~41 / Q4 -42~42 天，锚点 3/31、6/30、9/30、12/31）；原生打帧行匹配率 100%，窗口外间隙记录原生 `frame=None`（例：KR 截至 2025-08-16 财季无 frame、COST 截至 2026-02-15 财季无 frame、KR/COST 财季无原生 frame；另查明 KEYS 营收缺失系主营收标签缓存缺 10-K 年度值，补抓 SEC `Revenues` 标签 JSON 后补齐 10-K 差分）。SEC API 基础地址 `https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{tag}.json`（请求须带 UA，本轮治理纯离线读取缓存，零新增网络下载）。 |
| SEC Frames 季度表 | `data/raw/sec_frames_quarterly.csv`（514,260 行，含 `FY2024`/`FY2025` 年度行） | 其 `CYyyyyQn` 标签与上述窗口规则 100% 一致；证实 2/15–16、8/16、10/31 等截止日落入 SEC 不留 frame 的间隙带。`build_tables.py` 合并时已过滤非 `YYYYQn` 行防止年度值混入季度宽表。 |
| 10-K/10-Q 与历史补缺记录 | 本地 HTML 补缺缓存与旧 `sec_quarterly.csv` 中的 `inline_10q`（10-Q inline XBRL）/`filing_q4_fill`/`filing_3m_fill` 及手工 8-K 3M 行 | `relabel_sec_quarterly.py` 全量离线重建时保留全部未被 `companyconcept` 标准格点覆盖的历史手工/补缺行，并保留 `form` 白名单过滤；幂等验证连续两次 sha256 相同。 |
| 第 36 轮区间链产物与历史 PE 分位文件 | `clean_sec_ttm_chain`（`build_tables.py` 内）与 `sector-pe-percentile*.csv`、`sector-pe-history*.csv` | 主表重算后 16 周区间链由 7 家减至 5 家（COST/PEP/AZO/KR/DPZ），JBL/FDS 归位 `sec_4q`；因覆盖率标准差 0.03 门槛在直接重跑时会把必需消费分位从 87.5% 人为跳至 100%，本轮冻结已发布历史分位/历史序列 4 张 CSV，仅修复 `build_pe_history.py` 代码防未来错位。 |

## 十五、第 43 轮油服（SLB/BKR/HAL）净债务与 EV/Adjusted EBITDA 来源（2026-12-31）

所有 10-Q/10-K/8-K EX-99 原文均已 gzip 缓存于 `data/raw/filings_html/` 与 `data/raw/oilfield_8k/`，离线复跑：`build_oilfield_ev.py` → `verify/verify_oilfield_ev.py`。

### 定期报告主文档（统一资产负债表日 2026-09-30；HAL 另用 FY2025 10-K）

- SLB 2026Q3 10-Q（期末 2026-09-30）：`Cash` 2,621M、`Short-term investments` 930M、短期借款及一年内到期长债 1,653M、`Long-term Debt` 11,147M、`Noncontrolling interests` 1,162M；`Components of Liquidity` 表自报净债务 `(9,249)`（现金+短投减债务口径）：https://www.sec.gov/Archives/edgar/data/87347/000119312526435577/slb-20260930.htm
- BKR 2026Q3 10-Q（期末 2026-09-30）：现金 4,068M、`Short-term debt` 788M、`Long-term debt` 17,476M（债务附注 `Total debt` 18,264M 与年初 6,087M 对照）、`Noncontrolling interests` 428M；Note 2 Business Acquisitions（Chart 于 2026-07-16 交割、$210/股、总对价 $14.8B、净现金 $14.2B、商誉增量 $8,330M、备考营收与归母净利表）、Note 10 债务（两笔合计 $2.0B Term Loans 与新发 Senior Notes）：https://www.sec.gov/Archives/edgar/data/1701605/000170160526000035/bkr-20260930.htm
- HAL 2026Q3 10-Q（期末 2026-09-30）：`Cash and equivalents` 1,843M、一年内到期长期债 90M、`Long-term debt` 7,072M、`Noncontrolling interest in consolidated subsidiaries` 43M：https://www.sec.gov/Archives/edgar/data/45012/000004501226000074/hal-20260930.htm
- HAL 2025 10-K（FY2025，用于同公式重建 FY25 Adjusted EBITDA）：合并 Net income 1,292M、净利息费用 352M、所得税 479M、D&A 1,136M、Impairments and other charges 831M；分部附注 (c) 与 MD&A 明确 FY2025 阿根廷投资减值 $23M（在 `Other, net` 内）：https://www.sec.gov/Archives/edgar/data/45012/000004501226000015/hal-20251231.htm

### 业绩 8-K EX-99 附件（Adjusted EBITDA 与三路径互验来源）

- SLB Q3 2026（`Adjusted EBITDA` Q3'26 2,067 / Q2'26 1,899 / Q3'25 2,061；9M26 5,739 / 9M25 6,133）：https://www.sec.gov/Archives/edgar/data/87347/119312526429435/d151271dex99.htm
- SLB Q2 2026（Q2'26 1,899 / Q1'26 1,773；6M26 3,672）：https://www.sec.gov/Archives/edgar/data/87347/119312526315068/d122193dex99.htm
- SLB Q4 2025（Q4'25 2,331；FY25 8,463）：https://www.sec.gov/Archives/edgar/data/87347/119312526020133/d59412dex99.htm
- BKR Q3 2026（Q3'26 Adj EBITDA 1,415、分部 Chart EBITDA 156）：https://www.sec.gov/Archives/edgar/data/1701605/170160526000033/earningsreleaseex991093020.htm
- BKR Q2 2026（Q2'26 1,231 / Q1'26 1,158）：https://www.sec.gov/Archives/edgar/data/1701605/170160526000021/earningsreleaseex991063020.htm
- BKR Q4 2025（Q4'25 1,337 / FY25 4,825，五列布局 `[Q4'25, Q3'25, Q4'24, FY25, FY24]`）：https://www.sec.gov/Archives/edgar/data/1701605/170160526000003/earningsreleaseex991123120.htm
- BKR Q1 2026（交叉锚：直披 Q1'25 Adjusted EBITDA **1,037** 百万，区别于用全年减累计倒推的 1,038 百万）：https://www.sec.gov/Archives/edgar/data/1701605/170160526000012/earningsreleaseex991033120.htm
- HAL Q3 2026（首次披露公司整体 Adjusted EBITDA 与 EBITDA 调节表，五列 1,000/1,007/948/2,894/3,019 百万）：https://www.sec.gov/Archives/edgar/data/45012/4501226000070/livemastererdocument.htm
- HAL Q4 2025 与 Q2 2026 附件亦已下载缓存（下方 URL），但正文无 `EBITDA` 字样（该指标 2026Q3 才引入），仅作“历史季报未披露”证据、不作数值来源：https://www.sec.gov/Archives/edgar/data/45012/4501226000008/livemastererdocument.htm 、https://www.sec.gov/Archives/edgar/data/45012/4501226000057/livemastererdocument.htm
- GICS 官方层级核实（`201040` Electrical Equipment 下辖 `20104010` 与 `20104020`，用于下一轮排期）：MSCI GICS Methodology https://www.msci.com/index/methodology/latest/GICS

## 十六、第 44 轮电气设备（201040）正常化 PE、分部与需求链来源（2026-12-31）

定期报告 HTML 缓存于 `data/raw/filings_html/`（`{cik}_{acc}.html.gz`），业绩 8-K EX-99 缓存于 `data/raw/elec_eq_8k/`（`manifest.csv` 25 份与 `periodic_manifest.csv` 16 份）。离线复跑：`python3 data/scripts/build_elec_201040.py` → `python3 data/scripts/verify/verify_elec_201040.py`；在线重拉 `python3 data/scripts/pull_201040_filings.py`（已验证重拉+重建后 `data/elec-201040.csv` sha256 不变：`dbb464286c33e41fe1aa156d0c1c07f82941fc7dd867cdf7f7906fdd16a0dda7`）。

### 定期报告（各公司截至 2026-09-30 的最新季报/财年报与 2025 年度 10-K）

- GEV 2026Q3 10-Q（期末 2026-09-30；Note 8 Prolec GE 收购 52.54 亿美元现金对价、Note 16 `nontaxable gain` 3,992M）：https://www.sec.gov/Archives/edgar/data/1996810/000199681026000163/gev-20260930.htm
- GEV FY2025 10-K（税率调节表 `Changes in valuation allowance` 行 −2,600M / −91.9pp、FY25 所得税 −2,051M 净收益）：https://www.sec.gov/Archives/edgar/data/1996810/000199681026000015/gev-20251231.htm
- ETN 2026Q3 10-Q：https://www.sec.gov/Archives/edgar/data/1551182/000155118226000040/etn-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1551182/000155118226000007/etn-20251231.htm
- EMR **FY2026 10-K**（9/30 财年止，仓库 `2026Q3` 槽位）：https://www.sec.gov/Archives/edgar/data/32604/000003260426000054/emr-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/32604/000003260425000087/emr-20250930.htm
- VRT 2026Q3 10-Q：https://www.sec.gov/Archives/edgar/data/1674101/000162828026067893/vrt-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1674101/000167410126000008/vrt-20251231.htm
- BE 2026Q3 10-Q：https://www.sec.gov/Archives/edgar/data/1664703/000162828026066931/be-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1664703/000162828026006516/be-20251231.htm
- AME 2026Q3 10-Q：https://www.sec.gov/Archives/edgar/data/1037868/000103786826000196/ame-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1037868/000103786826000016/ame-20251231.htm
- ROK **FY2026 10-K**（9/30 财年止，仓库 `2026Q3` 槽位）：https://www.sec.gov/Archives/edgar/data/1024478/000102447826000048/rok-20260930.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1024478/000102447825000116/rok-20250930.htm
- GNRC 2026Q3 10-Q：https://www.sec.gov/Archives/edgar/data/1474735/000143774926034665/gnrc20260930_10q.htm ；FY2025 10-K：https://www.sec.gov/Archives/edgar/data/1474735/000143774926004568/gnrc20251231_10k.htm

### 业绩 8-K EX-99（非 GAAP EPS 调节表、GEV 分部与 Adjusted EBITDA、订单与指引）

`Q3_2026` 槽位 8 家全部用于 Q3 单季同比与调整后 EPS（EMR/ROK 此处即其各自 FY26 Q4 财报，含 ROK 上年减值 224M、石棉环保 141M 与 Adjusted Income 377→432M 对照列）：

- GEV Q3'26（订单 $29.3B、积压 $197B、分部有机与收购拆解、Adjusted EBITDA 1,943M vs 811M）：https://www.sec.gov/Archives/edgar/data/1996810/000199681026000162/gevpressrelease3q26.htm
- ETN Q3'26（Adj EPS 3.68 vs 3.07、Electrical 订单与积压、分部利润率 25.3%）：https://www.sec.gov/Archives/edgar/data/1551182/000155118226000037/etn09302026exhibit99.htm
- EMR FY26 Q4（Adj EPS 1.86 vs 1.62、基础订单 +9%、全年展望）：https://www.sec.gov/Archives/edgar/data/32604/000003260426000049/a2026q4release_ex991.htm
- VRT Q3'26（Non-GAAP 稀释 EPS 2.21 vs 1.24、调整后净利 867.6M vs 485.3M、有机订单 >100%）：https://www.sec.gov/Archives/edgar/data/1674101/000162828026067707/q32026exhibit991vrt10282026.htm
- BE Q3'26（营收 1,235.837M vs 519.048M、GAAP EPS 0.78、Non-GAAP EPS 0.94 vs 0.15、全年营收指引 44–46 亿美元）：https://www.sec.gov/Archives/edgar/data/1664703/000162828026066890/ex991_q326financialresults.htm
- AME Q3'26（Adj EPS 2.21 vs 1.89）：https://www.sec.gov/Archives/edgar/data/1037868/000103786826000194/ametek8kexhibit99111032026.htm
- ROK FY26 Q4（GAAP EPS 3.11 vs 1.23、Adj EPS 3.88 vs 3.34、Adjusted Income 432M vs 377M、减值与石棉调节行）：https://www.sec.gov/Archives/edgar/data/1024478/000102447826000045/fy2026ex99.htm
- GNRC Q3'26（Adj 摊薄 EPS 2.54 vs 1.83、C&I 外部营收 +28%、数据中心积压约 45 亿美元、亚马逊 24 亿美元协议）：https://www.sec.gov/Archives/edgar/data/1474735/000143774926033685/ex_1032565.htm

TTM Adjusted EBITDA 与一次性收益归属窗口补充用的 GEV 历史窗口 8-K 及 EMR/ROK 2025 年秋季 8-K：

- GEV Q4'25（Q4 Adjusted EBITDA 1,158M 及头条“约 $2.9B”税备抵释放口径、FY25 Adjusted EBITDA 3,196M）：https://www.sec.gov/Archives/edgar/data/1996810/000199681026000012/gevpressrelease4q25.htm
- GEV Q1'26（Q1 Adjusted EBITDA 调节与 44.94 亿美元业务权益买卖收益净额）：https://www.sec.gov/Archives/edgar/data/1996810/000199681026000063/gevpressrelease1q26.htm
- EMR FY25 Q4 业绩（`FYQ4_2025` 槽位，背景留存，构建未引用）：https://www.sec.gov/Archives/edgar/data/32604/000003260425000079/a2025q4release_ex991.htm ；ROK FY25 Q4 业绩（`FYQ4_2025` 槽位 `fy2025ex99.htm`，用于核对基期减值数字亦可在 ROK Q3_2026 对照列直接取得）：https://www.sec.gov/Archives/edgar/data/1024478/000102447825000112/fy2025ex99.htm

### 需求与外部行业数据

- 四大云厂资本开支：仓库 `data/raw/hyperscaler_capex.csv`（单位十亿美元/季），本轮用 SEC companyconcept 原值核实 AMZN 单季资本开支标签 `PaymentsToAcquireProductiveAssets`（2026-07-01～2026-09-30 为 77.259B 美元）：https://data.sec.gov/api/xbrl/companyconcept/CIK0001018724/us-gaap/PaymentsToAcquireProductiveAssets.json
- IEA《Energy and AI》（2025-04，2024 年 415 TWh / 2030 Base Case 945 TWh）：https://www.iea.org/reports/energy-and-ai 与 https://www.iea.org/reports/energy-and-ai/executive-summary
- IEA《Key Questions on Energy and AI》（2026-04-16，2025 年 485 TWh → 2030 执行摘要约数 950 TWh / 附表精确 945 TWh，AI 数据中心用电三倍增长，价值链瓶颈限制激进近期情景）：https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary （全文 PDF：https://www.iea.org/files/3179f7f8-01f6-4dd6-bffa-c9f7b73f1dc9/KeyQuestionsonEnergyandAI.pdf ）
- National Laboratory of the Rockies（NLR，DOE 下属）技术报告 NLR/TP-5700-96742（2026 年 5 月）：典型 LPT 采购周期由早年 12–18 个月拉长至 30–36 个月，H1 2025 平均交期约 30 个月（2010 年为 5–16 个月），EHV 最长约 60 个月；美国约 80% 大型变压器与高牌号取向硅钢进口依赖：https://www.nlr.gov/docs/fy26osti/96742.pdf （镜像可访问域：https://docs.nlr.gov/docs/fy26osti/96742.pdf ）
- 工业板块官方四级码核实：MSCI GICS Methodology https://www.msci.com/index/methodology/latest/GICS
- 中美同代码对照：`/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/sectors/20-industrials/201040-electrical-equipment.md`（A 股 356 家：东财映射电池 109 家 9M 净利 +53.4%、电网设备 142 家 −5.5%、宁德时代 PE 10.9 倍；注意其东财行业归并与官方 GICS 个股映射存在口径差）。

## 十七、第 45 轮机械（201060）三子行业 19 家深化来源（2026-12-31）

- 专表文件：`data/mach-201060.csv`（**19 行 × 53 列**，sha256 = `89e68e36445484e1fe5902c88d55ae9ab8dff61aff7a043309f49ea91388a520`）。
- 采集与离线构建：`data/scripts/pull_201060_filings.py`（增量幂等；19 家 × 5 个仓库槽位 `2025Q3`–`2026Q3` 共 95 个 8-K 窗口、按真实 `(start,end)` 期末日 +2～+55 天定窗口；`periodic_manifest.csv` 57 行 = 19 家 × 最新定期报告、2025Q3 定期报告、FY2025 10-K；`companyconcept/` 缓存 `NetIncomeLoss`、`ProfitLoss`、`NetIncomeLossAvailableToCommonStockholdersBasic`）→ `data/scripts/build_mach_201060.py`（纯离线）→ `data/scripts/verify/verify_mach_201060.py`。
- 官方四级码核实：MSCI GICS Methodology（2026 年 4 月版）`20106010` Construction Machinery & Heavy Transportation Equipment、`20106015` Agricultural & Farm Machinery（尾号 **15**，A 股报告文首写的 `20106030` 为笔误）、`20106020` Industrial Machinery & Supplies & Components：https://www.msci.com/index/methodology/latest/GICS

### 19 家 Q3（仓库 `2026Q3` 槽位）业绩 8-K 附件（非 GAAP 调节表与公司指引一手出处）

- CAT：`https://www.sec.gov/Archives/edgar/data/18230/000001823026000052/ex991toformcat3q2026earnin.htm`
- CMI：`https://www.sec.gov/Archives/edgar/data/26172/000002617226000035/cmi2026q38-kex99.htm`
- PCAR：`https://www.sec.gov/Archives/edgar/data/75362/000119312526432729/pcar-ex99_1.htm`
- WAB：`https://www.sec.gov/Archives/edgar/data/943452/000094345226000017/a3q26pressreleaseword.htm`
- DE：`https://www.sec.gov/Archives/edgar/data/315189/000110465926131741/de-ex99d1.htm`
- PH：`https://www.sec.gov/Archives/edgar/data/76334/000007633426000170/exhibit991q1fy27.htm`
- ITW：`https://www.sec.gov/Archives/edgar/data/49826/000004982626000057/a20260930-3q26ex991pressre.htm`
- GWW：`https://www.sec.gov/Archives/edgar/data/277135/000027713526000088/gww8kex991q32026.htm`
- IR：`https://www.sec.gov/Archives/edgar/data/1699150/000162828026068260/ir2026q3ex991.htm`
- OTIS：`https://www.sec.gov/Archives/edgar/data/1781335/000178133526000124/a2026-09x308xkerexhibit99.htm`
- DOV：`https://www.sec.gov/Archives/edgar/data/29905/000002990526000032/a202610228-kexhibit991pr.htm`
- HUBB：`https://www.sec.gov/Archives/edgar/data/48898/000162828026067421/exhibit991_10272026.htm`
- XYL：`https://www.sec.gov/Archives/edgar/data/1524472/000152447226000146/xyl10272026ex991.htm`
- FTV：`https://www.sec.gov/Archives/edgar/data/1659166/000165916626000039/ftv-q3x2026xearningsxpress.htm`
- SNA：`https://www.sec.gov/Archives/edgar/data/91440/000009144026000169/q32026pressreleaseforpress.htm`
- NDSN：`https://www.sec.gov/Archives/edgar/data/72331/000007233126000085/ndsn-20261213xex991.htm`
- IEX：`https://www.sec.gov/Archives/edgar/data/832101/000083210126000026/iex-20260930xex991.htm`
- SWK：`https://www.sec.gov/Archives/edgar/data/93556/000009355626000036/exhibit992financialsq32026.htm`
- PNR：`https://www.sec.gov/Archives/edgar/data/77360/000007736026000055/q32026pressrelease.htm`
- DE FY27 展望与分部利润率演示稿（2026-11-25，`de-ex99d2.htm`）：https://www.sec.gov/Archives/edgar/data/315189/000110465926131741/de-ex99d2.htm
- SWK Q3 新闻稿附件 EX-99.1（关税退款 $0.67 EPS 脚注）：https://www.sec.gov/Archives/edgar/data/93556/000009355626000036/ex991q32026.htm

### 历史槽位补充附件（TTM 内特殊项、离散税与基期核对）

- CMI Q4/全年 2025 8-K（Q4 Special items：Accelera actions 218M；离散税 +69M；Atmus 收益在 FY2024 列而非 Q4'25）：`https://www.sec.gov/Archives/edgar/data/26172/000002617226000004/cmi2025q48-kex99.htm`
- CMI Q1'26 8-K（1.99 亿美元燃料电池损失 `no tax benefit was recognized`；其他离散税 +7M）：`https://www.sec.gov/Archives/edgar/data/26172/000002617226000013/cmi2026q18-kex99.htm`
- CMI Q2'26 8-K（Q2 净不利离散税 29M）：`https://www.sec.gov/Archives/edgar/data/26172/000002617226000026/cmi2026q28-kex99.htm`
- SWK Q4'25 财务附表（Q4 出售业务行为 0；资产减值 20.4M）：`https://www.sec.gov/Archives/edgar/data/93556/000009355626000004/exhibit992financialsq42025.htm`
- GWW Q4'25 8-K（FY25 全年英国退出调整仍为 196M，Q4 尾差为 0）：`https://www.sec.gov/Archives/edgar/data/277135/000027713526000004/gww8kex991q42025.htm`
- FTV Q4'25 8-K（Q4'25 持续经营净利直披 191.5M）：`https://www.sec.gov/Archives/edgar/data/1659166/000165916626000003/q42025-ex991.htm`
- PH FY26 Q4（仓库 2026Q2 槽位）业绩 8-K（关税退款税前 84M 行）：`https://www.sec.gov/Archives/edgar/data/76334/000007633426000082/exhibit991q4fy26.htm`

### 定期报告（10-Q / 10-K，SEC EDGAR 原文，来自 `periodic_manifest.csv`）

- CAT `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-13）：https://www.sec.gov/Archives/edgar/data/18230/000001823026000008/cat-20251231.htm
- CAT `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-11-04）：https://www.sec.gov/Archives/edgar/data/18230/000001823026000057/cat-20260930.htm
- CMI `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-10）：https://www.sec.gov/Archives/edgar/data/26172/000002617226000009/cmi-20251231.htm
- CMI `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-11-05）：https://www.sec.gov/Archives/edgar/data/26172/000002617226000037/cmi-20260930.htm
- DE `fy2025_10k`（10-K，期末 2025-11-02，申报 2025-12-18）：https://www.sec.gov/Archives/edgar/data/315189/000110465925122321/de-20251102x10k.htm
- DE `period_2026Q3`（10-K，期末 2026-11-01，申报 2026-12-17）：https://www.sec.gov/Archives/edgar/data/315189/000110465926138268/de-20261101x10k.htm
- DOV `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-13）：https://www.sec.gov/Archives/edgar/data/29905/000002990526000009/dov-20251231.htm
- DOV `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-22）：https://www.sec.gov/Archives/edgar/data/29905/000002990526000033/dov-20260930.htm
- FTV `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-25）：https://www.sec.gov/Archives/edgar/data/1659166/000165916626000007/ftv-20251231.htm
- FTV `period_2026Q3`（10-Q，期末 2026-10-02，申报 2026-10-28）：https://www.sec.gov/Archives/edgar/data/1659166/000165916626000040/ftv-20261002.htm
- GWW `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-19）：https://www.sec.gov/Archives/edgar/data/277135/000027713526000011/gww-20251231.htm
- GWW `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-11-04）：https://www.sec.gov/Archives/edgar/data/277135/000027713526000090/gww-20260930.htm
- HUBB `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-12）：https://www.sec.gov/Archives/edgar/data/48898/000162828026007500/hubb-20251231.htm
- HUBB `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-28）：https://www.sec.gov/Archives/edgar/data/48898/000162828026067729/hubb-20260930.htm
- IEX `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-19）：https://www.sec.gov/Archives/edgar/data/832101/000083210126000003/iex-20251231.htm
- IEX `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-28）：https://www.sec.gov/Archives/edgar/data/832101/000083210126000029/iex-20260930.htm
- IR `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-17）：https://www.sec.gov/Archives/edgar/data/1699150/000162828026008617/iri-20251231.htm
- IR `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-30）：https://www.sec.gov/Archives/edgar/data/1699150/000162828026068577/iri-20260930.htm
- ITW `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-13）：https://www.sec.gov/Archives/edgar/data/49826/000004982626000008/itw-20251231.htm
- ITW `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-28）：https://www.sec.gov/Archives/edgar/data/49826/000004982626000060/itw-20260930.htm
- NDSN `fy2025_10k`（10-K，期末 2025-10-31，申报 2025-12-17）：https://www.sec.gov/Archives/edgar/data/72331/000007233125000144/ndsn-20251031.htm
- NDSN `period_2026Q3`（10-K，期末 2026-10-31，申报 2026-12-16）：https://www.sec.gov/Archives/edgar/data/72331/000007233126000087/ndsn-20261031.htm
- OTIS `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-05）：https://www.sec.gov/Archives/edgar/data/1781335/000178133526000011/otis-20251231.htm
- OTIS `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-29）：https://www.sec.gov/Archives/edgar/data/1781335/000178133526000127/otis-20260930.htm
- PCAR `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-18）：https://www.sec.gov/Archives/edgar/data/75362/000119312526057025/pcar-20251231.htm
- PCAR `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-28）：https://www.sec.gov/Archives/edgar/data/75362/000119312526436124/pcar-20260930.htm
- PH `fy2025_10k`（10-K，期末 2025-06-30，申报 2025-08-22）：https://www.sec.gov/Archives/edgar/data/76334/000007633425000035/ph-20250630.htm
- PH `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-11-05）：https://www.sec.gov/Archives/edgar/data/76334/000007633426000172/ph-20260930.htm
- PNR `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-24）：https://www.sec.gov/Archives/edgar/data/77360/000007736026000007/pnr-20251231.htm
- PNR `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-27）：https://www.sec.gov/Archives/edgar/data/77360/000007736026000058/pnr-20260930.htm
- SNA `fy2025_10k`（10-K，期末 2026-01-03，申报 2026-02-12）：https://www.sec.gov/Archives/edgar/data/91440/000009144026000045/sna-20260103.htm
- SNA `period_2026Q3`（10-Q，期末 2026-10-03，申报 2026-10-22）：https://www.sec.gov/Archives/edgar/data/91440/000009144026000172/sna-20261003.htm
- SWK `fy2025_10k`（10-K，期末 2026-01-03，申报 2026-02-24）：https://www.sec.gov/Archives/edgar/data/93556/000009355626000009/swk-20260103.htm
- SWK `period_2026Q3`（10-Q，期末 2026-10-03，申报 2026-11-04）：https://www.sec.gov/Archives/edgar/data/93556/000009355626000039/swk-20261003.htm
- WAB `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-13）：https://www.sec.gov/Archives/edgar/data/943452/000162828026008067/wab-20251231.htm
- WAB `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-21）：https://www.sec.gov/Archives/edgar/data/943452/000162828026066629/wab-20260930.htm
- XYL `fy2025_10k`（10-K，期末 2025-12-31，申报 2026-02-25）：https://www.sec.gov/Archives/edgar/data/1524472/000152447226000012/xyl-20251231.htm
- XYL `period_2026Q3`（10-Q，期末 2026-09-30，申报 2026-10-27）：https://www.sec.gov/Archives/edgar/data/1524472/000152447226000148/xyl-20260930.htm
- PCAR Q3'25 10-Q（含 2025Q1 EC 索赔计提税前 $350.0M / 税后 $264.5M 原句）：https://www.sec.gov/Archives/edgar/data/75362/000119312525258509/pcar-20250930.htm

### 外部需求与宏观行业数据（一手官方发布）

- AEM《United States Ag Tractor and Combine Report, November 2026》（2026-12-09 官方 PDF）：https://www.aem.org/getattachment/e8c732bc-f86f-47ef-8716-9be44fb08b21/November-2026-Farm_Flash_Trade_Press_With_Chart_PreRelease-United-States.pdf （报告汇总页：https://www.aem.org/business-intelligence/us-ag-tractor-and-combine-reports ）
- USDA ERS《Farm Sector Income & Finances – Farm Sector Income Forecast》（2026-12-02 更新：2026 净农场收入 $143.6B、名义 −11.8%）：https://www.ers.usda.gov/topics/farm-economy/farm-sector-income-finances/farm-sector-income-forecast
- ISM《November 2026 Manufacturing PMI Report》（2026-12-01 发布：PMI 55.4%、新订单 56.9%、价格 70.2%）：https://www.ismworld.org/supply-management-news-and-reports/reports/ism-pmi-reports/pmi/november/
- A 股同码对照报告（只读引用未修改；文首农机四级码 `20106030` 为笔误，官方为 `20106015`）：`/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-china/sectors/20-industrials/201060-machinery.md`
