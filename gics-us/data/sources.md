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
