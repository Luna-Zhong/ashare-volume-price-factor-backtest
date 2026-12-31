"""
一键运行全流程 (A股经典量价类三因子截面回测: Ret20 / Vol20 / STR)

    python run_pipeline.py               # 智能模式: data/ 已有中间数据则跳过, 只跑回测+出图
    python run_pipeline.py --full        # 从原始 CSV 开始全部重跑
    python run_pipeline.py --from panel  # 从某一步开始往后跑 (extract / panel / backtest)
    python run_pipeline.py --only backtest
    python run_pipeline.py --dry-run     # 只显示计划不执行

backtest_engine.py 是被 run_all_and_plot.py 导入的引擎库, 不单独作为一步运行。
"""
import argparse
import os
import subprocess
import sys
import time

from config import BASE_DIR, DATA_DIR, OUT_DIR, RAW_DIR

# (步骤名, 脚本, 说明, 该步产物——智能模式下产物齐全则跳过)
STEPS = [
    ("extract", "extract_data.py", "原始CSV -> data/*.parquet",
     ["ashareeodprices_2013plus.parquet", "asharederivative_2013plus.parquet",
      "trade_calendar.parquet", "stock_first_dates.parquet", "asharest.parquet"]),
    ("panel", "prepare_monthly_panel.py", "日频 -> 月度面板 monthly_panel.parquet",
     ["monthly_panel.parquet"]),
    ("backtest", "run_all_and_plot.py", "回测 + 出图 + 指标 (调用 backtest_engine.py)", None),
]
NAMES = [s[0] for s in STEPS]


def outputs_exist(files):
    return files is not None and all(os.path.exists(os.path.join(DATA_DIR, f)) for f in files)


def main():
    ap = argparse.ArgumentParser(description="量价因子复现 - 一键流水线")
    ap.add_argument("--full", action="store_true", help="强制全部重跑 (含数据抽取)")
    ap.add_argument("--from", dest="start", choices=NAMES, help="从指定步骤开始执行")
    ap.add_argument("--only", choices=NAMES, help="只执行某一步")
    ap.add_argument("--dry-run", action="store_true", help="只显示计划, 不执行")
    args = ap.parse_args()

    if args.only:
        plan = [args.only]
    elif args.start:
        plan = NAMES[NAMES.index(args.start):]
    elif args.full:
        plan = list(NAMES)
    else:
        plan = []
        for name, _, _, outs in STEPS:
            if not plan and outputs_exist(outs):
                continue  # 产物齐全且上游无需重跑 -> 跳过
            plan.append(name)

    if "extract" in plan and not os.path.isdir(RAW_DIR):
        sys.exit(f"找不到原始数据目录: {RAW_DIR}\n请在 config.py 中修改 RAW_DIR。")

    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([BASE_DIR, env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["MPLBACKEND"] = "Agg"

    print("=" * 66)
    for name, script, desc, _ in STEPS:
        print(f"  [{'RUN ' if name in plan else 'skip'}] {name:<9} {script:<26} {desc}")
    print("=" * 66)
    if args.dry_run:
        return

    t_all = time.time()
    for name, script, _, _ in STEPS:
        if name not in plan:
            continue
        print(f"\n>>> [{name}] python {script}", flush=True)
        t0 = time.time()
        ret = subprocess.run([sys.executable, os.path.join(BASE_DIR, script)], cwd=BASE_DIR, env=env)
        dt = time.time() - t0
        if ret.returncode != 0:
            print(f"\n!!! 步骤 [{name}] 失败 (exit {ret.returncode}, {dt:.1f}s), 流水线中止。")
            sys.exit(ret.returncode)
        print(f"<<< [{name}] 完成, 用时 {dt:.1f}s", flush=True)

    print(f"\n全部完成, 总用时 {time.time() - t_all:.1f}s。结果见: {OUT_DIR}")


if __name__ == "__main__":
    main()
