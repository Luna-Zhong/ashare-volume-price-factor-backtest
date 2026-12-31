import os        #路径拼接与建目录
import shutil      #文件复制
import time         #获取当前时间
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pv
import pyarrow.parquet as pq

from config import RAW_DIR as SRC_DIR, SAMPLE_POOL, DATA_DIR as OUT_DIR
os.makedirs(OUT_DIR, exist_ok=True)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# 1. Copy sample filter CSV and convert small tables
log("Copying sample pool CSV and converting ASHAREST / ASHARETRADINGSUSPENSION / AINDEXMEMBERS...")
if os.path.exists(SAMPLE_POOL):
    shutil.copy2(SAMPLE_POOL, os.path.join(OUT_DIR, "sample_pool_20131231.csv"))

df_st = pd.read_csv(
    os.path.join(SRC_DIR, "ASHAREST.csv"),
    dtype={"S_INFO_WINDCODE": str, "S_TYPE_ST": str, "REASON": str},
    low_memory=False,
)
df_st.to_parquet(os.path.join(OUT_DIR, "asharest.parquet"), index=False)
log(f"Saved asharest.parquet: {df_st.shape}")

df_susp = pd.read_csv(
    os.path.join(SRC_DIR, "ASHARETRADINGSUSPENSION.csv"),
    usecols=[
        "S_INFO_WINDCODE",
        "S_DQ_SUSPENDDATE",
        "S_DQ_SUSPENDTYPE",
        "S_DQ_RESUMPDATE",
        "S_DQ_CHANGEREASON",
        "S_DQ_CHANGEREASONTYPE",
    ],
    dtype={"S_INFO_WINDCODE": str, "S_DQ_CHANGEREASON": str},
    low_memory=False,
)
df_susp.to_parquet(os.path.join(OUT_DIR, "asharesuspension.parquet"), index=False)
log(f"Saved asharesuspension.parquet: {df_susp.shape}")

df_idx_mem = pd.read_csv(
    os.path.join(SRC_DIR, "AINDEXMEMBERS.csv"),
    usecols=["S_INFO_WINDCODE", "S_CON_WINDCODE", "S_CON_INDATE", "S_CON_OUTDATE", "CUR_SIGN"],
    dtype={"S_INFO_WINDCODE": str, "S_CON_WINDCODE": str},
    low_memory=False,
)
df_idx_mem.to_parquet(os.path.join(OUT_DIR, "aindexmembers.parquet"), index=False)
log(f"Saved aindexmembers.parquet: {df_idx_mem.shape}")

# 2. Stream ASHAREEODPRICES.csv:
#    - Track global calendar dates, first_record_dt, first_active_dt, pre2013_count per stock
#    - Write TRADE_DT >= 20130101 to ashareeodprices_2013plus.parquet
log("Streaming ASHAREEODPRICES.csv...")
eod_cols = {
    "S_INFO_WINDCODE": pa.string(),
    "TRADE_DT": pa.int64(),
    "S_DQ_PRECLOSE": pa.float64(),
    "S_DQ_OPEN": pa.float64(),
    "S_DQ_HIGH": pa.float64(),
    "S_DQ_LOW": pa.float64(),
    "S_DQ_CLOSE": pa.float64(),
    "S_DQ_PCTCHANGE": pa.float64(),
    "S_DQ_VOLUME": pa.float64(),
    "S_DQ_AMOUNT": pa.float64(),
    "S_DQ_ADJPRECLOSE": pa.float64(),
    "S_DQ_ADJOPEN": pa.float64(),
    "S_DQ_ADJCLOSE": pa.float64(),
    "S_DQ_ADJFACTOR": pa.float64(),
    "S_DQ_TRADESTATUS": pa.string(),
    "S_DQ_TRADESTATUSCODE": pa.float64(),
    "S_DQ_LIMIT": pa.float64(),
    "S_DQ_STOPPING": pa.float64(),
}

read_opts = pv.ReadOptions(block_size=64 * 1024 * 1024, encoding="utf8")
convert_opts = pv.ConvertOptions(
    include_columns=list(eod_cols.keys()),
    column_types=eod_cols,
    strings_can_be_null=True,
)

all_trade_dates = set()
first_record_dt = {}
first_active_dt = {}
status_values = set()

eod_out_path = os.path.join(OUT_DIR, "ashareeodprices_2013plus.parquet")
writer = None
kept_rows = 0

with pv.open_csv(os.path.join(SRC_DIR, "ASHAREEODPRICES.csv"), read_options=read_opts, convert_options=convert_opts) as reader:
    for batch in reader:
        # Update calendar & first trade date stats
        codes = batch.column("S_INFO_WINDCODE")
        dts = batch.column("TRADE_DT")
        vols = batch.column("S_DQ_VOLUME")
        statuses = batch.column("S_DQ_TRADESTATUS")

        # Unique trade dates in batch
        uniq_dts = pc.unique(dts).to_pylist()
        for d in uniq_dts:
            if d is not None:
                all_trade_dates.add(int(d))

        uniq_st = pc.unique(statuses).to_pylist()
        for s in uniq_st:
            status_values.add(s)

        # Group min TRADE_DT in pandas for speed on batch
        df_b = pa.Table.from_arrays([codes, dts, vols], names=["code", "dt", "vol"]).to_pandas()
        grp_min = df_b.groupby("code", sort=False)["dt"].min()
        for c, d in grp_min.items():
            if c not in first_record_dt or d < first_record_dt[c]:
                first_record_dt[c] = int(d)

        df_act = df_b[df_b["vol"] > 0]
        if not df_act.empty:
            grp_act = df_act.groupby("code", sort=False)["dt"].min()
            for c, d in grp_act.items():
                if c not in first_active_dt or d < first_active_dt[c]:
                    first_active_dt[c] = int(d)

        # Filter TRADE_DT >= 20130101
        mask = pc.greater_equal(dts, 20130101)
        filtered = batch.filter(mask)
        if filtered.num_rows > 0:
            tbl = pa.Table.from_batches([filtered])
            if writer is None:
                writer = pq.ParquetWriter(eod_out_path, tbl.schema, compression="snappy")
            writer.write_table(tbl)
            kept_rows += filtered.num_rows

if writer is not None:
    writer.close()

log(f"Saved ashareeodprices_2013plus.parquet: {kept_rows} rows. Unique trade statuses: {status_values}")

# Save calendar & stock listing metadata
df_cal = pd.DataFrame({"TRADE_DT": sorted(all_trade_dates)})
df_cal.to_parquet(os.path.join(OUT_DIR, "trade_calendar.parquet"), index=False)
log(f"Saved trade_calendar.parquet: {len(df_cal)} dates ({df_cal['TRADE_DT'].min()} -> {df_cal['TRADE_DT'].max()})")

df_meta = pd.DataFrame(
    [
        {
            "S_INFO_WINDCODE": c,
            "FIRST_RECORD_DT": dt,
            "FIRST_ACTIVE_DT": first_active_dt.get(c, dt),
        }
        for c, dt in sorted(first_record_dt.items())
    ]
)
df_meta.to_parquet(os.path.join(OUT_DIR, "stock_first_dates.parquet"), index=False)
log(f"Saved stock_first_dates.parquet: {len(df_meta)} stocks")

# 3. Stream ASHAREEODDERIVATIVEINDICATOR.csv (TRADE_DT >= 20130101)
log("Streaming ASHAREEODDERIVATIVEINDICATOR.csv...")
deriv_cols = {
    "S_INFO_WINDCODE": pa.string(),
    "TRADE_DT": pa.int64(),
    "S_VAL_MV": pa.float64(),
    "S_DQ_MV": pa.float64(),
    "S_DQ_TURN": pa.float64(),
    "S_DQ_FREETURNOVER": pa.float64(),
    "TOT_SHR_TODAY": pa.float64(),
    "FLOAT_A_SHR_TODAY": pa.float64(),
    "FREE_SHARES_TODAY": pa.float64(),
    "S_DQ_CLOSE_TODAY": pa.float64(),
    "UP_DOWN_LIMIT_STATUS": pa.float64(),
    "LOWEST_HIGHEST_STATUS": pa.float64(),
}
deriv_convert = pv.ConvertOptions(
    include_columns=list(deriv_cols.keys()),
    column_types=deriv_cols,
    strings_can_be_null=True,
)
deriv_out_path = os.path.join(OUT_DIR, "asharederivative_2013plus.parquet")
writer = None
kept_deriv = 0

with pv.open_csv(os.path.join(SRC_DIR, "ASHAREEODDERIVATIVEINDICATOR.csv"), read_options=read_opts, convert_options=deriv_convert) as reader:
    for batch in reader:
        mask = pc.greater_equal(batch.column("TRADE_DT"), 20130101)
        filtered = batch.filter(mask)
        if filtered.num_rows > 0:
            tbl = pa.Table.from_batches([filtered])
            if writer is None:
                writer = pq.ParquetWriter(deriv_out_path, tbl.schema, compression="snappy")
            writer.write_table(tbl)
            kept_deriv += filtered.num_rows

if writer is not None:
    writer.close()
log(f"Saved asharederivative_2013plus.parquet: {kept_deriv} rows")

# 4. Stream AINDEXEODPRICES.csv for major indices (TRADE_DT >= 20130101)
log("Streaming AINDEXEODPRICES.csv...")
idx_cols = {
    "S_INFO_WINDCODE": pa.string(),
    "TRADE_DT": pa.int64(),
    "S_DQ_PRECLOSE": pa.float64(),
    "S_DQ_OPEN": pa.float64(),
    "S_DQ_CLOSE": pa.float64(),
    "S_DQ_PCTCHANGE": pa.float64(),
}
idx_convert = pv.ConvertOptions(
    include_columns=list(idx_cols.keys()),
    column_types=idx_cols,
    strings_can_be_null=True,
)
target_indices = pa.array([
    "000300.SH", "000905.SH", "000852.SH", "000985.CSI", "000985.SH",
    "881001.WI", "000001.SH", "399001.SZ", "399006.SZ", "000016.SH"
])
idx_tables = []
with pv.open_csv(os.path.join(SRC_DIR, "AINDEXEODPRICES.csv"), read_options=read_opts, convert_options=idx_convert) as reader:
    for batch in reader:
        m1 = pc.greater_equal(batch.column("TRADE_DT"), 20130101)
        m2 = pc.is_in(batch.column("S_INFO_WINDCODE"), value_set=target_indices)
        filtered = batch.filter(pc.and_(m1, m2))
        if filtered.num_rows > 0:
            idx_tables.append(pa.Table.from_batches([filtered]))

if idx_tables:
    pq.write_table(pa.concat_tables(idx_tables), os.path.join(OUT_DIR, "aindexeodprices_2013plus.parquet"), compression="snappy")
    log(f"Saved aindexeodprices_2013plus.parquet: {sum(t.num_rows for t in idx_tables)} rows")

# 5. Stream ASHAREAUCTION.csv (TRADE_DT >= 20130101)
log("Streaming ASHAREAUCTION.csv...")
auc_cols = {
    "S_INFO_WINDCODE": pa.string(),
    "TRADE_DT": pa.int64(),
    "OPEN_AUCTION_PRICE": pa.float64(),
    "OPEN_AUCTION_VOLUME": pa.float64(),
    "MAXUP": pa.float64(),
    "MAXDOWN": pa.float64(),
}
auc_convert = pv.ConvertOptions(
    include_columns=list(auc_cols.keys()),
    column_types=auc_cols,
    strings_can_be_null=True,
)
auc_out_path = os.path.join(OUT_DIR, "ashareauction_2013plus.parquet")
writer = None
kept_auc = 0
with pv.open_csv(os.path.join(SRC_DIR, "ASHAREAUCTION.csv"), read_options=read_opts, convert_options=auc_convert) as reader:
    for batch in reader:
        mask = pc.greater_equal(batch.column("TRADE_DT"), 20130101)
        filtered = batch.filter(mask)
        if filtered.num_rows > 0:
            tbl = pa.Table.from_batches([filtered])
            if writer is None:
                writer = pq.ParquetWriter(auc_out_path, tbl.schema, compression="snappy")
            writer.write_table(tbl)
            kept_auc += filtered.num_rows

if writer is not None:
    writer.close()
log(f"Saved ashareauction_2013plus.parquet: {kept_auc} rows")
log("ALL DATA EXTRACTION COMPLETE!")
