# 数据目录说明

本目录只放**可核验、可复现**的派生数据。原始抓取（全 A 股逐只行情/财报，约 40MB）刻意不入库，用下方命令重跑即可。

**唯一的例外**：单季口径的 7 个报告期累计数（`raw/fin_q/`，4.8MB）、行情快照（`raw/val_20261225.json`，3.3MB）保留在库。理由不是它们不可重建（重跑 3 分钟即可），而是**下一季度更新只需补 1 期**（如 2026 年报）而不必重拉 12 万行；同时保证任何人拿到仓库就能复核 `market-overview-quarterly.md` 的每一个数字。全目录约 12MB。

## 已入库文件

| 文件 | 内容 | 行数/大小 | 生成方式 |
| --- | --- | --- | --- |
| `2026-12-25-a-share-gics-sectors.csv` | A 股 11 个 GICS 板块快照（公司数、总/流通市值、权重、整体法 PE、PE 中位、一年前 PE、净利同比、TTM 净利、亏损家数） | 11 行 × 14 列 | `scripts/agg.py` |
| `2026-12-25-a-share-gics-industry-groups.csv` | 27 个行业/行业组快照（与 27 篇报告一一对应，含 452020-2 / 453010-2 分部行） | 27 行 | `scripts/agg.py` + `scripts/three.py` + 452030/252010/351020/452020-2/453010-2/203030/201060 手工补行 |
| `2026-12-25-hk-gics-sectors.csv` | 港股 11 个板块快照（2,765 只、70.19 万亿 HKD） | 11 行 | `scripts/hk_agg.py` |
| `2019-2026-sector-pe-quarterly.csv` | 32 个季末的板块整体法 PE 序列 + 全市场 | 32 行 × 13 列 | `scripts/hist_pull.py` → `scripts/hist_agg.py` |
| `2025-2026-a-share-single-quarter-sectors.csv` | 11 个板块 × 7 个季度（25Q1–26Q3）单季净利/营收 + 同比、环比、亏损家数、单季年化 PE | 11 行 × 40 列 | `scripts/pull_q.py` → `scripts/q_agg.py` |
| `2025-2026-a-share-single-quarter-industries.csv` | 128 个东财二级行业的单季净利/营收 + 26Q3 同比/环比（单季拐点榜的数据源） | 128 行 | `scripts/pull_q.py` → `scripts/q_agg.py` |
| `2025-2026-a-share-single-quarter-company.csv` | 5,585 家逐公司 × 7 个季度的单季净利/营收 + 东财行业 + 板块 + 市值（单季结论的逐公司底稿） | 5,585 行 × 19 列，1.0MB | `scripts/q_agg.py` |
| `2025-2026-a-share-single-quarter-nonrecurring.csv` | 逐公司 × 7 季的单季净利/扣非净利/非经常性损益（第 11 节扫描的底稿） | 5,585 行 × 26 列 | `scripts/nr_agg.py` |
| `2025-2026-a-share-single-quarter-nonrecurring-sectors.csv` | 11 板块 × 7 季的净利/扣非/非经常性聚合 | 11 行 | `scripts/nr_agg.py` |
| `sources.md` | 全部来源登记（覆盖范围、指标、数据日期、链接） | — | 手工维护 |
| `raw/three.json` | 302020 / 451030 / 352030 的逐公司明细（84KB） | 345 家 | `scripts/three.py` |
| `raw/hk_state.json`、`raw/hk_snap.json` | 港股 2,775 只的行业归属与市值/PE/PB（301KB） | — | `scripts/hk_pull2.py`、`scripts/hk_snap.py` |
| `raw/hk_sector_map.json` | 富途 113 个港股行业 → GICS 板块映射表 | 113 条 | 手工维护 |
| `raw/hk_agg.json`、`raw/pe_percentile.json`、`raw/sectors_final.json` | 聚合中间结果 | — | 对应脚本 |
| `raw/fin_q/<报告期>.json` | 7 个报告期的逐公司累计净利/营收（每期 5,582–5,590 家，单期约 690KB，合计 4.8MB，**保留在库**） | 7 期 | `scripts/pull_q.py` |
| `raw/val_20261225.json` | 全 A 股 2026-12-25 行情与估值快照（单季口径的样本边界与市值来源，3.3MB） | 5,585 家 | `scripts/pull.py` |
| `raw/q_single.json` | 逐公司 × 7 季单季 + 板块/行业聚合（脚本中间件，2.7MB；对外请用 company CSV） | 5,585 家 | `scripts/q_agg.py` |
| `raw/q_tables.md` | `market-overview-quarterly.md` 第 2–10 节的 9 张表格（脚本生成，防止手工誊写误差） | 9 表 | `scripts/q_tables.py` |
| `raw/fin_is/<报告期>.json` | 7 个报告期的利润表摘要（含**扣非归母净利**），单期 5,593–5,618 家（**保留在库**） | 7 期 | `scripts/pull_is.py` |
| `raw/nr_tables.md`、`raw/nr_scan.json` | 第 11 节（扣非扫描）的 5 张表格与聚合结果 | — | `scripts/nr_tables.py`、`scripts/nr_agg.py` |
| `raw/fin_roe.json` | 2026 三季报的加权 ROE 与销售毛利率（代表公司表用） | 5,891 家 | `scripts/pull_roe.py` |
| `raw/r452030_tables.md` | 452030 报告的 6 张表格 | 6 表 | `scripts/drill_452030_tables.py` |

## 原始数据的重跑命令

原始 JSON 不入库，重跑顺序如下（脚本均在本目录 `scripts/`）：

```bash
# 0) 依赖
pip install requests pandas futu-api

# 1) 全 A 股行情 + 估值（东方财富，必须带 TRADE_DATE filter）
python3 pull.py          # → val_20261225.json / val_20251225.json

# 2) 全 A 股财报（三季报 + 上年三季报 + 上年年报）
python3 pull2.py         # → fin_2026Q3.json / fin_2025Q3.json / fin_2025FY.json

# 3) 板块聚合（128 个东财行业 → 11 个 GICS 板块）
python3 agg.py           # → agg.json / sectors_final.json

# 4) 板块 PE 历史序列（32 个季末，约 8 分钟）
python3 hist_pull.py && python3 hist_agg.py

# 5) 港股全样本（需本地 Futu OpenD 监听 127.0.0.1:11111，约 7 分钟）
python3 hk_pull2.py      # 113 个板块逐个拉成分股，3.2s 间隔防限流
python3 hk_snap.py       # 分批 200 只取快照
python3 hk_agg.py

# 6) 302020 / 451030 / 352030 三篇的报告数据
python3 three.py

# 7) 单季口径（7 个报告期差分，约 3 分钟）
cd scripts
python3 pull_q.py        # → ../raw/fin_q/<报告期>.json（7 期业绩报表：净利/营收）
python3 pull_is.py       # → ../raw/fin_is/<报告期>.json（7 期利润表：含扣非净利）
python3 q_agg.py         # → 3 个单季 CSV（板块/行业/逐公司） + raw/q_single.json
python3 nr_agg.py        # → 2 个扣非 CSV + raw/nr_scan.json（非经常性扫描）
python3 q_tables.py > ../raw/q_tables.md   # → 第 2–10 节的 9 张表格
python3 nr_tables.py > ../raw/nr_tables.md # → 第 11 节的 5 张表格

# 8) 452030 报告（元件 66 家的子环节/代表公司/同业表，需先取 ROE 与毛利率）
python3 pull_roe.py      # → ../raw/fin_roe.json（2026 三季报 WEIGHTAVG_ROE / XSMLL）
python3 drill_452030_tables.py > ../raw/r452030_tables.md
python3 drill_252010_tables.py > ../raw/r252010_tables.md   # 252010 报告
python3 drill_351020_tables.py > ../raw/r351020_tables.md   # 351020 报告
python3 drill_452020b_tables.py > ../raw/r452020b_tables.md # 452020 分部报告
python3 drill_453010b_tables.py > ../raw/r453010b_tables.md # 453010 分部（光伏）
python3 drill_203030_tables.py > ../raw/r203030_tables.md # 203030 海运
python3 drill_201060_tables.py > ../raw/r201060_tables.md # 201060 机械制造（599 家）
# 10) 低持续性主营收入专题（纯标准库、零网络，读本地缓存可离线跑）
python3 lpr_scan.py && python3 build_low_persistence.py
python3 verify_low_persistence.py && python3 check_links.py
# 11) 港股中资/港资/外资拆分（纯标准库、零网络）
python3 build_hk_origin.py && python3 verify_hk_origin.py
# 12) 银行资产质量专题（pull 在线拉缓存一次；build/verify 纯离线）
python3 pull_bank_quality.py
python3 build_bank_quality.py && python3 verify_bank_quality.py
# 13) 全球同业与药明康德 A/H 复核（pull 用 anaconda python + 本地富途 OpenD，缓存齐全自动跳过）
/opt/anaconda3/bin/python3 pull_global_peers.py
python3 build_global_peers.py && python3 verify_global_peers.py
python3 check_links.py
```

## 已知坑（重跑前必读）

1. `RPT_VALUEANALYSIS_DET` **必须带** `filter=(TRADE_DATE='YYYY-MM-DD')`，否则返回"服务器繁忙"；`TRADE_DATE` 必须是真实交易日，用非交易日返回 `code 9201 返回数据为空`。
2. `push2.eastmoney.com/api/qt/clist/get` 抓全市场会被风控（RemoteDisconnected），不要用。
3. 富途 `get_plate_stock` 约 30 秒限 10 次。**间隔低于 3 秒会有近半数板块静默失败**（返回非 0，看起来像"该板块没股票"），第一版就是这么漏掉 2,400 只的。
4. 腾讯 `qt.gtimg.cn` 与东方财富可能共享底层行情源，三源校验只能证明"没有录入错误"，不能证明"数据源独立"。独立校验要用交易所、行业协会、监管口径。
5. **单季差分要求四个端点齐全**：缺一季报或半年报的公司整季为缺失（不插补）。同一报告期 `RPT_LICO_FN_CPD` 会返回多条记录（正式报表 + 快报 + 预告），必须按 `DATATYPE` 结尾筛选，否则会出现"净利翻倍"的假象。
6. **单季环比最大的坑是一次性损益**：迪哲医药 26Q3 单季 38.5 亿元（BD 授权）、东方精工 26Q2 38.6 亿元（处置收益）、九安医疗 26Q2 27.8 亿元，都能把子行业环比变成相反的符号。写单季结论前必须逐家看有没有非经常性损益，脚本不做自动剔除。
7. `RPT_LICO_FN_CPD` 的 `BOARD_NAME` 可直接取东财行业，无需先从行情快照取行业；但样本边界仍要用行情快照（5,585 家）对齐，否则财务表里 2–5 家无行情的公司会破坏与累计口径的一致性。
8. **扣非净利不要用 `RPT_LICO_FN_CPD.DEDUCT_BASIC_EPS`**：该字段只在年报/半年报填充，**三季报为空**，无法差分单季。要用 `RPT_DMSK_FN_INCOME`（利润表，filter 用 `REPORT_DATE` 而非 `REPORTDATE`）的 `DEDUCT_PARENT_NETPROFIT`，按报告期可批量取全市场（5,593 行/期）。
9. **扣非口径的两个盲区**：① 计入主营的一次性收入（BD 首付款、大额订单）不影响扣非——迪哲医药 26Q3 的 38.5 亿元扣非仍有 38.4 亿元；② 金融/地产的公允价值与投资收益属主营，扣非≈净利，扫描无信息量。别把"非经常性小"读成"可持续"。定量清单与还原见 [../low-persistence-revenue.md](../low-persistence-revenue.md)。

### 低持续性专题新增的 3 张 CSV（2026-12-31）

| 文件 | 行数×列数 | 内容 |
| --- | --- | --- |
| `2025-2026-low-persistence-screen.csv` | 228 × 13 | 全市场 5,618 家离线三通道初筛候选（互斥 4 桶），含触发季、最大营收倍数、TTM 营收/归母/扣非与扣非 PE |
| `2025-2026-low-persistence-adjustment-companies.csv` | 13 × 27 | 13 家定量闭集标的各窗口（Q3、9M、TTM）扣非原值、税后扣减区间、正常化区间与扣非 PE、来源 URL |
| `2025-2026-low-persistence-industry-impact.csv` | 12 × 20 | 11 家 A 类授权对化学制药、生物制品及 GICS 医疗保健映射合计的 26Q3/9M 营收与扣非同比影响 |

### 港股人群拆分新增的 2 张 CSV（2026-12-31）

| 文件 | 行数 × 列数 | 内容 |
| --- | --- | --- |
| `2026-12-25-hk-origin-summary.csv` | 60 × 12 | 5 个口径（全港股、狭义中资内部归一化、中资+港资内部归一化、剔5家内部归一化、微盘尾部）× 11 板块及合计 |
| `2026-12-25-hk-company-origin.csv` | 2,765 × 10 | 逐公司市值/PE/PB、互斥归属桶、人工核实层级与判定依据 |

### 银行资产质量专题新增 CSV 与缓存（2026-12-31）

- `2025-2026-bank-asset-quality.csv`（42 行 × 36 列）：42 家上市银行不良/拨备 5 期原值与 Q3 同比、H1 关注与逾期、压测 20%/30%/40% 结果、核心一级资本/净息差、四档标签与半年报来源 URL。
- 缓存 `data/raw/bank_quality/`：`f10_{5个报告期}.json`（东财 HSF10 接口结构化字段）、`sml_h1_evidence.json`（42 家关注类逐家核公告值与 URL）、`bank_codes.json`、`manifest.json`。
### 全球同业与药明康德复核新增 CSV 与缓存（2026-12-31）

- `2026-12-25-global-peers.csv`（72 行 × 16 列）：11 个 GICS 板块全球主板龙头 12-24 收盘价、回推 12-25 基准 PE/PB、折人民币市值与回推口径说明。
- `2026-12-25-cxo-global-peers.csv`（11 行 × 12 列）：药明 A/H（含扣非 PE）、药明生物/合联、5 家美股 CXO 参照及新补齐的 Lonza、Samsung Biologics。
- `2026-12-25-wuxi-ah-review.csv`（4 行 × 15 列）：药明康德四个时点/汇率情景下 A 与 H 的溢价率及表观/扣非同口径 PE 矩阵。
- 缓存 `data/raw/global_peers/`：`futu_snapshot.json`、`eastmoney_klines.json`、`manifest.json`（含 81 个富途代码对应的东财 secid 与未复权收盘价）。
- **坑⑬**：富途不支持美股 OTC（主板 ADR 优先）；美股 REIT 多数 `pe_ttm_ratio`/`pb_ratio`/`total_market_val` 返回**字符串 `'None'`**（判空须显式排除字符串）；富途 `request_history_kline` 串行 80+ 只触发限流超时，历史 K 线改用东财 `push2his`（美股前缀 105/106/107 顺序探测，小并发带延时）；圣诞节 12-25 美股/港股均休市，估值对齐用 12-24 收盘价。
- **坑⑫**：银行关注类贷款占比季报不强制披露（仅半年报/年报统一披露），做 42 家横向对比必须用 H1 同截面、另列 Q3 补充；东财接口日期 filter 必须单引号且 HSF10 主机为 `datacenter.eastmoney.com/securities/api/data/v1/get`（`source=HSF10`）。

**港股离线复现两个额外坑**：⑩ `hk_snap.json` 含 10 家 REITs 的 `NaN` 市值，必须用 `math.isfinite` 过滤，只写 `<=0` 会把 NaN 加进总和；⑪ 腾讯 45→50 的人工板块挪动未回写 `hk_state.json`，直接跑 `hk_agg.py` 会跟旧文档对不上，需显式加 `{"HK.00700":"50"}`。

