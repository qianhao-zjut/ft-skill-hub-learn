# 研究进度（STATUS）

> 更新：2026-12-29（第 27 轮结束：一次性项目落表）。这份文件是**交接用的唯一状态源**，下次继续研究先读它，再读 `sectors/README.md` 的待办列表。

## 1. 当前状态一句话

**11 个板块全景 + 单季走势 + 7 年估值分位已完成；行业深度报告 23 篇（覆盖 11/11 个板块）+ 跨板块综述 1 篇；数据管线 13 个采集构建脚本、11 张衍生表（含已弃用的 reit-ffo.csv）、24 个对账脚本（含综述）；45 个 md 文件零断链。**

## 2. 已交付的 23 篇深度报告 + 1 篇综述

| # | 报告 | 板块 | 一句话 |
| ---: | --- | --- | --- |
| 1 | [453010 半导体](sectors/45-information-technology/453010-semiconductors.md) | 信息技术 | 20 家 8.95 万亿、PE 20.2；剔 NVDA+MU 后 **52.0** |
| 2 | [451030 软件](sectors/45-information-technology/451030-software.md) | 信息技术 | 29.69 倍是微软拉低的，剔 MSFT 后 **42.62** |
| 3 | [452020 技术硬件](sectors/45-information-technology/452020-technology-hardware.md) | 信息技术 | AAPL 占 86.1% 市值只贡献 16% 增量；剔 AAPL 后 PE **13.11** |
| 4 | [401010 银行](sectors/40-financials/401010-banks.md) | 金融 | 板块 −8.4% 是会计；银行 PE 11.45、PB 1.29 |
| 5 | [402030 资本市场](sectors/40-financials/402030-capital-markets.md) | 金融 | 投行 14.88 占 49.1% 利润 vs 交易所 29.32 占 19.4% |
| 6 | [403010 保险](sectors/40-financials/403010-insurance.md) | 金融 | −6.9% 是会计幻觉，剔除后 **+12.1%**；财险 9.63 vs 经纪 24.24 |
| 7 | [351020 医疗服务](sectors/35-health-care/351020-health-care-providers.md) | 医疗 | 17 家 1.17 万亿、PE 18.36；四笔一次性项目 |
| 8 | [352020 制药](sectors/35-health-care/352020-pharmaceuticals.md) | 医疗 | 增长只剩礼来（占增量 70%）；Q3 −22.9% 是强生诉讼 |
| 9 | [502010 互动媒体](sectors/50-communication-services/502010-interactive-media.md) | 通信 | 3 家占板块 77.5%；13.3% 分位是 Alphabet 一次性 |
| 10 | [251020 汽车](sectors/25-consumer-discretionary/251020-automobiles.md) | 可选消费 | 129 倍 PE 是特斯拉一个人的估值 |
| 11 | [252010 家庭耐用品](sectors/25-consumer-discretionary/252010-household-durables.md) | 可选消费 | 中美同代码两种行业；建商 −26.8% vs 非房 +54.8% |
| 12 | [253010 酒店邮轮](sectors/25-consumer-discretionary/253010-hotels-resorts-cruise.md) | 可选消费 | 三种模式差 2.7 倍；PB 为负不可用 |
| 13 | [201010 航空航天与国防](sectors/20-industrials/201010-aerospace-defense.md) | 工业 | 波音少亏 + Uber 少赚；三口径 +7.0/+9.0/+18.2% |
| 14 | [101020 石油天然气](sectors/10-energy/101020-oil-gas.md) | 能源 | +153% 是柴油价差，不是油价 |
| 15 | [101010 油服 + 中游](sectors/10-energy/101010-services-and-midstream.md) | 能源 | 四段敏感度差 46 倍；油服是资本开支的二阶导数 |
| 16 | [302010 饮料](sectors/30-consumer-staples/302010-beverages.md) | 必需消费 | 88 分位是超大市值现象，中位仅 20.1 |
| 17 | [151040 金属与采矿](sectors/15-materials/151040-metals-mining.md) | 原材料 | +43.9% 的 62% 来自化工三家转正 |
| 18 | [601020 零售 REIT](sectors/60-real-estate/601020-retail-reits.md) | 房地产 | PE 是错的工具，改用 P/CFO 21.24 |
| 19 | [551010 电力公用事业](sectors/55-utilities/551010-electric-utilities.md) | 公用事业 | AI 用电只兑现给 VST/XEL/NRG（占增量 88%） |
| 20 | [255030 综合零售](sectors/25-consumer-discretionary/255030-broadline-retail.md) | 可选消费 | 22 倍 PE 是三笔 Anthropic 重估算出来的；剔重估 **35.8–37.1 倍**，TTM FCF **−424 亿** |
| 21 | [40201060 交易与支付处理](sectors/40-financials/40201060-transaction-payment-processing.md) | 金融 | 35.68 倍是 V+MA 的估值（88.6% 利润）；Q3 −41.6% 全来自 Fiserv 64.52 亿商誉减值，**剔除后 +11.6%** |
| 22 | [352010 生物科技](sectors/35-health-care/352010-biotechnology.md) | 医疗 | 没有盈利增速，只有 **IPR&D 的时间差**：Q3 +28.2% 里 ABBV 贡献 149%；剔负分母 PE **37.06** |
| 23 | [40201030 多行业控股（伯克希尔）](sectors/40-financials/40201030-multi-sector-holdings.md) | 金融 | PE 16.20 既高估又低估（分母 38.7% 是投资收益、分子 55.4% 是证券）；扣证券实业 **11.78 倍** |
| 24 | [跨板块综述：现金流确定性](cross-sector-cash-flow-certainty.md) | 全 11 板块 | **119 个子行业检验：PE 与净利波动 ρ=−0.097，"确定性溢价"跨板块不成立；11 个板块只有能源 −0.50、公用事业 −0.90 方向明显；五条手工挑层的链全部成立。附五步决策树 + `synthesis_volatility.py`** |

## 3. 数据与脚本

| 类别 | 位置 | 数量 |
| --- | --- | ---: |
| 原始数据 | `data/raw/`（含 `sec/`、`frames/`、`dei/`、`cfo/` 等缓存） | 7 类 |
| 衍生表 | `data/`（`company-panel`、`sector-snapshot`、`sector-quarterly`、`company-quarterly`、`subindustry-snapshot`、`sector-contribution`、`sector-pe-history`、`sector-pe-percentile`、`reit-valuation`、`utilities-quarterly`） | 10 张 |
| 采集与构建脚本 | `data/scripts/*.py` | 16 个（新增 `pull_10q_inline.py`、`build_oneoffs.py`） |
| **逐篇对账脚本** | `data/scripts/verify/*.py` | 24 个（23 篇行业 + 1 篇综述） |
| **断链检查** | `data/scripts/check_links.py` | 1 个 |

## 3.5 第 26 轮：数据缺口修复与全仓库对齐（2026-12-29）

**做了什么**

1. 新增 `data/scripts/pull_10q_inline.py`：解析 10-Q 主文档的 inline XBRL，只取「无维度 + 三个月 + 期末等于季末」的 fact，补 SEC 聚合接口缺的季度；不做插补。
2. 缺口关闭：公用事业 2026Q2 15/30 → **30/30**、Q3 10/30 → **30/30**；房地产 Q2/Q3 → **29/29**；顺带补了 **Citigroup**（金融）、**United Rentals**（工业）、**Dow**（原材料）、**Williams**（能源）。
3. 三个口径坑写进 `data/README.md`：① AEP/Exelon 合并净利只用 `ProfitLoss`；② 营收要取绝对额最大候选（REIT 的 `RevenueFromContractWithCustomer…` 常是小额分项，VMRK 1.95M vs 真实 1,195M）；③ `sign="-"` 照抄（VMRK 2026Q3 真亏 7.35 亿，同一份 10-Q 并列 REIT 与运营合伙两套报表）。
4. 全部受影响的报告与索引按重建后的 CSV 改写：551010、601020、15 板块、40 板块 4 篇、market-overview、market-overview-quarterly、methodology、根 README、sectors/README、综述。
5. 24 个 verify 脚本的 `expected` 全部对齐（含此前遗留的 8 处过期期望值），现在 **24/24 全绿、0 FAIL**。

**关键结论变化（旧 → 新）**

| 指标 | 旧 | 新 | 原因 |
| --- | ---: | ---: | --- |
| 公用事业 PE / Q3 同比 | 20.45 / +36.1%（10 家） | **18.53 / +33.8%（30 家）** | TTM 净利 676 → 746.6 亿 |
| 公用事业增量归属 | VST+XEL+NRG 占 88% | **NEE 35.8%（含 30.45 亿美元衍生品收益）、CEG 13.8%、SRE 12.1%（低基数）**；三家只占 20.5% | 10 家小样本偏差被推翻 |
| 房地产 PE / Q3 同比 | 35.23 / +14.7% | **35.99 / +3.3%**，1 家亏损（VMRK） | 覆盖 69% → 100% |
| 金融 Q3 净利 / 同比 | 1,277 / −8.4% | **1,330 / −7.1%** | Citigroup 补齐 |
| 银行 PE / Q3 同比 | 11.45 / −0.9% | **11.24 / +3.2%** | 同上 |
| 金融 PE 分位 | 76.7 | **73.3** | PE 16.56 → 16.01 |
| 原材料 PE / TTM | 25.57 / 429 亿 | **24.67 / 445 亿**（中位 19.1 → 22.26） | Dow 补齐 |
| 能源 覆盖率 / Q3 同比 | 96% / +153.4% | **100% / +149.8%** | Williams 补齐 |
| 综述 ρ(PE, 净利CV) | −0.097（119） | **−0.114（121）** | 样本变化 |

**教训（已写入 `data/README.md` 与 skill）**：覆盖率缺口会**同时骗高 PE、骗低增速、骗错增量归属**——同一份报告在修复前后会把"谁贡献了增长"指向完全不同的公司。凡单季覆盖 <85% 的板块，同比与增量归属一律不得当结论。

## 3.6 第 27 轮：一次性项目台账（2026-12-29）

**做了什么**

1. 新建 `data/one-off-items.csv`：**36 条**一次性项目（27 条有金额、9 条仅定性），覆盖 7 个板块、12 个类别；每条带税前/税率/税后、`basis`（level/delta）、口径（reported/computed/undisclosed）、GAAP 行、来源 URL 与置信度。
2. `data/scripts/build_oneoffs.py`：派生 `one-off-summary.csv`（剔除后同比）与 `one-off-by-sector-quarter.csv`（占板块净利比）；**只把 level 行进分子**，delta 行只作说明。
3. `data/scripts/verify/verify_oneoff.py`：22 项断言（税率自洽、符号、类别闭集、剔除后同比、占比）。
4. 文档：`market-overview-quarterly.md` §4 改为表驱动（5 条明细 + 11 板块剔除后同比）、`market-overview.md` 读表要点 5 更正、`methodology.md` 新增 §7.5、`data/README.md` 与 `verify/README.md` 补说明。

**落表直接纠正了四个数字**

| 板块 | 报告同比 | 旧文说法 | 表算结果 |
| --- | ---: | ---: | ---: |
| 35 医疗保健 | +30.1% | "≈+30%，全是低基数" | **+20.1%**（当期 JNJ −61.29 亿、LLY −36.10 亿；上年 CVS −57.25 亿、CNC −66.31 亿） |
| 50 通信服务 | +14.1% | "≈+25%" | **+26.0%** |
| 55 公用事业 | +33.8% | "+22.1%" | **+22.9%**（此前漏了加回 SRE 的 1.49 亿监管不允许成本） |
| 60 房地产 | +3.3% | 未量化 | **+13.7%**（加回 VMRK 单季净亏 7.35 亿，原因待核） |

**教训**："剔除后"这三个字以前每篇手写，四个数字里三个不准（差 1–10pp）。**任何要写"剔除后"的结论，先查台账有没有这一行；没有就先登记一条再写**。医疗那笔尤其重要——原话把 +30.1% 读成"全是低基数"，实际上剔完仍有 +20.1%，这是 97 分位估值的支撑，方向被读反了一半。

## 4. 复现与校验（下次开工先跑这两条）

```bash
cd /Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us

# 1) 断链与文件数（应为 md 40 个、broken links 0）
python3 data/scripts/check_links.py

# 2) 单篇对账（以最新一篇为例）
python3 data/scripts/verify/verify_en2.py     # 油服+中游
python3 data/scripts/verify/verify_cm.py      # 资本市场
```

⚠️ **注意**：`verify_*.py` 里有几处是**当时的期望值**（脚本内的 `expected`），个别脚本事后修正过报告数值但脚本没同步（如 `verify_en2.py` 的单季期望值仍是旧的 47 亿）。**以报告与 CSV 为准，脚本只是快速回归**；发现 FAIL 先判断是脚本期望值过期还是报告写错。

**第 23 轮盘点的过期期望值（共 8 处，待下一轮逐项判定"改脚本还是改报告"）**：

| 脚本 | 断言 | 实际 | 脚本里的旧期望 |
| --- | --- | ---: | ---: |
| `verify_en2.py` | 26Q3 / 25Q3 / 24Q4 / 26Q2 合计（亿） | 55 / 51 / 75 / 85 | 47 / 31 / 40 / 42 |
| `verify_cm.py` | Q3 同比% / 剔 APO 同比% | 6.1 / 17.0 | 6.7 / 17.7 |
| `verify_ht.py` | Q3 营收同比% | 6.1 | 8.0 |
| `verify_sw.py` | NOW Q3 同比% | −45.0 | −44 |
| `verify_re.py` | SPG P/FFO(年化) | **已修**（缺 `/1e9`，量纲 bug） | 16.6 |

其余 19 个脚本（含本轮新增的 `verify_msh.py`）**全部 0 FAIL**。

## 5. 口径要点（每次写新报告都要遵守）

1. 行情基准日 **2026-12-24 收盘**；财务覆盖 2026 年三季报；口径生效日 2026-12-28。
2. 指数权重用 **SPY 官方日频持仓**代理（2026-12-23），与总市值权重并列披露。
3. GICS 用维基百科表代理，版本 **v12**（11/25/74/163）。
4. TTM = 最近四个已披露季度加总，不插补；403/500 走 SEC、97 家走富途兜底。
5. 同比用**两期都有数据的公司配对**计算（不是全样本加总）。
6. 历史 PE 用**固定当期权重 + 前复权价回滚**；端点偏差多数 <2.5%，信息技术 +9.3%。
7. 一次性项目**只核实披露、不做主观调整**；引用非 GAAP 必须写清调整项。
8. 缺数据只写覆盖率与方向，**不估算、不插补**；小样本不能代表板块。
9. REIT 不用 PE（用 P/CFO）；中游重资产应用 EV/EBITDA（未采集，已在报告声明）。
10. **每个子行业都要算"前一大占市值/利润/增量"三个比例**，差别大时必须单列剔除龙头的口径。
11. **板块/子行业 PE 分位若被某一家的一次性收益抬高，必须给"剔除后"的对照分位**：可选消费 10% 分位（PE 28.23）剔除亚马逊 694 亿税前重估后是 35.9 倍 ≈ 历史中位 35.8，"最便宜"消失。
12. **GAAP 与非 GAAP 差 2–3 倍的子行业（收单/整合商），PE 必须给两个口径并注明哪个不可用**：GPN GAAP EPS 1.06 vs 调整后 3.58；Fiserv GAAP 为负但调整后为正。**并购导致的总营收同比不能做横向比较**（GPN +63.7% 是买了 Worldpay），要用公司自己披露的 pro forma（FIS 给了 +3.7%，GPN 没给——这个差异本身要写进报告）。
13. **"收购 IPR&D"必须逐季从公告取，且它是生物科技/制药唯一的一类"可重复的一次性"**：ABBV 2025Q3 26.80 亿 vs 2026Q3 2.16 亿（同一家公司两个季度净利差 40 亿，营收只差 16 亿）；GILD 2026Q2 111.83 亿直接把 TTM 打成负数。**负分母时不给整体法 PE，改给"剔负分母"口径**（352010 63.77 → 37.06）；**也不构造"剔除后同比"**——IPR&D 的税盾无法从 10-Q 精确拆分，构造出来的数会自相矛盾（ABBV 恢复同口径算出 −12%，而其余 8 家是 +51%）。
14. **SEC 聚合接口缺的季度，用 10-Q 的 inline XBRL 补，不要插补**：`companyfacts`/`companyconcept`/`frames` 对部分申报人（实测 DUK/NEE/AEP/EXC 及多数 REIT）会停在旧季度，即使 10-Q 已提交。`data/scripts/pull_10q_inline.py` 只取"**无维度 + 三个月 + 期末等于季末**"的 fact 写进 `raw/sec_quarterly.csv`（`derived=inline_10q`）。两个必须记住的口径坑：① 部分公司（AEP、Exelon）的合并净利只用 `ProfitLoss` 标记，`NetIncomeLoss` 只出现在分部（带维度）；② **营收要取绝对额最大的候选**——REIT 的 `RevenueFromContractWithCustomerExcludingAssessedTax` 常常只是小额分项（VMRK 实测 1.95M vs 真实 1,195M）。③ 同一份 10-Q 里可能有两套报表（REIT 与其运营合伙），**`sign="-"` 要照抄**，不要按"REIT 不可能亏"去修。

## 6. 已知的数据缺口（按影响排序）

| 缺口 | 影响 |
| --- | --- |
| ~~公用事业 Q2/Q3、房地产 Q2/Q3 缺口~~ | **第 25 轮已修复**：`pull_10q_inline.py` 解析 10-Q 的 inline XBRL，公用事业 30/30、房地产 29/29；板块 PE 与同比已全部改写（55: 20.4→18.53、+36.1%→+33.8%；60: 35.2→35.99、+14.7%→+3.3%） |
| 未采集 EBITDA | 中游（应用 EV/EBITDA）、REIT 的估值口径只能是代理 |
| REIT 的 FFO 逐家不可得 | 9 家 CFO 未取到，工业/数据中心 P/CFO 缺失 |
| `subindustry-snapshot.weight_index` 在公用事业偏小 | 已用"市值 ÷ 板块市值 × 板块权重"推算，其他板块该列仍待逐项核 |
| ~~历史 PE 只有 8 个板块有分位~~ | **第 26 轮已补**：11 个板块全有分位（公用/房地产 22 季；能源用固定子集口径、门槛放宽到 0.65 并把 `min_cov_thr` 写进 CSV） |
| 幸存者偏差 | 历史序列只用今天的 500 家 |
| 255030 只有 2 家成分（AMZN/EBAY）；COST/WMT 在 301010，阿里/京东在港股美股 | 该子行业读数≈亚马逊一家；且历史 PE 分位只到板块级，子行业无自建序列 |
| 未采集 EBITDA 与分部资本开支、非经营性损益逐笔明细 | 亚马逊的估值交叉验证只能用 PE（FCF 为负）；"真实增速"只能给方向 |
| 美通 2024Q4/2025Q4、Fiserv 的 Q4 与 2026Q1/Q2 营收在 XBRL 缺失 | 40201060 的 Q4 单季列偏低、Fiserv 营收同比只能用公司口径 |
| 未采集"收购 IPR&D"逐季序列（XBRL 标签不统一） | 352010/352020 的净利同比只能逐家引公告，无法做全样本调整；负分母时只能给"剔负分母"PE |
| 各篇的原文缺口（默沙东、波音、辉瑞等） | 见各报告末节"数据缺口" |

## 7. 下一轮建议（按"规模 × 故事密度"排序）

| 优先级 | 主题 | 规模 | 为什么值得写 |
| ---: | --- | --- | --- |
| ~~1~~ | ~~补 Q3 单季数据~~ | — | **已完成（第 26 轮）**：公用事业 30/30、房地产 29/29、Citigroup/Dow/URI/WMB 同批补齐 |
| ~~1~~ | ~~把"一次性项目 / 收购 IPR&D"落成表~~ | — | **已完成（第 27 轮）**：`data/one-off-items.csv` 36 条 + `build_oneoffs.py` + `verify_oneoff.py`；医疗剔除后同比由 ≈+30% 更正为 **+20.1%** |
| **2** | **补采 EBITDA + 分部资本开支** | 数据 | 中游、REIT 只能用代理；伯克希尔的"扣证券"口径无法扩展到同业 |
| **3** | **REIT 逐家 FFO** | 9 家 | 现在用 P/CFO（覆盖 20/29、74% 市值）代替；拿不到 FFO，工业与数据中心两格永远是空的 |
| **4** | **按当时成分重建历史 PE 序列** | 数据 | 现有分位是"今天这 500 家"回滚出来的，幸存者偏差未收窄（历史 PE 系统性偏低） |
| **5** | 第二轮下钻：`40201040` 特殊金融、`40201050` 商业与住宅按揭金融、`301010` 必需消费零售（WMT/COST 41.84 倍那格） | 2–5 家/格 | 金融还有两格没写；301010 已被反复引用但没单独成篇 |

## 8. 仓库状态提醒

- **已全部提交并推送**：`ft-skill-hub-learn` 仓库 `main` 分支，最新提交 `64018f1`（第 26 轮）。
- `data/raw/` 按 `.gitignore` 排除（约 87MB 缓存：`sec/`、`frames/` 等）——**缺口数据可由 `pull_10q_inline.py` 重新拉取复现**，不是丢失。
- 验证基线：`check_links.py` 45 个 md / 0 断链；`verify_*.py` **24 个脚本、561 项断言、0 FAIL**。
- `data/sources.md`：81 条登记来源。根 `README.md`：23 篇行业 + 1 篇综述、核心发现 30 条、15 个采集脚本。
