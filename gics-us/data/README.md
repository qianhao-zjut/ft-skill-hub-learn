# 数据目录

来源登记见 [sources.md](sources.md)。本目录保存可复算的表格与脚本，任何结论性数字都应能从这里重跑出来。

## 一、主表（可直接用于复核）

| 文件 | 行数 | 字段与含义 |
| --- | ---: | --- |
| `company-panel.csv` | 500 | 逐公司：`symbol`、`security`、`cik`、`sector`、`sector_code`、`gics_sub_industry`、`weight`（SPY 权重%）、`mcap`、`mcap_source`（`futu_snapshot` / `stockanalysis_reit`）、`last_price`、`pe_futu`、`pb_ratio`、`net_income_ttm`、`revenue_ttm`、`ttm_end`、`ttm_gap`、`ttm_src`（`sec_4q` 484 / `sec_4q_16w_chain` 7 / `unavailable` 9）、`ttm_window`（重拼 4 季起止日）、`ni_25q3`、`ni_26q3`、`rev_25q3`、`rev_26q3` |
| `sector-snapshot.csv` | 11 | 板块：`companies`、`weight_index`（SPY 权重/100）、`mcap_bn`、`weight_mcap`、`pe_ttm`、`pe_median`、`ni_ttm_bn`、`rev_ttm_bn`、`ni_yoy_q3`、`rev_yoy_q3`、`loss_makers`、`ttm_ni_mcap_cov`（TTM 市值覆盖率）、`ni_coverage`、`rev_coverage`、`ni_coverage_mcap` |
| `sector-quarterly.csv` | 88 | 板块 × 8 季度（2024Q4–2026Q3）：`companies`、`companies_ni`、`revenue_bn`、`net_income_bn`、`operating_income_bn`、`loss_makers`、`ni_yoy`（配对同比）、`rev_yoy`、`ni_qoq` |
| `company-quarterly.csv` | 4,000 | 逐公司逐季：`symbol`、`cik`、`sector`、`quarter`、`revenue`、`net_income`、`operating_income` |
| `subindustry-snapshot.csv` | 128 | GICS 子行业：公司数、市值、指数权重、TTM 净利、PE、净利同比；第 36 轮新增 `ni_ttm_mcap_cov`（TTM 市值覆盖率），整体法 PE 分子分母均限 TTM 覆盖样本 |
| `sector-contribution.csv` | 500 | 板块内逐公司对 2026Q3 同比增量的贡献（`delta_bn`、`share_of_sector_delta`） |
| `sector-pe-history.csv` | 330 | 2019Q4–2026Q4 板块 PE 重建序列：固定当期权重 + 前复权价回滚；`weight_covered` <0.85 的季度不可用 |
| `sector-pe-percentile.csv` | 8 | 板块当前 PE 与 7 年分位（P25/中位/P75/极值/有效季度）；能源、公用事业、房地产不发布 |
| `reit-ffo.csv` | 29 | **第 37 轮真 FFO**：`ffo_25q3/ffo_25q4/ffo_26q1..q3`、`ffo_ttm`、`ffo_basis`（Nareit/Real Estate/Core/Normalized FFO 等）、`ttm_method`、`norm_or_core_ffo_ttm`（Core/Normalized 参考列）、`ttm_4q_vs_9m_diff`、`q123_vs_9m_diff`、`p_ffo`；覆盖 **26/29（94.75% 市值）**，不插补 |
| `reit-valuation.csv` | 29 | REIT 估值：`mcap`、`net_income_ttm`（与 panel 同步）、`cfo_ttm`、`pe`、`p_cfo`（CFO **29/29、100% 市值**，板块 P/CFO **21.19**）；已合入 `ffo_ttm_true`、`ffo_basis`、`p_ffo_true`、`norm_or_core_ffo_ttm`；旧 `ffo_proxy`/`p_ffo_proxy` 仅留历史对照、弃用于结论 |
| `dc-reits.csv` | 2（第 40 轮） | 数据中心 REIT（`60108050`：EQIX/DLR）专表：真 Nareit P/FFO（与 `reit-ffo.csv` 断言一致）、DLR Core FFO(ex-promote)、表观与正常化 P/AFFO（DLR 扣 TTM 内 1.879 亿美元 net promote）、扣 SBC 敏感性、2026-09-30 含融资租赁互斥债务/现金/优先股/NCI 自算 EV 与 EV/Adj EBITDA、自报与自算杠杆、每股指引前瞻倍数 |
| `elec-452030.csv` | 11（第 41 轮） | `452030` 电子元件与仪器组专表：官方四级代码（`45203015` 电子元件等）、真实财季期末日与窗口说明、10-K 减 9M 精确差分补全的单季营收/营业利润/税前/税额/归母净利（`FY−9M` 补 JBL FY26 Q4 并纠正其重复错贴的 `2025Q3`，补 KEYS Q4 营收）、核心营业利润同比（JBL 加回重组与剥离损失）、ROP Indicor 10.587 亿美元投资收益正常化 PE 区间、COHR 优先股股息与普通股可享净利、KEYS 税率敏感性 PE、仓库标签原值对照列 |
| `itsvc-451020.csv` | 7（第 39 轮） | `451020` IT 服务专表：子行业官方代码 `45102010`/`45102030`、市值与自算/正常化 PE、PB、Q3 营收/净利/税前 EBT（含 ACN FY Q4 精确差分）、纯税后一次性加回基数项、税前优化成本与当期重组/处置收益、调整前后同比（`ni_yoy_q3_at_base_adj`、`ebt_yoy_q3_pre_tax_adj`） |
| `company-ev.csv` | 5（第 38 轮） | 中游（10102040）EV/EBITDA 专表：2026-09-30 资产负债表 `total_debt_usd`、`cash_usd`、`net_debt_usd`、`preferred_claim_usd`、`nci_claim_usd`、`ev_ex_nci_usd`、`ev_incl_nci_usd`；`nci_basis_of_ebitda` 指定配对的 `ev_matched_usd`；公司披露 `adj_ebitda_ttm_usd`（三路径互验 `adj_ttm_max_diff` 全 0）与 `ev_adj_ebitda`（整体 **12.95x**）；并列 `gaap_ebitda_ttm_usd`、`ev_gaap_ebitda`（整体 **14.23x**）与 `pe_self`（整体 **22.19**） |
| `oilfield-ev.csv` | 3（第 43 轮） | 油服（101010，SLB/BKR/HAL）EV/EBITDA 专表（与中游隔离）：2026-09-30 `total_debt_usd`/`cash_usd`/`short_term_invest_usd`/`net_debt_usd`/`nci_claim_usd`（三家 `incl_nci` 配 `ev_incl_nci_usd`）；`adj_ebitda_ttm_usd`（三路径互验，整体 EV/Adj EBITDA **10.17x**：HAL 7.78 / SLB 10.01 / BKR 12.27）、`base_ebitda_ttm_usd`（合并净利+税+净息+D&A，EV/base 整体 **10.82x**）、SLB 官方净债 92.49 亿与短投敏感性列、BKR Chart 并购对价与 Note 2 备考营收/净利 TTM 推算列（金额列全部美元原值） |
| `elec-201040.csv` | 8（第 44 轮） | 电气设备（`20104010`/`20104020`）专表：市值、自算/富途 PE、PB、TTM 净利与 TTM 营收、Q3 营收/归母与配对同比（BE 负基期 `q3_ni_yoy` 置 NaN）、调整后 EPS 两期与同比（GEV 用 Adjusted EBITDA 替代），以及 GEV 正常化专列 `gev_tax_val_allow_exact_usd`（26.00 亿 10-K 税率调节行）/`gev_tax_benefit_headline_usd`（29 亿头条宽口径）/`gev_prolec_nontaxable_gain_usd`（39.92 亿免税重估）/`gev_ttm_business_gains_pre_usd`（46.31 亿税前业务权益收益合计）/`gev_etr_q3`（27.7%）与算好的 `gev_norm_ni_min_usd`/`gev_norm_ni_max_usd`/`gev_norm_pe_min`/`gev_norm_pe_max`，另有 ROK 基期减值/石棉与 Adjusted Income 同比列；主表与全局 `one-off-items.csv` 未改动 |
| `mach-201060.csv` | 19（第 45 轮） | 机械（`20106010`/`20106015`/`20106020`）专表（53 列）：仓库与归母对齐 TTM/PE 双列（修 CMI `ProfitLoss` NCI 混算）、持续经营 Q3/TTM 与同比（FTV/DOV/PNR）、公司 Adj NI/EPS 两期（仅纵向对照不加总）、最小干预闭集 TTM 与 Q3 调整上下限及规范化闭集同比区间、正常化 PE 区间、离散税敏感列、DE 分部关税分摊说明。sha256 `89e68e36…` |
| `utilities-quarterly.csv` | 150 | 公用事业 30 家 × 5 季（2025Q3–2026Q3）的 `revenue`、`net_income` 与 `ni_src`/`rev_src`；用 YTD 差分补单季，2026Q1 达 30/30 覆盖 |

## 二、原始数据（`raw/`）

| 文件/目录 | 内容 |
| --- | --- |
| `constituents.csv` | 503 只证券 + GICS 板块/子行业 + CIK + 纳入日期 |
| `spy_holdings.csv` | SPY 2026-12-23 官方持仓（505 行、权重 100.27%） |
| `futu_snapshot.csv` | 富途快照：503 只证券的市值、PE、PB、TTM 净利 |
| `reit_mcap.csv` | 24 只 REIT 市值补齐 |
| `prices_quarter_end.csv` | 503 只 × 33 个季末收盘价（含 `trade_date` 实际交易日） |
| `index_etf_returns.csv` | S&P 500 与 12 个 ETF 的区间涨跌 |
| `sec_frames_quarterly.csv` | SEC frames 原始季度数据，50.6 万行（32 季度 × 8 标签） |
| `sec_quarterly.csv` | companyconcept 抽取的逐公司季度值（含 `derived` 说明来源） |
| `frames/` · `sec/` | 原始 JSON 缓存（gzip），可离线复算 |
| `midstream_8k/` | 第 38 轮中游 5 家 Q3'26/FY25/Q2'26 三次业绩 8-K EX-99（含 `manifest.csv` 15 个文件；OKE Q2 财报附在并购 Item 2.01/7.01 8-K 内，脚本已按正文含 Q2 关键词筛选） |
| `oilfield_8k/` | 第 43 轮油服 3 家业绩 8-K EX-99 缓存（`manifest.csv` 11 条记录：SLB/BKR/HAL 的 Q4'25、Q2'26、Q3'26 窗口加 BKR/SLB 的 Q1'26 交叉锚；HAL Q4'25 与 Q2'26 原文件本身无 EBITDA 字样，仅作未披露证据留存）。注意 manifest 的 `path` 已统一规范为绝对路径并去重 |
| `elec_eq_8k/` | 第 44 轮电气设备 8 家的业绩 8-K EX-99（`manifest.csv` 25 份，每 `(symbol, win)` 取解压后最大 HTML；`FYQ4_2025` 窗口仅限 9/30 财年止的 EMR/ROK，避免把日历年公司 Q3'25 误标为 FY Q4）与定期报告清单 `periodic_manifest.csv`（16 份：8 份最新定期报告含 EMR/ROK 的 FY26 10-K，加 8 份 FY2025 10-K） |
| `mach_201060_8k/` | 第 45 轮机械 19 家的业绩 8-K 与定期报告缓存：`manifest.csv` 95 行（19 家 × 5 槽位 `2025Q3`–`2026Q3` 全覆盖）、全量候选 `candidates.csv`（非 GAAP 解析首选，避免单文件优选漏表）、`periodic_manifest.csv` 57 行（含 reportDate 为 2026-01-03 的 SWK/SNA FY25 10-K）、`companyconcept/` 三种净利标签缓存 |
| `reit_8k/` · `filings_html/` | 第 37 轮 REIT 业绩 8-K EX-99 附件（含 `manifest.csv`）与 29 家 10-K/10-Q 主文档缓存（gzip HTML），解析离线复跑 |
| `hyperscaler_capex.csv` | 五家云厂商季度资本开支（XBRL 累计数差分） |

## 三、复现步骤

按顺序执行（约 15 分钟，SEC 全量首次拉取约 40 分钟）：

```bash
cd data/scripts
python3 pull_constituents.py   # 成分 + SPY 权重
python3 pull_snapshot.py       # 富途快照（需 OpenD 在 127.0.0.1:11111）
python3 pull_reit.py           # REIT 市值补齐
python3 pull_frames.py         # SEC frames（主财务口径，约 8 分钟）
python3 pull_sec.py            # companyconcept 补缺（首次约 40 分钟，有缓存后续秒级）
python3 pull_prices.py         # 33 个季末价格
python3 pull_index.py          # 指数与 ETF 涨跌
python3 pull_shares.py         # 统计局披露股本（dei，仅做历史 PE 时需要）
python3 build_tables.py        # 生成全部主表
python3 build_pe_history.py    # 历史 PE 序列与分位
python3 pull_reit_ffo_8k.py      # 第 37 轮：拉 REIT 业绩 8-K EX-99（含缓存增量）
python3 build_reit_ffo.py        # 解析公司披露真 FFO → reit-ffo.csv（离线缓存秒级）
python3 build_reit_valuation.py  # REIT 的 P/CFO + 合入真 FFO → reit-valuation.csv
python3 pull_midstream_ev.py     # 第 38 轮：拉中游净债务相关 XBRL 缓存与 Q3/Q4/Q2 8-K（增量走缓存）
python3 build_ebitda.py          # 生成 EBITDA（仅对中游原缺口做同标签 YTD 差分，本轮补 WMB）
python3 build_midstream_ev.py    # 生成 company-ev.csv（NCI 匹配 EV + 三路径互验 Adj EBITDA）
python3 pull_oilfield_ev.py      # 第 43 轮：拉油服 3 家 10-Q 与 8-K EX-99（增量缓存、独立 manifest 绝对路径去重，自动缓存 HAL 2025 10-K）
python3 build_oilfield_ev.py     # 第 43 轮：纯离线生成 oilfield-ev.csv（含 SLB 官方净债/10-K 原行/跨公告重叠季断言）
python3 build_itsvc_451020.py    # 第 39 轮：离线生成 itsvc-451020.csv（含本地 10-Q/10-K 原文断言，防跨期错取）
python3 build_elec_452030.py      # 第 41 轮：离线生成 elec-452030.csv（10-K 与 10-Q 同标签差分、破折号/括号解析、与主表既有值交叉断言）
python3 pull_201040_filings.py     # 第 44 轮：拉 201040 八家定期报告（含 EMR/ROK 10-K）与三季业绩 8-K（幂等合并、同 symbol+win 选最大 HTML）
python3 build_elec_201040.py       # 第 44 轮：纯离线生成 elec-201040.csv（GEV 税项/免税重估正常化、分部有机与收购拆解、非 GAAP EPS 逐表列序断言）
python3 pull_201060_filings.py     # 第 45 轮：按真实季末+2~+55天拉 19 家五槽位 8-K 与精确 reportDate 定期报告（幂等合并，缓存 companyconcept 净利标签）
python3 build_mach_201060.py       # 第 45 轮：纯离线生成 mach-201060.csv（19 行；归母/持续经营对齐、最小干预闭集区间与 DE 分部关税重算）
python3 build_dc_reits.py        # 第 40 轮：离线解析本地 8-K/10-Q 生成 dc-reits.csv（与 reit-ffo/reit-valuation 交叉断言）
python3 build_utilities_quarterly.py # 公用事业单季（YTD 差分）
```

依赖：`pandas`、`numpy`、`requests`、`lxml`、`html5lib`，以及富途 OpenD（`/Users/admin/.claude/skills/futuapi/scripts`）。

## 四、已知的坑（重跑时必看）

1. **SEC 的 `frames` 接口必须带 `CY` 前缀**：`.../USD/CY2026Q3.json`。写成 `2026Q3` 会静默返回 404，第一次拉取时我把 256 个文件全部缓存成了空结果，排查了一轮。
2. **不要用 `python3` 直接跑后台任务**：本机 `nohup python3` 会落到 Python 3.14（无 pandas），要用 `/opt/anaconda3/bin/python3`。前台调用则正常。
3. **富途不返回美国 REIT 的市值与 PE**，24 只全部为空，必须走 `pull_reit.py` 补齐，否则房地产板块权重会少 1.3pp。
4. **富途一次的 snapshot 上限约 100 只**，超过要分批；批量请求之间留 0.4 秒，否则触发限流。
5. **`frames` 的季度标签按财季起始月份归集**：博通 5–8 月的财季落在 `CY2026Q2`，好市多 8–11 月落在 `CY2026Q4` 区间。不要自己按月份重切，否则同比会错位。
6. **多类别股票必须按 CIK 去重**：GOOGL/GOOG、FOX/FOXA、NWS/NWSA 三家如果不去重，通信服务板块的净利会虚增约一倍（我第一次跑出来 2026Q2 是 2,744 亿，正确值是 1,619 亿）。
7. **维基百科用 `requests` 直接抓会 403**，要用 `curl` 带浏览器 UA；`pandas.read_html` 需要 `html5lib` + `lxml`。
8. **S&P 官方权重接口 403**，只能拿 SPY 持仓做代理，并在报告里声明这与指数的差异。
9. **`prices_quarter_end.csv` 里同一 (symbol, quarter) 会有多行**（两次拉取重叠、末尾季度有 9-16 与 9-30 两版），必须按 `trade_date` 取最晚一条；直接 `drop_duplicates` 会拿到旧价（NVDA 会取到 2018 年的 13 美元）。
10. **申报股本不能乘复权价**：`dei:EntityCommonStockSharesOutstanding` 是拆股前口径，与 2026 年的复权价相乘会把英伟达市值高估 61%。历史 PE 一律走固定权重 + 复权价回滚（`build_pe_history.py`）。
11. **REIT 不能用 PE**：折旧被当作费用扣掉，而 REIT 资产升值，PE 系统性失真（医疗 REIT 109 倍）。估值用**真 FFO + P/CFO 双锚**：真 FFO 从 8-K EX-99 解析公司披露值（`build_reit_ffo.py`，覆盖 **26/29**、94.75% 市值；不披露的 CBRE/CSGP/WY 留空），P/CFO 覆盖 29/29（P/CFO **21.19**，CFO 缓存由 `build_reit_valuation.py` 复算）。旧的 `净利+D&A` 近似（`ffo_proxy`）因未扣处置收益已弃用。
12. **单季数据要从累计数差分**：REIT 与公用事业大量只报 YTD（年初至今）数，`10-Q` 里没有 3 个月的单季值。差分要按"同一会计年度起点"依次相减（6M−Q1、9M−6M、年报−9M），否则 Q2/Q3 会整季丢失。
13. **差分也补不出源数据里不存在的季度**：公用事业 30 家里有 20 家的 companyconcept 只更新到 2026-03-31（NEE、SO、DUK 实测如此），所以 2026Q2 只能覆盖 15/30、Q3 只有 10/30。**这是数据可得性缺口，不是脚本 bug**——报告里必须写明，并且不要用 10 家样本的 +36.1% 代表板块（这 10 家恰好是 VST/XEL/NRG 这类高弹性公司）。用 2026Q1 的 +23.7%（30/30）作为板块增速。
14. **`subindustry-snapshot.csv` 的 `weight_index` 列在公用事业板块明显偏小**（Electric Utilities 0.174 = 0.17%，实际应按 53.8% × 2.14% = 1.15%）。该板块的指数权重请用"子行业市值 ÷ 板块市值 × 板块权重"推算，或直接查 `sector-snapshot.csv`。

## 五、校验记录

| 校验项 | 结果 |
| --- | --- |
| 富途 PE_TTM vs 自算市值/TTM 净利（第 36 轮独立样本） | 491 家全部为 SEC 独立 TTM，无循环引用；正 PE 正 TTM **446 家**中位偏差 **1.93%**、90 分位 **7.98%**，市值 >1,000 亿美元的 **114 家**中位偏差 **1.42%** |
| TTM 来源构成（第 36 轮） | SEC 连续 4 财季 **491 家（98.2%）**：第 42 轮季度标签对齐 SEC 官方 frame 窗口后为 `sec_4q` **486** 家 + 16 周财季区间链重拼 `sec_4q_16w_chain` **5** 家（JBL/FDS 归位标准 `sec_4q`；第 36 轮时点为 484+7，见 methodology §7.15）；`unavailable` **9 家（1.8%）**净利置空。**已取消富途 `net_profit` 兜底**（实测其与 `市值/pe_ttm` 隐含 TTM 在 ±5% 内一致的比例仅约 21%） |
| 富途 TTM 净利 vs SEC 四季度加总 | 大市值公司一致；差异集中在财年错位公司（由 `ttm_gap` 列标记） |
| 英伟达 2026Q3 | 本仓库营收 1,158.4 亿 / 净利 653 亿 vs 公司公告 1,158 亿 / 653 亿，一致 |
| 苹果、微软、亚马逊、摩根大通 | 单季净利与公司公告逐家核对，差异 <0.5% |
| 板块权重合计 | 100.27%（含 0.26% 现金），与 SPY 持仓文件合计一致 |
| 2026Q3 净利覆盖率 | 全样本 466/500 家有单季数据（93.2%），板块级 33%–100%，见 `methodology.md` 第 6 节 |

## 校验脚本

| 脚本 | 用途 |
| --- | --- |
| `scripts/check_links.py` | 断链检查（当前应为 md 38 个、broken links 0） |
| `scripts/verify/verify_*.py` | 逐篇对账，每个脚本对应一篇行业报告，索引见 `scripts/verify/README.md` |

⚠️ `verify/*.py` 里的 `expected` 对应报告当前口径（第 35、36 轮数据修正后已全量同步，33 个脚本 0 FAIL）。后续若再补数导致 FAIL，**先判断是脚本期望值过期还是报告写错**，不要盲改其中一边。

## 交接

状态、口径要点、数据缺口与下一轮建议顺序见根目录 **[STATUS.md](../STATUS.md)**。

## 配套体检脚本

`python3 data/scripts/synthesis_volatility.py` 打印全样本 PE 与 8 季净利/收入/营业利润的变异系数（CV）、板块内部的 Spearman 相关、以及按波动三分位的中位 PE；加参数可体检单个子行业：

```bash
python3 data/scripts/synthesis_volatility.py 40201060
python3 data/scripts/synthesis_volatility.py 352010
```

它是 [跨板块综述](../cross-sector-cash-flow-certainty.md) 第 2 节的复现工具，只读 CSV、不联网。

## 10-Q inline XBRL 补数（第 25 轮新增）

`pull_10q_inline.py` 直接从 10-Q 主文档的 inline XBRL 取单季值，补 SEC 聚合接口（companyfacts / companyconcept / frames）的缺口：

```bash
python3 data/scripts/pull_10q_inline.py --missing                 # 自动找出全部缺口并补
python3 data/scripts/pull_10q_inline.py --missing --sector 公用事业
python3 data/scripts/pull_10q_inline.py --cik 1326160 --quarters 2026Q2,2026Q3   # 单家
python3 data/scripts/pull_10q_inline.py --missing --dry-run       # 只看不写
```

写入 `raw/sec_quarterly.csv`（`derived=inline_10q`），再由 `build_tables.py` 自然并入 `company-quarterly.csv`。**不做插补**。

三条选择规则（踩过的坑，改脚本前先读）：

1. **只取无维度 + 三个月 + 期末等于季末**的 fact；带维度的（分部）一律跳过。
2. **净利按 `NetIncomeLoss > ProfitLoss` 回退**：AEP、Exelon 等公司的合并净利只用 `ProfitLoss` 标记，`NetIncomeLoss` 只出现在分部表里。
3. **营收取绝对额最大的候选**（并列时按标签优先级）：REIT 的 `RevenueFromContractWithCustomerExcludingAssessedTax` 常是小额分项（VMRK 实测 1.95 百万 vs 真实 1,195 百万）。
4. **`sign="-"` 照抄**：同一份 10-Q 里可能并列报两个实体（REIT 与其运营合伙），负号是真值（VMRK 2026Q3 净亏 7.35 亿美元，其 TTM 因此为 −1.5 亿）。

效果：公用事业 2026Q2 15/30 → **30/30**、Q3 10/30 → **30/30**；房地产 Q2/Q3 → **29/29**。

## 一次性项目台账（第 27 轮新增）

| 文件 | 内容 |
| --- | --- |
| `one-off-items.csv` | **唯一台账**：36 条（27 条有金额、9 条仅定性），字段含类别/税前/税率/税后/`basis`/口径/GAAP 行/来源 URL/置信度 |
| `one-off-summary.csv` | 派生表：2026Q3 vs 2025Q3 的**剔除后同比**（含未量化行数） |
| `one-off-by-sector-quarter.csv` | 派生表：板块 × 季度的一次性项目合计与**占板块净利比** |

```bash
python3 data/scripts/build_oneoffs.py        # 重建两张派生表并打印
python3 data/scripts/verify/verify_oneoff.py # 22 项断言（税率自洽、符号、剔除后同比、占比）
```

**规则**：`basis=level` 才进剔除后同比；`delta`（同比差额）只作说明。任何一侧有 `undisclosed` 行时，结果是边界值，报告必须写出未量化项。

## EBITDA 与折旧强度（第 28 轮新增，部分可用）

| 文件 | 内容 |
| --- | --- |
| `company-ebitda.csv` | 公司级：`da_ttm` / `capex_ttm` / `operating_income_ttm` / `ebitda_ttm` / `ebitda_margin` / `da_to_ebitda` / `da_ttm_src` |
| `ebitda-snapshot.csv` | 板块级：EBITDA、利润率、capex/EBITDA、D&A/EBITDA、**覆盖率** |
| `ebitda-subindustry.csv` | 子行业级（同上，引用前必须先看 `coverage_mcap`） |

```bash
python3 data/scripts/pull_frames.py --only da,capex --start 2024Q4 --end 2026Q3 --merge  # 季度帧
python3 data/scripts/pull_frames.py --only da,capex --periods 2024,2025 --merge           # 年度帧（补 Q4 用）
python3 data/scripts/build_ebitda.py            # 重建三张表
python3 data/scripts/verify/verify_ebitda.py    # 12 项断言（含覆盖率）
```

**覆盖率的现实**：500 家里 D&A TTM **180** 家、EBITDA **146** 家（第 38 轮仅补 WMB 后的值，原 179/145）、capex **16** 家——D&A 在 10-Q 里经常不单列季度值。
所以 ①只有覆盖率 ≥50% 市值且公司数 ≥3 的 **20 个**子行业能引用 EBITDA；②覆盖率 <20% 的 **37 个**子行业禁止给 EBITDA/EV/EBITDA；③capex 列不用于结论。
`Telecom Tower REITs` 的 EBITDA 利润率 599% 是口径错误（营业利润含处置收益），禁止引用。

## REIT 的 CFO / FFO（第 29 轮补齐）

```bash
python3 data/scripts/patch_cfo_from_10q.py          # 自动找出 sector=60 且缺 CFO 的公司，补 10-Q 的 YTD 事实
python3 data/scripts/build_reit_valuation.py        # 重建 reit-valuation.csv（P/CFO + FFO 近似）
```

`patch_cfo_from_10q.py` 把 10-Q 主文档里**无维度的累计（YTD）现金流事实**写回
`data/raw/cfo/{cik}_{tag}.json.gz`，`quarterize()` 会自动差分（Q2 = 6M − Q1、Q3 = 9M − 6M），所以不需要改建表脚本。
**只写申报原文存在的数，不插补。**

结果：CFO 覆盖 **20/29 → 29/29（74% → 100% 市值）**，板块 P/CFO **21.24 → 21.19**；
工业 REIT 首次有值 **23.2**、数据中心 **25.4**（EQIX 25.5 / DLR 24.9）、写字楼 **8.4**。

`reit-valuation.csv` 另加两列：`ffo_proxy`（= 净利 + D&A，**未扣处置收益**）与 `p_ffo_proxy`。
覆盖只有 **16/29 家（68% 市值）**——**此第 29–36 轮旧近似结论已废弃，仅作历史存档，不要再引用**（Simon 的 P/FFO 11.9 是把处置收益算进分母的假值）。

### 第 37 轮更新：公司披露真 FFO（取代旧近似）

```bash
python3 data/scripts/pull_reit_ffo_filings.py  # 补拉 29 家 10-K/10-Q 主文档缓存（首次联网，之后走缓存）
python3 data/scripts/pull_reit_ffo_8k.py       # 拉四季业绩 8-K EX-99 到 raw/reit_8k/
python3 data/scripts/build_reit_ffo.py         # 生成 reit-ffo.csv
python3 data/scripts/build_reit_valuation.py   # 把真 FFO 合入 reit-valuation.csv
python3 data/scripts/verify/verify_reit_ffo.py # 26 项断言（FAIL 非零退出）
```

实测结果：真 FFO TTM 覆盖 **26/29 家、94.75% 市值**，覆盖样本 **P/FFO 22.01**（对照覆盖 PE **36.49**，同 26 家 P/CFO **20.96**——P/CFO 并未比 P/FFO 高 10–20%，反而略低 4.8%）；纯 Nareit/Real Estate FFO 24 家整体 P/FFO **21.75**（80.49% 市值）。22 家可双路径互验，21 家差 <2%。未覆盖 3 家为 CBRE、CSGP（服务类不披露 FFO）与 WY（林业 REIT 不披露）。WELL 的 Nareit FFO TTM 26.1 亿（P/FFO 75.00）受其单季特殊调节影响，公司自身 Normalized FFO 参考 TTM 为 45.3 亿（已并列在 `norm_or_core_ffo_ttm`）。

## 指数成分与幸存者偏差（第 30 轮）

| 文件 | 内容 |
| --- | --- |
| `index-cohorts.csv` | 503 行成分：`date_added`（维基 Date added）、`cohort_2019`、今日市值/TTM 净利 |
| `sector-pe-history-cohort.csv` | 只用 2019 批次（398 家）回滚的历史 PE 序列 |
| `sector-pe-percentile-cohort.csv` | 该口径的分位（与全样本并列进 `market-overview.md`） |

```bash
python3 data/scripts/build_index_cohorts.py         # 解析入指日 → index-cohorts.csv
python3 data/scripts/build_pe_history.py --cohort   # 2019 批次口径（不覆盖全样本文件）
python3 data/scripts/verify/verify_cohort.py        # 8 项断言（含两口径差 ≤13.5pp，第 35 轮后区间 −10.0~+12.9pp）
```

**两个口径偏的东西不一样**：全样本有前视偏差（102 家 2019 后才入指），批次口径偏幸存（被剔除者缺价格）。
第 30 轮初测分位差 0–9pp、全样本偏低；**第 35 轮清理与补缺后分位差扩大到 −10.0pp（可选）~ +12.9pp（公用）**，多数板块全样本偏低、可选反向（详见 `methodology.md` §7.7）。PE 水平差最大的可选消费约 −22%（TSLA）。两列都要报，不能只用一列。

## 301010 必需消费综合零售（第 31 轮）

| 文件 | 内容 |
| --- | --- |
| `staple-retail-quarterly.csv` | WMT/COST/TGT/DG/DLTR 五家单季加总：营收、净利、一次性项目（税后）、剔除后净利 |
| `staple-retail-snapshot.csv` | 同比对照：报告 vs 剔除后（含基期一次性金额） |

```bash
python3 data/scripts/build_staple_retail.py      # 重建两张表
python3 data/scripts/verify/verify_staple.py     # 21 项断言
```

**为什么单独一张表**：这五家全是零售财年（WMT/TGT/DG/DLTR 财年 1 月底、COST 8 月底），期末落在 10 月底–11 月中，仓库统一归到 2026Q3 —— **更新更及时，但不能与日历季公司直接比**。COST 的季末常跨出日历季窗口，`sec_frames` 取不到 2025Q2/2026Q2，因此它只出现在 Q1/Q3，加总口径已在表里标记。

## 第 35 轮已根治：DEF 14A 污染与主文档净利补缺（2026-12-29）

**已修复，不再是未决缺口**：`raw/sec_quarterly.csv` 原来的 **811 行 DEF 14A / 14C 委托书数据已全部清零**（`sec_quarterly` 的 `form` 现 100% 属于 10-Q/10-K/8-K 等白名单）。

复现顺序（第 35 轮清理后）：

```bash
python3 data/scripts/pull_sec.py                 # 本地缓存离线重算（form 白名单在 facts() 生效），并保留白名单内的旧补缺行
python3 data/scripts/fill_ni_from_filings.py     # 从 10-K/10-Q 主文档补缺净利缺口（幂等，重算前先剥离旧 fill 行；约 100 行）
python3 data/scripts/build_tables.py             # 重建主表
python3 data/scripts/build_pe_history.py         # 全样本 PE 序列与分位
python3 data/scripts/build_pe_history.py --cohort# 2019 批次序列与分位
python3 data/scripts/build_oneoffs.py            # 一次性项目派生表
python3 data/scripts/build_staple_retail.py      # 301010 零售表
python3 data/scripts/build_reit_valuation.py     # REIT P/CFO + 真 FFO 表
python3 data/scripts/verify/verify_def14a.py     # 专项断言：零 DEF 行、100 补缺行、SCHW/MDT/ED/XOM/F 等真值、能源 24 季
```

**为什么清理 DEF 14A 后还要跑 `fill_ni_from_filings.py`**：
1. 旧 `sec_quarterly.csv` 里有些季度**只有 DEF 14A 一个值**（删掉后变缺口），叠加 SEC `companyfacts`/`companyconcept` 对 XOM 等只返回最近两三份 10-Q 的截断问题，以及 10-K 用 `NetIncomeLossAvailableToCommonStockholdersBasic`/`ProfitLoss` 而非 `NetIncomeLoss` 的标签差异，使 44 家公司 TTM 落到「跨 5 个日历季的最近 4 个非空季」。
2. `fill_ni_from_filings.py` 直接解析 10-K/10-Q 主文档无维度 fact（缓存在 `data/raw/filings_html/`，含 submissions 合并分页与 HTML 完整性校验 `_html_ok` 防 Akamai 截断页），同标签内算 3M 或 FY−9M，并按与 `wide` 已知邻居重叠误差选最匹配的标签。对 2026 年控股重组的 XOM（新壳 CIK 2115436）自动回查前身 CIK 34088。
3. **第 36 轮 TTM 加固已闭环**：原 `ttm_gap != 3` 或 `ttm_end < 2026Q3` 的 16 家中，7 家由连续 4 财季区间链重拼（`sec_4q_16w_chain`），9 家无法无缝拼出最新 4 财季记 `unavailable`（TTM 置空并从板块/子行业整体法 PE 分子分母同步剔除），不再用跨 5 季凑 4 季的假 TTM。详见 `methodology.md` §7.9 与 `data/scripts/verify/verify_ttm.py`。
