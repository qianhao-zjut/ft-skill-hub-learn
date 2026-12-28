# 研究进度（STATUS）

> 更新：2026-12-28（第 19 轮结束）。这份文件是**交接用的唯一状态源**，下次继续研究先读它，再读 `sectors/README.md` 的待办列表。

## 1. 当前状态一句话

**11 个板块全景 + 单季走势 + 7 年估值分位已完成；行业深度报告 19 篇，覆盖 11/11 个板块；数据管线 13 个采集构建脚本、11 张衍生表（含已弃用的 reit-ffo.csv）、19 个逐篇对账脚本；40 个 md 文件零断链。**

## 2. 已交付的 19 篇深度报告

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

## 3. 数据与脚本

| 类别 | 位置 | 数量 |
| --- | --- | ---: |
| 原始数据 | `data/raw/`（含 `sec/`、`frames/`、`dei/`、`cfo/` 等缓存） | 7 类 |
| 衍生表 | `data/`（`company-panel`、`sector-snapshot`、`sector-quarterly`、`company-quarterly`、`subindustry-snapshot`、`sector-contribution`、`sector-pe-history`、`sector-pe-percentile`、`reit-valuation`、`utilities-quarterly`） | 10 张 |
| 采集与构建脚本 | `data/scripts/*.py` | 13 个 |
| **逐篇对账脚本** | `data/scripts/verify/*.py` | 19 个（每个对应一篇报告） |
| **断链检查** | `data/scripts/check_links.py` | 1 个 |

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

## 6. 已知的数据缺口（按影响排序）

| 缺口 | 影响 |
| --- | --- |
| 公用事业 2026Q2 15/30、Q3 10/30；房地产 9/29 | 板块增速只能用 2026Q1 全覆盖的 +23.7% |
| 未采集 EBITDA | 中游（应用 EV/EBITDA）、REIT 的估值口径只能是代理 |
| REIT 的 FFO 逐家不可得 | 9 家 CFO 未取到，工业/数据中心 P/CFO 缺失 |
| `subindustry-snapshot.weight_index` 在公用事业偏小 | 已用"市值 ÷ 板块市值 × 板块权重"推算，其他板块该列仍待逐项核 |
| 历史 PE 只有 8 个板块有分位 | 能源、公用事业、房地产无分位 |
| 幸存者偏差 | 历史序列只用今天的 500 家 |
| 各篇的原文缺口（默沙东、波音、辉瑞等） | 见各报告末节"数据缺口" |

## 7. 下一轮建议（按"规模 × 故事密度"排序）

| 优先级 | 主题 | 规模 | 为什么值得写 |
| ---: | --- | --- | --- |
| **1** | **255030 Broadline Retail（AMZN + COST，2 家 3.01 万亿美元、PE 21.98）** | 占可选消费约 44% | 全市场最大的未覆盖子行业；**两种零售模式（电商+云 vs 会员制）**，且亚马逊的利润几乎全来自 AWS，零售本身薄利 |
| **2** | **402020 交易与支付处理服务 Transaction & Payment Processing（9 家、1.62 万亿、PE 35.68）** | 金融板块最贵 | V/MA 的"收过路费"vs PayPal 的增长焦虑；是"现金流确定性"范式的第五个样本 |
| **3** | **352010 生物科技（9 家、1.42 万亿、PE 63.77）** | 医疗第二贵 | 与制药形成对照：**并购驱动的管线估值**，PE 几乎无意义 |
| **4** | **Multi-Sector Holdings（1 家 = 伯克希尔，1.25 万亿、PE 16.20，GICS 代码本仓库未登记，写报告前先核）** | 单家公司 | 一家公司 = 一个板块的会计难题；投资收益 vs 经营利润 |
| **5** | **跨板块综述：「现金流确定性」定价范式** | 综合 | 已在保险/金融/消费/能源四次验证，含 REIT 与科技硬件的反例；**这是 19 篇里最有复用价值的一条主线** |

## 8. 仓库状态提醒

- 工作目录 `gics-us/` 下**全部内容尚未 git 提交**（`git status` 显示未跟踪）。若要提交，注意 `data/raw/` 有约 87MB 缓存（`sec/`、`frames/` 等），**应先加 `.gitignore` 排除缓存再提交**。
- `data/sources.md`：56 条带链接来源 + 15 条接口/本地记录。
- 根 `README.md`：19 篇、核心发现 25 条、10 张主表、13 个脚本、14 个坑。
