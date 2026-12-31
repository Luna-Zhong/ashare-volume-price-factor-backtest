"""
项目统一配置: 所有路径都在这里改, 其他脚本一律 from config import ...

项目目录 BASE_DIR 按本文件位置自动推算, 整个文件夹搬到哪里都能直接运行。
只有原始数据 (约 21GB 的万得 CSV) 放在项目外, 如有变动改 RAW_DIR / SAMPLE_POOL 即可。
"""
import os
import shutil

# ---------------- 项目内目录 (自动) ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")          # 中间数据: parquet + 月度面板
OUT_DIR = os.path.join(BASE_DIR, "output")         # 回测结果: csv / json
CHART_DIR = os.path.join(OUT_DIR, "charts")        # 图表 png

# ---------------- 原始数据 (项目外, 支持环境变量覆盖或直接修改路径) ----------------
RAW_DIR = os.environ.get("ASHARE_RAW_DIR", r"E:\量化\A股日频数据\A股日频数据")          # ASHAREEODPRICES.csv 等所在目录
SAMPLE_POOL = os.environ.get("ASHARE_SAMPLE_POOL", r"E:\量化\2013-12-31_股票池筛选明细.csv")

# ---------------- 可选: 成果额外复制到某个目录 ----------------
# 设为 None 则不复制; 例如 r"E:\量化\成果" 则每次生成的图会同步复制过去
EXPORT_DIR = None

for _d in (DATA_DIR, OUT_DIR, CHART_DIR):
    os.makedirs(_d, exist_ok=True)


def export_copy(src_path: str) -> None:
    """若设置了 EXPORT_DIR, 把生成的文件复制一份过去; 否则什么都不做。"""
    if EXPORT_DIR:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        shutil.copy2(src_path, os.path.join(EXPORT_DIR, os.path.basename(src_path)))
