# -*- coding: utf-8 -*-
"""
存储模块

负责 data/rankings.csv 的初始化、追加写、最新批次查询、历史趋势查询与最后更新时间读取。
被 crawler.py / analysis.py / api/routes.py 调用；CSV 只追加不覆盖。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import csv
import threading
from pathlib import Path
from typing import Optional

import pandas as pd
from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO

from backend.models import SongRecord

# 追加写锁：Flask 多线程环境下防止并发追加写串行
_WRITE_LOCK = threading.Lock()


# ==============================================================================
# 常量
# ==============================================================================
CSV_COLUMNS = [
    "platform",
    "chart_key",
    "chart_name",
    "rank",
    "title",
    "artist",
    "score",
    "fetched_at",
    "batch_id",
]


# ==============================================================================
# 对外函数
# ==============================================================================
def ensure_data_file(path: str) -> None:
    """确保 CSV 文件存在且表头完整（不存在就写表头）。

    调用者: append_records, 服务启动时
    说明: 父目录不存在自动创建；文件不存在或为空写表头（utf-8，表头 CSV_COLUMNS）；
          文件已存在则核对首行表头，不一致打 ERROR 并抛 ValueError（不覆盖已有数据）。
    副作用: 可能创建目录、写表头文件；异常时打 ERROR 并抛 ValueError。
    """
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    if not file_path.exists() or file_path.stat().st_size == 0:
        with file_path.open("w", encoding="utf-8", newline="") as fp:
            fp.write(",".join(CSV_COLUMNS) + "\n")
        return

    with file_path.open("r", encoding="utf-8-sig", newline="") as fp:
        header_line = fp.readline().rstrip("\r\n")

    actual = header_line.split(",") if header_line else []
    if actual != CSV_COLUMNS:
        MLN_LOG_ERROR(
            "数据文件表头异常：%s，期望 %s，实际 %s；请检查或备份后删除该文件",
            str(file_path),
            CSV_COLUMNS,
            actual,
        )
        raise ValueError(
            "数据文件表头异常：%s（期望 %s，实际 %s）" % (str(file_path), CSV_COLUMNS, actual)
        )


def append_records(records: list[SongRecord], path: str) -> int:
    """把记录追加写入 CSV，返回写入条数。

    调用者: services/crawler.py :: crawl_charts
    说明: 空列表直接返回 0；先 ensure_data_file；加 _WRITE_LOCK 串行追加（utf-8）；
          每行用 rec.to_dict() 按 CSV_COLUMNS 写，score=None 写成空串。
    日志: INFO 写入条数。
    """
    if not records:
        return 0

    with _WRITE_LOCK:
        ensure_data_file(path)
        count = 0
        with Path(path).open("a", encoding="utf-8", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=CSV_COLUMNS)
            for record in records:
                writer.writerow(record.to_dict())
                count += 1

    MLN_LOG_INFO("写入 CSV %d 条 → %s", count, path)
    return count


def load_latest(
    path: str,
    platform: Optional[str] = None,
    chart_key: Optional[str] = None,
) -> pd.DataFrame:
    """读取指定平台/榜单最新一批（最大 fetched_at 对应 batch）的数据。

    调用者: api/routes.py :: get_rankings / post_chat
    说明: 文件不存在/为空/过滤后无数据 → 返回列同 CSV_COLUMNS 的空 DataFrame；
          取 fetched_at 最大值对应的全部行，按 rank 升序后重置索引。
    副作用: 只读文件，不打日志。
    """
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return pd.DataFrame(columns=CSV_COLUMNS)

    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS)

    if platform is not None:
        df = df[df["platform"] == platform]
    if chart_key is not None:
        df = df[df["chart_key"].astype(str) == str(chart_key)]

    if df.empty:
        return pd.DataFrame(columns=CSV_COLUMNS)

    latest = df["fetched_at"].max()
    latest_df = df[df["fetched_at"] == latest].copy()
    latest_df = latest_df.sort_values("rank", kind="mergesort").reset_index(drop=True)
    return latest_df


def load_all_latest(path: str) -> pd.DataFrame:
    """读取全库每个 (platform, chart_key) 各自最新一批的数据。

    调用者: api/routes.py :: post_chat（跨榜单检索用）
    说明: 文件不存在/为空/异常 → 返回列同 CSV_COLUMNS 的空 DataFrame；
          同一榜单取 fetched_at 最大值的行，按 platform / chart_key / rank 稳定排序。
    副作用: 只读文件，不打日志。
    """
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return pd.DataFrame(columns=CSV_COLUMNS)

    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS)

    if df.empty:
        return pd.DataFrame(columns=CSV_COLUMNS)

    latest = df.groupby(["platform", "chart_key"])["fetched_at"].transform("max")
    result = df[df["fetched_at"] == latest].copy()
    result = result.sort_values(["platform", "chart_key", "rank"], kind="mergesort").reset_index(drop=True)
    return result


def load_history(
    path: str,
    platform: str,
    chart_key: str,
    title: Optional[str] = None,
) -> pd.DataFrame:
    """读取某平台某榜的历史快照（可按歌名过滤），用于趋势图。

    调用者: services/analysis.py :: song_trend
    说明: 文件不存在/为空/异常 → 返回列同 CSV_COLUMNS 的空 DataFrame；
          过滤 platform、chart_key（转 str），title 非空时按 title 精确匹配；
          按 fetched_at 升序稳定排序后重置索引。
    副作用: 只读文件，不打日志。
    """
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return pd.DataFrame(columns=CSV_COLUMNS)

    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS)

    df = df[
        (df["platform"] == platform)
        & (df["chart_key"].astype(str) == str(chart_key))
    ]
    if title is not None:
        df = df[df["title"] == title]

    if df.empty:
        return pd.DataFrame(columns=CSV_COLUMNS)

    result = df.sort_values("fetched_at", kind="mergesort").reset_index(drop=True)
    return result


def get_last_updated(path: str) -> Optional[str]:
    """返回全表最新的 fetched_at；文件不存在或无数据时返回 None。

    调用者: api/routes.py :: get_status
    说明: 只读 fetched_at 一列；返回字符串形式（YYYY-MM-DD HH:MM:SS）。
    副作用: 只读文件，不打日志。
    """
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return None

    try:
        df = pd.read_csv(file_path, encoding="utf-8", usecols=["fetched_at"])
    except (pd.errors.EmptyDataError, ValueError):
        return None

    if df.empty or df["fetched_at"].dropna().empty:
        return None
    return str(df["fetched_at"].max())