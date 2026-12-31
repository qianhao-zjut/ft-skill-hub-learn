# verify/ —— 逐篇对账脚本

每个脚本对应一篇行业深度报告，把报告里的关键数字用 `data/` 下的 CSV 重算一遍，用 `OK / FAIL` 逐项打印。

用法：

```bash
cd /Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us
python3 data/scripts/verify/verify_hw.py   # 452020 技术硬件
```

| 脚本 | 对应报告 |
| --- | --- |
| `verify_cs.py` / `verify_final.py` | 早期整体校验（板块快照、单季、覆盖率） |
| `verify_hc.py` | 351020 医疗服务 |
| `verify_sw.py` | 451030 软件 |
| `verify_hw.py` | 452020 技术硬件 |
| `verify_ind.py` / `verify_ind2.py` | 201010 航空航天与国防 |
| `verify_en.py` | 101020 石油天然气 |
| `verify_en2.py` | 101010 油服 + 中游储运 |
| `verify_st.py` | 302010 饮料 |
| `verify_mt.py` | 151040 金属与采矿 |
| `verify_re.py` | 601020 零售 REIT |
| `verify_ut.py` | 551010 电力公用事业 |
| `verify_ins.py` | 403010 保险 |
| `verify_ph.py` | 352020 制药 |
| `verify_cd.py` | 251020 汽车 |
| `verify_hd.py` | 252010 家庭耐用品 |
| `verify_ht.py` | 253010 酒店邮轮 |
| `verify_cm.py` | 402030 资本市场 |
| `verify_br.py` | 255030 综合零售 |
| `verify_tp.py` | 40201060 交易与支付处理 |
| `verify_bio.py` | 352010 生物科技 |
| `verify_msh.py` | 40201030 多行业控股（伯克希尔） |
| `verify_synth.py` | 跨板块综述「现金流确定性」 |
| `verify_ttm.py` | **第 36/42 轮专项**：TTM 来源构成 486/5/9（R42 JBL/FDS 归位 `sec_4q`）、5 家 16 周财季区间链重拼 + 486 家 TTM 原始区间与加总精确一致、9 家 unavailable 剔除与覆盖分子一致、SYY CIK 96021 |
| `verify_quarter_labels.py` | **第 42 轮季度标签治理专项**：`sec_quarterly` 标准标签唯一性/原生 frame 一致性/`UNMAPPED` 间隙保留、JBL 8 季连续序列修复、COST/AZO 真实 16 周差分入 Q3 格点、MU 最新 TTM 1,269.40 亿与 25Q3 去重、11 家 TTM 修正精确值、486 家 `sec_4q` 区间连续护栏与加总复算、全部子行业 `ni_yoy_q3` 配对精算、历史 PE 分位冻结锚与报告正文一致性（FAIL 退出码 1） |
| `verify_reit_ffo.py` | **第 37 轮专项**：REIT 真 FFO 26/29 覆盖（94.75% 市值）、双路径互验与护栏、纯 Nareit/回退 basis、P/FFO 22.01、零售真 P/FFO 15.32（硬断言 FAIL 退出码 1） |
| `verify_med_eq.py` | **第 37 轮专项**：351010 设备 16 家/耗材 3 家 PE、8 季序列、MDT MiniMed 19.83 亿与 ISRG 4.50 亿诉讼原文常量调整、ABT Exact Sciences 拖累（硬断言 FAIL 退出码 1） |
| `verify_midstream_ev.py` | **第 38 轮专项**：中游 5/5 Adj 与 GAAP EBITDA 覆盖、NCI 匹配 EV 口径、三路径 Adj EBITDA 互验全 0、整体 EV/Adj EBITDA 12.95、WMB 3.80x/KMI LTM 交叉锚、非中游 D&A 175 家零外溢（硬断言 FAIL 退出码 1） |
| `verify_oilfield_ev.py` | **第 43 轮专项**：油服 3 家 2026-09-30 净债务/NCI 恒等式与全 `incl_nci` 配对、整体 EV/Adj EBITDA 10.17（HAL 7.78/SLB 10.01/BKR 12.27）、三路径 Adj EBITDA 互验与百万原值断言、SLB 官方净债 92.49 亿与短投敏感性（9.89x）及 Adj−base 9.13 亿、BKR Chart 对价/总债 +200.05%/Note 2 备考 TTM 306.81 亿营收与 16.59x 备考 PE、HAL Q4'25/Q2'26 原文件零 EBITDA 字样与 10-K 重建 41.13 亿、中游 `company-ev.csv` 5 行零外溢、正文整行表格断言（107 项硬断言，FAIL 退出码 1） |
| `verify_elec_201040.py` | **第 44 轮专项**：201040 8 家与快照 PE/同比一致、正文代表公司表 8 行与 8 季序列表逐格数值对账、GEV 正常化净利 31.37–33.14 亿/PE 64.99–68.66（宽口径税 71.46–75.92）与板块正常化 PE 43.12–43.60 独立重算、利润占比 20.00%–20.89%、ROK 基期坑不在 TTM 而 GEV 一次性在 TTM 的时间窗断言、剔 BE 五家 PE 33.40、ETN 前瞻 Adj PE 24.30–24.47、GEV 分部与收购行离线复解析、云厂 capex 原值交叉及主表/台账零外溢（140 项硬断言，FAIL 退出码 1） |
| `verify_mach_201060.py` | **第 45 轮专项**：201060 19 家 `mach-201060.csv` sha256 与恒等式自洽、与快照 PE/同比配对一致、正常化 PE 与闭集同比公式独立重算（整体 26.06–26.21 / 16.89%～21.16% 附近闭集界）、CAT/CMI/IR/SWK/DE 原始 8-K/10-K 行离线复解析、DE 分部关税同比与养老金指引调整、PCAR/DOV 历史单点 10-Q/10-K 原文复核、正文表 A/B/子集/8 季序列逐格对账、主表与 elec/oilfield 专表零外溢、sources 第十七节 URL 登记（705 项硬断言，FAIL 退出码 1） |
| `verify_it_services.py` | **第 39 轮专项**：451020 七家 TTM/PE 分层（R42 后整体 19.70、咨询 18.96/剔 IBM 14.25、互联网 27.54；ACN TTM 滚入 11/30 季 85.95 亿但 FY26 年报锚断言保留）、三口径调整同比（39.28%→15.05%→EBT +5.51%）、8 季序列逐季比对、ACN 差分与正常化 PE、A 股申万 IT服务Ⅱ 外部对账（硬断言 FAIL 退出码 1） |
| `verify_elec_452030.py` | **第 41 轮专项**：`452030` 11 家整体 PE 29.66 与子行业 PE（37.23/24.99/23.55/21.36）同快照一致，快照配对同比与仓库 `company-quarterly` 严格同源，JBL XBRL 原始区间证明 1.46 亿属 `2025-09-01~11-30`（FY26 Q1）而非上年 Q4、KEYS 10-K 差分补 Q4 营收（补后仪器营收同比 +18.56%、EMS 净利同比 +44.54%），ROP Indicor 10.587 亿收益正常化 PE 25.53–26.62（全组 30.88–30.99），COHR 核心 OI +124.37%/普通股可享 +99.45% 四层口径，KEYS 9.72% 低税率敏感性 PE 38.91，8 季 10 家/9 家净利序列与 A 股申万元件/消费电子/其他电子对照（151 项硬断言 FAIL 退出码 1） |
| `verify_dc_reits.py` | **第 40 轮专项**：60108050（EQIX/DLR）真 P/FFO 与 `reit-ffo` 交叉一致（合并 28.08）、DLR 扣 1.879 亿 net promote 的正常化 P/AFFO（合并 25.52）与 Core FFO(ex-promote)、扣 SBC 敏感性（合并 28.10）、统一 2026-09-30 EV/Adj EBITDA（合并 24.52）、8 季序列与股息率（硬断言 FAIL 退出码 1） |
| `verify_def14a.py` | **第 35 轮专项**：`sec_quarterly` 表单 100% 白名单（0 行 DEF 14A）、100 行主文档补缺、SCHW/MDT/ED/ANET/F/XOM/LITE/BKNG 关键值、能源分位 24 季门槛 0.65 |

## 重要提醒

脚本里的 `expected` 是**写报告当时的期望值**。后续若修正过报告数值而没有同步脚本，脚本会报 FAIL——**先判断是脚本期望值过期，还是报告真的写错**。第 35 轮 DEF 14A 清理与主文档补缺后、以及第 36 轮 TTM 口径加固（跨洞 TTM 区间链重拼或置空，PE 分子分母统一限 TTM 覆盖样本）后，全量 `verify_*.py` 的期望值已按新 CSV 统一刷新（属正常数据口径修正，非报告笔误）；同时 26 个 verify 脚本内的整体法自算 PE 分子统一改为 `g[g.net_income_ttm.notna()].mcap.sum()`。

## `verify_oneoff.py`（第 27 轮新增）

一次性项目台账对账：49 行 / 类别闭集 / 来源齐全 / `computed` 行的税后与「税前 ×(1−税率)」自洽 /
减值与诉讼类符号为负 / 剔除后同比（医疗 **19.8**（第 35 轮前 20.1）、金融 −1.0、通信 26.0、公用 22.9、房地产 13.7）/
占板块净利比（通信 2026Q2 **73.3**%、医疗 2025Q3 **−26.4**%）。
