# A-Share Volume-Price Factor Backtest Framework (Ret20 / Vol20 / STR)
### A股经典量价选股三因子工业级截面回测、实盘交易约束建模与多维绩效归因

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Data](https://img.shields.io/badge/Market-China%20A--Shares%20(SH%2FSZ)-E6211A)
![Sample](https://img.shields.io/badge/Backtest%20Period-2014.01--2026.09%20(153%20Months)-005BAC)
![Engine](https://img.shields.io/badge/Vectorized-NumPy%20%7C%20Pandas%20%7C%20PyArrow-F37021)
![License](https://img.shields.io/badge/License-MIT-green)

本项目构建了一套**严格无未来函数、贴合 A 股真实微观交易制度**的月频横截面多因子回测与绩效评价框架，完整复现并深度检验了三大经典量价选股因子——**短期反转因子（`Ret20`）**、**特质波动率因子（`Vol20`）**与**换手率稳定性因子（`STR`）**在 2014 年 1 月至 2026 年 9 月（共 **153 个持仓月**，覆盖逾 5,000 只沪深 A 股）上的实证表现。

---

## 核心亮点 (Key Features)

- **21GB+ 日频行情流式瘦身与向量化面板构建**：采用 `PyArrow` 64MB 分块流式扫描千万行级万得（Wind）落地 CSV，高压缩转存为 Snappy Parquet；将全市场日频量价与状态映射为 `(交易日数 × 股票数)` 稠密二维 `NumPy` 矩阵，避免按股票循环，30 秒内完成 64 万行 × 30 列月度面板构建。
- **零未来函数的时间轴隔离**：严格区分月末观测日 $T$ 收盘已知信息与下月首日开盘成交价格，采用**下月首日复权开盘价至下月月末复权收盘价（`ret_next_oc`）**核算真实持有收益。
- **A 股历史真实微观交易约束建模**：
  - **动态股票池准入**：逐月动态剔除上市未满 60 个交易日次新股、ST/\*ST 股、当月停牌或非正常交易过半股票，以及北交所/B股。
  - **分板块历史涨跌幅改革适配**：精准还原科创板（`688/689` 始终 20%）、创业板（`300/301/302` 自 **2020-08-24** 注册制起由 10% 切换为 20%）与主板（10%）的历史真实涨跌停阈值。
  - **买不进剔除 & 卖不出被动留仓**：下月首日开盘涨停或停牌股票禁止建仓；上月持仓股若在本月末换仓日收盘跌停，模拟实盘无法平仓而被动留存至下月组合。
- **标准化截面预处理与多维归因体系**：集成 `3MAD`（正态一致性修正系数 $1.4826$）缩尾去极值、对数流通市值 OLS 回归残差中性化、十分组单调性检验、多头/空头超额收益拆解、20/40/60 日参数敏感性检验、分年度牛熊周期拆解及因子截面相关性分析。

---

## 因子定义与金融学逻辑

在每月最后一个交易日 $T$ 回看过去 20 个交易日 $[T-19, T]$（要求窗口内正常交易日 $> 10$ 天，停牌日置 `NaN` 不参与统计）：

| 因子简称 | 面板字段 | 数学定义（窗口内正常交易日） | 因子方向 | 金融行为学逻辑 |
| :---: | :---: | :---: | :---: | --- |
| **Ret20** | `ret20` | $\operatorname{mean}(r_{i, d})$ | 负向（越小越优） | **短期反转效应**：A 股个人投资者交易占比高，短期急涨往往伴随过度反应，次月存在显著均值回复。 |
| **Vol20** | `vol20` | $\operatorname{std}(r_{i, d},\ \text{ddof}=1)$ | 负向（越小越优） | **特质波动率异象**：高波动股票具有类似“彩票型股票”的右偏博弈特征，投机溢价导致预期收益显著偏低。 |
| **STR** | `str20_turn` | $\operatorname{std}(\text{Turn}_{i, d},\ \text{ddof}=1)$ | 负向（越小越优） | **换手率稳定性（量稳选股）**：换手率剧烈波动反映注意力驱动的过热炒作与筹码分歧；成交量平稳的个股机构持仓更稳、后续超额收益显著更强。 |

---

## 核心实证结果汇总（2014.01 – 2026.09，共 153 个月）

### 1. 三因子多空组合绩效与研报基准对账（`G1 - G10` 月度等权再平衡）

| 评价指标 | Ret20（复现） | Ret20（基准） | Vol20（复现） | Vol20（基准） | **STR（复现）** | **STR（基准）** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **期末多空净值 ($NAV$)** | 10.82 | - | 4.97 | - | **43.43** | - |
| **年化收益率 (`AnnRet`)** | 20.53% | 21.61% | 13.41% | 12.86% | **34.42%** | 34.51% |
| **年化波动率 (`AnnVol`)** | 22.95% | 22.96% | 24.41% | 24.45% | **18.42%** | 18.47% |
| **信息比率 (`IR`)** | 0.89 | 0.94 | 0.55 | 0.53 | **1.87** | 1.87 |
| **月度胜率 (`WinRate`)** | 64.05% (98/153) | 64.05% | 60.78% (93/153) | 61.44% | **73.20% (112/153)** | 73.20% |
| **最大回撤 (`MaxDD`)** | 37.45% | 37.73% | 33.55% | 34.87% | **20.51%** | 21.22% |
| **IC 均值 (`Pearson`)** | -0.046 | -0.048 | -0.042 | -0.038 | **-0.063** | -0.063 |
| **年化 ICIR** | -1.14 | -1.16 | -0.95 | -0.86 | **-1.72** | -1.71 |
| **RankIC 均值 (`Spearman`)** | -0.067 | -0.065 | -0.090 | -0.090 | **-0.108** | -0.109 |
| **年化 RankICIR** | -1.63 | -1.54 | -1.88 | -1.84 | **-2.84** | -2.83 |

### 2. 多头超额 vs 空头超额收益拆解（相对于十组等权市场基准）

| 因子 | 多头端（G1）年化超额 | 多头端 IR | 多头端月胜率 | 空头端（G10）年化超额 | 空头端 IR | 实证结论 |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Ret20** | 2.58% | 0.25 | 47.06% | 18.49% | 1.22 | 收益主要来自空头端（规避短期暴涨股） |
| **Vol20** | 0.75% | 0.07 | 54.90% | 13.90% | 0.93 | 典型负向排雷因子，空头区分度远大于多头 |
| **STR** | **12.56%** | **1.42** | **67.32%** | **20.31%** | **1.79** | **多空双翼齐飞**：纯做多端亦具备极强独立 Alpha |

### 3. 中性化后三因子截面相关性矩阵（153 个月均值）

| 因子 | Ret20 | Vol20 | STR |
| :---: | :---: | :---: | :---: |
| **Ret20** | 1.0000 | 0.3282 | 0.2646 |
| **Vol20** | 0.3282 | 1.0000 | 0.6925 |
| **STR** | 0.2646 | 0.6925 | 1.0000 |

---

## 可视化回测结果画廊 (Backtest Visuals)

### 1. 三因子多空净值横向对比与回看窗口（20D / 40D / 60D）参数敏感性
![三大因子多空净值对比与参数敏感性](output/charts/factors_ls_and_sensitivity.png)

### 2. 十分组年化收益率单调性对比与月度累计 RankIC 走势
![十分组单调性与累计RankIC走势](output/charts/factors_monotonicity_and_ic.png)

### 3. 各因子十分组净值曲线与多空对冲净值（左轴 G1–G10，右轴 G1–G10 多空）

#### (1) `STR`（20日换手率标准差）—— 期末多空净值 43.43 倍，IR = 1.87
![STR十分组净值图](output/charts/STR_10group_nav.png)

#### (2) `Ret20`（20日收益率均值）—— 期末多空净值 10.82 倍，IR = 0.89
![Ret20十分组净值图](output/charts/Ret20_10group_nav.png)

#### (3) `Vol20`（20日收益率标准差）—— 期末多空净值 4.97 倍，IR = 0.55
![Vol20十分组净值图](output/charts/Vol20_10group_nav.png)

---

## 系统流水线架构与时间轴设计

```mermaid
flowchart LR
    A["万得原始 CSV (~21GB)"] -->|"① extract_data.py"| B["Snappy Parquet (~1.38GB)"]
    B -->|"② prepare_monthly_panel.py"| C["月度面板 (64万行 × 30列)"]
    C -->|"③ backtest_engine.py"| D["3MAD去极值 + 市值中性化 + 涨跌停修正"]
    D -->|"④ run_all_and_plot.py"| E["output/ 300DPI图表 + 净值CSV + 指标JSON"]
```

**无未来函数调仓时间轴**：
- **$T$ 日收盘后（月末观测日 `factor_dt`）**：筛选 `in_univ` 股票池 $\rightarrow$ 基于 $[T-19, T]$ 计算原始因子 $\rightarrow$ 截面 `3MAD` 去极值与 $\ln(\text{流通市值})$ OLS 中性化 $\rightarrow$ 升序切分 `G1 ~ G10` $\rightarrow$ 标记当月末收盘跌停无法卖出的上月持仓股。
- **$T+1$ 日开盘（下月首个交易日 `hold_start_dt`）**：按复权开盘价建仓，剔除开盘一字涨停或停牌无法买入的标的，合并上月跌停被动留存标的。
- **下月月末收盘（`hold_end_dt`）**：按 `ret_next_oc` 等权结算各组月度收益率、多空收益及截面 `IC / RankIC`。

---

## 仓库目录结构

```text
ashare-volume-price-factor-backtest/
├─ config.py                     # 统一路径与环境变量配置中心 (RAW_DIR / DATA_DIR / OUT_DIR)
├─ run_pipeline.py               # 一键智能流水线入口 (支持断点跳过、指定阶段重跑)
├─ run.bat                       # Windows 一键运行脚本
├─ extract_data.py               # 阶段①：PyArrow 分块流式抽取万得 CSV -> Parquet
├─ prepare_monthly_panel.py      # 阶段②：二维矩阵向量化构建月度因子与收益面板
├─ backtest_engine.py            # 阶段③：截面预处理、十分组回测、涨跌停留仓与指标引擎
├─ run_all_and_plot.py           # 阶段④：三因子批量回测、参数敏感性、相关性与图表绘制
├─ requirements.txt              # Python 依赖声明
├─ 因子复现全流程详解.md          # 深度技术文档：完整算法逻辑与单月微缩推演示例
├─ 指标计算公式.md                # 数学参考手册：9 大核心绩效与 IC 类指标严格定义与验算
├─ PROJECT_EXPERIENCE.md         # 项目经历档案（中英文简历要点、作品概述与面试卡片）
├─ data/
│  ├─ README.md                  # 原始万得表结构要求与本地 Parquet 生成指南
│  └─ sample_pool_20131231.csv   # 首期（2013-12-31）股票池筛选与剔除原因核对样例
└─ output/
   ├─ charts/                    # 300 DPI 高清复现图表 (.png)
   ├─ *_10group_nav.csv          # 各因子 G1~G10、多空、多空超额月度累计净值序列
   ├─ *_yearly.csv               # 2014–2026 分年度收益、波动、IR、胜率与最大回撤
   ├─ parameter_sensitivity.csv  # 20D / 40D / 60D 回看窗口敏感性测试结果
   ├─ factor_cross_corr.csv      # 中性化后三因子截面相关性矩阵
   └─ summary_metrics.json       # 全量复现指标 vs 研报目标对账 JSON
```

---

## 快速开始 (Quick Start)

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置原始行情数据路径

编辑 [`config.py`](config.py) 中的 `RAW_DIR`（或通过环境变量 `ASHARE_RAW_DIR` 指定万得日频 CSV 目录，详见 [`data/README.md`](data/README.md)）：

```bash
# Windows PowerShell 示例
$env:ASHARE_RAW_DIR = "E:\量化\A股日频数据\A股日频数据"
```

### 3. 运行流水线

```bash
# 全量运行（首次无本地 Parquet 时：CSV 流式抽取 -> 月度面板 -> 回测与出图）
python run_pipeline.py --full

# 智能增量运行（data/ 下已有中间面板时自动跳过前两步，约 40 秒完成全部回测与绘图）
python run_pipeline.py

# 修改因子面板逻辑后，从阶段②开始重跑
python run_pipeline.py --from panel

# 仅查看执行计划（Dry Run）
python run_pipeline.py --dry-run
```

---

## 如何扩展自定义因子

1. 在 [`prepare_monthly_panel.py`](prepare_monthly_panel.py) 中利用二维日频矩阵向量化计算新因子，将列名写入 `df_m`。
2. 在 [`run_all_and_plot.py`](run_all_and_plot.py) 的 `factor_defs` 与 `palette` 中注册新因子名称与面板列名。
3. （可选）如需对标外部研报基准，在 [`backtest_engine.py`](backtest_engine.py) 的 `PPT_TARGETS` 中补充目标指标字典。
4. 执行 `python run_pipeline.py --from panel` 一键生成全套十分组净值图、IC 曲线与汇总表。

---

## 延伸技术文档

- [**因子复现全流程详解**](因子复现全流程详解.md)：四个阶段数据流、二维矩阵加速细节、涨跌停处理边界以及 2024 年 1 月截面单步微缩推演。
- [**指标计算公式与手动验算**](指标计算公式.md)：年化收益、波动率、IR、最大回撤、IC / RankIC / 年化 ICIR 的严格数学公式与 STR 因子手算核验。
- [**Project Experience（项目经历档案）**](PROJECT_EXPERIENCE.md)：项目结构化简介、中英文简历描述要点与核心量化成果提炼。

---

## License

Released under the [MIT License](LICENSE).
