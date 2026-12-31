import os
import time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from config import DATA_DIR


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    log("Loading calendar, first dates, and ST records...")
    cal = pd.read_parquet(os.path.join(DATA_DIR, "trade_calendar.parquet"))["TRADE_DT"].sort_values().tolist()
    cal_idx = {d: i for i, d in enumerate(cal)}

    meta = pd.read_parquet(os.path.join(DATA_DIR, "stock_first_dates.parquet"))
    # Filter to SH and SZ A-shares (exclude .BJ and T00018.SH)
    valid_codes = meta[
        meta["S_INFO_WINDCODE"].str.endswith((".SH", ".SZ"))
        & ~meta["S_INFO_WINDCODE"].str.startswith(("T", "900", "200"))
    ]["S_INFO_WINDCODE"].tolist()
    valid_code_set = set(valid_codes)
    first_dt_map = meta.set_index("S_INFO_WINDCODE")["FIRST_RECORD_DT"].to_dict()
    log(f"Valid SH/SZ A-share codes: {len(valid_codes)}")

    # Calendar dates from 2013-08-01 to 2026-10-31
    sub_cal = [d for d in cal if 20130801 <= d <= 20261031]
    sub_cal_idx = {d: i for i, d in enumerate(sub_cal)}
    n_days = len(sub_cal)
    n_stocks = len(valid_codes)
    code_to_col = {c: j for j, c in enumerate(valid_codes)}
    log(f"Panel dimensions: {n_days} trading days x {n_stocks} stocks")

    log("Reading ASHAREEODPRICES (>= 20130801)...")
    eod_tbl = pq.read_table(
        os.path.join(DATA_DIR, "ashareeodprices_2013plus.parquet"),
        columns=[
            "S_INFO_WINDCODE", "TRADE_DT", "S_DQ_PRECLOSE", "S_DQ_OPEN",
            "S_DQ_CLOSE", "S_DQ_PCTCHANGE", "S_DQ_ADJOPEN", "S_DQ_ADJCLOSE",
            "S_DQ_TRADESTATUS"
        ],
        filters=[("TRADE_DT", ">=", 20130801), ("TRADE_DT", "<=", 20261031)],
    )
    df_eod = eod_tbl.to_pandas()
    df_eod = df_eod[df_eod["S_INFO_WINDCODE"].isin(valid_code_set)].copy()
    log(f"Filtered EOD rows: {len(df_eod)}")

    log("Reading ASHAREEODDERIVATIVEINDICATOR (>= 20130801)...")
    der_tbl = pq.read_table(
        os.path.join(DATA_DIR, "asharederivative_2013plus.parquet"),
        columns=[
            "S_INFO_WINDCODE", "TRADE_DT", "S_DQ_MV", "S_VAL_MV",
            "S_DQ_TURN", "S_DQ_FREETURNOVER"
        ],
        filters=[("TRADE_DT", ">=", 20130801), ("TRADE_DT", "<=", 20261031)],
    )
    df_der = der_tbl.to_pandas()
    sub_cal_set = set(sub_cal)
    df_der = df_der[
        df_der["S_INFO_WINDCODE"].isin(valid_code_set)
        & df_der["TRADE_DT"].isin(sub_cal_set)
    ].copy()
    log(f"Filtered DERIV rows: {len(df_der)}")

    # Map (TRADE_DT, S_INFO_WINDCODE) into 2D dense numpy matrices (n_days x n_stocks)
    log("Populating dense 2D daily matrices...")
    r_idx = df_eod["TRADE_DT"].map(sub_cal_idx).to_numpy(dtype=np.int32)
    c_idx = df_eod["S_INFO_WINDCODE"].map(code_to_col).to_numpy(dtype=np.int32)

    normal_statuses = {"交易", "XD", "XR", "DR", "N"}
    is_normal_1d = df_eod["S_DQ_TRADESTATUS"].isin(normal_statuses).to_numpy(dtype=bool)
    is_susp_1d = (df_eod["S_DQ_TRADESTATUS"] == "停牌").to_numpy(dtype=bool)

    is_normal = np.zeros((n_days, n_stocks), dtype=bool)
    is_susp = np.zeros((n_days, n_stocks), dtype=bool)
    has_eod = np.zeros((n_days, n_stocks), dtype=bool)

    preclose = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    open_p = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    close_p = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    adj_open = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    adj_close = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    ret_raw = np.full((n_days, n_stocks), np.nan, dtype=np.float64)

    has_eod[r_idx, c_idx] = True
    is_normal[r_idx, c_idx] = is_normal_1d
    is_susp[r_idx, c_idx] = is_susp_1d
    preclose[r_idx, c_idx] = df_eod["S_DQ_PRECLOSE"].to_numpy(dtype=np.float64)
    open_p[r_idx, c_idx] = df_eod["S_DQ_OPEN"].to_numpy(dtype=np.float64)
    close_p[r_idx, c_idx] = df_eod["S_DQ_CLOSE"].to_numpy(dtype=np.float64)
    adj_open[r_idx, c_idx] = df_eod["S_DQ_ADJOPEN"].to_numpy(dtype=np.float64)
    adj_close[r_idx, c_idx] = df_eod["S_DQ_ADJCLOSE"].to_numpy(dtype=np.float64)
    # Daily return = (Close - PreClose) / PreClose
    ret_1d = (df_eod["S_DQ_CLOSE"].to_numpy(dtype=np.float64) - df_eod["S_DQ_PRECLOSE"].to_numpy(dtype=np.float64)) / df_eod["S_DQ_PRECLOSE"].to_numpy(dtype=np.float64)
    ret_raw[r_idx, c_idx] = ret_1d

    del df_eod, eod_tbl

    r_der = df_der["TRADE_DT"].map(sub_cal_idx).to_numpy(dtype=np.int32)
    c_der = df_der["S_INFO_WINDCODE"].map(code_to_col).to_numpy(dtype=np.int32)

    dq_mv = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    val_mv = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    turn = np.full((n_days, n_stocks), np.nan, dtype=np.float64)
    freeturn = np.full((n_days, n_stocks), np.nan, dtype=np.float64)

    dq_mv[r_der, c_der] = df_der["S_DQ_MV"].to_numpy(dtype=np.float64)
    val_mv[r_der, c_der] = df_der["S_VAL_MV"].to_numpy(dtype=np.float64)
    turn[r_der, c_der] = df_der["S_DQ_TURN"].to_numpy(dtype=np.float64)
    freeturn[r_der, c_der] = df_der["S_DQ_FREETURNOVER"].to_numpy(dtype=np.float64)

    del df_der, der_tbl

    # Build ST boolean matrix (n_days x n_stocks)
    log("Building ST daily mask...")
    df_st = pd.read_parquet(os.path.join(DATA_DIR, "asharest.parquet"))
    df_st = df_st[
        df_st["S_INFO_WINDCODE"].isin(valid_code_set)
        & df_st["S_TYPE_ST"].isin(["S", "Y", "Z", "P", "L", "X"])
    ].copy()
    df_st["REMOVE_DT"] = df_st["REMOVE_DT"].fillna(99991231).astype(np.int64)
    sub_cal_arr = np.array(sub_cal, dtype=np.int64)
    is_st = np.zeros((n_days, n_stocks), dtype=bool)
    for _, row in df_st.iterrows():
        j = code_to_col[row["S_INFO_WINDCODE"]]
        m = (sub_cal_arr >= int(row["ENTRY_DT"])) & (sub_cal_arr < int(row["REMOVE_DT"]))
        if m.any():
            is_st[m, j] = True

    # Identify all year-months from 201311 to 202610
    ym_arr = sub_cal_arr // 100
    unique_yms = sorted(np.unique(ym_arr).tolist())
    # We want factor months from 201311 to 202609 (so holding months include 201401..202609)
    factor_yms = [ym for ym in unique_yms if 201311 <= ym <= 202609]
    log(f"Computing monthly panel for {len(factor_yms)} months ({factor_yms[0]} -> {factor_yms[-1]})...")

    # Masked versions (only normal trading days count as valid observations)
    ret_valid = np.where(is_normal, ret_raw, np.nan)
    turn_valid = np.where(is_normal, turn / 100.0, np.nan)       # convert % to decimal (note: scale doesn't affect OLS residual rank/IC, only scale)
    freeturn_valid = np.where(is_normal, freeturn / 100.0, np.nan)

    first_global_idx = np.array([cal_idx[first_dt_map[c]] for c in valid_codes], dtype=np.int32)
    codes_arr = np.array(valid_codes)
    is_20pct_board = np.array([c.startswith(("300", "301", "302", "688", "689")) for c in valid_codes], dtype=bool)
    is_star_board = np.array([c.startswith(("688", "689")) for c in valid_codes], dtype=bool)

    records = []
    for k, ym in enumerate(factor_yms):
        m_indices = np.where(ym_arr == ym)[0]
        m_len = len(m_indices)
        end_pos = int(m_indices[-1])
        end_dt = int(sub_cal_arr[end_pos])
        end_global_idx = cal_idx[end_dt]

        # Universe checks at month-end `ym`
        listed_days = end_global_idx - first_global_idx + 1
        norm_days = is_normal[m_indices, :].sum(axis=0)
        st_days = is_st[m_indices, :].sum(axis=0)

        in_univ = (
            (listed_days >= 60)
            & (norm_days > (m_len - norm_days))
            & ~(st_days > (m_len - st_days))
            & has_eod[end_pos, :]
        )

        # Rolling 20-day window [end_pos - 19 : end_pos + 1]
        w20_ret = ret_valid[end_pos - 19 : end_pos + 1, :]
        w20_cnt = np.sum(~np.isnan(w20_ret), axis=0)
        valid_20 = w20_cnt > 10

        with np.errstate(invalid="ignore", divide="ignore"):
            ret20 = np.where(valid_20, np.nanmean(w20_ret, axis=0), np.nan)
            vol20 = np.where(valid_20, np.nanstd(w20_ret, axis=0, ddof=1), np.nan)

            w20_turn = turn_valid[end_pos - 19 : end_pos + 1, :]
            w20_tc = np.sum(~np.isnan(w20_turn), axis=0)
            str20_turn = np.where(w20_tc > 10, np.nanstd(w20_turn, axis=0, ddof=1), np.nan)

            w20_fturn = freeturn_valid[end_pos - 19 : end_pos + 1, :]
            w20_ftc = np.sum(~np.isnan(w20_fturn), axis=0)
            str20_fturn = np.where(w20_ftc > 10, np.nanstd(w20_fturn, axis=0, ddof=1), np.nan)

            # Also unmasked 20-day (including suspended 0s) to compare if needed
            w20_ret_all = ret_raw[end_pos - 19 : end_pos + 1, :]
            w20_turn_all = (turn[end_pos - 19 : end_pos + 1, :]) / 100.0
            ret20_unmasked = np.where(np.sum(~np.isnan(w20_ret_all), axis=0) > 10, np.nanmean(w20_ret_all, axis=0), np.nan)
            vol20_unmasked = np.where(np.sum(~np.isnan(w20_ret_all), axis=0) > 10, np.nanstd(w20_ret_all, axis=0, ddof=1), np.nan)
            str20_turn_unmasked = np.where(np.sum(~np.isnan(w20_turn_all), axis=0) > 10, np.nanstd(w20_turn_all, axis=0, ddof=1), np.nan)

            # 40-day and 60-day windows for parameter sensitivity
            if end_pos >= 59:
                w40_r = ret_valid[end_pos - 39 : end_pos + 1, :]
                w40_t = turn_valid[end_pos - 39 : end_pos + 1, :]
                ret40 = np.where(np.sum(~np.isnan(w40_r), axis=0) > 20, np.nanmean(w40_r, axis=0), np.nan)
                vol40 = np.where(np.sum(~np.isnan(w40_r), axis=0) > 20, np.nanstd(w40_r, axis=0, ddof=1), np.nan)
                str40 = np.where(np.sum(~np.isnan(w40_t), axis=0) > 20, np.nanstd(w40_t, axis=0, ddof=1), np.nan)

                w60_r = ret_valid[end_pos - 59 : end_pos + 1, :]
                w60_t = turn_valid[end_pos - 59 : end_pos + 1, :]
                ret60 = np.where(np.sum(~np.isnan(w60_r), axis=0) > 30, np.nanmean(w60_r, axis=0), np.nan)
                vol60 = np.where(np.sum(~np.isnan(w60_r), axis=0) > 30, np.nanstd(w60_r, axis=0, ddof=1), np.nan)
                str60 = np.where(np.sum(~np.isnan(w60_t), axis=0) > 30, np.nanstd(w60_t, axis=0, ddof=1), np.nan)
            else:
                ret40 = vol40 = str40 = ret60 = vol60 = str60 = np.full(n_stocks, np.nan)

        # Month-end close limit-down check:
        # SOP: 当股票当月最后一个交易日的收盘价低于前一个交易日收盘价的0.902倍时 (创业板/科创板 0.804)
        # Note: PreClose on end_pos is previous trading day's ex-right close! Also compute raw prev close ratio.
        ratio_end_close_pre = close_p[end_pos, :] / preclose[end_pos, :]
        # Board limit threshold on end_dt:
        # Variant 1: 20% for 300/301/302/688/689 always (as literally written in SOP)
        dn_mult_always = np.where(is_20pct_board, 0.804, 0.902)
        # Variant 2: 20% for STAR always, ChiNext >= 20200824
        use_20_end = is_star_board | (is_20pct_board & (end_dt >= 20200824))
        dn_mult_hist = np.where(use_20_end, 0.804, 0.902)

        close_limit_dn_always = (ratio_end_close_pre < dn_mult_always) & is_normal[end_pos, :]
        close_limit_dn_hist = (ratio_end_close_pre < dn_mult_hist) & is_normal[end_pos, :]

        # Next month holding returns & open limit-up check
        next_ym = unique_yms[unique_yms.index(ym) + 1]
        next_indices = np.where(ym_arr == next_ym)[0]
        next_first_pos = int(next_indices[0])
        next_last_pos = int(next_indices[-1])
        next_first_dt = int(sub_cal_arr[next_first_pos])
        next_last_dt = int(sub_cal_arr[next_last_pos])

        # Next month returns:
        # Open-to-Close (adjusted)
        ret_next_oc = adj_close[next_last_pos, :] / adj_open[next_first_pos, :] - 1.0
        # Close-to-Close (adjusted)
        ret_next_cc = adj_close[next_last_pos, :] / adj_close[end_pos, :] - 1.0

        # Next month first day open limit-up check:
        # SOP: 当股票下个月月初的开盘价高于上个月月末收盘价的1.098倍时 (创业板/科创板 1.196)
        ratio_next_open_adj = adj_open[next_first_pos, :] / adj_close[end_pos, :]
        ratio_next_open_raw = open_p[next_first_pos, :] / close_p[end_pos, :]

        up_mult_always = np.where(is_20pct_board, 1.196, 1.098)
        use_20_next = is_star_board | (is_20pct_board & (next_first_dt >= 20200824))
        up_mult_hist = np.where(use_20_next, 1.196, 1.098)

        open_limit_up_always = ratio_next_open_adj > up_mult_always
        open_limit_up_hist = ratio_next_open_adj > up_mult_hist
        open_limit_up_raw = ratio_next_open_raw > up_mult_always
        next_first_susp = is_susp[next_first_pos, :] | ~is_normal[next_first_pos, :]

        # Only store stocks that have listed by end_dt (reduces table size by 50%)
        keep_row = listed_days >= 1
        idx_keep = np.where(keep_row)[0]

        df_m = pd.DataFrame({
            "factor_ym": ym,
            "hold_ym": next_ym,
            "factor_dt": end_dt,
            "hold_start_dt": next_first_dt,
            "hold_end_dt": next_last_dt,
            "code": codes_arr[idx_keep],
            "in_univ": in_univ[idx_keep],
            "dq_mv": dq_mv[end_pos, idx_keep],
            "val_mv": val_mv[end_pos, idx_keep],
            "ret20": ret20[idx_keep],
            "vol20": vol20[idx_keep],
            "str20_turn": str20_turn[idx_keep],
            "str20_fturn": str20_fturn[idx_keep],
            "ret20_unmasked": ret20_unmasked[idx_keep],
            "vol20_unmasked": vol20_unmasked[idx_keep],
            "str20_turn_unmasked": str20_turn_unmasked[idx_keep],
            "ret40": ret40[idx_keep],
            "vol40": vol40[idx_keep],
            "str40": str40[idx_keep],
            "ret60": ret60[idx_keep],
            "vol60": vol60[idx_keep],
            "str60": str60[idx_keep],
            "ret_next_oc": ret_next_oc[idx_keep],
            "ret_next_cc": ret_next_cc[idx_keep],
            "open_limit_up_always": open_limit_up_always[idx_keep],
            "open_limit_up_hist": open_limit_up_hist[idx_keep],
            "open_limit_up_raw": open_limit_up_raw[idx_keep],
            "close_limit_dn_always": close_limit_dn_always[idx_keep],
            "close_limit_dn_hist": close_limit_dn_hist[idx_keep],
            "next_first_susp": next_first_susp[idx_keep],
        })
        records.append(df_m)

    panel = pd.concat(records, ignore_index=True)
    out_path = os.path.join(DATA_DIR, "monthly_panel.parquet")
    panel.to_parquet(out_path, index=False)
    log(f"Saved monthly_panel.parquet: {panel.shape} ({os.path.getsize(out_path)/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
