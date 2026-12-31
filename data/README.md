# 数据目录说明 (`data/`)

由于原始与中间行情数据体量较大（约 **1.38 GB** Parquet 中间表，源自约 **21 GB** 万得落地 CSV），且涉及金融行情商业数据版权合规要求，所有 `*.parquet` 数据文件已通过 `.gitignore` 排除，不上传至公开 GitHub 仓库。

本目录仅在仓库中保留一份首期股票池筛选审计样例 [`sample_pool_20131231.csv`](sample_pool_20131231.csv)，用于展示动态股票池准入与剔除判定逻辑。

---

## 一、从原始 CSV 一键生成中间数据

若本地拥有万得（Wind）A 股日频落地 CSV 表，只需在项目根目录 [`config.py`](../config.py) 中配置 `RAW_DIR`（或设置环境变量 `ASHARE_RAW_DIR`），然后运行：

```bash
python run_pipeline.py --full
```

流水线会自动依次生成以下两级 Parquet 数据产物：

### 1. 第一阶段抽取产物（由 `extract_data.py` 生成）

| 生成文件 | 来源原始表 (`RAW_DIR`) | 核心字段与用途 |
|---|---|---|
| `ashareeodprices_2013plus.parquet` | `ASHAREEODPRICES.csv` | 2013 年以来日频前后复权开收盘价、涨跌幅、交易状态 |
| `asharederivative_2013plus.parquet` | `ASHAREEODDERIVATIVEINDICATOR.csv` | 流通市值 (`S_DQ_MV`)、总市值、换手率 (`S_DQ_TURN`)、自由流通换手率 |
| `asharest.parquet` | `ASHAREST.csv` | 历史 ST / \*ST / 退市整理进出日期记录 |
| `trade_calendar.parquet` | `ASHAREEODPRICES.csv` 全历史扫描 | A 股全历史交易日历索引 |
| `stock_first_dates.parquet` | `ASHAREEODPRICES.csv` 全历史扫描 | 每只股票全历史首个行情记录日与首个有成交日（用于精确判定上市满 60 个交易日） |
| `asharesuspension.parquet` | `ASHARETRADINGSUSPENSION.csv` | 停复牌明细表（备用扩展） |
| `aindexmembers.parquet` | `AINDEXMEMBERS.csv` | 指数成分进出表（备用扩展） |
| `aindexeodprices_2013plus.parquet` | `AINDEXEODPRICES.csv` | 沪深300、中证500、中证1000、万得全A等宽基指数行情（备用扩展） |
| `ashareauction_2013plus.parquet` | `ASHAREAUCTION.csv` | 开盘集合竞价价格与成交量（备用扩展） |

### 2. 第二阶段月度面板产物（由 `prepare_monthly_panel.py` 生成）

- **`monthly_panel.parquet`**（约 63.96 万行 × 30 列，约 88 MB）：
  - 覆盖因子观测月 `2013-11 ~ 2026-09`（对应回测持仓月 `2014-01 ~ 2026-09`，共 153 个完整持仓月）。
  - 包含股票池准入标记 `in_univ`、市值、20/40/60 日窗口因子原始值（`ret20` / `vol20` / `str20_turn` 等）、下月开盘至收盘复权收益 `ret_next_oc`，以及考虑科创板与创业板注册制历史改革时点的开盘涨停、停牌与月末收盘跌停标记。
