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

from pathlib import Path
from typing import Optional

import pandas as pd

from backend.models import SongRecord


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
# 对外函数（占位）
# ==============================================================================
def ensure_data_file(path: str) -> None:
    """确保 CSV 文件存在且表头完整（不存在就写表头）。

    调用者: append_records, 服务启动时
    TODO: 实现待确认（表头不一致时的处理）。
    """
    raise NotImplementedError


def append_records(records: list[SongRecord], path: str) -> int:
    """把记录追加写入 CSV，返回写入条数。

    调用者: services/crawler.py :: crawl_charts
    日志: INFO 写入条数
    TODO: 实现待确认（追加时的编码 utf-8 / 并发安全）。
    """
    raise NotImplementedError


def load_latest(
    path: str,
    platform: Optional[str] = None,
    chart_key: Optional[str] = None,
) -> pd.DataFrame:
    """读取指定平台/榜单最新一批（最大 fetched_at 对应 batch）的数据。

    调用者: api/routes.py :: get_rankings
    TODO: 实现待确认（文件不存在时返回空表还是报错）。
    """
    raise NotImplementedError


def load_history(
    path: str,
    platform: str,
    chart_key: str,
    title: Optional[str] = None,
) -> pd.DataFrame:
    """读取某平台某榜的历史快照（可按歌名过滤），用于趋势图。

    调用者: services/analysis.py :: song_trend
    TODO: 实现待确认。
    """
    raise NotImplementedError


def get_last_updated(path: str) -> Optional[str]:
    """返回全表最新的 fetched_at；文件不存在或无数据时返回 None。

    调用者: api/routes.py :: get_status
    TODO: 实现待确认。
    """
    raise NotImplementedError