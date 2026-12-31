import json
import os
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from backtest_engine import PPT_TARGETS, calc_nav_metrics, run_backtest

# Configure Chinese typography
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False

from config import BASE_DIR, DATA_DIR, OUT_DIR, CHART_DIR, export_copy

os.makedirs(CHART_DIR, exist_ok=True)

RAINBOW_COLORS = [
    "#E6211A",  # 分组1 - Red
    "#F26C4F",  # 分组2 - Coral Orange-Red
    "#F6B233",  # 分组3 - Amber Orange
    "#F9DE28",  # 分组4 - Bright Yellow
    "#8CCA57",  # 分组5 - Lime Green
    "#37A85A",  # 分组6 - Emerald Green
    "#2BB6C9",  # 分组7 - Cyan
    "#1E7AC7",  # 分组8 - Royal Blue
    "#18357A",  # 分组9 - Deep Navy
    "#7E47A8",  # 分组10 - Purple
]
LS_COLOR = "#7F7F7F"
THEME_NAVY_BLUE = "#005BAC"
THEME_LIGHT_BLUE = "#4B9CD3"
THEME_ACCENT_ORANGE = "#F37021"


def build_dates_and_nav(df_grets: pd.DataFrame):
    # Prepend 2013-12-31 with NAV = 1.0
    dts = [pd.Timestamp("2013-12-31")] + [
        pd.to_datetime(str(int(d)), format="%Y%m%d") for d in df_grets["hold_end_dt"].tolist()
    ]
    cols = [f"G{i}" for i in range(1, 11)] + ["LS", "long_excess", "short_excess"]
    nav_df = pd.DataFrame(index=dts)
    for c in cols:
        s = (1.0 + df_grets[c]).cumprod()
        nav_df[c] = [1.0] + s.tolist()
    return nav_df


def plot_10group_nav(nav_df: pd.DataFrame, factor_title: str, out_path: str, ncol_legend: int = 4):
    fig, ax1 = plt.subplots(figsize=(11.2, 5.8), dpi=300)
    fig.patch.set_facecolor("white")
    ax1.set_facecolor("white")
    ax2 = ax1.twinx()

    lines = []
    labels = []
    for i in range(10):
        col = f"G{i+1}"
        (ln,) = ax1.plot(
            nav_df.index,
            nav_df[col],
            color=RAINBOW_COLORS[i],
            linewidth=1.85,
            label=f"分组{i+1}",
            zorder=3 + (10 - i) * 0.1,
        )
        lines.append(ln)
        labels.append(f"分组{i+1}")

    (ln_ls,) = ax2.plot(
        nav_df.index,
        nav_df["LS"],
        color=LS_COLOR,
        linestyle="--",
        linewidth=2.2,
        label="分组1-分组10（右轴）",
        zorder=10,
    )
    lines.append(ln_ls)
    labels.append("分组1-分组10（右轴）")

    # Axes formatting for dual-axis 10-group NAV & L-S curve
    ax1.set_ylabel("净值", fontsize=12, color="#222222", labelpad=8)
    ax2.set_ylabel("分组1-分组10多空净值", fontsize=12, color="#666666", labelpad=10)

    ax1.set_xlim(nav_df.index[0], nav_df.index[-1])
    y1_max = float(nav_df[[f"G{i}" for i in range(1, 11)]].max().max())
    ax1.set_ylim(0, np.ceil(y1_max * 1.08))

    y2_max = float(nav_df["LS"].max())
    ax2.set_ylim(0, y2_max * 1.08)

    ax1.xaxis.set_major_locator(mdates.YearLocator(1))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.tick_params(axis="x", labelsize=10.5, colors="#222222")
    ax1.tick_params(axis="y", labelsize=10.5, colors="#222222")
    ax2.tick_params(axis="y", labelsize=10.5, colors="#666666")

    # Spines
    ax1.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax1.spines["left"].set_color("#222222")
    ax1.spines["left"].set_linewidth(0.9)
    ax1.spines["bottom"].set_color("#222222")
    ax1.spines["bottom"].set_linewidth(0.9)
    ax2.spines["right"].set_color("#7F7F7F")
    ax2.spines["right"].set_linewidth(0.9)

    ax1.grid(axis="y", linestyle=":", alpha=0.35, color="#CCCCCC")

    # Legend at top
    fig.legend(
        lines,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.99),
        ncol=ncol_legend,
        frameon=False,
        fontsize=10.5,
        handlelength=2.6,
        columnspacing=2.2,
    )

    plt.subplots_adjust(left=0.07, right=0.92, top=0.84, bottom=0.09)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_group_bar_and_ic(results_map: dict, out_path: str):
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.8), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: 10-group annualized return comparison across 3 factors
    ax = axes[0]
    x = np.arange(1, 11)
    width = 0.26
    palette = {"Ret20": "#005BAC", "Vol20": "#4B9CD3", "STR": "#F37021"}
    offsets = {"Ret20": -width, "Vol20": 0.0, "STR": width}

    for fname in ["Ret20", "Vol20", "STR"]:
        df_g = results_map[fname]["group_rets"]
        n = len(df_g)
        ann_g = [float(((1.0 + df_g[f"G{i}"]).prod()) ** (12.0 / n) - 1.0) * 100.0 for i in range(1, 11)]
        ax.bar(x + offsets[fname], ann_g, width=width, color=palette[fname], label=fname, alpha=0.9)

    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([f"G{i}" for i in range(1, 11)], fontsize=9.5)
    ax.set_ylabel("分组年化收益率 (%)", fontsize=10.5)
    ax.set_title("十分组年化收益率单调性对比", fontsize=12, fontweight="bold", pad=10, color="#1B365D")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    ax.legend(frameon=False, fontsize=10)

    # Panel B: Cumulative RankIC & Multi-factor L-S NAV (log scale or dual comparison)
    ax_r = axes[1]
    for fname in ["Ret20", "Vol20", "STR"]:
        df_g = results_map[fname]["group_rets"]
        dts = [pd.Timestamp("2013-12-31")] + [
            pd.to_datetime(str(int(d)), format="%Y%m%d") for d in df_g["hold_end_dt"].tolist()
        ]
        cum_ric = [0.0] + results_map[fname]["rank_ic_series"].cumsum().tolist()
        ax_r.plot(dts, cum_ric, color=palette[fname], linewidth=2.2, label=f"{fname} 累计RankIC")

    ax_r.set_ylabel("累计月度 RankIC", fontsize=10.5)
    ax_r.set_title("三因子月度累计 RankIC 走势（2014/01-2026/09）", fontsize=12, fontweight="bold", pad=10, color="#1B365D")
    ax_r.xaxis.set_major_locator(mdates.YearLocator(2))
    ax_r.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    ax_r.grid(axis="y", linestyle=":", alpha=0.4)
    ax_r.legend(frameon=False, fontsize=10)

    plt.tight_layout(pad=1.6)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_sensitivity_and_ls_compare(panel: pd.DataFrame, results_map: dict, out_path: str):
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.8), dpi=300)
    fig.patch.set_facecolor("white")

    palette = {"Ret20": "#005BAC", "Vol20": "#4B9CD3", "STR": "#F37021"}

    # Panel A: 3-factor L-S NAV direct comparison
    ax0 = axes[0]
    for fname in ["Ret20", "Vol20", "STR"]:
        nav_df = build_dates_and_nav(results_map[fname]["group_rets"])
        ax0.plot(nav_df.index, nav_df["LS"], color=palette[fname], linewidth=2.2, label=f"{fname} 多空净值 (终值={nav_df['LS'].iloc[-1]:.1f})")

    ax0.set_ylabel("分组1-分组10 多空净值", fontsize=10.5)
    ax0.set_title("三大因子多空对冲净值横向对比", fontsize=12, fontweight="bold", pad=10, color="#1B365D")
    ax0.xaxis.set_major_locator(mdates.YearLocator(2))
    ax0.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax0.spines["top"].set_visible(False)
    ax0.spines["right"].set_visible(False)
    ax0.grid(axis="y", linestyle=":", alpha=0.4)
    ax0.legend(frameon=False, fontsize=9.8)

    # Panel B: Parameter sensitivity (20D / 40D / 60D Information Ratio & RankICIR)
    ax1 = axes[1]
    sens_records = []
    bt_kw = dict(outlier_method="3mad_adj", ret_col="ret_next_oc", ic_ret_col="ret_next_oc", limit_mode="hist", drop_open_susp=True)
    col_map = {
        ("Ret", 20): "ret20", ("Ret", 40): "ret40", ("Ret", 60): "ret60",
        ("Vol", 20): "vol20", ("Vol", 40): "vol40", ("Vol", 60): "vol60",
        ("STR", 20): "str20_turn", ("STR", 40): "str40", ("STR", 60): "str60",
    }
    for base in ["Ret", "Vol", "STR"]:
        for w in [20, 40, 60]:
            m = run_backtest(panel, factor_col=col_map[(base, w)], **bt_kw)["metrics"]
            sens_records.append({
                "base": base,
                "window": w,
                "ann_ret": m["ann_ret"],
                "ann_vol": m["ann_vol"],
                "ir": m["ir"],
                "win_rate": m["win_rate"],
                "max_dd": m["max_dd"],
                "ic_mean": m["ic_mean"],
                "icir": m["icir"],
                "rank_ic_mean": m["rank_ic_mean"],
                "rank_icir": m["rank_icir"],
            })
    df_sens = pd.DataFrame(sens_records)

    x = np.arange(3)
    w_bar = 0.25
    win_colors = {20: "#005BAC", 40: "#4B9CD3", 60: "#F37021"}
    for idx_w, w in enumerate([20, 40, 60]):
        vals = [float(df_sens[(df_sens["base"] == b) & (df_sens["window"] == w)]["ir"].iloc[0]) for b in ["Ret", "Vol", "STR"]]
        bars = ax1.bar(x + (idx_w - 1) * w_bar, vals, width=w_bar, color=win_colors[w], label=f"回看 {w} 日")
        for b_rect, v in zip(bars, vals):
            ax1.text(b_rect.get_x() + b_rect.get_width() / 2.0, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8)

    ax1.set_xticks(x)
    ax1.set_xticklabels(["全天收益率 (Ret)", "收益波动率 (Vol)", "量稳换手率 (STR)"], fontsize=10)
    ax1.set_ylim(0, float(df_sens["ir"].max()) * 1.2)
    ax1.set_ylabel("多空信息比率 (IR)", fontsize=10.5)
    ax1.set_title("回看窗口参数敏感性测试（20日 / 40日 / 60日）", fontsize=12, fontweight="bold", pad=10, color="#1B365D")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle=":", alpha=0.4)
    ax1.legend(frameon=False, fontsize=9.8)

    plt.tight_layout(pad=1.6)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return df_sens


def calc_yearly_breakdown(df_grets: pd.DataFrame) -> pd.DataFrame:
    df = df_grets.copy()
    df["year"] = [int(ym) // 100 for ym in df.index]
    rows = []
    for yr, grp in df.groupby("year"):
        n_m = len(grp)
        g1_ann = float(((1.0 + grp["G1"]).prod()) ** (12.0 / n_m) - 1.0)
        g10_ann = float(((1.0 + grp["G10"]).prod()) ** (12.0 / n_m) - 1.0)
        ls_stats = calc_nav_metrics(grp["LS"])
        label = f"{yr}（至9月底）" if yr == 2026 else str(yr)
        rows.append({
            "year": label,
            "G1_ann_ret": g1_ann,
            "G10_ann_ret": g10_ann,
            "LS_ann_ret": ls_stats["ann_ret"],
            "LS_ann_vol": ls_stats["ann_vol"],
            "LS_ir": ls_stats["ir"],
            "LS_win_rate": ls_stats["win_rate"],
            "LS_max_dd": ls_stats["max_dd"],
        })
    return pd.DataFrame(rows)


def main():
    panel = pd.read_parquet(os.path.join(DATA_DIR, "monthly_panel.parquet"))
    bt_kw = dict(
        outlier_method="3mad_adj",
        ret_col="ret_next_oc",
        ic_ret_col="ret_next_oc",
        limit_mode="hist",
        drop_open_susp=True,
    )

    factor_defs = [
        ("Ret20", "ret20", 4),
        ("Vol20", "vol20", 4),
        ("STR", "str20_turn", 3),
    ]

    results_map = {}
    summary_data = {}

    for fname, fcol, ncol in factor_defs:
        res = run_backtest(panel, factor_col=fcol, **bt_kw)
        results_map[fname] = res
        nav_df = build_dates_and_nav(res["group_rets"])
        nav_df.to_csv(os.path.join(OUT_DIR, f"{fname}_10group_nav.csv"))

        chart_path = os.path.join(CHART_DIR, f"{fname}_10group_nav.png")
        plot_10group_nav(nav_df, fname, chart_path, ncol_legend=ncol)
        export_copy(chart_path)

        # Decomposition metrics (Long-Short, Short Excess, Long Excess)
        ls_m = res["metrics"]
        short_ex_m = calc_nav_metrics(res["group_rets"]["short_excess"])
        long_ex_m = calc_nav_metrics(res["group_rets"]["long_excess"])

        yearly_df = calc_yearly_breakdown(res["group_rets"])
        yearly_df.to_csv(os.path.join(OUT_DIR, f"{fname}_yearly.csv"), index=False)

        summary_data[fname] = {
            "reproduced": ls_m,
            "ppt_target": PPT_TARGETS[fname],
            "decomposition": {
                "LS": {k: ls_m[k] for k in ["ann_ret", "ann_vol", "ir", "win_rate", "max_dd"]},
                "short_excess": {k: short_ex_m[k] for k in ["ann_ret", "ann_vol", "ir", "win_rate", "max_dd"]},
                "long_excess": {k: long_ex_m[k] for k in ["ann_ret", "ann_vol", "ir", "win_rate", "max_dd"]},
            },
            "yearly": yearly_df.to_dict(orient="records"),
        }

    # Additional multi-factor analytical charts
    mono_ic_path = os.path.join(CHART_DIR, "factors_monotonicity_and_ic.png")
    plot_group_bar_and_ic(results_map, mono_ic_path)
    export_copy(mono_ic_path)

    sens_path = os.path.join(CHART_DIR, "factors_ls_and_sensitivity.png")
    df_sens = plot_sensitivity_and_ls_compare(panel, results_map, sens_path)
    export_copy(sens_path)
    df_sens.to_csv(os.path.join(OUT_DIR, "parameter_sensitivity.csv"), index=False)

    # Cross-sectional correlation matrix among neutralized Ret20, Vol20, STR
    f_all = (
        results_map["Ret20"]["factors"].rename(columns={"factor": "Ret20"})
        .merge(results_map["Vol20"]["factors"][["hold_ym", "code", "factor"]].rename(columns={"factor": "Vol20"}), on=["hold_ym", "code"])
        .merge(results_map["STR"]["factors"][["hold_ym", "code", "factor"]].rename(columns={"factor": "STR"}), on=["hold_ym", "code"])
    )
    corr_months = []
    for _, grp in f_all.groupby("hold_ym"):
        corr_months.append(grp[["Ret20", "Vol20", "STR"]].corr())
    avg_corr = sum(corr_months) / len(corr_months)
    avg_corr.to_csv(os.path.join(OUT_DIR, "factor_cross_corr.csv"))

    summary_data["sensitivity"] = df_sens.to_dict(orient="records")
    summary_data["cross_corr"] = avg_corr.to_dict()

    with open(os.path.join(OUT_DIR, "summary_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    print("Cross-sectional average correlation matrix:")
    print(avg_corr.round(4).to_string())
    print("\nSensitivity summary:")
    print(df_sens.to_string(index=False))
    print("\nALL CHARTS AND SUMMARY TABLES GENERATED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
