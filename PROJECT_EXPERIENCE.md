# Project Experience — 项目经历档案

> 本文档整理了本项目的标准化项目名称、项目简介、核心技术亮点、实证成果以及可直接用于**中文简历 / 英文 CV / 个人作品集主页**的描述模板。

---

## 一、基础卡片信息 (Portfolio Metadata)

- **项目名称（中文）**：A股经典量价选股三因子（Ret20 / Vol20 / STR）工业级截面回测与绩效归因框架
- **Project Title (English)**：Cross-Sectional Backtesting & Attribution Framework for A-Share Volume-Price Alpha Factors (Ret20 / Vol20 / STR)
- **建议 GitHub 仓库名 (Repo Slug)**：`ashare-volume-price-factor-backtest`
- **GitHub 仓库简介 (About Description)**：`A股量价选股三因子（Ret20 / Vol20 / STR）工业级截面回测框架：基于21GB日频行情的流式ETL、无未来函数月度调仓、涨跌停可交易性修正与多维绩效归因（2014–2026）`
- **建议 GitHub Topics 标签**：`quantitative-finance` `factor-investing` `backtesting` `china-a-shares` `alpha-factors` `pandas` `pyarrow` `numpy`
- **作品链接 (GitHub URL)**：https://github.com/Luna-Zhong/ashare-volume-price-factor-backtest
- **技术栈 (Tech Stack)**：`Python` · `NumPy` · `Pandas` · `PyArrow` · `Parquet` · `Matplotlib` · `OLS Cross-Sectional Regression`
- **回测样本覆盖**：2014.01 – 2026.09（共 153 个持仓月，覆盖全市场 5,000+ 只沪深 A 股）

---

## 二、项目一句话概述与背景描述

### 1. 一句话简介（适合作品集列表 / 个人主页卡片）
从零搭建面向全市场 5,000+ 只沪深 A 股的月频横截面因子研究流水线，打通 21GB 万得原始日频数据流式 ETL、向量化面板合成、实盘涨跌停与制度改革约束建模及九维绩效评价，高精度复现经典量价选股三因子（`Ret20`、`Vol20`、`STR`），其中 `STR` 量稳因子实现 **34.42%** 年化多空收益与 **1.87** 信息比率。

### 2. 项目详细描述（适合项目文档 / 作品集详情页）
针对量化选股研究中常见的“大体量日频数据读取慢”、“收盘价成交隐含未来函数”以及“忽略 A 股涨跌停与板块制度变迁导致回测虚高”三大痛点，本项目严格遵循机构级量化选股因子开发规范，独立设计并实现了四阶段模块化回测工程（`extract_data` $\rightarrow$ `prepare_monthly_panel` $\rightarrow$ `backtest_engine` $\rightarrow$ `run_all_and_plot`）。框架不仅在 153 个持仓月（2014–2026）上将 `Ret20`（短期反转）、`Vol20`（特质波动率）、`STR`（换手率稳定性）三大因子的复现误差控制在极小范围内，还进一步完成了多空超额收益来源拆解、20/40/60 日窗口参数敏感性检验、分年度周期归因与截面相关性分析，验证了 `STR` 因子在多头端（年化超额 12.56%，IR 1.42）与空头端（年化超额 20.31%，IR 1.79）兼具稳健 Alpha 的优越特性。

---

## 三、中文简历版 Project Experience（可直接复制）

> **A股量价选股因子截面回测与多维归因系统（Ret20 / Vol20 / STR）** | 独立开发  
> **技术栈**：Python, NumPy, Pandas, PyArrow, Matplotlib | **作品链接**：https://github.com/Luna-Zhong/ashare-volume-price-factor-backtest
> - **大数据流式 ETL 与向量化加速**：基于 `PyArrow` 64MB 分块流式处理 21GB+ 万得全历史日频行情并压缩为 1.38GB Parquet；将千万行级日频表映射为 `(交易日 × 股票)` 二维稠密 `NumPy` 矩阵向量化计算滚动窗口因子，30 秒内生成 64 万行月度研究面板。
> - **无未来函数与 A 股微观交易约束建模**：严格隔离月末 $T$ 日收盘因子观测与次月首日开盘建仓（Open-to-Close 复权收益）；构建动态股票池（剔除上市未满 60 日次新股、ST 股及停牌过半股），精准适配科创板及 2020 年 8 月创业板注册制 20% 涨跌幅改革，实现“开盘涨停/停牌禁买、月末跌停被动留仓”的实盘可交易修正。
> - **截面因子纯化与多维稳健性检验**：逐月执行 `3MAD` 缩尾去极值与对数流通市值 OLS 回归残差中性化，输出十分组净值、单调性、多空超额拆解、分年度表现、20/40/60 日参数敏感性及截面相关性矩阵。
> - **核心实证成果**：在 2014.01–2026.09（153 个月）全样本回测中高精度复现研报基准；其中换手率稳定性因子 `STR` 表现最优，多空年化收益达 **34.42%**（期末净值 **43.43** 倍）、信息比率 **IR 1.87**、月胜率 **73.20%**、年化 **RankICIR -2.84**，且纯多头端相对市场等权基准仍具 **12.56%** 年化超额收益（IR **1.42**）。

---

## 四、English Resume / CV Version（可直接复制）

> **Cross-Sectional Alpha Factor Backtesting & Attribution Framework for China A-Shares**  
> *Tech Stack: Python, NumPy, Pandas, PyArrow, Matplotlib* | *GitHub: https://github.com/Luna-Zhong/ashare-volume-price-factor-backtest*
> - **High-Throughput Financial Data Pipeline**: Engineered a streaming ETL pipeline using `PyArrow` (64MB chunking) to compress 21GB+ raw Wind daily market CSVs into 1.38GB Snappy Parquet files; vectorized rolling factor calculations over dense 2D `NumPy` `(days × stocks)` matrices, building a 640K-row monthly panel across 5,000+ A-shares in under 30 seconds.
> - **Zero Look-Ahead Microstructure Simulation**: Enforced strict Next-Month Open-to-Close (`ret_next_oc`) execution with dynamic universe filtering (excluding recent IPOs `< 60` trading days, ST stocks, and illiquid/suspended names); modeled historical board-specific price limits (10% Main Board, 20% STAR Market, and ChiNext's August 2020 registration-based 10%-to-20% reform), incorporating limit-up buy blocks and month-end limit-down position carry-overs.
> - **Cross-Sectional Factor Purification & Attribution**: Implemented monthly `3MAD` winsorization and log-float-market-cap OLS residual neutralization across `Ret20` (short-term reversal), `Vol20` (return volatility), and `STR` (turnover stability), conducting 10-decile monotonicity tests, long/short excess decomposition, 20D/40D/60D lookback sensitivity checks, and cross-sectional correlation analysis.
> - **Empirical Results (2014.01–2026.09, 153 Months)**: Closely replicated institutional benchmark metrics; demonstrated that `STR` significantly outperforms traditional price factors with a **34.42%** annualized long-short return (**43.43x** cumulative NAV), **1.87** Information Ratio, **73.20%** monthly win rate, **-2.84** annualized RankICIR, and **12.56%** annualized long-only excess return (IR **1.42**).

---

## 五、面试高频技术追问速查 (Interview Q&A)

1. **Q：为什么持仓收益要用 `ret_next_oc`（下月首日开盘到月末收盘），而不是传统的本月末收盘到下月末收盘（`ret_next_cc`）？**
   - **A**：本月末 $T$ 日的收盘价、涨跌幅和全天换手率在 $T$ 日 15:00 收盘后才确定，实盘不可能穿越回 15:00 按收盘价买入。若用 `ret_next_cc`，会把“下月首日跳空高开/低开的隔夜收益”错误计入组合，甚至买入次日一字涨停根本买不进的股票；改用次月首日复权开盘价建仓并配合开盘涨停剔除，才能彻底消除交易层面的未来函数。

2. **Q：为什么同样衡量“波动”，换手率标准差 `STR` 的表现（IR 1.87）远好于收益率标准差 `Vol20`（IR 0.55）？**
   - **A**：从多空超额拆解可以清晰看到原因：`Vol20` 的超额几乎全靠空头端（年化 13.90%），多头端（低价格波动组）年化超额仅 0.75%，因为价格低波动股里混杂了大量缺乏资金关注、基本面平庸的“僵尸股”；而 `STR` 衡量的是**成交活跃度的稳定性**，市值中性化后的低 `STR` 股并非无人问津，而是换手率平稳、筹码锁仓良好、未受短期游资脉冲炒作的标的，因此多头端依然贡献了 **12.56%** 的年化超额收益（IR 1.42），在 A 股只做多（Long-Only / 指数增强）场景下实用价值远高于 `Vol20`。

3. **Q：月末跌停被动留仓在代码里是怎么精确处理的？**
   - **A**：回测引擎用 `prev_groups[g]` 维护上月第 $g$ 组实际成交的股票集合。每到月末换仓日 `factor_dt`，先检查 `prev_groups[g]` 中的股票在当日是否触发历史真实跌停阈值（主板 `< 0.902`、科创板及 2020-08-24 后的创业板 `< 0.804`）；若触发跌停，实盘无法卖出，该股票被强制并入下月第 $g$ 组的持仓集合 `curr_groups[g]` 继续承受下月收益，真实刻画极端行情下的流动性冲击。
