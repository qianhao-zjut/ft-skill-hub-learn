# 数据目录

来源登记见 [sources.md](sources.md)。本目录保存可复算的表格与脚本，任何结论性数字都应能从这里重跑出来。

## 一、主表（可直接用于复核）

| 文件 | 行数 | 字段与含义 |
| --- | ---: | --- |
| `company-panel.csv` | 500 | 逐公司：`symbol`、`security`、`cik`、`sector`、`sector_code`、`gics_sub_industry`、`weight`（SPY 权重%）、`mcap`、`mcap_source`（`futu_snapshot` / `stockanalysis_reit`）、`last_price`、`pe_futu`、`pb_ratio`、`net_income_ttm`、`revenue_ttm`、`ttm_end`、`ttm_gap`、`ni_25q3`、`ni_26q3`、`rev_25q3`、`rev_26q3` |
| `sector-snapshot.csv` | 11 | 板块：`companies`、`weight_index`（SPY 权重/100）、`mcap_bn`、`weight_mcap`、`pe_ttm`、`pe_median`、`ni_ttm_bn`、`rev_ttm_bn`、`ni_yoy_q3`、`rev_yoy_q3`、`loss_makers`、`ni_coverage`、`rev_coverage`、`ni_coverage_mcap` |
| `sector-quarterly.csv` | 88 | 板块 × 8 季度（2024Q4–2026Q3）：`companies`、`companies_ni`、`revenue_bn`、`net_income_bn`、`operating_income_bn`、`loss_makers`、`ni_yoy`（配对同比）、`rev_yoy`、`ni_qoq` |
| `company-quarterly.csv` | 4,000 | 逐公司逐季：`symbol`、`cik`、`sector`、`quarter`、`revenue`、`net_income`、`operating_income` |
| `subindustry-snapshot.csv` | 128 | GICS 子行业：公司数、市值、指数权重、TTM 净利、PE、净利同比 |
| `sector-contribution.csv` | 500 | 板块内逐公司对 2026Q3 同比增量的贡献（`delta_bn`、`share_of_sector_delta`） |
| `sector-pe-history.csv` | 330 | 2019Q4–2026Q4 板块 PE 重建序列：固定当期权重 + 前复权价回滚；`weight_covered` <0.85 的季度不可用 |
| `sector-pe-percentile.csv` | 8 | 板块当前 PE 与 7 年分位（P25/中位/P75/极值/有效季度）；能源、公用事业、房地产不发布 |
| `reit-valuation.csv` | 29 | 房地产板块的替代估值：`mcap`、`net_income_ttm`、`cfo_ttm`（TTM 经营性现金流）、`pe`、`p_cfo`、`cfo_covered`；覆盖 20/29 家、74% 市值 |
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
python3 build_reit_valuation.py # REIT 的 P/CFO（PE 对 REIT 无意义）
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
11. **REIT 不能用 PE**：折旧被当作费用扣掉，而 REIT 的资产在升值，PE 会系统性地把收租型公司算成"极贵"（医疗 REIT 101 倍、Realty Income 40 倍）。必须用 FFO 或 P/CFO；FFO 的 Q4 折旧在 XBRL 里常缺失（覆盖率 1/29），所以本仓库用 P/CFO（`build_reit_valuation.py`，覆盖 74% 市值）。
12. **单季数据要从累计数差分**：REIT 与公用事业大量只报 YTD（年初至今）数，`10-Q` 里没有 3 个月的单季值。差分要按"同一会计年度起点"依次相减（6M−Q1、9M−6M、年报−9M），否则 Q2/Q3 会整季丢失。
13. **差分也补不出源数据里不存在的季度**：公用事业 30 家里有 20 家的 companyconcept 只更新到 2026-03-31（NEE、SO、DUK 实测如此），所以 2026Q2 只能覆盖 15/30、Q3 只有 10/30。**这是数据可得性缺口，不是脚本 bug**——报告里必须写明，并且不要用 10 家样本的 +36.1% 代表板块（这 10 家恰好是 VST/XEL/NRG 这类高弹性公司）。用 2026Q1 的 +23.7%（30/30）作为板块增速。
14. **`subindustry-snapshot.csv` 的 `weight_index` 列在公用事业板块明显偏小**（Electric Utilities 0.174 = 0.17%，实际应按 53.8% × 2.14% = 1.15%）。该板块的指数权重请用"子行业市值 ÷ 板块市值 × 板块权重"推算，或直接查 `sector-snapshot.csv`。

## 五、校验记录

| 校验项 | 结果 |
| --- | --- |
| 富途 PE_TTM vs 自算市值/TTM 净利（390 家） | 中位偏差 **2.21%**，90 分位 9.11%；市值 >1,000 亿美元的 101 家样本中位偏差 **1.49%**。注意：TTM 有 97/500 家用富途兜底，这部分比对是循环引用，独立验证只覆盖 SEC 四季口径的 403 家 |
| TTM 来源构成 | SEC 四季度加总 **403 家（80.6%）**；富途快照兜底 **97 家（19.4%）**。SEC 口径里 341 家的 2025Q4 由「年报 − 9M」差出（10-K 不报单季） |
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

⚠️ `verify/*.py` 里的 `expected` 是写报告当时的期望值，个别已过期（如 `verify_en2.py` 的单季值）。**以报告与 CSV 为准**，FAIL 时先判断是脚本过期还是报告写错。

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

**覆盖率的现实**：500 家里 D&A TTM 只有 **179** 家、EBITDA **145** 家、capex **16** 家——D&A 在 10-Q 里经常不单列季度值。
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
覆盖只有 **16/29 家（68% 市值）**，板块 P/FFO 19.72 vs P/CFO 22.39——**只用它校准量级，不能替代 P/CFO**：
Simon 的 P/FFO 11.9 远低于 P/CFO 19.6，正是因为 `净利 + D&A` 把处置收益也算进了 FFO。

## 指数成分与幸存者偏差（第 30 轮）

| 文件 | 内容 |
| --- | --- |
| `index-cohorts.csv` | 503 行成分：`date_added`（维基 Date added）、`cohort_2019`、今日市值/TTM 净利 |
| `sector-pe-history-cohort.csv` | 只用 2019 批次（398 家）回滚的历史 PE 序列 |
| `sector-pe-percentile-cohort.csv` | 该口径的分位（与全样本并列进 `market-overview.md`） |

```bash
python3 data/scripts/build_index_cohorts.py         # 解析入指日 → index-cohorts.csv
python3 data/scripts/build_pe_history.py --cohort   # 2019 批次口径（不覆盖全样本文件）
python3 data/scripts/verify/verify_cohort.py        # 8 项断言（含两口径差 ≤9.5pp）
```

**两个口径偏的东西不一样**：全样本有前视偏差（102 家 2019 后才入指），批次口径偏幸存（被剔除者缺价格）。
实测分位差 0–9pp，**全样本偏低**（新成员历史盈利薄，回滚会抬高历史 PE）；PE 水平差最大的可选消费 −22.2%（TSLA）。两列都要报，不能只用一列。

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

## 已知数据问题：DEF 14A 的季度值

`raw/sec_quarterly.csv` 里有 **811 行**来自股东大会委托书（DEF 14A / 14C / DEFC14A / DEFR14A），
它们的 `derived=ytd_diff`，既可能是真季度值（Allstate 2024Q4 = 18.11 亿），也可能是把 9 个月累计取负的假值
（Arista 2024Q4 = −20.51 亿、实际 +7.94 亿）。**第 34 轮只手工修了 Arista 两季**（台账第 49 行）。

下一步（下一轮第一优先）：给 `pull_sec.py` 加 `form` 白名单（10-Q / 10-K / 10-Q/A / 10-K/A / 10-KT / 8-K），
重拉后用「年报 − 前 9 个月」回补 Q4，再全量重跑建表与对账。
