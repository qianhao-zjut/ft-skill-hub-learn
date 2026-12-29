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

## 重要提醒

脚本里的 `expected` 是**写报告当时的期望值**。后续若修正过报告数值而没有同步脚本，脚本会报 FAIL——**先判断是脚本期望值过期，还是报告真的写错**。

已知过期的例子：`verify_en2.py` 里八家单季净利的期望值仍是早期的错误值（47/31/40/42），报告的现值（55/51/75/85）才是对的。

## `verify_oneoff.py`（第 27 轮新增）

一次性项目台账对账：36 行 / 类别闭集 / 来源齐全 / `computed` 行的税后与「税前 ×(1−税率)」自洽 /
减值与诉讼类符号为负 / 剔除后同比（医疗 20.1、金融 −1.0、通信 26.0、公用 22.9、房地产 13.7）/
占板块净利比（通信 2026Q2 73.6%、医疗 2025Q3 −26.3%）。共 22 项。
