# 60 房地产

## 板块概览

- 指数权重 **1.92%**，29 家公司（**全部是 REIT，没有开发商**）、总市值 **1.28 万亿美元**，TTM 净利 **352.2 亿美元**、**1 家亏损**（VMRK 单季计提，TTM −1.5 亿），PE_TTM **36.31**。
- **PE 36.3 没有经济含义**：折旧被当作费用扣掉，而 REIT 的资产在升值。改用**真 FFO 与 P/CFO 双锚**：第 37 轮起公司披露真 FFO **P/FFO 22.01（覆盖 26/29 家、94.75% 市值）**，P/CFO 保持 **21.19（覆盖 29/29 家、100% 市值**；脚本 `build_reit_ffo.py` + `build_reit_valuation.py` + `patch_cfo_from_10q.py`）。
- 单季净利波动极大（9 亿→102 亿），主因是资产处置损益与减值——**这是 REIT 的常态，不是异常**。**第 24 轮补齐 Q2/Q3 后（29/29），2026Q3 净利 73 亿、同比 +3.3%**（原 +14.7% 是 20/29 的样本偏差）。
- 子行业分化：医疗 109.3 倍 PE / 39.9 倍 P/CFO、数据中心 67.4 / 25.3、零售 21.7 / 16.2、酒店 13.2 / 9.7（PE 13.2 是板块最低）。全样本重建 7 年分位 **58.3%**（原 54.5%，2019 批次 62.5%）。
- **第 37 轮真 FFO 已落地（取代旧 `净利+D&A` 近似）**：从 8-K EX-99（必要时 10-Q/10-K）解析公司披露 FFO，24 家为标准 Nareit/Real Estate FFO，PLD（Core FFO）与 VMRK（Normalized FFO）按 `ffo_basis` 标明回退。22 家可双路径互验、21 家差 <2%。**未覆盖 3 家均不披露 FFO**：CBRE、CSGP（`Real Estate Services` 服务类）与 WY（Timber 林业）。同 26 家口径 P/FFO **22.01** 与 P/CFO **20.96** 接近（旧稿“P/CFO 必高 10–20%”推测被实测否定）。子行业真 P/FFO 对照：零售 **15.32**（P/CFO 16.22）、数据中心 **28.08**（25.26）、电信塔 **18.79**（17.16）、医疗 REIT **45.15**（39.88）；WELL 表观 Nareit TTM 受特殊调节偏低（P/FFO 75.00），公司 Normalized FFO TTM 为 45.3 亿，已并列在 `reit-ffo.csv` 的 `norm_or_core_ffo_ttm`。详见 [研究口径](../../methodology.md) §7.10 与 `verify_reit_ffo.py`。
- **第 40 轮数据中心 REIT（官方代码 `60108050`，`601080` Specialized REITs 下）深化已完成**：新增 [60108050 数据中心 REIT](60108050-data-center-reits.md) 第 30 篇深度与 `data/dc-reits.csv`。EQIX 真 P/FFO **34.32** 对 DLR **21.82**（合并 28.08）的裂口在换到正常化 AFFO 后基本收敛（EQIX **24.90** 对 DLR 剔 26Q2 1.879 亿美元 net promote 后 **26.57**，合并正常化 **25.52**；扣 SBC 敏感性 **28.52 vs 27.46**），EV/Adj EBITDA **25.04 vs 23.79**（合并 24.52）。差距主因 DLR Q2 promote 抬高 FFO、EQIX Nareit FFO 不加回非地产折旧且背着 Q4'25 减值；但 EQIX AFFO 加回每年 5.42 亿美元 SBC、扩张 capex 指引 47–57 亿美元约为 AFFO 的 1.2 倍，两家公司股息率仅 1.92%–2.72%。

## 子行业结构（13 个，PE 与 P/CFO 并列）

| 子行业 | 公司数 | 市值(亿美元) | PE_TTM | P/CFO | CFO 覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Health Care REITs | 3 | 2,598 | 109.34 | 39.9 | 100% |
| Retail REITs | 5 | 1,817 | **21.68** | 16.2 | 100% |
| Data Center REITs（[详见 60108050](60108050-data-center-reits.md)） | 2 | 1,734 | **67.37** | **25.3** | **100%** |
| Telecom Tower REITs | 3 | 1,539 | 29.66 | 17.2 | 100% |
| Industrial REITs | 1 | 1,290 | **29.71** | **23.2** | **100%** |
| Multi-Family Residential REITs | 5 | 1,102 | **45.47** | 21.6 | 100% |
| Self-Storage REITs | 2 | 982 | 33.42 | 20.0 | 100% |
| Real Estate Services | 2 | 532 | 34.12 | 26.4 | 100% |
| Hotel & Resort REITs | 2 | 432 | 13.16 | 9.7 | 100% |
| Other Specialized REITs | 1 | 344 | 72.14 | 20.2 | 100% |
| Single-Family Residential REITs | 1 | 164 | 23.98 | 13.8 | 100% |
| Timber REITs | 1 | 139 | 30.79 | 26.3 | 100% |
| Office REITs | 1 | 113 | **21.27** | **8.4** | **100%** |

## 行业分析索引

| 报告 | 覆盖 | 关键结论 |
| --- | --- | --- |
| [60108050 数据中心 REIT](60108050-data-center-reits.md) | 2 家（EQIX、DLR，1,734.5 亿美元），真 P/FFO 28.08 / 正常化 P/AFFO **25.52** / EV/Adj EBITDA **24.52** | **“EQIX 34.32 倍 FFO vs DLR 21.82 倍”的大裂口是口径假象**：DLR 26Q2 含 1.879 亿美元 Net promote 推高 FFO（剔后 Core FFO(ex-promote) P 22.95x、正常化 P/AFFO 26.57x），EQIX Nareit FFO 不加回每年 5.53 亿美元非地产折旧（旧 `净利+D&A` 反而把设备折旧也加进去使 proxy 偏低至 27.76x）；切到正常化 AFFO（24.90 vs 26.57）与 EV/Adj EBITDA（25.04 vs 23.79）两家几乎同价。EQIX 互联平台 MRR 双位数增长但扩张 capex 47–57 亿美元约为 AFFO 1.2 倍、SBC 占 AFFO 12.7%；DLR backlog 18 亿美元创纪录、续租涨租 11.8% 但起租滞后 17 个月；与 A 股首批 IDC 公募 REIT（180901/508060，强制 90% 分红对应 5%–7% 分派率）制度对照 |
| [601020 零售 REIT](601020-retail-reits.md) | 5 家（1,817 亿美元），PE 21.68 / P/CFO 16.22 | 同一子行业内 PE 与 P/CFO 排序相反：Realty Income PE 40.3 但 P/CFO 13.8；Simon PE 16.1 但 P/CFO 19.6（TTM 净利含处置收益）；Simon 入住率 96.5%、租金 +6.1%、租户销售 +14.8%，P/CFO 19.6 与公司 P/FFO 16.6 交叉验证；与 A 股 88 家开发商（TTM −1,677 亿、61 家亏损）对照，两边不是同一种资产 |

